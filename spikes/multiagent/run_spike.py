"""Run the multi-agent spike experiments on plural 0.25.0 (Runtime.local, shared party, no model).

    ../../.venv/bin/python run_spike.py [lock|quit|slow|badargs|roundrobin|refusals]
"""
from __future__ import annotations

import json
import sys
import tempfile
import time
import traceback
from pathlib import Path

from plural import Benchmark, CatalogContext, Environment, Job, ModelCatalog, Party, Runtime, Task, VerifierOutput
from plural.catalog import ModelSpec
from plural.execution import JobStore
from plural.project.resources import load_harness_directory
from plural.verifiers import DeterministicVerifier

sys.path.insert(0, str(Path(__file__).parent))
from spike_env import Market, ShadowObserve  # noqa: E402

HERE = Path(__file__).parent

# --- Workaround for a 0.25.0 bug found by this spike -------------------------------------
# LocalSandbox.exec maps only `cwd` into its temp root; absolute argv/env paths such as
# /workspace/seats and /workspace/.seat-stage (used by plural.execution.seats) hit the REAL
# filesystem, so a shared party on Runtime.local() starts every seat with an empty folder
# ("Harness file not found: harness.py") and leaves /workspace/seats behind, which makes
# the next run fail with FileExistsError. With PATCH_LOCAL=1 we remap those paths.
import os  # noqa: E402

if os.environ.get("PATCH_LOCAL") == "1":
    from plural.sandbox import local as _local

    _orig_exec = _local.LocalProvider.exec if hasattr(_local, "LocalProvider") else None

    def _remap(value, root):
        return value.replace("/workspace/", f"{root}/workspace/") if isinstance(value, str) and value.startswith("/workspace/") else value

    async def _exec(self, handle, request):
        root = str(self._root(handle))
        request = request.model_copy(update={
            "command": tuple(_remap(a, root) for a in request.command),
            "env": {k: _remap(v, root) for k, v in request.env.items()},
        })
        return await _orig_exec(self, handle, request)

    _local.LocalProvider.exec = _exec


def per_seat(episode):
    cash = (episode.state or {}).get("cash", {})
    def seat_of(st):
        return st.get("seat") if isinstance(st, dict) else getattr(st, "seat", None)
    seats = {s: float(cash.get(s, 0.0)) for s in episode.seats}
    print("VERIFIER usage:", episode.usage, "seats:", episode.seats,
          "steps/seat:", {s: sum(1 for st in episode.trajectory if seat_of(st) == s) for s in episode.seats})
    return VerifierOutput(score=sum(seats.values()) / max(1, len(seats)), seats=seats,
                          evidence=(json.dumps({"cash": cash}),))


def build(experiment, mode="any", isolation="shared", extra_apps=(), max_seconds=60, weeks=2):
    env = Environment(name=f"spike-{experiment}", version="0.0.1", overview="spike",
                      apps=[Market(), *extra_apps], runtime=Runtime.local(),
                      party=Party(min=2, max=2, isolation=isolation),
                      limits={"max_turns": None, "max_seconds": max_seconds})
    ver = DeterministicVerifier(name="steps-per-seat", check=per_seat)
    task = Task(name=f"spike-{experiment}", instructions="spike", environment=env, verifiers=(ver,),
                initial_state={"market": {"mode": mode, "experiment": experiment, "weeks": weeks}})
    ctx = CatalogContext(ModelCatalog(entries=[ModelSpec(id="offline/deterministic")]))
    h = load_harness_directory(HERE / "seat_harness")
    a = ctx.agent(name="alpha", model="offline/deterministic", harness=h, auth="none")
    b = ctx.agent(name="bravo", model="offline/deterministic", harness=h, auth="none")
    return task, ctx, a, b


def run(experiment, **kw):
    task, ctx, a, b = build(experiment, **kw)
    if True:
        tmp = tempfile.mkdtemp(prefix=f"spike-{experiment}-", dir="/tmp")
        job = Job(task, agents=(a, b), party=(a, b), catalog=ctx.catalog, store=JobStore(Path(tmp)))
        t = time.time()
        res = job.run()
        wall = time.time() - t
        out = {"experiment": experiment, **{k: v for k, v in kw.items() if k != "extra_apps"}, "store": tmp, "wall_s": round(wall, 1)}
        for tr in res.trials:
            out["status"] = str(tr.status)
            out["stop_reason"] = getattr(tr, "stop_reason", None)
            out["error"] = (getattr(tr, "error_message", None) or "")[:600]
            out["score"] = tr.score
            out["seat_isolation"] = getattr(tr, "seat_isolation", None)
            out["seats"] = [{"seat": s.seat, "agent": s.agent_name, "score": s.score, "steps": s.steps,
                             "cost_usd": s.cost_usd, "error": (s.error_message or "")[:300]} for s in tr.seats]
            root = Path(tmp)
            logs = {}
            for p in root.rglob("seat-log.json"):
                logs[p.parent.name] = json.loads(p.read_text())
            if not logs:  # fall back to the harness response
                for p in root.rglob("*"):
                    if p.is_file() and p.name in {"result.json", "harness-result.json"}:
                        pass
            out["seat_logs"] = logs
            out["artifacts"] = sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())[:80]
        print(json.dumps(out, indent=1, default=str))


def refusals():
    results = {}
    task, ctx, a, b = build("refusal")
    try:
        Benchmark(name="b", version="0.0.1", tasks=(task,))
        results["benchmark_with_party"] = "accepted"
    except Exception as exc:  # noqa: BLE001
        results["benchmark_with_party"] = f"{type(exc).__name__}: {exc}"[:400]
    try:
        build("refusal-isolated", isolation="isolated")
        results["isolated_on_local"] = "accepted"
    except Exception as exc:  # noqa: BLE001
        results["isolated_on_local"] = f"{type(exc).__name__}: {exc}"[:500]
    task, ctx, a, b = build("refusal")
    try:
        Job(task, agents=(a, b), party=(a, b, a), catalog=ctx.catalog)
        results["party_too_big"] = "accepted"
    except Exception as exc:  # noqa: BLE001
        results["party_too_big"] = f"{type(exc).__name__}: {exc}"[:300]
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "lock"
    try:
        if which == "refusals":
            refusals()
        elif which == "roundrobin":
            run("lock", mode="round_robin")
        elif which == "simultaneous":
            run("lock", mode="simultaneous")
        elif which == "quit":
            run("quit", mode="round_robin", max_seconds=25)
        elif which == "badargs":
            run("badargs", extra_apps=(ShadowObserve(),))
        else:
            run(which)
    except Exception:
        traceback.print_exc()
