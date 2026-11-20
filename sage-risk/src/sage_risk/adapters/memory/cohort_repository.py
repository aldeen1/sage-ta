"""Penyimpanan kelompok mahasiswa hanya di memori proses. Tidak ada basis data dan tidak ada berkas yang ditulis."""
from __future__ import annotations

from collections import OrderedDict
from threading import Lock

from ...application.ports import CohortRepository
from ...domain.entities import Cohort


class InMemoryCohortRepository(CohortRepository):
    def __init__(self, max_sessions: int = 50):
        self._data: OrderedDict[str, Cohort] = OrderedDict()
        self._lock = Lock()
        self._max = max_sessions

    def get(self, session_id: str) -> Cohort | None:
        with self._lock:
            return self._data.get(session_id)

    def save(self, session_id: str, cohort: Cohort) -> None:
        with self._lock:
            self._data[session_id] = cohort
            self._data.move_to_end(session_id)
            while len(self._data) > self._max:
                self._data.popitem(last=False)

    def delete(self, session_id: str) -> None:
        with self._lock:
            self._data.pop(session_id, None)
