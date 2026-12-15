import pytest
from loop_fuse.core import LoopFuse
from loop_fuse.exceptions import LoopDetectedError
from loop_fuse.logger import save_loop_log


def make_fuse(**overrides):
    kwargs = {"log_to_file": False}
    kwargs.update(overrides)
    return LoopFuse(**kwargs)

def test_basic_loop_detection():
    """测试基础循环检测"""
    fuse = make_fuse(window_size=5, threshold=3)

    fuse.monitor("action1")
    fuse.monitor("action1")

    with pytest.raises(LoopDetectedError):
        fuse.monitor("action1")

def test_window_size():
    """测试滚动窗口"""
    fuse = make_fuse(window_size=3, threshold=2)

    fuse.monitor("a")
    fuse.monitor("b")
    fuse.monitor("c")
    fuse.monitor("a")

    with pytest.raises(LoopDetectedError):
        fuse.monitor("a")

def test_different_actions():
    """测试不同操作不触发"""
    fuse = make_fuse(threshold=3)

    fuse.monitor("action1")
    fuse.monitor("action2")
    fuse.monitor("action3")
    fuse.monitor("action4")


def test_cost_saved_counts_blocked_calls():
    costs = []
    fuse = make_fuse(
        threshold=3,
        cost_per_call=0.01,
        on_loop_detected=lambda history, fp, cost: costs.append(cost),
    )

    fuse.monitor("a")
    fuse.monitor("a")

    with pytest.raises(LoopDetectedError):
        fuse.monitor("a")
    assert costs[-1] == pytest.approx(0.01)

    with pytest.raises(LoopDetectedError):
        fuse.monitor("a")
    assert costs[-1] == pytest.approx(0.02)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"window_size": 0},
        {"window_size": -1},
        {"threshold": 0},
        {"threshold": -1},
        {"window_size": 2, "threshold": 3},
        {"cost_per_call": -0.1},
        {"cost_per_call": float("nan")},
        {"cost_per_call": float("inf")},
        {"on_loop_detected": "not-callable"},
    ],
)
def test_parameter_validation(kwargs):
    with pytest.raises(ValueError):
        make_fuse(**kwargs)


def test_ui_shows_total_calls_not_window_length(capsys):
    from loop_fuse.ui import display_circuit_break_warning

    history = [("fp", "a"), ("fp", "a")]
    display_circuit_break_warning(history, "fp", 0.01, call_count=12)

    output = capsys.readouterr().out
    assert "总调用次数: 12" in output


def test_custom_log_dir_creates_log(tmp_path):
    fuse = make_fuse(threshold=2, log_to_file=True, log_dir=tmp_path)
    fuse.monitor("a")

    with pytest.raises(LoopDetectedError):
        fuse.monitor("a")

    logs = list(tmp_path.glob("loop_*.json"))
    assert len(logs) == 1
    assert "a" in logs[0].read_text(encoding="utf-8")


def test_logging_failure_does_not_mask_circuit_break(tmp_path):
    not_a_dir = tmp_path / "not_a_dir"
    not_a_dir.write_text("x", encoding="utf-8")
    fuse = make_fuse(threshold=2, log_to_file=True, log_dir=not_a_dir)
    fuse.monitor("a")

    with pytest.raises(LoopDetectedError):
        fuse.monitor("a")


def test_default_log_dir_is_outside_cwd(tmp_path, monkeypatch):
    workdir = tmp_path / "workdir"
    workdir.mkdir()
    monkeypatch.chdir(workdir)
    monkeypatch.delenv("LOOP_FUSE_LOG_DIR", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))

    fuse = make_fuse(threshold=2, log_to_file=True)
    fuse.monitor("a")
    with pytest.raises(LoopDetectedError):
        fuse.monitor("a")

    home_logs = list((tmp_path / "home" / ".loop-fuse" / "logs").glob("loop_*.json"))
    assert len(home_logs) == 1
    assert not (workdir / ".loop-fuse-logs").exists()


def test_log_dir_env_override(tmp_path, monkeypatch):
    env_dir = tmp_path / "env-logs"
    monkeypatch.setenv("LOOP_FUSE_LOG_DIR", str(env_dir))

    fuse = make_fuse(threshold=2, log_to_file=True)
    fuse.monitor("a")
    with pytest.raises(LoopDetectedError):
        fuse.monitor("a")

    assert len(list(env_dir.glob("loop_*.json"))) == 1


def test_log_to_file_false_creates_no_log(tmp_path, monkeypatch):
    workdir = tmp_path / "workdir"
    workdir.mkdir()
    monkeypatch.chdir(workdir)

    fuse = make_fuse(threshold=2, log_to_file=False)
    fuse.monitor("a")
    with pytest.raises(LoopDetectedError):
        fuse.monitor("a")

    assert not (workdir / ".loop-fuse-logs").exists()


def test_save_loop_log_does_not_overwrite_same_second(tmp_path):
    first = save_loop_log([("fp", "a")], "fp", 0.0, log_dir=tmp_path)
    second = save_loop_log([("fp", "a")], "fp", 0.0, log_dir=tmp_path)

    assert first != second
    assert first.exists() and second.exists()
