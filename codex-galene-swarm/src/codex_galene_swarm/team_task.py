from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_ALLOWED_OUTPUT_KINDS = ("code", "unified_diff", "analysis")


def _validate_id(value: object, name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string")
    if not _SAFE_ID_RE.fullmatch(value):
        raise ValueError(
            f"{name} must be 1..64 characters of alphanumeric, underscore, or hyphen"
        )
    return value


def _validate_text(value: object, name: str, max_len: int, allow_blank: bool) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string")
    if not allow_blank and not value.strip():
        raise ValueError(f"{name} must be nonblank")
    if len(value) > max_len:
        raise ValueError(f"{name} must be at most {max_len} characters")
    return value


def _validate_list(value: object, name: str) -> List[str]:
    if not isinstance(value, list):
        raise ValueError(f"{name} must be a list")
    if len(value) > 32:
        raise ValueError(f"{name} must contain at most 32 items")
    result: List[str] = []
    for item in value:
        if not isinstance(item, str):
            raise ValueError(f"items in {name} must be strings")
        if not item.strip():
            raise ValueError(f"items in {name} must be nonblank")
        if len(item) > 1000:
            raise ValueError(f"items in {name} must be at most 1000 characters")
        result.append(item)
    return result


def _validate_allowed_file(value: object, index: int) -> str:
    if not isinstance(value, str):
        raise ValueError("allowed_files items must be strings")
    path = value
    if "\\" in path:
        raise ValueError("allowed_files must use forward slashes only")
    if ":" in path:
        raise ValueError("allowed_files must not contain drive letters or colons")
    if path.startswith("/"):
        raise ValueError("allowed_files must be relative paths")
    segments = path.split("/")
    for segment in segments:
        if segment == "" or segment == "." or segment == "..":
            raise ValueError(
                "allowed_files must not contain empty, dot, or dotdot segments"
            )
    return path


def _validate_max_tokens(value: object) -> Optional[int]:
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError("max_tokens must be an integer or None")
    if not isinstance(value, int):
        raise ValueError("max_tokens must be an integer or None")
    if value <= 0:
        raise ValueError("max_tokens must be positive")
    return value


@dataclass(frozen=True)
class BoardTask:
    task_id: str
    agent_id: str
    objective: str
    context: str = ""
    allowed_files: Tuple[str, ...] = ()
    acceptance_checks: Tuple[str, ...] = ()
    depends_on: Tuple[str, ...] = ()
    output_kind: str = "analysis"
    max_tokens: Optional[int] = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "task_id", _validate_id(self.task_id, "task_id"))
        object.__setattr__(self, "agent_id", _validate_id(self.agent_id, "agent_id"))
        object.__setattr__(
            self,
            "objective",
            _validate_text(self.objective, "objective", 4000, allow_blank=False),
        )
        object.__setattr__(
            self,
            "context",
            _validate_text(self.context, "context", 16000, allow_blank=True),
        )
        if not isinstance(self.allowed_files, tuple):
            object.__setattr__(self, "allowed_files", tuple(self.allowed_files))
        if not isinstance(self.acceptance_checks, tuple):
            object.__setattr__(
                self, "acceptance_checks", tuple(self.acceptance_checks)
            )
        if not isinstance(self.depends_on, tuple):
            object.__setattr__(self, "depends_on", tuple(self.depends_on))

        if len(self.allowed_files) > 32:
            raise ValueError("allowed_files must contain at most 32 items")
        for i, item in enumerate(self.allowed_files):
            object.__setattr__(
                self,
                "allowed_files",
                (
                    *self.allowed_files[:i],
                    _validate_allowed_file(item, i),
                    *self.allowed_files[i + 1 :],
                ),
            )

        if len(self.acceptance_checks) > 32:
            raise ValueError("acceptance_checks must contain at most 32 items")
        for i, item in enumerate(self.acceptance_checks):
            if not isinstance(item, str):
                raise ValueError("acceptance_checks items must be strings")
            if not item.strip():
                raise ValueError("acceptance_checks items must be nonblank")
            if len(item) > 1000:
                raise ValueError("acceptance_checks items must be at most 1000 chars")
            object.__setattr__(
                self,
                "acceptance_checks",
                (
                    *self.acceptance_checks[:i],
                    item,
                    *self.acceptance_checks[i + 1 :],
                ),
            )

        if len(self.depends_on) > 32:
            raise ValueError("depends_on must contain at most 32 items")
        for i, item in enumerate(self.depends_on):
            if not isinstance(item, str):
                raise ValueError("depends_on items must be strings")
            if not item.strip():
                raise ValueError("depends_on items must be nonblank")
            if len(item) > 1000:
                raise ValueError("depends_on items must be at most 1000 chars")
            object.__setattr__(
                self,
                "depends_on",
                (*self.depends_on[:i], item, *self.depends_on[i + 1 :]),
            )

        if self.output_kind not in _ALLOWED_OUTPUT_KINDS:
            raise ValueError(
                "output_kind must be one of code, unified_diff, analysis"
            )
        if self.output_kind in ("code", "unified_diff") and not self.allowed_files:
            raise ValueError(
                f"output_kind '{self.output_kind}' requires non-empty allowed_files"
            )
        object.__setattr__(self, "max_tokens", _validate_max_tokens(self.max_tokens))

    @classmethod
    def from_dict(cls, value: dict) -> "BoardTask":
        if not isinstance(value, dict):
            raise TypeError("value must be a dict")
        known_fields = {
            "task_id",
            "agent_id",
            "objective",
            "context",
            "allowed_files",
            "acceptance_checks",
            "depends_on",
            "output_kind",
            "max_tokens",
        }
        unknown = set(value.keys()) - known_fields
        if unknown:
            raise ValueError(f"unknown fields: {sorted(unknown)}")

        kwargs = {}
        for key in known_fields:
            if key in value:
                kwargs[key] = value[key]

        # Convert lists to tuples for frozen dataclass compatibility
        for list_key in ("allowed_files", "acceptance_checks", "depends_on"):
            if list_key in kwargs:
                if not isinstance(kwargs[list_key], list):
                    raise ValueError(f"{list_key} must be a list")
                kwargs[list_key] = tuple(kwargs[list_key])

        return cls(**kwargs)

    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "agent_id": self.agent_id,
            "objective": self.objective,
            "context": self.context,
            "allowed_files": list(self.allowed_files),
            "acceptance_checks": list(self.acceptance_checks),
            "depends_on": list(self.depends_on),
            "output_kind": self.output_kind,
            "max_tokens": self.max_tokens,
        }