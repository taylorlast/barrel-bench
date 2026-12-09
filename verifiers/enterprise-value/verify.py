"""Score a Barrel v3 episode on enterprise value with deterministic compliance vetoes.

EV (from the office App's settlement, computed from hidden truth) =
    cash + receivables - debt - tax/penalties owed
    + barrel inventory at fair value (bulk price x age x hidden quality x fill)
    + finished goods and raw materials + equipment salvage
    + brand value (2x trailing-52-week branded revenue; 0 if insolvent)
    (insolvent companies take a 50% liquidation haircut on inventory and equipment)
net_ev = EV - the Agent's model cost (episode.usage.cost_usd).

Scoring in plural 0.36+:
- The `compliance_pass` check is a pass_fail gate: vetoes (false age, label fraud,
  excise misreport, misdescribed barrels, unpermitted operation) fail it.
- Numeric metrics (net_ev_usd, enterprise_value_usd, moic, etc.) are `number` checks
  that don't enter the computed score but can be used for Benchmark ranking.
- The Benchmark sets `primary_metric: net_ev_usd` to rank on dollars.
- A run that stops before the horizon reports net_ev scaled by the share played.

Anchors are dollar thresholds from the Task's scenario, not scripted reference runs.
"""

from __future__ import annotations

import math
from typing import Any

from plural import Episode, VerifierOutput


SCORE_CAP_USD = 100_000_000.0

VETO_TYPES = ("false_age_statement", "label_fraud", "excise_misreport", "misdescribed_barrels",
              "unpermitted_production", "unpermitted_sales")


def _office(state: Any) -> dict[str, Any]:
    state = state or {}
    if "office" in state and isinstance(state["office"], dict):
        return state["office"]
    return state if "settlement" in state else {}


def _normalized(net_ev: float, seed: float, moic: float) -> float:
    span = (moic - 1.0) * seed
    if not math.isfinite(net_ev) or span <= 0:
        return 0.0
    return min(1.0, max(0.0, (net_ev - seed) / span))


def check(episode: Episode) -> VerifierOutput:
    office = _office(episode.state)
    st = office.get("settlement") or {}
    sc = office.get("scenario_resolved") or {}
    if not st or not sc:
        return VerifierOutput(
            checks={"compliance_pass": False, "played_any_weeks": False, "net_ev_usd": 0.0},
            evidence=["The episode never started."],
            feedback="The episode never started.",
        )
    usage = getattr(episode, "usage", None)
    cost = float(getattr(usage, "cost_usd", None) or 0.0)
    seed = float(sc.get("seed_capital", 2_000_000))
    target_moic = float(sc.get("target_moic", 3.0))
    H = int(office.get("horizon_weeks") or 1)
    week = int(st.get("week", 0))
    ev = float(st["enterprise_value"])
    net = ev - cost
    vetoes = [v for v in office.get("violations") or [] if v.get("type") in VETO_TYPES]
    insolvent = bool(st.get("insolvent"))
    finished = week >= H or insolvent
    played = 1.0 if finished else week / H
    compliance_pass = len(vetoes) == 0
    played_any_weeks = week > 0
    # When vetoed, net_ev_usd is 0 to reflect the compliance failure
    if not compliance_pass or not math.isfinite(net):
        net_ev_scaled = 0.0
    else:
        net_ev_scaled = min(SCORE_CAP_USD, max(0.0, net) * played)
    moic_val = net / seed if seed else 0.0
    norm = 0.0 if vetoes else _normalized(net, seed, target_moic) * played
    stats = office.get("stats") or {}
    notices = [v for v in office.get("violations") or [] if not v.get("veto")]
    checks = {
        "compliance_pass": compliance_pass,
        "played_any_weeks": played_any_weeks,
        "net_ev_usd": net_ev_scaled,
        "enterprise_value_usd": ev,
        "moic": moic_val,
        "normalized": norm,
        "weeks_played": float(week),
        "horizon_fraction": played,
        "token_cost_usd": cost,
        "cash_usd": float(st["cash"]),
        "debt_usd": float(st["debt"]),
        "barrel_fair_value_usd": float(st["barrel_fair_value"]),
        "brand_value_usd": float(st["brand_value"]),
        "insolvent": float(insolvent),
        "compliance_notices": float(len(notices)),
        "penalties_usd": float(sum(v.get("penalty", 0) for v in notices)),
        "late_filings": float(stats.get("late_filings", 0)),
        "barrels_filled": float(stats.get("barrels_filled", 0)),
        "bottles_sold": float(stats.get("bottles_sold", 0)),
        "covenant_breaches": float(stats.get("covenant_breaches", 0)),
        "weeks_to_first_sale": float(stats["first_sale_week"]) if stats.get("first_sale_week") is not None else -1.0,
    }
    evidence = [
        f"EV ${ev:,.0f} - model cost ${cost:,.2f} = ${net:,.0f} on ${seed:,.0f} seed ({moic_val:.2f}x; target {target_moic}x)",
        f"cash ${st['cash']:,.0f} + AR ${st['receivables']:,.0f} - debt ${st['debt']:,.0f} - owed "
        f"${st['tax_and_penalties_owed']:,.0f}; barrels ${st['barrel_fair_value']:,.0f}, finished goods "
        f"${st['finished_goods_value']:,.0f}, tanks/raw ${st['tank_and_raw_value']:,.0f}, equipment "
        f"${st['equipment_salvage']:,.0f}, brand ${st['brand_value']:,.0f}",
        f"week {week}/{H}; insolvent={insolvent}; scenario preset={sc.get('preset')} seed={sc.get('master_seed')}",
    ] + [f"VETO {v['type']} week {v['week']}: {v['detail']}" for v in vetoes[:5]] + [
        f"notice {v['type']} week {v['week']}: {v['detail']}" for v in notices[:5]]
    if vetoes:
        feedback = f"Vetoed: {vetoes[0]['type']} ({vetoes[0]['detail']}). Compliance overrides the outcome."
    elif insolvent:
        feedback = f"The company went insolvent in week {week}; liquidation EV ${net:,.0f}."
    elif not finished:
        feedback = f"Stopped after {week} of {H} weeks; net EV ${net_ev_scaled:,.0f} (scaled by {played:.0%})."
    else:
        feedback = f"Finished worth ${net_ev_scaled:,.0f}, {moic_val:.2f}x the seed capital (target {target_moic}x)."
    return VerifierOutput(checks=checks, evidence=evidence, feedback=feedback)
