import math
from collections import deque
from typing import Any, Callable, Optional
from .fingerprint import generate_fingerprint
from .exceptions import LoopDetectedError
from .ui import display_circuit_break_warning
from .logger import save_loop_log

class LoopFuse:
    def __init__(
        self,
        window_size: int = 5,
        threshold: int = 3,
        cost_per_call: float = 0.0,
        on_loop_detected: Optional[Callable] = None,
        log_dir=None,
        log_to_file: bool = True,
    ):
        if isinstance(window_size, bool) or not isinstance(window_size, int) or window_size < 1:
            raise ValueError("window_size must be an integer >= 1")
        if isinstance(threshold, bool) or not isinstance(threshold, int) or threshold < 1:
            raise ValueError("threshold must be an integer >= 1")
        if threshold > window_size:
            raise ValueError("threshold cannot be greater than window_size")
        if (
            isinstance(cost_per_call, bool)
            or not isinstance(cost_per_call, (int, float))
            or not math.isfinite(cost_per_call)
            or cost_per_call < 0
        ):
            raise ValueError("cost_per_call must be a finite number >= 0")
        if on_loop_detected is not None and not callable(on_loop_detected):
            raise ValueError("on_loop_detected must be callable or None")

        self.history = deque(maxlen=window_size)
        self.window_size = window_size
        self.threshold = threshold
        self.cost_per_call = cost_per_call
        self.on_loop_detected = on_loop_detected
        self.log_dir = log_dir
        self.log_to_file = log_to_file
        self.call_count = 0
        self._blocked_calls = {}

    def monitor(self, action: Any) -> None:
        """监控单次操作"""
        fingerprint = generate_fingerprint(action)
        self.history.append((fingerprint, action))
        self.call_count += 1

        count = sum(1 for fp, _ in self.history if fp == fingerprint)

        if count >= self.threshold:
            self._trigger_circuit_break(fingerprint, action)

    def _trigger_circuit_break(self, fingerprint: str, action: Any) -> None:
        """触发熔断机制"""
        # Each trigger blocks the current call. cost_saved estimates the cost of
        # calls that were actually prevented, not calls that already ran.
        self._blocked_calls[fingerprint] = self._blocked_calls.get(fingerprint, 0) + 1
        cost_saved = self.cost_per_call * self._blocked_calls[fingerprint]

        if self.on_loop_detected:
            self.on_loop_detected(list(self.history), fingerprint, cost_saved)

        if self.log_to_file:
            try:
                save_loop_log(
                    list(self.history),
                    fingerprint,
                    cost_saved,
                    log_dir=self.log_dir,
                )
            except OSError:
                # Logging is best-effort; it must never mask the circuit break.
                pass

        display_circuit_break_warning(
            list(self.history),
            fingerprint,
            cost_saved,
            call_count=self.call_count,
        )

        raise LoopDetectedError(
            f"循环检测到！指纹 {fingerprint[:8]} 重复 {self.threshold} 次"
        )
