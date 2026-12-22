"""Compare observed verification costs without running AnTT."""

import posixpath
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import PureWindowsPath
from typing import Literal

from .model import (
    MISSING, Declaration, DirectoryReport, FileCounters, FileReport, JsonObject,
    JsonValue, ModuleReport, Producer, Report, Steps, Value,
)

type Metric = Literal["kernel", "elaboration", "generated"]
METRICS = ("kernel", "elaboration", "generated")
type Row = Declaration | ModuleReport
type Identity = tuple[str | None, str]
type Classification = Literal[
    "increased", "decreased", "unchanged", "added", "removed", "not-comparable",
    "step-limit", "new-step-limit", "limit-regression", "error",
]


@dataclass(frozen=True)
class Entry:
    identity: Identity
    base: tuple[Row, ...]
    candidate: tuple[Row, ...]
    classification: Classification
    reason: str | None = None
    delta: int | None = None
    delta_percent: float | None = None


@dataclass(frozen=True)
class Total:
    base: Value[int]
    candidate: Value[int]
    delta: int | None
    reason: str | None


@dataclass(frozen=True)
class Comparison:
    base: Report
    candidate: Report
    metric: Metric
    incompatibilities: tuple[str, ...]
    entries: tuple[Entry, ...]
    total: Total | None


def selected_steps(steps: Value[Steps], metric: Metric) -> Value[int]:
    if isinstance(steps.value, Steps):
        return getattr(steps.value, metric)
    return Value(steps.value)


def producer_id(report: Report) -> tuple[str | None, str | None]:
    producer = report.antt.value
    if isinstance(producer, Producer):
        version, build = producer.version.value, producer.kernel_build.value
        return version if isinstance(version, str) else None, build if isinstance(build, str) else None
    return None, None


def _library_names(report: DirectoryReport) -> tuple[str, ...]:
    libraries = report.libraries.value
    if isinstance(libraries, list):
        return tuple(sorted(library["name"] for library in libraries if isinstance(library.get("name"), str)))
    return ()


def _path(text: str) -> str:
    return posixpath.normpath(text.replace("\\", "/"))


def _absolute(path: str) -> bool:
    return posixpath.isabs(path) or PureWindowsPath(path).is_absolute()


def _project_folder(report: DirectoryReport) -> str | None:
    if not isinstance(report.folder.value, str):
        return None
    folder = _path(report.folder.value)
    project_dir = posixpath.dirname(_path(report.project)) or "."
    if _absolute(folder) == _absolute(project_dir):
        return posixpath.relpath(folder, project_dir)
    return folder


def _incompatibilities(base: Report, candidate: Report) -> tuple[str, ...]:
    if base.kind != candidate.kind:
        return ("tipo de informe distinto (FILE frente a DIR)",)

    reasons = []
    for label, left, right in zip(("versión", "build"), producer_id(base), producer_id(candidate)):
        if not left or not right:
            reasons.append(f"{label} de AnTT no acreditado en ambos informes")
        elif left != right:
            reasons.append(f"{label} de AnTT distinto")
    if isinstance(base, FileReport) and isinstance(candidate, FileReport):
        if not base.module or not candidate.module:
            reasons.append("módulo principal no acreditado en ambos informes")
        elif base.module != candidate.module:
            reasons.append("módulo principal distinto")
    if isinstance(base, DirectoryReport) and isinstance(candidate, DirectoryReport):
        left, right = _path(base.project), _path(candidate.project)
        if _absolute(left) or _absolute(right):
            left, right = posixpath.basename(left), posixpath.basename(right)
        if left != right:
            reasons.append("proyecto distinto")
        if (
            _library_names(base) != _library_names(candidate)
            or base.only != candidate.only
            or _project_folder(base) != _project_folder(candidate)
        ):
            reasons.append("alcance del proyecto distinto")
    return tuple(reasons)


def reported_limits(report: Report) -> JsonObject:
    trust = report.trust.value
    if isinstance(report, DirectoryReport) and isinstance(report.limits.value, dict):
        return report.limits.value
    if isinstance(trust, dict) and isinstance(limits := trust.get("limits"), dict):
        return limits
    return {}


def _different_settings(base: Report, candidate: Report) -> bool:
    left_limits, right_limits = reported_limits(base), reported_limits(candidate)
    if any(
        type(left_limits[key]) is int and type(right_limits[key]) is int
        and left_limits[key] != right_limits[key]
        for key in left_limits.keys() & right_limits.keys()
    ):
        return True
    left, right = base.trust.value, candidate.trust.value
    return isinstance(left, dict) and isinstance(right, dict) and any(
        left[key] is not None and right[key] is not None and left[key] != right[key]
        for key in ("assumed", "native_extensions", "plugins", "interfaces")
        if key in left and key in right
    )


def _same_step_budget(base: Report, candidate: Report) -> bool:
    left, right = reported_limits(base).get("steps"), reported_limits(candidate).get("steps")
    return type(left) is int and left >= 0 and type(right) is int and left == right


def _indexed_rows(report: Report) -> dict[Identity, list[Row]]:
    rows = defaultdict(list)
    if isinstance(report, FileReport):
        for declaration in report.declarations:
            rows[report.module, declaration.name].append(declaration)
    else:
        for module in report.modules:
            library = module.library.value
            rows[library if isinstance(library, str) else None, module.name].append(module)
    return rows


def _diagnostics(row: Row) -> list[JsonValue]:
    if isinstance(row, Declaration):
        return row.errors.value if isinstance(row.errors.value, list) else []
    diagnostics: list[JsonValue] = [row.stopped.value] if isinstance(row.stopped.value, dict) else []
    if isinstance(row.declaration_reports.value, list):
        for declaration in row.declaration_reports.value:
            errors = declaration.get("errors")
            if isinstance(errors, list):
                diagnostics.extend(errors)
    return diagnostics


def _at_step_limit(row: Row) -> bool:
    return (
        isinstance(row, ModuleReport) and row.verdict.value == "step-limit"
    ) or any(
        isinstance(error, dict) and error.get("kind") == "ResourceLimit" and error.get("limit") == "steps"
        for error in _diagnostics(row)
    )


def _failed(row: Row) -> bool:
    if _diagnostics(row):
        return True
    if isinstance(row, Declaration):
        return row.status.value not in ("admitted", "axiom", "has-holes", MISSING, None)
    return row.verdict.value not in ("accepted", "accepted:with-axioms", "accepted:with-holes", MISSING, None)


def _complete(row: Row) -> bool:
    return (
        row.provenance == "fresh" and not _diagnostics(row)
        and (isinstance(row, Declaration) or row.verdict.value == "accepted")
    )


def _same_steps(base: Row, candidate: Row) -> bool:
    left, right = base.steps.value, candidate.steps.value
    return isinstance(left, Steps) and isinstance(right, Steps) and all(
        getattr(left, metric) == getattr(right, metric) for metric in (*METRICS, "largest_task")
    )


def _report_stopped(report: Report) -> bool:
    return bool(isinstance(report.caught.value, list) and report.caught.value) or (
        isinstance(report, FileReport) and report.stopped.state == "value"
    )


def _entry_result(
    left: tuple[Row, ...], right: tuple[Row, ...], metric: Metric,
    base: Report, candidate: Report, settings_differ: bool,
) -> tuple[Classification, str | None, int | None, float | None]:
    if len(left) > 1 or len(right) > 1:
        return "not-comparable", "identidad duplicada", None, None
    old = left[0] if left else None
    new = right[0] if right else None
    accepted = base.verdict == candidate.verdict == "accepted" and not (
        _report_stopped(base) or _report_stopped(candidate)
    )

    if any(_at_step_limit(row) for row in left + right):
        if (
            old is not None and new is not None and _complete(old) and not _at_step_limit(old)
            and _at_step_limit(new) and base.verdict == "accepted" and not _report_stopped(base)
            and new.provenance not in ("reused", "partial")
        ):
            attempted = (
                new.reused.value is False if isinstance(new, Declaration) else
                new.came.value == "elaborated" and new.origin.value == "elaborated this run"
                and new.elaborated_this_run.value is True and new.reused_declarations.value == 0
            )
            if attempted and not settings_differ and _same_step_budget(base, candidate):
                return "limit-regression", "límite de pasos con el mismo presupuesto", None, None
            return "new-step-limit", "comprobación parcial por límite de pasos", None, None
        return "step-limit", "límite de pasos sin transición acreditada", None, None
    if old is None or new is None:
        if accepted:
            return ("added" if old is None else "removed"), None, None, None
        return "not-comparable", "contraparte no observada en informes incompletos", None, None
    if _failed(old) or _failed(new):
        return "error", "estado o diagnóstico sin comprobación completa", None, None
    if "reused" in (old.provenance, new.provenance):
        return "not-comparable", "caché", None, None
    if "partial" in (old.provenance, new.provenance):
        return "not-comparable", "registros reutilizados", None, None
    if settings_differ:
        return "not-comparable", "configuración informada distinta", None, None
    if not accepted and not (
        isinstance(base, FileReport) and base.verdict == "accepted" and candidate.verdict == "step-limit"
        and not (_report_stopped(base) or _report_stopped(candidate)) and _same_steps(old, new)
    ):
        return "not-comparable", "veredicto global o cobertura no completos", None, None
    old_cost, new_cost = selected_steps(old.steps, metric).value, selected_steps(new.steps, metric).value
    if not isinstance(old_cost, int) or not isinstance(new_cost, int):
        return "not-comparable", "medida nula o ausente", None, None
    if not (_complete(old) and _complete(new)):
        return "not-comparable", "comprobación nueva y completa no acreditada", None, None
    delta = new_cost - old_cost
    classification = "increased" if delta > 0 else "decreased" if delta < 0 else "unchanged"
    try:
        percent = (delta * 100) / old_cost if old_cost else None
    except OverflowError:
        percent = None
    return classification, None, delta, percent


def _total(base: FileReport, candidate: FileReport, metric: Metric, settings_differ: bool) -> Total:
    def cost(report: FileReport) -> Value[int]:
        counters = report.counters.value
        return selected_steps(Value(counters.steps), metric) if isinstance(counters, FileCounters) else Value(counters)

    old, new = cost(base), cost(candidate)
    for report in (base, candidate):
        if report.verdict != "accepted" or _report_stopped(report):
            return Total(old, new, None, "informe no completo")
        if (
            isinstance(report.reused_declarations.value, int) and report.reused_declarations.value > 0
            or not all(_complete(row) for row in report.declarations)
            or len(_indexed_rows(report)) != len(report.declarations)
        ):
            return Total(old, new, None, "total con filas reutilizadas, ambiguas o incompletas")
    if settings_differ:
        return Total(old, new, None, "configuración informada distinta")
    if isinstance(old.value, int) and isinstance(new.value, int):
        return Total(old, new, new.value - old.value, None)
    return Total(old, new, None, "medida nula o ausente")


def _sort_key(entry: Entry) -> tuple[int, int, str, bool, str]:
    priority = {
        "limit-regression": 0, "new-step-limit": 0, "step-limit": 0, "error": 0,
        "increased": 1, "decreased": 2, "unchanged": 3,
    }
    scope, name = entry.identity
    return priority.get(entry.classification, 4), -(entry.delta or 0), scope or "", scope is not None, name


def summarize(entries: tuple[Entry, ...]) -> JsonObject:
    return {
        "entries": len(entries),
        "compared": sum(entry.delta is not None for entry in entries),
        "cached": sum(
            any(row.provenance == "reused" for row in entry.base + entry.candidate) for entry in entries
        ),
        "counts": dict(Counter(entry.classification for entry in entries)),
    }


def compare_reports(base: Report, candidate: Report, metric: Metric = "kernel") -> Comparison:
    reasons = _incompatibilities(base, candidate)
    if reasons:
        return Comparison(base, candidate, metric, reasons, (), None)
    left, right = _indexed_rows(base), _indexed_rows(candidate)
    settings_differ = _different_settings(base, candidate)
    entries = []
    for identity in left.keys() | right.keys():
        old, new = tuple(left.get(identity, ())), tuple(right.get(identity, ()))
        result = _entry_result(old, new, metric, base, candidate, settings_differ)
        entries.append(Entry(identity, old, new, *result))
    total = None
    if isinstance(base, FileReport) and isinstance(candidate, FileReport):
        total = _total(base, candidate, metric, settings_differ)
    return Comparison(base, candidate, metric, (), tuple(sorted(entries, key=_sort_key)), total)
