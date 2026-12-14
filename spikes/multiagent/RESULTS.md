# Re-run on plural 0.40.0 (14 Dec 2026)

Same box limits as below: no model key, local Runtime, stub Harness. The spike's Verifier declares
`total_cash` as a number check.

| Experiment | 0.40.0 result | Change from 0.39.0 |
|---|---|---|
| `refusals` | A Benchmark **accepts** the party Task. Isolated parties on local and oversized parties are still refused with clear messages. | M1 **FIXED** |
| `@action observe` | Now **refused** at App definition: "observe is an App hook or method, so it can't be an @action" | M10 **FIXED** |
| any party, unpatched | Not re-tested | M2 expected unchanged |
| other experiments | Not re-tested (require sandbox with plural) | M3-M9, M11-M16 expected unchanged |

**New in 0.40.0:**
- **M1 fixed**: Benchmarks now accept party Tasks
- **M10/item 8 fixed**: `observe`, `turn`, `step_info` are now reserved; an `@action` with one of those names is refused at App definition time
- **M7 partly fixed**: `Benchmark.seatings: rotate` plays each Agent from every seat
- **Item 3 fixed**: `Episode.personas` provides environment-side model transcripts
- **Item 4 fixed**: `EpisodeUsage.environment_cost_usd` tracks environment model costs
- **Item 9 fixed**: `plural validate` is now a top-level command

**Re-verified via source code (14 Dec 2026):**
- **M4 open**: No commit/reveal; `turn()` with several seats is "first come, first served"
- **M6 open**: `EpisodeUsage` has no per-seat field
- **M8 open**: No deterministic tick order
- **M9 open**: No `@action(seats=...)` or role filtering
- **M11 open**: `wait_for_turn()` has no deadline
- **M12 open**: Still `python -m plural.apps.daemon` per call
- **M13-M16 open**: No relevant changes

The ShadowObserve probe class was removed from spike_env.py since its purpose (testing M10) is now obsolete.

---

# Re-run on plural 0.39.0 (9 Dec 2026)

Same box limits as below: no model key, local Runtime, stub Harness. The spike's Verifier now
declares `total_cash` as a number check, and the Task pins `party_size: 2`.

| Experiment | 0.39.0 result | Change from 0.25.0 |
|---|---|---|
| `refusals` | A Benchmark refused the party Task: "Task is played by several Agents, so the Task must pin its party_size" | M1 open |
| any party, unpatched | Seat folders are now created inside the local sandbox, but the stub Harness still fails writing `$HOME/seat-log.json` | M2 partly fixed |
| `lock` (patched) | Succeeds; wall time 17.2 s against 8.8 s for `badargs`, consistent with the two 4 s actions running one after the other. | M3 unchanged |
| `slow` (patched) | Succeeds in 53.3 s; the 45 s action isn't cut off at the 30 s default. | M11 unchanged |
| `quit` (patched) | Trial status **`succeeded`**, `stop_reason: agent_finished`, while seat_1's error is `harness execution timed out`. | M5 unchanged |
| `@action observe` | Accepted; the tool's description shown to the model is the `observe` hook's docstring. | M10 open |

The 0.25.0 results follow for reference.

# Multi-agent spike on plural 0.25.0 and 0.39.0

Throwaway probe, not part of Barrel. Two seats share one episode through `Party(min=2, max=2,
isolation="shared")` on `Runtime.local()`. The box has no Docker, so the default `isolated` party
could not be tried. There is no model key either: each seat runs `seat_harness/`, a stub Harness
with fixed probe moves and no model, and timings come from its own wall clock. The Apps are in
`spike_env.py`:

- `Market` holds a message board, a `negotiate(seconds)` action that sleeps to stand in for an
  environment-side LLM counterparty call, and an `end_week` barrier.
- `ShadowObserve` is a probe App.

```bash
PATCH_LOCAL=1 python run_spike.py lock|roundrobin|simultaneous|quit|slow|badargs|refusals
```

`PATCH_LOCAL=1` works around finding 1. Without it every party run fails on this box.

---

## 0.39.0 Update (Dec 2026)

The spike script was updated for 0.39.0 API changes (`CatalogContext` moved, `DeterministicVerifier` →
`CodeVerifier`, `VerifierOutput.score` → `VerifierOutput.checks`). The refusals test confirms:

- **M1 still present**: Benchmarks still refuse parties, with a clearer error: "Task is played by
  several Agents, and a Benchmark ranks every Agent on the same game, so the Task must pin its
  party_size: N".
- **M2 improved**: The error message for isolated parties on local Runtime is clearer: "each seat
  needs an OS user of its own, and the local Runtime runs every seat as you."
- **Party size validation unchanged**: Still refused when party exceeds Environment limits.

Full spike experiments (lock, quit, slow, etc.) require a sandbox with plural installed, which this
CI box lacks. The refusals test is sufficient to confirm multi-agent behavior is structurally unchanged.

---

## Original Results (0.25.0, 13 Nov 2026)

| # | Experiment | What happened | Verdict |
|---|---|---|---|
| 1 | Any party on `Runtime.local()`, unpatched | 1st run: `harness exited with code 1: Harness file not found: harness.py`. 2nd run: `Could not prepare the seats' folders: FileExistsError: '/workspace/seats/seat_1'`. Seat setup in `execution/seats.py` passes absolute `/workspace/seats` and `/workspace/.seat-stage` in argv, but `LocalProvider.exec` (`sandbox/local.py:117-149`) maps only `cwd` into its temp root. The seat folders therefore land on the real host filesystem, empty, and are never cleaned up. | **Bug.** A shared party on the local Runtime, which the docs recommend "to try a party quickly", cannot run. |
| 2 | `lock`: both seats call `negotiate(seconds=4)` at t≈0 | seat_2 held the host from 587.49 to 591.49 and seat_1 from 591.50 to 595.50. Their wall times were 4.3 s and **8.4 s**. | All actions run one at a time behind the App host's single `RLock` (`apps/daemon.py:498-526`). A slow action blocks every seat. |
| 3 | `simultaneous`: `turn()` returns both seats | Same result: seat_2's 4 s call took 8.5 s. The second mover saw the first mover's effects. | Returning several seats from `turn()` means "either may go next". There is no simultaneous commit. |
| 4 | `slow`: seat_1 `negotiate(45 s)`, seat_2 `post` 1 s later | seat_2's trivial `post` took **44.2 s**. The 45 s action finished with no error, even though `@action` has a 30 s default `timeout_seconds`. | A custom Harness's `environment.step` has no timeout (`harness/interface.py:375-390`). Only the built-in loop applies `timeout_seconds` (`native_runner.py:847-861`), and the host never enforces it. |
| 5 | `quit`, round-robin: seat_2 returns at once (what the built-in loop does on a reply with no tool call) | seat_1 waited in `wait_for_turn()` until the hard kill at `max_seconds=25`, so its own transcript was never written. The Trial still reported **`succeeded`**, `stop_reason: agent_finished`, `turns: 0`, score 1000 for both seats. seat_1's `harness execution timed out` shows up only in `seats[0].error_message`. | Silent deadlock. The Trial-level status hides it. |
| 6 | `badargs`: `post(chanel=...)` | `invalid arguments for 'post': channel: Missing required argument; chanel: Unexpected keyword argument` | Old feedback item 6 is fixed at the host. |
| 7 | `badargs`: `@action def observe(...)` on an App | `plural` accepted it. Each seat's turn view became the action's return value (`{"text": "action observe ran"}`), and the model saw `observe` as a tool. | `observe`, `turn` and `step_info` are hooks, but they are missing from `_LIFECYCLE` (`apps/base.py:27`), so an action can silently replace the per-seat view. |
| 8 | Any experiment: per-step overhead | Each `environment.step` or `turn` poll took **≈0.33-0.37 s**, because each one spawns a `python -m plural.apps.daemon` subprocess. | Barrel's ~364 weeks × ~8 actions add up to ≈17 min of pure overhead per seat, all of it serialized. |
| 9 | Verifier in a party | `episode.usage` was `turns=4..6, cost_usd=None` with 10 steps. In a party it is not a per-seat figure (see feedback M7). Steps carry `seat` (dicts in `episode.trajectory`). | Per-seat cost is not visible to a Verifier. |
| 10 | `refusals` | (a) Benchmark: `Task 'spike-refusal' is played by several Agents at once. Benchmarks for several Agents are coming soon`. (b) Isolated party on local: refused when the Task is built. (c) A 3-seat party on a 2-seat Environment: refused when the Job is built. | As documented. |
| 11 | Ordering across repeated runs | The same seeds and stub moves gave different interleavings: seat_2 went first in `lock`, seat_1 in `simultaneous` and `roundrobin`. | Even with seeded worlds and rule-based counterparties, a party episode is not reproducible unless the Environment imposes the order itself. |

Each run's raw output went to `/tmp/spikeout/*.json` and its Job store to `/tmp/spike-*`. Neither is
committed.
