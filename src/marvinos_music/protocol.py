"""Backend-neutral request and capability types.

The frontend never imports a model runtime. It asks a backend worker to
describe itself, then renders whatever fields and tasks that worker lists.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


FIELD_KINDS = ("text", "multiline", "number", "bool", "choice", "file")


@dataclass
class FieldSpec:
    id: str
    label: str
    kind: str
    tasks: list[str] = field(default_factory=list)
    default: Any = None
    optional: bool = False
    minimum: float | None = None
    maximum: float | None = None
    step: float | None = None
    choices: list[str] = field(default_factory=list)
    placeholder: str = ""
    help: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FieldSpec:
        return cls(
            id=str(data["id"]),
            label=str(data.get("label") or data["id"]),
            kind=str(data.get("kind") or "text"),
            tasks=list(data.get("tasks") or []),
            default=data.get("default"),
            optional=bool(data.get("optional", False)),
            minimum=data.get("minimum"),
            maximum=data.get("maximum"),
            step=data.get("step"),
            choices=list(data.get("choices") or []),
            placeholder=str(data.get("placeholder") or ""),
            help=str(data.get("help") or ""),
        )


@dataclass
class TaskSpec:
    id: str
    label: str
    needs_source: bool = False
    help: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TaskSpec:
        return cls(
            id=str(data["id"]),
            label=str(data.get("label") or data["id"]),
            needs_source=bool(data.get("needs_source", False)),
            help=str(data.get("help") or ""),
        )


@dataclass
class BackendInfo:
    id: str
    title: str
    ready: bool
    ready_detail: str
    tasks: list[TaskSpec]
    fields: list[FieldSpec]
    license: str = ""
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "ready": self.ready,
            "ready_detail": self.ready_detail,
            "license": self.license,
            "notes": self.notes,
            "tasks": [task.to_dict() for task in self.tasks],
            "fields": [item.to_dict() for item in self.fields],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BackendInfo:
        return cls(
            id=str(data["id"]),
            title=str(data.get("title") or data["id"]),
            ready=bool(data.get("ready", False)),
            ready_detail=str(data.get("ready_detail") or ""),
            license=str(data.get("license") or ""),
            notes=str(data.get("notes") or ""),
            tasks=[TaskSpec.from_dict(item) for item in data.get("tasks") or []],
            fields=[FieldSpec.from_dict(item) for item in data.get("fields") or []],
        )

    def fields_for(self, task_id: str) -> list[FieldSpec]:
        visible: list[FieldSpec] = []
        for item in self.fields:
            if not item.tasks or task_id in item.tasks:
                visible.append(item)
        return visible


@dataclass
class GenerateRequest:
    task: str
    values: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {"task": self.task, "values": dict(self.values)}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GenerateRequest:
        return cls(task=str(data.get("task") or ""), values=dict(data.get("values") or {}))


@dataclass
class GenerateResult:
    path: str
    backend: str
    task: str
    detail: str = ""
    meta: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GenerateResult:
        return cls(
            path=str(data["path"]),
            backend=str(data.get("backend") or ""),
            task=str(data.get("task") or ""),
            detail=str(data.get("detail") or ""),
            meta=dict(data.get("meta") or {}),
        )
