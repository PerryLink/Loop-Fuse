import inspect
from functools import wraps
from typing import Any, Callable, Mapping, Optional
from .core import LoopFuse


def _canonicalize(value: Any) -> Any:
    """Produce a deterministic representation for bound arguments."""
    if isinstance(value, Mapping):
        return (
            "mapping",
            tuple(
                sorted(
                    ((str(k), _canonicalize(v)) for k, v in value.items()),
                    key=lambda item: item[0],
                )
            ),
        )
    if isinstance(value, list):
        return ("list", tuple(_canonicalize(v) for v in value))
    if isinstance(value, tuple):
        return ("tuple", tuple(_canonicalize(v) for v in value))
    if isinstance(value, (set, frozenset)):
        return (
            "set",
            tuple(sorted((_canonicalize(v) for v in value), key=repr)),
        )
    return value


def _bound_action(signature: inspect.Signature, args, kwargs) -> dict:
    bound = signature.bind(*args, **kwargs)
    bound.apply_defaults()
    action = {}
    for name, value in bound.arguments.items():
        if name in ("self", "cls"):
            continue
        action[name] = _canonicalize(value)
    return {name: action[name] for name in sorted(action)}


def loop_fuse(
    window_size: int = 5,
    threshold: int = 3,
    cost_per_call: float = 0.0,
    on_loop_detected: Optional[Callable] = None,
    log_dir=None,
    log_to_file: bool = True,
):
    """循环检测装饰器"""
    fuse = LoopFuse(
        window_size,
        threshold,
        cost_per_call,
        on_loop_detected,
        log_dir=log_dir,
        log_to_file=log_to_file,
    )

    def decorator(func):
        signature = inspect.signature(func)

        @wraps(func)
        def wrapper(*args, **kwargs):
            fuse.monitor(_bound_action(signature, args, kwargs))
            return func(*args, **kwargs)
        return wrapper
    return decorator
