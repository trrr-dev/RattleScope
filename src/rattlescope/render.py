"""Text and JSON presentation for AnTT imports and comparisons."""

import json
from dataclasses import fields, is_dataclass
from typing import Literal

from .compare import Comparison, Metric, Row, producer_id, reported_limits, selected_steps, summarize
from .model import (
    MISSING,
    Declaration,
    DirectoryReport,
    FileCounters,
    FileReport,
    JsonObject,
    JsonValue,
    ModuleReport,
    Producer,
    Report,
    Steps,
    Value,
)

type OutputFormat = Literal["text", "json"]

_PROVENANCE_LABELS = {
    "fresh": "actual",
    "reused": "caché",
    "partial": "registros reutilizados",
    "unknown": "desconocida",
}


def _json_value(value: object) -> JsonValue:
    if isinstance(value, Value):
        return {
            "state": value.state,
            "value": None if value.value is MISSING else _json_value(value.value),
        }
    if is_dataclass(value):
        result = {item.name: _json_value(getattr(value, item.name)) for item in fields(value)}
        if isinstance(value, FileReport):
            result["totals"] = result.pop("counters")
        if isinstance(value, (Declaration, ModuleReport)):
            result["provenance"] = value.provenance
        return result
    if isinstance(value, dict):
        return {key: _json_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_value(item) for item in value]
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    raise TypeError(f"valor no serializable: {type(value).__name__}")


def _display(value: object) -> str:
    if isinstance(value, Value):
        value = value.value
    if value is MISSING:
        return "ausente"
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    text = str(value)
    return "".join(char if char.isprintable() else ascii(char)[1:-1] for char in text)


def _step_cells(steps: Value[Steps]) -> tuple[str, str, str]:
    if not isinstance(steps.value, Steps):
        label = _display(steps)
        return label, label, label
    return (
        _display(steps.value.elaboration),
        _display(steps.value.kernel),
        _display(steps.value.generated),
    )


def _diagnostic(error: JsonObject) -> str:
    kind = error.get("kind")
    limit = error.get("limit")
    label = _display(kind) if isinstance(kind, str) else "sin tipo informado"
    if isinstance(limit, str):
        return f"{label} ({_display(limit)})"
    return label


def _declaration_diagnostics(row: Declaration) -> str:
    if isinstance(row.errors.value, list):
        return ", ".join(_diagnostic(error) for error in row.errors.value) or "—"
    return _display(row.errors)


def _module_diagnostics(row: ModuleReport) -> str:
    labels = []
    if isinstance(row.stopped.value, dict):
        labels.append(_diagnostic(row.stopped.value))
    if isinstance(row.declaration_reports.value, list):
        for report in row.declaration_reports.value:
            errors = report.get("errors")
            if isinstance(errors, list):
                labels.extend(_diagnostic(error) for error in errors if isinstance(error, dict))
        return ", ".join(labels) or "—"
    return ", ".join(labels) or _display(row.declaration_reports)


def _file_lines(report: FileReport) -> list[str]:
    lines = [
        f"Archivo: {_display(report.file)}; módulo: {_display(report.module)}",
        f"Declaraciones: {len(report.declarations)}; reutilizadas: {_display(report.reused_declarations)}",
    ]
    if isinstance(report.counters.value, FileCounters):
        totals = report.counters.value
        elaboration, kernel, generated = _step_cells(Value(totals.steps))
        steps_label = "Pasos parciales" if report.verdict == "step-limit" else "Pasos totales"
        lines.extend(
            [
                f"{steps_label}: elaboración {elaboration}; núcleo {kernel}; generados {generated}",
                f"Tiempo de pared (µs): elaboración {_display(totals.time.elab_micros)}; "
                f"núcleo {_display(totals.time.kernel_micros)}",
                f"Pico interno (bytes): elaboración {_display(totals.memory.elaboration_peak_bytes)} "
                f"(imputado {_display(totals.memory.elaboration_peak_charged_bytes)}); "
                f"núcleo {_display(totals.memory.kernel_peak_bytes)} "
                f"(imputado {_display(totals.memory.kernel_peak_charged_bytes)})",
            ]
        )
    else:
        lines.append(f"Contadores del archivo: {_display(report.counters)}")
    if isinstance(report.stopped.value, dict):
        lines.append(f"Detenido: {_diagnostic(report.stopped.value)}")
    lines.append("Declaración | Estado | Procedencia | Elaboración | Núcleo | Generados | Diagnóstico")
    for row in report.declarations:
        provenance = _PROVENANCE_LABELS[row.provenance]
        if row.reused.value is False and row.kernel_checked.value is False:
            provenance = "no reutilizada (incompleta)"
        cells = (
            _display(row.name),
            _display(row.status),
            provenance,
            *_step_cells(row.steps),
            _declaration_diagnostics(row),
        )
        lines.append(" | ".join(cells))
    return lines


def _directory_lines(report: DirectoryReport) -> list[str]:
    counts = report.sums.value
    admitted = counts.get("admitted", MISSING) if isinstance(counts, dict) else MISSING
    reused = sum(row.provenance == "reused" for row in report.modules)
    lines = [
        f"Proyecto: {_display(report.project)}; salida informada por AnTT: {_display(report.exit_status)}",
        f"Módulos: {len(report.modules)}; cargados de caché: {reused}; declaraciones admitidas: {_display(admitted)}",
        f"Tiempo de pared de la sesión (s): {_display(report.seconds)}",
        "Módulo | Veredicto | Procedencia | Elaboración | Núcleo | Generados | Diagnóstico",
    ]
    for row in report.modules:
        cells = (
            _display(row.name),
            _display(row.verdict),
            _PROVENANCE_LABELS[row.provenance],
            *_step_cells(row.steps),
            _module_diagnostics(row),
        )
        lines.append(" | ".join(cells))
    return lines


def _render_text(report: Report) -> str:
    lines = [f"AnTT {report.kind.upper()} — {_display(report.verdict)}"]
    if isinstance(report.antt.value, Producer):
        producer = report.antt.value
        lines.append(f"Versión: {_display(producer.version)}; build: {_display(producer.kernel_build)}")
    if isinstance(report, FileReport):
        lines.extend(_file_lines(report))
    else:
        lines.extend(_directory_lines(report))
    if isinstance(report.caught.value, list) and report.caught.value:
        lines.append(f"Incidencias internas comunicadas por AnTT: {len(report.caught.value)}")
    return "\n".join(lines)


def render_error(error: Exception) -> str:
    return f"rattlescope: error: {_display(error)}"


def _document(command: str, **payload: JsonValue) -> str:
    return json.dumps({"schema_version": 1, "command": command, **payload}, ensure_ascii=False)


def render_import(report: Report, output_format: OutputFormat) -> str:
    if output_format == "json":
        return _document("import", report=_json_value(report))
    return _render_text(report)


def _metadata(report: Report) -> JsonObject:
    version, build = producer_id(report)
    metadata: JsonObject = {
        "kind": report.kind, "version": version, "build": build, "verdict": report.verdict,
        "caught": _json_value(report.caught), "limits": reported_limits(report),
    }
    if isinstance(report, FileReport):
        metadata.update(
            module=report.module, totals=_json_value(report.counters), stopped=_json_value(report.stopped),
        )
    else:
        metadata.update(
            project=report.project, only=_json_value(report.only), folder=_json_value(report.folder),
            seconds=_json_value(report.seconds), sums=_json_value(report.sums),
        )
        if report.exit_status.value is not MISSING:
            metadata["exit_code"] = report.exit_status.value
    return metadata


def _side(rows: tuple[Row, ...], metric: Metric) -> JsonValue:
    if not rows:
        return None
    if len(rows) > 1:
        return {"ambiguous": [_side((row,), metric) for row in rows]}
    row = rows[0]
    data: JsonObject = {
        "provenance": row.provenance, "value": _json_value(selected_steps(row.steps, metric)),
        "steps": _json_value(row.steps), "kernel_checked": _json_value(row.kernel_checked),
    }
    if isinstance(row, Declaration):
        data.update(
            status=_json_value(row.status), errors=_json_value(row.errors), reused=_json_value(row.reused),
            time=_json_value(row.counters), memory=_json_value(row.memory),
        )
    else:
        data.update(
            verdict=_json_value(row.verdict), came=_json_value(row.came), origin=_json_value(row.origin),
            stopped=_json_value(row.stopped), declaration_reports=_json_value(row.declaration_reports),
            reused_declarations=_json_value(row.reused_declarations),
        )
    return data


def _comparison_json(result: Comparison, summary: JsonObject) -> str:
    scope_field = "module" if isinstance(result.base, FileReport) else "library"
    return _document(
        "compare",
        metric=result.metric,
        unit="steps",
        compatibility={
            "status": "incompatible" if result.incompatibilities else "compatible",
            "reasons": list(result.incompatibilities),
        },
        base=_metadata(result.base),
        candidate=_metadata(result.candidate),
        summary={**summary, "total": _json_value(result.total)},
        entries=[
            {
                "identity": {scope_field: entry.identity[0], "name": entry.identity[1]},
                "base": _side(entry.base, result.metric),
                "candidate": _side(entry.candidate, result.metric),
                "delta": entry.delta,
                "delta_percent": entry.delta_percent,
                "classification": entry.classification,
                "reason": entry.reason,
            }
            for entry in result.entries
        ],
    )


def _signed(delta: int | None) -> str:
    if delta is None:
        return "—"
    return f"{delta:+d}" if delta else "0"


def _side_text(rows: tuple[Row, ...], metric: Metric) -> str:
    if len(rows) != 1:
        return "identidad ambigua" if rows else "—"
    row = rows[0]
    value = _display(selected_steps(row.steps, metric))
    if row.provenance in ("reused", "partial"):
        return f"{value} ({_PROVENANCE_LABELS[row.provenance]})"
    return value


def _comparison_text(result: Comparison, summary: JsonObject) -> str:
    base, candidate = result.base, result.candidate
    lines = [
        f"AnTT compare — {result.metric} (pasos)",
        f"Base: {base.kind.upper()} / {_display(base.verdict)}; "
        f"candidata: {candidate.kind.upper()} / {_display(candidate.verdict)}",
    ]
    if result.incompatibilities:
        lines.append("Compatibilidad: incompatible — " + "; ".join(result.incompatibilities))
        return "\n".join(lines)
    lines.append("Compatibilidad: compatible — diferencias observadas")
    if result.total is not None:
        total = result.total
        reason = f" ({total.reason})" if total.reason else ""
        lines.append(
            f"Total FILE: {_display(total.base)} → {_display(total.candidate)}; "
            f"Δ {_signed(total.delta)}{reason}"
        )
    if isinstance(base, DirectoryReport) and isinstance(candidate, DirectoryReport):
        lines.append(
            f"Tiempo de pared de la sesión (s, contexto): {_display(base.seconds)} → {_display(candidate.seconds)}"
        )
    lines.append(
        f"Entradas: {summary['entries']}; comparadas: {summary['compared']}; con caché: {summary['cached']}"
    )
    lines.append("Entidad | Base | Candidata | Δ | Δ% | Resultado")
    for entry in result.entries:
        result_text = entry.classification
        if entry.reason:
            result_text += f": {entry.reason}"
        if entry.classification in ("error", "step-limit", "new-step-limit", "limit-regression"):
            diagnostics = []
            for row in entry.candidate + entry.base:
                label = _declaration_diagnostics(row) if isinstance(row, Declaration) else _module_diagnostics(row)
                if label not in ("—", "ausente", "null") and label not in diagnostics:
                    diagnostics.append(label)
                elif entry.classification == "error":
                    status = row.status if isinstance(row, Declaration) else row.verdict
                    if status.state == "value" and status.value not in ("admitted", "accepted"):
                        diagnostics.append(_display(status))
            if diagnostics:
                result_text += f" [{'; '.join(diagnostics)}]"
        percent = f"{entry.delta_percent:+.2f}%" if entry.delta_percent else (
            "0.00%" if entry.delta_percent == 0 else "—"
        )
        lines.append(" | ".join((
            _display(entry.identity[1]),
            _side_text(entry.base, result.metric),
            _side_text(entry.candidate, result.metric),
            _signed(entry.delta),
            percent,
            result_text,
        )))
    return "\n".join(lines)


def render_comparison(result: Comparison, output_format: OutputFormat) -> str:
    summary = summarize(result.entries)
    if output_format == "json":
        return _comparison_json(result, summary)
    return _comparison_text(result, summary)
