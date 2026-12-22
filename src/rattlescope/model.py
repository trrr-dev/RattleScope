"""Typed AnTT report models shared by readers and presentation."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Literal

type JsonValue = str | int | float | bool | None | list[JsonValue] | dict[str, JsonValue]
type JsonObject = dict[str, JsonValue]
type Provenance = Literal["fresh", "reused", "partial", "unknown"]


class Missing(Enum):
    TOKEN = "missing"


MISSING = Missing.TOKEN


@dataclass(frozen=True)
class Value[T]:
    """Keep a missing key, JSON null and a supplied value distinct."""

    value: T | None | Missing = MISSING

    @property
    def state(self) -> Literal["missing", "null", "value"]:
        if self.value is MISSING:
            return "missing"
        if self.value is None:
            return "null"
        return "value"


@dataclass(frozen=True)
class Producer:
    version: Value[str]
    kernel_build: Value[str]


@dataclass(frozen=True)
class LargestTask:
    elaboration: Value[int]
    kernel: Value[int]


@dataclass(frozen=True)
class Steps:
    elaboration: Value[int]
    kernel: Value[int]
    generated: Value[int]
    largest_task: Value[LargestTask]
    phases: Value[JsonObject]
    spent: Value[JsonObject]
    toil: Value[JsonObject]


@dataclass(frozen=True)
class Counters:
    elab_micros: Value[int]
    kernel_micros: Value[int]
    metas_created: Value[int]
    metas_solved: Value[int]


@dataclass(frozen=True)
class InternalMemory:
    elaboration_peak_bytes: Value[int]
    elaboration_peak_charged_bytes: Value[int]
    kernel_peak_bytes: Value[int]
    kernel_peak_charged_bytes: Value[int]


@dataclass(frozen=True)
class FileCounters:
    steps: Steps
    time: Counters
    memory: InternalMemory


@dataclass(frozen=True)
class Declaration:
    name: str
    status: Value[str]
    span: Value[JsonObject]
    reused: Value[bool]
    kernel_checked: Value[bool]
    steps: Value[Steps]
    counters: Value[Counters]
    memory: Value[InternalMemory]
    errors: Value[list[JsonObject]]

    @property
    def provenance(self) -> Provenance:
        if self.reused.value is True:
            return "reused"
        if (
            self.reused.value is False
            and self.kernel_checked.value is True
            and self.status.value == "admitted"
        ):
            return "fresh"
        return "unknown"


@dataclass(frozen=True)
class ModuleReport:
    name: str
    library: Value[str]
    file: Value[str]
    came: Value[str]
    origin: Value[str]
    elaborated_this_run: Value[bool]
    reused_declarations: Value[int]
    kernel_checked: Value[bool]
    opened: Value[bool]
    verdict: Value[str]
    counts: Value[JsonObject]
    steps: Value[Steps]
    stopped: Value[JsonObject]
    declaration_reports: Value[list[JsonObject]]

    @property
    def provenance(self) -> Provenance:
        if self.came.value == "loaded" and self.origin.value == "loaded from the cache":
            if self.elaborated_this_run.value is not True and self.kernel_checked.value is not True:
                return "reused"
        if (
            self.came.value == "elaborated"
            and self.origin.value == "elaborated this run"
            and self.elaborated_this_run.value is True
            and self.kernel_checked.value is True
            and self.opened.value is not False
            and self.reused_declarations.value == 0
        ):
            return "fresh"
        if self.came.value in ("installed", "partly-installed"):
            if self.elaborated_this_run.value is not True and self.kernel_checked.value is not True:
                return "partial"
        return "unknown"


@dataclass(frozen=True)
class ReportHeader:
    antt: Value[Producer]
    verdict: str
    trust: Value[JsonObject]
    caught: Value[list[JsonObject]]


@dataclass(frozen=True)
class FileReport(ReportHeader):
    file: Value[str]
    module: str | None
    origin: Value[str]
    elaborated_this_run: Value[bool]
    reused_declarations: Value[int]
    declarations: list[Declaration]
    counters: Value[FileCounters]
    imported_modules: Value[list[JsonObject]]
    stopped: Value[JsonObject]
    kind: Literal["file"] = field(default="file", init=False)


@dataclass(frozen=True)
class DirectoryReport(ReportHeader):
    project: str
    only: Value[str]
    folder: Value[str]
    libraries: Value[list[JsonObject]]
    modules: list[ModuleReport]
    seconds: Value[int | float]
    exit_status: Value[int]
    limits: Value[JsonObject]
    sums: Value[JsonObject]
    kind: Literal["dir"] = field(default="dir", init=False)


type Report = FileReport | DirectoryReport
