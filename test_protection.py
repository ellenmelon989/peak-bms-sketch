import pytest
from harness import run
from scenarios import SCENARIOS, REQ_S


@pytest.mark.parametrize("seed", range(5))
@pytest.mark.parametrize("sc", SCENARIOS, ids=lambda s: s.name)
def test_protection(sc, seed):
    r = run(sc, seed=seed)
    if sc.expect is None:
        assert r.fault is None and r.t_open is None
    else:
        assert r.fault == sc.expect
        assert r.response is not None and r.response <= REQ_S


@pytest.mark.parametrize("seed", range(20))
def test_no_nuisance_trip(seed):
    r = run(SCENARIOS[0], seed=seed)
    assert r.fault is None
