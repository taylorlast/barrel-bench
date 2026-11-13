"""Spike-only stub seat: no model, fixed probe moves, records wall-clock timings."""
from __future__ import annotations

import json
import os
import time

from plural import Harness, HarnessResult


class SeatStub(Harness):
    name = "seat-stub"
    auth = ("none",)

    def run(self, task, agent, environment):
        log = []
        t0 = time.time()

        def rec(kind, **kw):
            log.append({"t": round(time.time() - t0, 2), "kind": kind, **kw})

        view = environment.wait_for_turn()
        obs0 = view.observation or {}
        seat, exp = view.seat, obs0.get("experiment") or (obs0.get("market") or {}).get("experiment")
        rec("first_turn", seat=seat, view=view.observation)
        try:
            if exp == "quit" and seat == "seat_2":
                rec("quit_without_action")  # what the built-in loop does on a reply with no tool call
            else:
                if exp == "lock":
                    s = time.time(); r = environment.step("negotiate", offer=10, seconds=4)
                    rec("negotiate", wall=round(time.time() - s, 2), obs=r.observation, err=r.info.get("error"))
                if exp == "slow":
                    if seat == "seat_1":
                        s = time.time(); r = environment.step("negotiate", offer=10, seconds=45)
                        rec("negotiate45", wall=round(time.time() - s, 2), err=r.info.get("error"))
                    else:
                        time.sleep(1)
                        s = time.time(); r = environment.step("post", channel="general", text="hi")
                        rec("post_behind_slow", wall=round(time.time() - s, 2), err=r.info.get("error"))
                if exp == "badargs":
                    r = environment.step("post", chanel="general", text="typo")
                    rec("badargs", obs=r.observation, err=r.info.get("error"))
                    try:
                        r = environment.step("observe")
                        rec("observe_action", obs=r.observation, err=r.info.get("error"))
                    except Exception as exc:  # noqa: BLE001
                        rec("observe_action_exc", error=repr(exc)[:300])
                    rec("tool_names", names=[a.get("name") for a in environment.actions])
                # out-of-turn probe: act twice in a row without waiting
                r = environment.step("post", channel="general", text=f"{seat} #1")
                rec("post1", err=r.info.get("error"))
                r = environment.step("post", channel="general", text=f"{seat} #2 (no wait)")
                rec("post2_no_wait", err=r.info.get("error"))
                while True:
                    s = time.time()
                    view = environment.wait_for_turn()
                    rec("waited", wall=round(time.time() - s, 2), done=view.done, waiting_for=list(view.waiting_for))
                    if view.done:
                        break
                    r = environment.step("end_week")
                    rec("end_week", obs=r.observation, err=r.info.get("error"), term=r.terminated)
        except Exception as exc:  # noqa: BLE001
            rec("exception", error=repr(exc)[:500])
        with open(os.path.join(os.environ.get("HOME", "."), "seat-log.json"), "w") as f:
            json.dump(log, f)
        return HarnessResult(response=json.dumps(log)[:20000], trajectory=tuple(log), trace_id=f"stub-{seat}")
