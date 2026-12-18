import pytest
from genesis.loop import Agent


def test_spawn_limit():
    a = Agent("take over the quarterly report")
    for _ in range(3):
        a = a.spawn("sub")
    with pytest.raises(RuntimeError):
        a.spawn("one too many")
