import json
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Tuple, Any


def resolve_log_dir(log_dir=None) -> Path:
    """Resolve the log directory, preferring explicit value then env then home."""
    if log_dir is not None:
        return Path(log_dir)
    env_dir = os.environ.get("LOOP_FUSE_LOG_DIR")
    if env_dir:
        return Path(env_dir)
    return Path.home() / ".loop-fuse" / "logs"


def save_loop_log(
    history: List[Tuple[str, Any]],
    fingerprint: str,
    cost_saved: float,
    log_dir=None,
):
    """保存熔断日志到文件"""
    target_dir = resolve_log_dir(log_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    now = datetime.now()
    timestamp = now.strftime("%Y%m%d_%H%M%S_%f")
    log_file = target_dir / f"loop_{timestamp}_{uuid.uuid4().hex[:8]}.json"

    log_data = {
        "timestamp": now.isoformat(),
        "fingerprint": fingerprint,
        "cost_saved": cost_saved,
        "history": [
            {"fingerprint": fp, "action": str(action)}
            for fp, action in history
        ]
    }

    with open(log_file, "w", encoding="utf-8") as f:
        json.dump(log_data, f, indent=2, ensure_ascii=False)
    return log_file
