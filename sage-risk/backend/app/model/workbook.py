"""An xlsx file as plain rows, before any validation."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class RawSheet:
    headers: list[str]
    rows: list[tuple[int, dict[str, Any]]] = field(default_factory=list)  # (row number in the file, value per column)


@dataclass
class RawWorkbook:
    students: RawSheet
    semesters: RawSheet | None = None
