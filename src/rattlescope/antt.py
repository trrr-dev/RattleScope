"""Read original FILE and DIR JSON reports without executing AnTT."""

import json
import math
from collections.abc import Callable
from pathlib import Path

from .model import (
    Counters,
    Declaration,
    DirectoryReport,
    FileCounters,
    FileReport,
    InternalMemory,
    JsonObject,
    JsonValue,
    LargestTask,
    ModuleReport,
    Producer,
    Report,
    ReportHeader,
    Steps,
    Value,
)

type Decoder[T] = Callable[[JsonValue, str], T]


class ReportError(ValueError):
    """The input could not be read as an AnTT report."""


def _object(value: JsonValue, location: str) -> JsonObject:
    if not isinstance(value, dict):
        raise ReportError(f"{location}: se esperaba un objeto JSON")
    return value


def _string(value: JsonValue, location: str) -> str:
    if not isinstance(value, str):
        raise ReportError(f"{location}: se esperaba una cadena")
    return value


def _nullable_string(value: JsonValue, location: str) -> str | None:
    return None if value is None else _string(value, location)


def _boolean(value: JsonValue, location: str) -> bool:
    if not isinstance(value, bool):
        raise ReportError(f"{location}: se esperaba un booleano")
    return value


def _integer(value: JsonValue, location: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ReportError(f"{location}: se esperaba un entero no negativo")
    return value


def _seconds(value: JsonValue, location: str) -> int | float:
    if isinstance(value, float) and math.isfinite(value) and value >= 0:
        return value
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    raise ReportError(f"{location}: se esperaba un número de segundos finito y no negativo")


def _array_of[T](decode: Decoder[T]) -> Decoder[list[T]]:
    def decode_array(value: JsonValue, location: str) -> list[T]:
        if not isinstance(value, list):
            raise ReportError(f"{location}: se esperaba una lista JSON")
        return [decode(item, f"{location}[{index}]") for index, item in enumerate(value)]

    return decode_array


class _Reader:
    def __init__(self, value: JsonValue, location: str) -> None:
        self.data = _object(value, location)
        self.location = location

    def required[T](self, key: str, decode: Decoder[T]) -> T:
        location = f"{self.location}.{key}"
        if key not in self.data:
            raise ReportError(f"{location}: falta el campo obligatorio")
        return decode(self.data[key], location)

    def optional[T](self, key: str, decode: Decoder[T]) -> Value[T]:
        if key not in self.data:
            return Value()
        value = self.data[key]
        if value is None:
            return Value(None)
        return Value(decode(value, f"{self.location}.{key}"))


def _producer(value: JsonValue, location: str) -> Producer:
    row = _Reader(value, location)
    return Producer(row.optional("version", _string), row.optional("kernel_build", _string))


def _largest_task(value: JsonValue, location: str) -> LargestTask:
    row = _Reader(value, location)
    return LargestTask(row.optional("elaboration", _integer), row.optional("kernel", _integer))


def _steps(value: JsonValue, location: str) -> Steps:
    row = _Reader(value, location)
    return Steps(
        elaboration=row.optional("elaboration", _integer),
        kernel=row.optional("kernel", _integer),
        generated=row.optional("generated", _integer),
        largest_task=row.optional("largest_task", _largest_task),
        phases=row.optional("phases", _object),
        spent=row.optional("spent", _object),
        toil=row.optional("toil", _object),
    )


def _read_counters(row: _Reader) -> Counters:
    return Counters(
        elab_micros=row.optional("elab_micros", _integer),
        kernel_micros=row.optional("kernel_micros", _integer),
        metas_created=row.optional("metas_created", _integer),
        metas_solved=row.optional("metas_solved", _integer),
    )


def _counters(value: JsonValue, location: str) -> Counters:
    return _read_counters(_Reader(value, location))


def _read_memory(row: _Reader, elaboration_prefix: str) -> InternalMemory:
    return InternalMemory(
        elaboration_peak_bytes=row.optional(f"{elaboration_prefix}_peak_bytes", _integer),
        elaboration_peak_charged_bytes=row.optional(f"{elaboration_prefix}_peak_charged_bytes", _integer),
        kernel_peak_bytes=row.optional("kernel_peak_bytes", _integer),
        kernel_peak_charged_bytes=row.optional("kernel_peak_charged_bytes", _integer),
    )


def _memory(value: JsonValue, location: str) -> InternalMemory:
    return _read_memory(_Reader(value, location), "elaboration")


def _file_counters(value: JsonValue, location: str) -> FileCounters:
    row = _Reader(value, location)
    return FileCounters(
        steps=Steps(
            elaboration=row.optional("elab_steps", _integer),
            kernel=row.optional("kernel_steps", _integer),
            generated=row.optional("generated_steps", _integer),
            largest_task=Value(),
            phases=Value(),
            spent=Value(),
            toil=Value(),
        ),
        time=_read_counters(row),
        memory=_read_memory(row, "elab"),
    )


def _declaration(value: JsonValue, location: str) -> Declaration:
    row = _Reader(value, location)
    return Declaration(
        name=row.required("name", _string),
        status=row.optional("status", _string),
        span=row.optional("span", _object),
        reused=row.optional("reused", _boolean),
        kernel_checked=row.optional("kernel_checked", _boolean),
        steps=row.optional("steps", _steps),
        counters=row.optional("counters", _counters),
        memory=row.optional("memory", _memory),
        errors=row.optional("errors", _array_of(_object)),
    )


def _module(value: JsonValue, location: str) -> ModuleReport:
    row = _Reader(value, location)
    return ModuleReport(
        name=row.required("name", _string),
        library=row.optional("library", _string),
        file=row.optional("file", _string),
        came=row.optional("came", _string),
        origin=row.optional("origin", _string),
        elaborated_this_run=row.optional("elaborated_this_run", _boolean),
        reused_declarations=row.optional("reused_declarations", _integer),
        kernel_checked=row.optional("kernel_checked", _boolean),
        opened=row.optional("opened", _boolean),
        verdict=row.optional("verdict", _string),
        counts=row.optional("counts", _object),
        steps=row.optional("steps", _steps),
        stopped=row.optional("stopped", _object),
        declaration_reports=row.optional("declaration_reports", _array_of(_object)),
    )


def _file_report(row: _Reader, header: ReportHeader) -> FileReport:
    return FileReport(
        antt=header.antt,
        verdict=header.verdict,
        trust=header.trust,
        caught=header.caught,
        file=row.optional("file", _string),
        module=row.required("module", _nullable_string),
        origin=row.optional("origin", _string),
        elaborated_this_run=row.optional("elaborated_this_run", _boolean),
        reused_declarations=row.optional("reused_declarations", _integer),
        declarations=row.required("declarations", _array_of(_declaration)),
        counters=row.optional("counters", _file_counters),
        imported_modules=row.optional("modules", _array_of(_object)),
        stopped=row.optional("stopped", _object),
    )


def _directory_report(row: _Reader, header: ReportHeader) -> DirectoryReport:
    return DirectoryReport(
        antt=header.antt,
        verdict=header.verdict,
        trust=header.trust,
        caught=header.caught,
        project=row.required("project", _string),
        only=row.optional("only", _string),
        folder=row.optional("folder", _string),
        libraries=row.optional("libraries", _array_of(_object)),
        modules=row.required("modules", _array_of(_module)),
        seconds=row.optional("seconds", _seconds),
        exit_status=row.optional("exit_status", _integer),
        limits=row.optional("limits", _object),
        sums=row.optional("sums", _object),
    )


def parse_report(value: JsonValue) -> Report:
    row = _Reader(value, "$")
    is_file = {"module", "declarations"} <= row.data.keys()
    is_directory = {"project", "modules"} <= row.data.keys()
    if is_file == is_directory:
        raise ReportError("la raíz no identifica un único informe AnTT FILE o DIR")
    header = ReportHeader(
        antt=row.optional("antt", _producer),
        verdict=row.required("verdict", _string),
        trust=row.optional("trust", _object),
        caught=row.optional("caught", _array_of(_object)),
    )
    if is_file:
        return _file_report(row, header)
    return _directory_report(row, header)


def _unique_keys(pairs: list[tuple[str, JsonValue]]) -> JsonObject:
    result: JsonObject = {}
    for key, value in pairs:
        if key in result:
            raise ReportError(f"JSON inválido: clave duplicada {key!r}")
        result[key] = value
    return result


def _reject_constant(token: str) -> None:
    raise ReportError(f"JSON inválido: número no finito {token}")


def _finite_float(token: str) -> float:
    value = float(token)
    if not math.isfinite(value):
        raise ReportError(f"JSON inválido: número fuera de rango {token}")
    return value


def load_report(path: Path) -> Report:
    try:
        with path.open(encoding="utf-8") as source:
            value = json.load(
                source,
                object_pairs_hook=_unique_keys,
                parse_constant=_reject_constant,
                parse_float=_finite_float,
            )
        return parse_report(value)
    except FileNotFoundError as exc:
        raise ReportError(f"{path}: archivo inexistente") from exc
    except OSError as exc:
        raise ReportError(f"{path}: no se pudo leer el archivo: {exc.strerror}") from exc
    except UnicodeError as exc:
        raise ReportError(f"{path}: el archivo no es UTF-8 válido") from exc
    except json.JSONDecodeError as exc:
        raise ReportError(f"{path}: JSON inválido (línea {exc.lineno}, columna {exc.colno})") from exc
    except ReportError as exc:
        raise ReportError(f"{path}: {exc}") from exc
    except (ValueError, RecursionError) as exc:
        raise ReportError(f"{path}: JSON inválido o fuera de los límites del lector") from exc
