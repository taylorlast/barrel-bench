# Plural SDK feedback from building Barrel

This is everything Barrel needs from the Plural SDK that it doesn't get yet, and what we did about
each gap. The new part is about **several agents acting at the same time in one Barrel world**:
competing distilleries, or an operator working with other model-driven roles, alongside
counterparties generated fresh each run. It covers what that's like on Plural today (Part A),
the shared primitives those agents need, starting with a message board (Part B), and how to
score them (Part C).

---

## Readiness Verdict (plural 0.40.0, 14 Dec 2026)

### Does 0.40.0 have everything Barrel needs to start testing real agents on whiskey making?

**YES for single-agent Barrel. CLOSER for multi-agent Barrel (M1 and M10 now fixed).**

#### ✅ Single-Agent Barrel: Ready for Live Runs

Plural 0.40.0 provides everything needed to run a single AI agent through the full 7-year
distillery simulation:

| Requirement | Status | Evidence |
|---|---|---|
| **Environment + 13 Apps** | ✅ Works | `plural validate` passes |
| **Verifier + scoring** | ✅ Works | `plural verifier validate enterprise-value` passes |
| **Benchmark validation** | ✅ Valid | `plural benchmark validate barrel --probes` passes: do-nothing and echo probes correctly fail |
| **Job execution** | ✅ Works | `plural run --task barrel-dev-calm-1 --agent mock-operator` succeeds in 56s |
| **Counterparty timeout** | ✅ Fixed | `end_week` and `place_call` now have `timeout_seconds=600` |
| **70 unit tests** | ✅ Pass | `BARREL_FORCE_RULE=1 pytest tests/` all 70 pass |
| **Reserved hook names** | ✅ **NEW in 0.40** | `observe`, `turn`, `step_info` are now reserved; `@action` with these names is refused |
| **Env model cost** | ✅ **NEW in 0.40** | `EpisodeUsage.environment_cost_usd` tracks environment-side model costs |
| **Env model transcripts** | ✅ **NEW in 0.40** | `Episode.personas` provides environment-side model transcripts |
| **Top-level validate** | ✅ **NEW in 0.40** | `plural validate` is now a top-level command |

**Smoke trial results (mock-operator on barrel-dev-calm-1):**
- **Gates:** score = 1.0, meaning both `compliance_pass` and `played_any_weeks` gates passed
- **Ranking metric:** `net_ev_usd` = $1,928,000 (on $2M seed capital, week 45 of 364)
- Agents are ranked by `net_ev_usd`; the score indicates gate pass/fail only

**To test a real model once a key is set:**
```bash
plural auth login                                    # or set PLURAL_API_KEY / OPENAI_API_KEY
plural run --task barrel-dev-calm-1 --agent notebook-operator
plural run --benchmark barrel-dev --agent summary-operator
```

#### ⚠️ Multi-Agent Barrel: Closer but not ready yet

Re-verified on 0.40.0 by re-running `spikes/multiagent/` (14 Dec 2026). Two more blockers are
now fixed (M1 and M10); the remaining issues are about fairness, wall time, and seat liveness.

| Item | Status on 0.40.0 | Evidence |
|---|---|---|
| **M1: Benchmarks refuse parties** | ✅ **Fixed in 0.40** | `refusals`: `"benchmark_with_party": "accepted"` |
| **M10: Hook names not reserved** | ✅ **Fixed in 0.40** | `@action def observe()` now raises `TypeError: 'observe' is an App hook or method, so it can't be an @action` |
| **M2: Shared party on local Runtime** | ⚠️ **Partly fixed** | Seat folders are mapped into the local sandbox, but `HOME`/`TMPDIR` still point to real filesystem |
| **M3: Global host lock** | ❌ Open | All actions still run one at a time behind one host lock |
| **M5: A dead seat is hidden** | ❌ Open | Trial reports `succeeded` while a seat timed out |
| **M4: No simultaneous moves** | ❌ Open | Source: no commit/reveal; `turn()` with several seats is "first come, first served" |
| **M6: Per-seat cost invisible** | ❌ Open | Source: `EpisodeUsage` has no per-seat field |
| **M7: Seat rotation** | ⚠️ Partly fixed | `Benchmark.seatings: rotate` exists; plays each Agent from every seat |
| **M8: Interleaving not reproducible** | ❌ Open | Source: no deterministic tick order |
| **M9: No per-seat tools/roles** | ❌ Open | Source: no `@action(seats=...)` or role filtering |
| **M11: No wait_for_turn timeout** | ❌ Open | Source: `wait_for_turn()` has no deadline |
| **M12: Subprocess overhead** | ❌ Open | Source: still `python -m plural.apps.daemon` per call |
| **M13-M16** | ❌ Open | Source review: no relevant changes |

### Item Status Summary (0.40.0)

#### (a) Blockers for single-agent Barrel: **None remaining**

All single-agent blockers have been addressed:
- Item 5 (click): **Fixed** in 0.39.0
- Item 15 (action timeout): **Fixed** in Barrel by setting `timeout_seconds=600`
- Item 14 (hard timeout drops attempt): **Mitigated** by `runtime.timeout_seconds: 22000` > `max_seconds: 21600`

#### (b) Nice-to-haves for single-agent Barrel

| Item | Status | Notes |
|---|---|---|
| 1 | Open | No counterparty primitive; Barrel implements its own |
| 2 | Partly | `App.rng` exists; gateway seed support unverified |
| 3 | ✅ **Fixed in 0.40** | `Episode.personas` provides env-side model transcripts via `EpisodePersona` |
| 4 | ✅ **Fixed in 0.40** | `EpisodeUsage.environment_cost_usd` tracks env-side model cost |
| 6 | **Fixed** | Wrong argument names now error |
| 7 | Partly | `Environment.on_step` works; no `env.store` |
| 8 | ✅ **Fixed in 0.40** | `observe`/`turn`/`step_info` now reserved (see M10) |
| 9 | ✅ **Fixed in 0.40** | `plural validate` is now a top-level command |
| 10 | n/a | `score_range` works as designed |
| 11 | Open | No merged config logging |
| 13 | Partly | `response_format` exists; gateway unverified |
| 16 | **Fixed** | `episode.usage.cost_usd` works |

#### (c) Multi-agent only

| Item | Status | Evidence |
|---|---|---|
| M1 | ✅ **Fixed in 0.40** | Spike `refusals`: benchmark accepts party |
| M10 | ✅ **Fixed in 0.40** | `@action observe` refused with clear error |
| M2 | Partly fixed | Seat folders mapped; seat `HOME`/`TMPDIR` not mapped on the local Runtime |
| M3 | Open | Single lock in the App host |
| M4 | Open | No simultaneous moves; `turn()` with several seats is "first come, first served" |
| M5 | Open | Trial `succeeded` while a seat timed out |
| M6 | Open | No per-seat cost in `EpisodeUsage` |
| M7 | ⚠️ Partly fixed | `Benchmark.seatings: rotate` exists but no Latin-square or rating model |
| M8 | Open | Interleaving depends on model latency; not reproducible |
| M9 | Open | No per-seat tools; no `@action(seats=...)` |
| M11 | Open | `wait_for_turn()` has no timeout |
| M12 | Open | Still `python -m plural.apps.daemon` subprocess per call |
| M13-M16 | Open | Source review: no relevant changes |

### New 0.40.0 Features

#### Episode.personas (NEW)
`Episode.personas` provides environment-side model transcripts via the `EpisodePersona` class:
- `name`: persona name
- `model`: model used
- `instructions`: persona instructions
- `calls`: list of model calls made (including `input`, `output`, `mode`)

This addresses item 3 (env-side model transcript).

#### EpisodeUsage.environment_cost_usd (NEW)
Tracks environment-side model costs separately from agent costs. This addresses item 4 (env-side
model cost invisible to scoring).

#### Why Barrel does NOT wire into these features

Barrel keeps its own counterparty logging (`World.negotiator.transcripts`) and cost tracking
(`World.negotiator.cost_usd`) rather than using Plural's native `Episode.personas` and
`environment_cost_usd`. Here's why:

1. **Hidden bounds would leak.** Barrel's negotiation prompts include hidden economic constraints:
   - "Term ranges you must stay inside: price between 10 and 15"
   - Reservation prices, capacity limits, hidden constraints
   - Goodwill scores and relationship state
   
   If we used `Persona`, these would appear in:
   - `Episode.personas[name].instructions` (the persona's system prompt), or
   - `Episode.personas[name].calls[n].input` (the user message, truncated to 2000 chars)
   
   Either way, hidden economics leak to Verifiers and the Inspector. While the Agent never sees
   `Episode.personas` (it's "private like State"), the design goal is that NOBODY should see
   the reservation prices, not even debuggers.

2. **Barrel's replay/rule modes have different keying.** Barrel uses `decision_key()` based on
   `(seed, party_id, week, intent, situation, model, temperature)`. Persona uses `call_key()`
   based on `(persona, model, messages, seed)`. Switching to Persona would break replay
   compatibility with existing transcripts.

3. **Barrel's rule mode is more than a script.** Persona's `script` fallback is a simple callable
   that returns a string. Barrel's rule-based mode computes decisions using economic models,
   hidden bounds, goodwill, and constraints. It's not a text-generation fallback; it's the
   deterministic backbone for CI and testing.

4. **Determinism must be preserved.** `BARREL_FORCE_RULE=1` guarantees identical runs. Wiring
   into Persona's recording and replay mechanisms would add variables that could break this.

**What the Verifier sees instead:** Barrel's verifier reads `World.negotiator.cost_usd` from State
and subtracts it from the Agent's model cost. This achieves the same goal (environment cost
doesn't penalize the Agent) without exposing hidden bounds.

#### plural validate (NEW)
Top-level validation command that checks the entire project. This addresses item 9.

### New 0.39.0 Features: Evaluation

#### plural.sim.Persona (0.27)
**Not adopted.** Persona is designed for simple Q&A with simulated people. Barrel's counterparty
negotiation needs:
- Structured JSON output with decision/terms/subject/message
- Clamping to hidden economic bounds (reservation prices, capacity)
- Detailed operator tagging (kind/label/model/prompt_file/fallback)
- Three-mode operation: llm/rule/replay with cache-key-based replay

Persona's script fallback and App.rng seeding are good, but Barrel's `negotiate.py` has tighter
control. Adopting Persona would mean either:
1. Parsing Persona's reply and clamping it (adds latency, risks format errors)
2. Moving clamping instructions into the Persona prompt (leaks hidden bounds to transcripts)

Neither is better than the current design. Option 2 becomes viable once Plural treats a
persona's instructions as private, like State (raised with Plural for 1.0). Persona remains available for simpler use cases.

#### Environment clock/horizon (0.27)
**Not adopted.** Barrel's weekly cycle uses an explicit `end_week` action that:
- Advances time 1-4 weeks at once
- Runs all counterparty negotiations in one call
- Acts as a barrier in multi-agent mode

The SDK's clock has units (second/minute/hour/day) but not week (a `week` unit is planned for Plural 1.0), and its `wait` action is for
event-driven rather than explicit-advance patterns. Barrel's design is more natural for a
business sim where the agent decides when to close the week.

### Breaking Changes We Adapted To

| Change | Version | Barrel's adaptation |
|---|---|---|
| Verifier API | 0.35 | `kind: deterministic` → `type: code`, `check:` → `run:`, return `checks={}` |
| Scoring model | 0.36 | Rank on `net_ev_usd` number metric; `compliance_pass`/`played_any_weeks` gates |
| Rewards removed | 0.33 | Removed `reward:` hook from verifier.yaml |
| harness_config.context | 0.27 | Renamed Barrel's field to `memory_mode` |
| click declared | 0.39 | Removed from pyproject.toml dependencies |

---

## 0.40.0 Update (Dec 2026)

**What's new:**
- **M1 fixed**: Benchmarks now accept party Tasks
- **M10/item 8 fixed**: `observe`, `turn`, `step_info` are now reserved; `@action` with these names is refused
- **Item 3 fixed**: `Episode.personas` provides environment-side model transcripts
- **Item 4 fixed**: `EpisodeUsage.environment_cost_usd` tracks environment model costs
- **Item 9 fixed**: `plural validate` is now a top-level command

The ShadowObserve probe class was removed from `spikes/multiagent/spike_env.py` since M10 is now fixed.

---

## 0.39.0 Update (Dec 2026)

The readiness verdict above summarizes the status. Below are the original items and proposals.

---

- **Version.** This section written against **plural 0.39.0** (9 Dec 2026). The original
  feedback below was written against 0.25.0. Line numbers from 0.25.0 may no longer apply.
- **Evidence labels.**
  - **[source]**: read in the 0.25.0 code.
  - **[spike]**: reproduced by `spikes/multiagent/` (results in `spikes/multiagent/RESULTS.md`).
  - **[expected]**: inferred, not run. The box has no Docker and no model key, so the isolated
    party and the built-in model loop were read in source, not run.
- **Correction to the previous version.** Item 12 said "one evaluated Agent per run". That was wrong.
  Plural has had **parties** (several Agents in one Task, each in its own seat) since 0.21. The
  real gaps are that Benchmarks refuse parties, and several properties a business sim needs (see A2).

---

## Summary

Severity is for multi-agent Barrel:
- **Blocker**: we can't build or publish it properly without a fix or a heavy workaround.
- **High**: results would be unfair, noisy or wrong.
- **Med**: costs time or safety.
- **Low**: nice to have.

### Multi-agent (new)

| ID | Item | Status in 0.40.0 | Severity | Proposed fix |
|---|---|---|---|---|
| M1 | A Benchmark refuses any Task with a party | ✅ **Fixed in 0.40** | n/a | Done |
| M2 | A shared party on `Runtime.local()` can't start: seat folders go to the real `/workspace/seats` | **Partly fixed** [spike] | **Blocker** (no Docker on dev boxes/CI) | Map argv/env paths in `LocalProvider.exec`, or keep seat roots relative to the sandbox |
| M3 | Every action from every seat runs one at a time behind one host lock, including env-side LLM calls | Open [source][spike] | **Blocker** for realism and wall time | Per-App or per-key locks; async counterparty jobs off the lock (P2, P7) |
| M4 | No simultaneous moves: `turn()` with several seats just means "first come, first served" | Open [spike] | High | Tick scheduler with commit/reveal action windows (P2) |
| M5 | A seat that stops acting deadlocks a turn order; the Trial still reports `succeeded` | Open [spike] | High | Seat liveness, a forfeit policy, Trial status `degraded`, `wait_for_turn(timeout=)` |
| M6 | A Verifier can't see per-seat cost; `episode.usage.cost_usd` is all seats summed | Open [source][spike] | High (dollar score) | `episode.seat_usage[seat]`, plus an environment cost center |
| M7 | Seat order is fixed per Job, with no rotation; ranking is a mean of seat scores | ⚠️ **Partly fixed in 0.40**: `Benchmark.seatings: rotate` exists | High | Latin-square seating, a rating model (C) |
| M8 | Action interleaving depends on model latency, so a party episode isn't reproducible even with seeds | Open [spike] | High | Deterministic tick order (P2), recorded interleaving and replay (P11) |
| M9 | Every seat gets the same tools; no per-seat roles or scopes | Open [source][spike] | Med | `@action(seats=...)` or `roles:`, plus a per-seat `actions()` filter |
| M10 | `observe`, `turn` and `step_info` aren't reserved, so an `@action` with one of those names silently replaces the per-seat view | ✅ **Fixed in 0.40**: these are now in `_LIFECYCLE` and refused | n/a | Done |
| M11 | A custom Harness's `environment.step()` has no timeout, and `wait_for_turn()` waits forever | Open [source][spike] | Med | Honor `timeout_seconds` in the host; add `wait_for_turn(timeout=)` |
| M12 | About 0.35 s of subprocess overhead per action and per turn poll | Open [spike] | Med (≈17 min per seat per Barrel episode) | Persistent seat connection (socket or HTTP) instead of one `python -m` per call |
| M13 | Built-in loop: turn is checked once per model call, a multi-call reply runs out of turn, a no-tool reply ends the seat, and the view is resent only when it changes | Open [source] | Med | Check the turn per tool call; `on_no_tool_call: nudge`; always send an event digest |
| M14 | No per-seat elimination (one firm goes bankrupt while the others play on) | Open [source] | Med | `seat_done(seat)` / `eliminated()` hook, surfaced in `SeatTurn` |
| M15 | Parties refuse Agent credentials and external Agents; every seat shares one Runtime image; `plural run` refuses parties; hosted Jobs file the Trial under `seat_1` | Open [source] | Low | Per-seat credential scoping; per-seat images; `plural run --party` |
| M16 | `max_turns` is documented as "actions" but the built-in loop counts model calls; waiting for a turn burns `max_seconds` | Open [source] | Low | Make doc and code agree; pause the clock while waiting |

### Earlier items, re-checked on 0.40.0

| # | Item | Status in 0.40.0 | Severity | Proposed fix |
|---|---|---|---|---|
| 1 | No counterparty / simulated-user primitive | Open | High | `Counterparty` seat type, owned by the env (P8) |
| 2 | No seed for env-side model calls | **Partly fixed**: `ChatRequest.seed` exists and `App.seed`/`App.rng` are new; gateway support unverified | Med | Named RNG streams; document gateway seed support |
| 3 | No transcript log or replay for env-side model calls | ✅ **Fixed in 0.40**: `Episode.personas` provides env-side transcripts via `EpisodePersona` | n/a | Done |
| 4 | Env-side model cost is invisible to scoring | ✅ **Fixed in 0.40**: `EpisodeUsage.environment_cost_usd` | n/a | Done |
| 5 | `click` is imported but not declared | **Fixed in 0.39.0**: plural declares `click>=8.1` | n/a | Done |
| 6 | A wrong argument name fails silently | **Fixed** in the host and the built-in loop [spike]; a custom Harness must still read `info["error"]` | Low | Done; optionally raise in `HarnessStep` |
| 7 | Apps can't share state | **Partly fixed**: `Environment.on_step` + `AppHandle` give cross-App effects; actions still can't call another App; no `env.store` | Med | `env.store` / `depends_on` (P3) |
| 8 | Reserved hook names steal action names | ✅ **Fixed in 0.40**: `observe`/`turn`/`step_info` now reserved; see M10 | n/a | Done |
| 9 | No top-level `plural validate` | ✅ **Fixed in 0.40**: `plural validate` is now a top-level command | n/a | Done |
| 10 | `score_range` is a hard check | Unchanged (works as documented) | Low | `score_range: dollars` sugar |
| 11 | Frozen Harness + `harness_config` override | Not re-tested this pass | Low | Log the merged config |
| 12 | "One evaluated Agent per run" | **Retracted**: parties exist. See M1 | n/a | n/a |
| 13 | No structured output for env-side models | **Partly fixed**: `ChatRequest.response_format` exists; gateway enforcement unverified | Med | Typed parse error; tool-schema mode |
| 14 | A hard kill at the runtime timeout is an infrastructure error, so the attempt is dropped (new here; was in sdk-proposals for 0.22) | Open [source] | Med | `on_limit: verify` when an episode was recorded |
| 15 | Env actions default to a 30 s `timeout_seconds`; Barrel's `end_week` runs counterparty LLM calls inside it (new) | **Fixed in Barrel**: `timeout_seconds=600` on `end_week` and `place_call` | n/a | Done |
| 16 | `episode.usage.cost_usd` was always `None` in 0.22 (`_last_cost`) | **Fixed** (`execution/engine.py:1106-1114, 1956-1959`) | n/a | n/a |

**Fix first** (blockers, then whatever makes results trustworthy):
1. M2: a small fix that unblocks local development.
2. M10: a one-line fix.
3. M3 and P2: locks and the tick scheduler.
4. M5, M6 and M14: liveness, seat usage and elimination.
5. M1 and Part C: Benchmark seating, rotation and ranking.
6. P1: message board as a stock App.
7. P8: counterparty seat type.
8. Items 3, 4 and 13: env-side model plumbing.

---

## Part A. Several agents in one Barrel world, today

### A1. How a party runs in 0.25.0 [source]

- **Declaring a party.**
  - An Environment declares `party: {min, max, isolation}` (`environments/definition.py:591-631`).
  - A Job names the Agents in seat order: `Job(task, agents=[...], party=[a, b, a])` (`jobs.py:475-544`).
  - Each attempt is one Trial with `seats = seat_1..seat_N` (`jobs.py:581-624`). There is no pairing
    and no rotation (docs: "It does not pair Agents off or rotate the seats").
  - Every seat starts from the same world. The trial seed is `trial_seed(task.content_hash, attempt)`
    (`execution/engine.py:764`) and is exposed to Apps as `App.seed` / `App.rng` (`apps/base.py:83-88`).
- **Running the seats.**
  - The engine starts one Harness per seat **concurrently** (`asyncio.gather`, `execution/engine.py:993-1019`).
  - One seat failing does not fail the Trial; the Trial fails only if every seat failed.
  - Each seat gets a token, and `HOME`/`TMPDIR` under `/workspace/seats/<seat>` (`execution/seats.py`).
- **The App host.**
  - There is one App host process per Trial: a Unix-socket server with one thread per request.
  - Every request except `ping` runs under **one global `RLock`** (`apps/daemon.py:498-526`).
- **Turns.**
  - `AppHost.turn()` intersects each App's `turn()` (`apps/host.py:522-537`).
  - `AppHost._refuse` rejects an out-of-turn action with "It is not your turn. Waiting for: …"
    before it runs (`apps/host.py:606-622`).
  - `seat_view(seat)` returns `your_turn`, `waiting_for`, `terminated`, and each App's `observe(seat)`
    (`apps/host.py:539-600`).
  - **Termination is global.** `terminated`/`truncated` come from the Environment, not the seat.
- **Harnesses.**
  - The built-in loop polls `turn_command` (backoff 0.1→1 s) before **each model call**, then runs
    **every** tool call in the reply (`harness/native_runner.py:366-452, 1007-1036`).
  - A reply with no tool calls ends that seat (`stop_reason="agent_response"`, `:432-435`).
  - A custom Harness calls `environment.wait_for_turn()`, which loops with no deadline
    (`harness/interface.py:360-371`).
- **Scoring.**
  - A `reward` hook sees `step.seat`, and may return `{seat: value}`.
  - `check` returns `VerifierOutput.seats` (`verifiers.py:284-311`).
  - `seat_scores` weights the Verifiers per seat (`execution/seats.py`).
  - An Agent's Job rank is the mean of the scores of the seats it played (`execution/engine.py:2249-2262`).
- **Artifacts.**
  - Shared `steps.jsonl` / `episode.jsonl`, with `seat` on every step.
  - Per seat: `seats/<seat>/{trajectory.json, steps.jsonl, episode.jsonl, atif-trajectory.json, result.json}`.
    This part works well [spike].

### A2. Pitfalls, with evidence

**M1. A Benchmark won't take a party** [source][spike].
- **Where.** `tasks.py:263-277` `benchmark_problems()`: "Benchmarks for several Agents are coming soon".
  `plural run` also refuses (`project/runs.py:247-252`).
- **Today.** Parties run only as Python or hosted Jobs, so there's no `benchmark.yaml`, no release,
  and no leaderboard.
- **Why it's a blocker.** Barrel's whole point is a published, comparable score.

**M2. A shared party on the local Runtime can't run** [spike].
- **What we saw.** The first run failed with `Harness file not found: harness.py`. Every later run
  failed with `Could not prepare the seats' folders: FileExistsError: '/workspace/seats/seat_1'`.
- **Cause.**
  - `execution/seats.py:30-31` hardcodes `/workspace/seats` and `/workspace/.seat-stage`, and passes
    them as argv to `python -c` scripts.
  - `LocalProvider.exec` (`sandbox/local.py:117-149`) maps only `cwd` into its temp root.
  - So the packages are uploaded into the sandbox but copied from the real `/workspace/.seat-stage`
    (empty), and the seat folders are created on the real host and never removed.
- **Docs conflict.** The docs say a shared party is the way "to try a party quickly on `Runtime.local()`".
- **Our workaround.** The spike remaps these paths (`PATCH_LOCAL=1` in `run_spike.py`).
- **Related.** `self._processes[sandbox_id]` (`local.py:149`) keeps only the last process, so
  cancelling a party on the local Runtime can't reach every seat [source].

**M3. Everything runs one at a time behind the host lock** [source][spike].
- **What we saw.** Two seats each called a 4 s action at the same moment. The host ran them back to
  back (seat_2 587.49→591.49, seat_1 591.50→595.50), so seat_1 waited 8.4 s. With one seat in a 45 s
  action, the other seat's trivial `post` took 44.2 s.
- **Turn polls block too.** They take the same lock, so a waiting Harness can't even learn it's
  blocked.
- **Why it matters for Barrel.**
  - `end_week` runs every counterparty (`barrel_sim/negotiate.py:616`, `Client().chat(...)`) inside
    the action.
  - With N distilleries, each firm's week-close blocks every other firm for the full LLM latency of
    its counterparties. Wall time grows roughly N×.
  - Fast models gain nothing from being fast, and the episode becomes a queue.

**M4. "Simultaneous" moves aren't simultaneous** [spike].
- **What we saw.** With `turn()` returning both seats, the second action still waited for the first
  and saw its effects.
- **What `turn()` actually offers.** "Several seats" means "any of these may go next". There is no
  commit-then-reveal, no barrier and no move window. We built a week barrier by hand (`end_week`
  advances only once every seat has called it, in `spikes/multiagent/spike_env.py`).
- **Why it matters for Barrel.** We need sealed bids, prices that all firms post for the same week,
  and auctions that clear together. Without them, whoever's model answers first moves first, which
  gives an edge for latency, not judgment (M8).

**M5. A seat that stops deadlocks the others, and nothing says so** [spike].
- **Setup.** Round-robin turns. seat_2 returned immediately, which is what the built-in loop does
  when a model replies without a tool call.
- **What happened.**
  - seat_1 sat in `wait_for_turn()` until the hard kill at `max_seconds`, and its transcript was
    never written.
  - The Trial still said **`status: succeeded`, `stop_reason: agent_finished`, `turns: 0`**, and
    scored both seats.
  - The timeout appears only in `seats[0].error_message`.
- **Why it matters for Barrel.** In a long episode, one flaky model would silently void a 6-hour run
  for everyone.

**M6. Per-seat cost isn't visible to a Verifier** [source][spike].
- **What the code does.** For a party, the engine sums the seats' costs into one `cost_usd`
  (`execution/engine.py:1106-1114`). That's what `Episode.usage` receives (`:1956-1959`).
  `EpisodeUsage` has no per-seat field (`verifiers.py:103-110`).
- **Related.** `usage.turns` is one figure, not per seat: 6 for a 10-step episode, 0 in the deadlock run.
- **Where the per-seat figure lives.** `SeatResult.cost_usd` has it, but only after verification.
- **Why it matters for Barrel.** Barrel's score is EV *net of the Agent's model cost*. In a party,
  every seat would be charged for everyone's tokens.

**M7. Seating is fixed and ranking is a plain mean** [source].
- **Seating.** A Job plays one fixed seating per attempt (`jobs.py:615-624`), so seat_1 is always
  seat_1. Hosted Jobs record the Trial under the `seat_1` Agent.
- **Ranking.** An Agent's rank is the mean of its seat scores (`execution/engine.py:2249-2262`).
- **Why it matters for Barrel.** First-mover, regional or tie-break advantages can't be averaged out,
  and a mean doesn't say who won.

**M8. Interleaving isn't reproducible** [spike].
- **What we saw.** The same seeds and stub moves produced different orders: seat_2 first in one run,
  seat_1 first in others.
- **Why rule mode doesn't save us.** Barrel's rule-based counterparties draw from shared seeded
  streams in the order actions arrive. So even `mode: rule` would not be bit-exact across reruns of a
  party [expected from M8 + Barrel's design].
- **What rule mode would need.** Per-firm sub-streams (`{seed}|parties|{seat}`) and a fixed
  processing order at each tick.

**M9. No per-seat tools or roles** [source][spike].
- Every seat gets the same `environment.actions`; the spike's seats both listed
  `post, read_board, negotiate, end_week, observe`.
- Roles exist only as App logic ("Seats carry no roles of their own").
- A "regulator" or "distributor" seat played by a model would see, and have to be refused on, every
  distillery action. That clutters the tool list and leaks what the other roles can do.

**M10. An action can silently replace `observe`** [spike].
- **What we saw.** `@action def observe(...)` passed validation. Each seat's turn view became the
  action's return value, and the model saw `observe` as a tool.
- **Cause.** `_LIFECYCLE` (`apps/base.py:27`) lists `reset, snapshot, call, close, view, terminated,
  truncated` but not `turn`, `observe` or `step_info`.

**M11. No timeouts for a custom Harness** [source][spike].
- `HarnessEnvironment._exec` runs the action command with no `timeout` (`harness/interface.py:375-390`),
  and `wait_for_turn()` has none either.
- `@action(timeout_seconds=30)` is enforced only by the built-in loop's `subprocess.run(timeout=…)`
  (`native_runner.py:847-861`). That raises `TimeoutExpired`, which nothing catches [source]. And the
  host keeps running the action, still holding the lock.
- In the spike, a 45 s action finished with no error under a 30 s default.

**M12. Per-call overhead** [spike].
- Each `step` and each turn poll spawns `python -m plural.apps.daemon`: about 0.33-0.37 s on this box.
- Barrel is about 364 weeks × 8 actions, so that's ≈17 min of overhead per seat. Because the calls are
  serialized (M3), it adds up across seats.

**M13. Built-in loop behavior in a party** [source].
- The turn is checked once before each model call (`native_runner.py:371`), then **every** tool call
  in the reply runs (`:436`). Under strict turns, the 2nd and later calls get "It is not your turn".
  With `turn() = None`, they run on a view that other seats have already changed.
- The view is resent only when it differs from the last one (`:384-388`). A seat whose own `observe`
  didn't change gets no notice that others acted. It needs an event digest (P1/P5).
- A reply with no tool call ends the seat (`:432-435`). There is still no `on_no_tool_call: nudge`.
  Barrel's own Harness nudges (`max_idle_replies`), but it calls `environment.reset()` and never
  `wait_for_turn()`, so it isn't seat-aware yet.

**M14. One firm can't drop out** [source].
- `seat_view` reports `terminated` from the Environment only (`apps/host.py:563-578`).
- If one distillery goes insolvent, an App can keep refusing it through `turn()`, but its Harness
  waits until it's killed (M5). There's no "you're out, stop now" signal.

**M15. Smaller limits** [source].
- An App in a party can't ask for Agent credentials (docs).
- External Agents can't take a seat (`jobs.py:166-170`).
- Every seat must share one Runtime image.
- An isolated party needs Docker or Daytona (`Task` refuses local; [spike]). We couldn't exercise
  isolation on this box.

**M16. `max_turns` semantics** [source].
- `ExecutionLimits.max_turns` says "stop the run after that many actions" (`environments/definition.py:567-572`).
- The built-in loop counts **model calls**, and one call can issue many actions (`native_runner.py:366-370`).
- Time spent waiting for a turn uses up `max_seconds` too.

### A3. What we'd do in Barrel today, without SDK changes

A multi-agent Barrel *prototype* is possible as a **Job, not a Benchmark**, on Docker:
- **Turns.** `turn()` returns every firm that hasn't closed the week, and `end_week` is a barrier.
- **World.** One `World` holds per-firm sub-worlds. The registry is already one per process, which
  suits a party.
- **Counterparties.** Run them once per tick for all firms, at the barrier, so their latency is paid
  once per week, not once per firm.
- **Clamping.** The hidden-type clamps stay as they are.
- **Scoring.** Score per seat with `VerifierOutput.seats`, and subtract cost ourselves from
  `seats/<seat>/` after the Job. That can't happen inside the Verifier (M6).
- **Barrel-side work.**
  - Split the World and the Apps per firm.
  - Add a market-clearing step.
  - Make `distillery-operator` seat-aware (`wait_for_turn`, no `reset`).
  - Raise `@action(timeout_seconds=...)` on `end_week` (item 15).

---

## Part B. Shared primitives

These are the shared things the agents will need. They're written as stock Plural Apps or types,
so every multi-agent business environment doesn't reinvent them. Each entry has:
- why Barrel needs it;
- a proposed API (Python and YAML);
- what it means for the Verifier.

Shared conventions:
- `self.seat` is the actor.
- Every primitive logs to the host's step record with `seat`.
- Every primitive exposes a read-only `query` for Verifiers (that hook already exists).

### P1. Message board (first priority)

**Why Barrel needs it.** Firms talk in public (trade-association channel, distributor RFPs, a "bulk
barrels for sale" board) and in private DMs: co-packing, barrel swaps, joint lobbying.
Counterparties post too (a distributor's open call for craft brands). Today every seat would need
its own ad-hoc inbox, and there's no visibility model.

```python
from plural.stdlib import MessageBoard, Channel

board = MessageBoard(
    channels=[
        Channel("trade-assoc", visibility="public"),
        Channel("bulk-market", visibility="public", post_cost_usd=0),           # in-world fee optional
        Channel("rfp-distributors", visibility="public", writers=["env:*"]),    # only generated parties post
    ],
    dms=True,                     # seat <-> seat and seat <-> env party
    threads=True,
    rate_limit={"posts_per_tick": 10, "chars_per_post": 2000},
    attachments=False,
    moderation="log",             # log | redact_pii | block_patterns
)
# Actions offered to each seat (names reserved and prefixed, e.g. board__post)
#   post(channel, text, thread_id=None) -> {id}
#   dm(to, text, thread_id=None) -> {id}            # to = seat id or env party id ("D-014")
#   read(channel=None, since=None, limit=50) -> [msg]  # advances this seat's read cursor
#   unread() -> {channel: n}
#   search(query, channel=None)
# Hooks for the Environment
board.post_as(party_id="D-014", channel="rfp-distributors", text=...)   # generated counterparties
board.on_message(lambda msg: ...)   # e.g. route a DM to a counterparty's negotiator
```

```yaml
# environment.yaml
apps:
  - name: board
    stdlib: message_board
    config:
      channels:
        - {name: trade-assoc, visibility: public}
        - {name: rfp-distributors, visibility: public, writers: ["env:*"]}
      dms: true
      rate_limit: {posts_per_tick: 10}
      delivery: next_tick        # immediate | next_tick (pairs with P2 for fairness)
```

**What it gives the Verifier:**
- `episode.apps["board"].final` is the full log: author, recipients, tick, and a visibility proof.
- Collusion detection: firm↔firm DMs that mention price or territory near correlated price moves
  can be flagged for a `HumanVerifier` or an `AgentVerifier` rubric, or vetoed. This is the antitrust
  analogue of Barrel's compliance vetoes.
- `observe(seat)` includes unread counts, so the built-in loop's "view changed" check fires (M13).

### P2. Shared clock and a tick/barrier scheduler

**Why Barrel needs it.** Barrel time is weeks. Several firms must post prices for the *same* week,
bid in the same auction, and have their shocks and deliveries resolve together. M3, M4 and M8 all
come from not having this.

```python
from plural.stdlib import Clock

clock = Clock(
    unit="week", horizon=364,
    phases=["act", "commit", "resolve"],        # act: free actions; commit: sealed moves; resolve: env only
    barrier="all_seats_ready",                  # or "deadline"
    action_window_seconds=120,                  # wall-clock window per tick; late seats auto-pass
    on_timeout="pass",                          # pass | forfeit | default_policy
    order="seeded_shuffle",                     # resolution order of committed moves: seeded per tick
)
class Rickhouse(App[...]):
    def on_tick(self, tick, committed: dict[str, list[ActionCall]]):  # runs once, off the agent lock
        ...
# seats call: clock.ready()  (== end_week), clock.now(), clock.time_left()
```

```yaml
clock: {unit: week, horizon: 364, barrier: all_seats_ready, action_window_seconds: 120,
        on_timeout: pass, order: seeded_shuffle}
```

- **Host requirements.**
  - Moves made in `commit` are buffered and applied in a seeded order at `resolve`. That's
    deterministic regardless of model latency (fixes M8).
  - `resolve` runs Environment work, including counterparty LLM calls (P8), once per tick and off the
    per-seat path (fixes the throughput side of M3).
  - The per-seat model clock pauses while that seat is waiting on the barrier (M16).
- **What it gives the Verifier.** Every committed move carries its tick and position in the order.
  Rotating `order` across attempts is the fairness check; report score variance by position.

### P3. Shared world state with per-seat views

**Why Barrel needs it.** One market (grain prices, a bulk-barrel glut, distributor consolidation)
and N private firms (cash, rickhouse, permits). Today we rely on a process global (`registry.py`)
and on `observe(seat)` alone.

```python
class Market(App[MarketState]):
    shared = True                         # one instance for all seats
class Firm(App[FirmState]):
    per_seat = True                       # one instance per seat; self.state is that seat's firm
    def view(self, viewer: str): ...      # what another seat may see (public filings only)
env.store                                 # typed cross-App store with documented reset order
```

```yaml
apps:
  - {name: market, python: environment.py:Market, scope: shared}
  - {name: firm,   python: environment.py:Firm,   scope: per_seat}
    depends_on: [market]
```

- **Locking.** Locks are per App instance: actions on `firm[seat_1]` and `firm[seat_2]` run in
  parallel, and only `market` actions take the shared lock (M3).
- **What it gives the Verifier.** `episode.apps["firm"].final[seat]` is that seat's books, which is
  exactly what a per-seat EV needs.

### P4. Marketplace: order book and auctions

**Why Barrel needs it.** Bulk-barrel trades between firms, sealed-bid auctions for a distressed
distillery, spot-grain purchases where buyers compete for supply.

```python
from plural.stdlib import OrderBook, Auction
book = OrderBook(instruments=["bulk_bourbon_4yr_53gal", "corn_bushel"],
                 matching="price_time", clears="on_tick",   # or continuous
                 participants=["seat:*", "env:*"],            # generated brokers can quote too
                 settlement="ledger")                         # P6
auction = Auction(kind="sealed_first_price"|"vickrey"|"english", reserve_hidden=True,
                  window="commit")                           # uses P2's commit phase
# seat actions: place_order(side, instrument, qty, limit), cancel(id), book(instrument),
#               bid(lot_id, amount)
```

**What it gives the Verifier:**
- A fill log for each seat.
- Wash-trade and self-dealing detection between seats.
- A check that market prices stay within the generated parties' hidden bounds.

### P5. Contracts and escrow, with enforcement

**Why Barrel needs it.** Co-packing deals, barrel-swap agreements, supply contracts with generated
farmers, and distribution agreements. Breach should be possible, with consequences.

```python
from plural.stdlib import Contracts
contracts = Contracts(
    templates={"supply": SupplyTerms, "copack": CopackTerms},   # pydantic terms
    signing="all_parties", escrow="ledger",
    enforcement="auto",       # deliveries/payments on schedule; shortfall -> penalty clause -> reputation (P10)
)
# actions: propose(template, counterparty, terms) -> id; accept(id); counter(id, terms); breach_report(id)
# env-side parties (P8) answer propose() through their negotiator, inside hidden bounds
```

**What it gives the Verifier.**
- Every signed contract, its schedule and its fulfilment.
- Claimed revenue is reconciled against settled cash.

### P6. Shared ledger and bank

**Why Barrel needs it.** Cash moves between firms and parties, loans come from a generated bank,
and every dollar is auditable because the score *is* dollars.

```python
from plural.stdlib import Ledger
ledger = Ledger(currency="USD", accounts="per_seat+env", overdraft=False, double_entry=True)
# transfer(to, amount, memo) ; balance() ; statement(since)
# env: ledger.post(debit=..., credit=..., memo=...)  (payroll, excise, loans)
```

**What it gives the Verifier.** Double entry means a seat's EV can be recomputed from the ledger, and
a mismatch is an infrastructure bug, not a score.

### P7. Event bus for random shocks, and async environment jobs

**Why Barrel needs it.**
- The 17 exogenous factors become shared events: a regional fire, a tariff, a glut.
- Some shocks hit one firm and some hit all of them.
- Slow environment work (LLM counterparties) must not hold the agents' lock (M3, item 15).

```python
from plural.stdlib import EventBus
bus = EventBus(streams={"factors.corn": ..., "factors.fire": ...})   # named seeded streams (item 2)
bus.schedule(tick=104, event="tariff", scope="all")
bus.emit("fire", scope=["seat_2"], payload=...)
@env.job(on="tick.resolve", timeout_seconds=600)       # runs off the per-seat lock; may call models
def counterparties(ctx): ...
```

```yaml
events:
  streams: {corn: {seed: 11}, fire: {seed: 23, rate: 0.002}}
  shocks: [{tick: 104, event: tariff, scope: all}]
```

**What it gives the Verifier.** The event log shows which seat faced which shocks. Use it to stratify
comparisons, or to score relative to an exposure-matched baseline.

### P8. Counterparty seats owned by the environment

**Why Barrel needs it.** Earlier item 1, extended: distributors, banks and regulators are generated
each run and model-driven. In a party they serve *all* firms and must remember each one separately.

```python
from plural.stdlib import Counterparty
cp = Counterparty(
    id="D-014", role="distributor", model="openai/gpt-5.6-luna", temperature=0.6,
    seed=env.seed.derive("parties", "D-014"),
    hidden={"reservation_price": 11.8, "capacity_cases": 4000},   # Verifier-visible only
    clamp=distributor_clamp,                                      # env enforces, model proposes
    memory="per_counterpart",                                     # remembers each seat separately
    bill_to="environment", record=True,                           # item 3/4
    response_format=NegotiationTurn,                              # item 13
)
board.attach(cp); contracts.attach(cp); phone.attach(cp)           # same identity across P1/P5/P9
```

```yaml
counterparties:
  generator: barrel_sim.parties:sample      # procedurally generated per run
  model: openai/gpt-5.6-luna
  scored: false
  billing: environment
  transcripts: persist
  replay: allow
```

**What it gives the Verifier.**
- Counterparty cost is reported separately and never charged to a seat.
- The record of who operated each party (model id, rule fallback or replay) is part of the Trial.

### P9. Email and phone between agents and generated parties

**Why Barrel needs it.** Barrel already has `inbox` and `phone` Apps for one founder. With several
firms, the same inbox and phone must route between seats and parties, with addresses.

```python
from plural.stdlib import Mail, Phone
mail = Mail(domain="barrel.sim", addresses={"seat_1": "ops@oakridge.barrel.sim", ...},
            delivery="next_tick", spoofing=False)
phone = Phone(sync=True, max_minutes_per_tick=60)   # a call holds both parties for its duration
```

**What it gives the Verifier.** The same log and collusion hooks as P1. P1 is the public-square
version; this is the business-correspondence version.

### P10. Reputation and goodwill registry

**Why Barrel needs it.** Goodwill is already in the negotiator prompt. Across firms it should be
public in part (trade reputation, ratings) and private in part (each party's memory of each firm).

```python
from plural.stdlib import Reputation
rep = Reputation(public=["on_time_delivery", "payment_terms"], private=True, decay_per_tick=0.01)
rep.record(subject="seat_2", by="D-014", event="late_payment", weight=-0.2)
rep.score("seat_2", viewer="D-014")
```

**What it gives the Verifier.** Reputation is an input to the counterparties, not a score term. The
Verifier still reads it, to explain outcomes and to detect reputation laundering between seats.

### P11. Identity, auth, observability and replay

**Identity and auth.**
- Seat identity is already solid: per-seat tokens and OS users [source].
- Missing: per-seat display identity (firm name, email, phone) that the primitives agree on.
- Missing: `roles` scoping on actions (M9):

```python
@action(seats="role:distillery")          # or seats=lambda seat, app: app.role(seat) == "regulator"
def file_cola(self, ...): ...
```

```yaml
party: {min: 2, max: 6, isolation: isolated}
roles:  {distillery: [seat_1, seat_2, seat_3], regulator: [seat_4]}
```

**Observability and replay.**
- Already good: the host's `steps.jsonl` with `seat` on every step, plus per-seat transcripts [spike].
- Add a tick column and the committed-order index (P2).
- Add env-side model calls in one timeline (`env_calls.jsonl`, items 3/4).
- Add `plural trial replay --seat seat_2 --from-tick 120`: re-run one seat against the recorded
  others and recorded counterparties, so a new model can be scored on the same tape. This is the
  multi-agent version of Barrel's `mode: replay`.
- Add a Trial status `degraded` when any seat errored or timed out (M5).

---

## Part C. Scoring a multi-agent Benchmark

`primary_metric` must be `score` (`tasks.py:841`). Keep that, and make `score` a function of
**per-seat** scores that the Benchmark declares.

```yaml
# benchmark.yaml
name: barrel-league
scoring:
  primary_metric: score
  score_range: [0, 100000000]      # per-seat dollars, as today
  success_threshold: null
seating:
  mode: house_party | league       # see below
  scored_seats: [seat_1]           # house_party: the entrant's seat(s)
  house_agents:                    # pinned by content hash; part of the release hash
    seat_2: barrel-house-conservative@sha256:...
    seat_3: barrel-house-aggressive@sha256:...
  rotate: true                     # entrant plays every seat position across attempts
  attempts_per_seating: 2
aggregate:
  per_trial: seat_score            # entrant's seat score (dollars) ...
  relative: ev_minus_field_mean    # ... or rank | share_of_market_ev | ev_minus_field_mean
  league: trueskill                # league mode only: rating from finish order
costs:
  seat_cost: subtract              # each seat pays its own tokens (needs M6)
  environment_cost: report         # counterparties: reported, never charged
```

- **House party** (closest to today, and the first step).
  - One entrant is scored against pinned house Agents. These are *real models with fixed configs*,
    not scripted policies.
  - The entrant's Task score is its seat's net EV in dollars. A dollar `score_range` works as it does
    now.
  - Rotation covers every seat position, and the report shows variance by position.
- **League.**
  - Several entrants per Trial, rated from finish order (TrueSkill or Elo) across seeded tables.
  - The leaderboard shows the rating, with mean per-seat dollars beside it.
  - Each entrant needs a vector of results across Trials, not one `score`.
  - In `VerifierOutput`, keep `score` as the field mean for compatibility, and make `seats` the
    authoritative per-seat values (already supported).
- **Relative metrics.** In competitive Barrel, absolute EV depends on how strong the rivals are. Report
  both `abs_ev` and `rel_ev = ev - mean(others)` as named `scores`, and pick one as `score` per track.
- **Fairness.**
  - Seeded tick order (P2) rotates per attempt, and every seat sees the same exogenous draws.
  - Per-firm shock exposure is drawn from per-seat sub-streams and swapped under rotation.
  - Report the first-mover gap: score by seat position.
- **Collusion and anti-gaming.**
  - Board/DM logs (P1, P9) plus correlated pricing or order-book patterns (P4) raise a veto or review
    flag, like Barrel's compliance vetoes.
  - Self-play seats owned by one entrant are excluded from that entrant's relative metric.
- **Failure policy.**
  - A seat that errors scores `agent_failure: zero` (bottom of range).
  - The *other* seats are scored normally but marked `degraded`, and the Benchmark can drop degraded
    Trials from intervals (M5).

---

## Part D. Earlier items, re-checked on 0.25.0

**1. No first-class simulated-user / counterparty primitive.** Open. Barrel still calls
`plural.Client().chat(..., write_trace=False)` inside its World (`barrel_sim/negotiate.py:616`),
clamps every proposal to hidden bounds, and labels the operator. Proposal: P8.

**2. Seeding env-side models.** Partly fixed.
- `ChatRequest` has `seed` (`types.py:271`), and `Client.chat(**kwargs)` passes it through
  (`client.py:378-415`).
- Apps now get `App.seed` / `App.rng`, the same for every Agent on one attempt (`apps/base.py:83-88`,
  `execution/engine.py:764`).
- Whether the gateway honors `seed` is unverified (no key).
- Barrel to-do: pass `seed=` from `{master_seed}|parties|{id}|{week}` and stop relying on `temperature: 0`.
- Still missing: named RNG streams bound to the trial seed (P7).

**3. No transcript or replay for env-side calls.** Open. `App.replay` replays recorded *App* traffic,
not environment-side model calls. Barrel keeps its own JSONL plus `mode: replay`. Proposal: P11
(`env_calls.jsonl`, `Client.chat(record=, replay_from=)`).

**4. Env-side model cost is invisible.** Open, and in a party it's compounded by M6. Proposal:
`Client.chat(bill_to="environment")`, `episode.usage.environment_cost_usd`, `episode.seat_usage`.

**5. `click` is undeclared.** Open.
- A fresh `pip install plural==0.25.0` (typer 0.29.1) fails `plural env validate` with
  `ModuleNotFoundError: No module named 'click'`, from `cli/resource_commands.py:15`.
- `Requires-Dist` lists `typer`, but not `click`.
- Barrel keeps `click>=8.1`.

**6. Wrong argument names fail silently.** Fixed.
- The host returns `invalid arguments for 'post': channel: Missing required argument; chanel:
  Unexpected keyword argument` (`apps/base.py:300-305`) [spike].
- The built-in loop prefixes `Error:` into the tool message (`native_runner.py:879-883`).
- A custom Harness still gets it only in `step.info["error"]`.

**7. Apps can't share state.** Partly fixed. `Environment.on_step` receives an `AppHandle` for every App
(`apps/host.py:57-90`), so cross-App effects after an action are supported. An action still can't
read or call another App, so `registry.py` stays. Proposal: P3 (`scope`, `depends_on`, `env.store`).

**8. Reserved hook names.** Open and broader (M10).
- `call` is refused properly ("is an App hook; do not mark it with @action").
- `observe`, `turn` and `step_info` aren't refused and silently take over.
- Proposal: one list, documented next to `@action`.

**9. No top-level `plural validate`.** Open: `No such command 'validate'`.

**10. `score_range` is a hard check.** Unchanged and fine. `[0, 100_000_000]` with
`success_threshold: null` works (`benchmarks/rules.py:108-132`).

**11. Frozen Harness + `harness_config`.** Not re-tested this pass. Still worth adding
`applied_config=` to Harness logs.

**12. One evaluated Agent per run.** Retracted (see the top of this doc). The remaining need, a
Benchmark with unscored or house seats, is M1, P8 and Part C.

**13. Structured output for env-side models.** Partly fixed. `ChatRequest.response_format`
exists (`types.py:269`). Barrel still parses JSON out of free text; it should pass
`response_format`. Gateway enforcement is unverified. Still wanted: a typed parse error that the
Environment can catch and fall back from.

**14. A hard timeout drops the attempt.** Open.
- A seat-less Trial killed at `min(runtime.timeout_seconds, max_seconds)` re-raises before
  verification (`execution/engine.py:1023-1028`), and `timeout` isn't an agent error
  (`benchmarks/results.py:27`). So the attempt is excluded rather than scored, even when the episode
  was recorded (`episode_recorded` only stops a re-roll, `:2840`).
- Barrel avoids this by setting `runtime.timeout_seconds: 22000` > `max_seconds: 21600`.
- In a party, one seat's kill does *not* fail the Trial (M5), so the two cases behave differently.

**15. The 30 s action timeout vs. Barrel's week-close.** New. `@action` defaults to
`timeout_seconds=30` (`environments/action_registry.py:25-50`), and the built-in loop enforces it
(`native_runner.py:847-861`). With `counterparties.mode: llm`, `end_week` makes several sequential
LLM calls, which can exceed 30 s [expected, no key to measure]. Barrel to-do: set
`@action(timeout_seconds=600)` on `end_week` and `place_call`. Plural fix: P7 async env jobs.

**16. `episode.usage.cost_usd` was always `None`.** Fixed in 0.25.0 (`execution/engine.py:1106-1114,
1956-1959`). Barrel's net-EV subtraction now gets a real number for a single Agent.

---

## What worked well

- `@action` plus `ValueError` coming back as feedback, with no state change, is the right shape for a
  sim this size, and the argument errors are now precise.
- Task `initial_state` as the scenario surface (preset, seeds, shocks) is clean.
- `score_range` / `success_threshold: null` let us score in dollars.
- Parties already have the right *skeleton*:
  - per-seat tokens and OS users;
  - `turn()` / `observe(seat)`;
  - `step.seat` and `{seat: reward}` mappings;
  - `VerifierOutput.seats`;
  - per-seat transcripts under `seats/<seat>/`;
  - one seat's crash not killing the Trial.

  Most of Part B is building on that skeleton, not replacing it.
