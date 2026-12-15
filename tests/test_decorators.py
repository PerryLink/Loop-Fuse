import pytest
from loop_fuse.decorators import loop_fuse
from loop_fuse.exceptions import LoopDetectedError

def test_decorator_basic():
    """测试装饰器基础功能"""
    @loop_fuse(threshold=2, log_to_file=False)
    def my_func(action):
        return action

    my_func("test")

    with pytest.raises(LoopDetectedError):
        my_func("test")

def test_decorator_with_callback():
    """测试装饰器回调"""
    callback_called = []

    def callback(history, fp, cost):
        callback_called.append(True)

    @loop_fuse(threshold=2, on_loop_detected=callback, log_to_file=False)
    def my_func(action):
        return action

    my_func("test")

    with pytest.raises(LoopDetectedError):
        my_func("test")

    assert len(callback_called) == 1


def test_decorator_detects_keyword_only_calls():
    @loop_fuse(threshold=2, log_to_file=False)
    def my_func(action):
        return action

    my_func(action="same")

    with pytest.raises(LoopDetectedError):
        my_func(action="same")


def test_decorator_positional_and_keyword_calls_match():
    @loop_fuse(threshold=2, log_to_file=False)
    def my_func(a, b):
        return a + b

    my_func(1, b=2)

    with pytest.raises(LoopDetectedError):
        my_func(b=2, a=1)


def test_decorator_method_ignores_self():
    class Agent:
        @loop_fuse(threshold=3, log_to_file=False)
        def act(self, action):
            return action

    agent = Agent()
    # Different actions must not be conflated via the self argument.
    agent.act("one")
    agent.act("two")
    agent.act("three")

    agent.act("one")
    with pytest.raises(LoopDetectedError):
        agent.act("one")


def test_decorator_monitors_zero_arg_functions():
    @loop_fuse(threshold=2, log_to_file=False)
    def tick():
        return 1

    tick()

    with pytest.raises(LoopDetectedError):
        tick()
