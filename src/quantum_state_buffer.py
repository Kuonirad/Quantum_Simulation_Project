"""Bounded history of discrete snapshots for Qt clients."""

from collections import deque
from threading import Lock

import numpy as np
from PyQt5.QtCore import QObject, pyqtSignal

from quantum_simulation.validation import integer, real


class QuantumStateBuffer(QObject):
    """Read copies of stored samples without inventing intermediate quantum states."""

    state_updated = pyqtSignal(object)
    buffer_cleared = pyqtSignal()

    def __init__(self, max_size=1000):
        super().__init__()
        self.max_size = integer(max_size, "max_size")
        self._samples = deque(maxlen=self.max_size)
        self._lock = Lock()

    def add_state(self, state, timestamp):
        t = real(timestamp, "timestamp")
        a = np.array(state, dtype=complex, copy=True)
        if not a.ndim or not a.size or not np.isfinite(a).all():
            raise ValueError("Expected finite amplitudes")
        with self._lock:
            if self._samples and t <= self._samples[-1][0]:
                raise ValueError("Timestamps must strictly increase")
            if self._samples and a.shape != self._samples[-1][1].shape:
                raise ValueError("The shape changed within the same history")
            self._samples.append((t, a))
        self.state_updated.emit(a.copy())

    def get_state_at_time(self, target_time):
        """Return the nearest stored sample or None outside the retained interval."""
        t = real(target_time, "target_time")
        with self._lock:
            if not self._samples or not self._samples[0][0] <= t <= self._samples[-1][0]:
                return None
            return min(self._samples, key=lambda pair: abs(pair[0] - t))[1].copy()

    def get_state_range(self, start_time, end_time):
        start = real(start_time, "start_time")
        end = real(end_time, "end_time")
        if start > end:
            raise ValueError("Time range is reversed")
        with self._lock:
            samples = [(t, a.copy()) for t, a in self._samples if start <= t <= end]
        return [a for _, a in samples], [t for t, _ in samples]

    def clear(self):
        with self._lock:
            self._samples.clear()
        self.buffer_cleared.emit()
