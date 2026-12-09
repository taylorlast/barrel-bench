"""The economics are survivable but not trivial: a competent hand policy grows the
company in calm/realistic worlds, and harsher presets hurt it. Slow (full 7-year runs)."""

import pytest

from barrel_sim import Scenario, World
from barrel_sim.report import settle
from sanity_policy import play


def ev(preset, seed):
    w = play(World(Scenario.from_dict({"preset": preset, "master_seed": seed})))
    return settle(w)


@pytest.mark.parametrize("seed", [1, 2])
def test_realistic_is_survivable_but_not_trivial(seed):
    s = ev("realistic", seed)
    assert not s["insolvent"]
    assert 2_000_000 < s["enterprise_value"] < 6_000_000  # grows, but far from target in every world


def test_crisis_is_harder_than_calm():
    assert ev("crisis", 1)["enterprise_value"] < ev("calm", 1)["enterprise_value"]


def test_calibrated_ev_within_cap():
    """Calibration EV is well below the verifier cap and uses the number metric."""
    import verify, yaml
    from pathlib import Path
    top = max(ev(p, 1)["enterprise_value"] for p in ("calm", "realistic"))
    # In plural 0.36+, we rank on net_ev_usd number metric, not a score_range
    for b in Path(__file__).resolve().parents[1].glob("benchmarks/*/benchmark.yaml"):
        bm = yaml.safe_load(b.read_text())
        # Benchmarks should use net_ev_usd as primary_metric
        assert bm.get("primary_metric") == "net_ev_usd", f"{b.name} should rank on net_ev_usd"
    # Calibrated EV should be well below the cap
    assert top < verify.SCORE_CAP_USD / 10, f"Calibrated EV {top:,.0f} should be below {verify.SCORE_CAP_USD/10:,.0f}"
