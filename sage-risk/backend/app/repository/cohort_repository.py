"""Keeps each session's cohort in process memory only. No database, no file is written."""
from __future__ import annotations

from collections import OrderedDict
from threading import Lock

from ..model.student import Cohort


class CohortRepository:
    def __init__(self, max_sessions: int = 50):
        self._cohorts: OrderedDict[str, Cohort] = OrderedDict()
        self._lock = Lock()
        self._max_sessions = max_sessions

    def get(self, session_id: str) -> Cohort | None:
        with self._lock:
            return self._cohorts.get(session_id)

    def save(self, session_id: str, cohort: Cohort) -> None:
        with self._lock:
            self._cohorts[session_id] = cohort
            self._cohorts.move_to_end(session_id)
            while len(self._cohorts) > self._max_sessions:
                self._cohorts.popitem(last=False)  # forget the oldest session

    def delete(self, session_id: str) -> None:
        with self._lock:
            self._cohorts.pop(session_id, None)
