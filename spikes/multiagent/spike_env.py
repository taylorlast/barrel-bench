"""Throwaway spike: two seats sharing one Plural episode (message board + market + clock).

Not part of Barrel. Used to probe how parties behave; see ../../docs/PLURAL-FEEDBACK.md.
Originally written for 0.25.0; still applicable to 0.39.0 (multi-agent issues remain open).
"""
from __future__ import annotations

import time
from typing import Any

from plural import App, State, action, initial


class BoardState(State):
    mode: str = initial("any", description="any | round_robin | simultaneous")
    experiment: str = initial("lock")
    weeks: int = initial(2)
    week: int = 0
    rr: int = 0
    ended: list[str] = []
    posts: list[dict[str, Any]] = []
    calls: list[dict[str, Any]] = []
    cash: dict[str, float] = {}


class Market(App[BoardState]):
    """Shared board, a slow 'counterparty' action, and a weekly barrier clock."""

    def reset(self, initial_state):
        super().reset(initial_state)
        self.state.cash = {seat: 1000.0 for seat in self.seats}

    @action
    def post(self, channel: str, text: str) -> str:
        """Post to a public channel."""
        self.state.posts.append({"seat": self.seat, "channel": channel, "text": text,
                                 "week": self.state.week, "t": time.time()})
        self._advance_rr()
        return f"posted as {self.seat}"

    @action(read_only=True)
    def read_board(self) -> list[dict[str, Any]]:
        """Read every post."""
        return self.state.posts

    @action
    def negotiate(self, offer: float, seconds: float = 3.0) -> dict[str, Any]:
        """Stand-in for an environment-side LLM counterparty call that takes `seconds`."""
        start = time.time()
        time.sleep(seconds)
        end = time.time()
        self.state.calls.append({"seat": self.seat, "start": start, "end": end})
        self.state.cash[self.seat] = self.state.cash.get(self.seat, 0) - offer
        self._advance_rr()
        return {"accepted": True, "seat": self.seat, "start": start, "end": end}

    @action
    def end_week(self) -> str:
        """Barrier: the week advances only when every seat has ended it."""
        if self.seat not in self.state.ended:
            self.state.ended.append(self.seat)
        self._advance_rr()
        if set(self.state.ended) >= set(self.seats):
            self.state.week += 1
            self.state.ended = []
            return f"week advanced to {self.state.week}"
        return f"{self.seat} waiting for {sorted(set(self.seats) - set(self.state.ended))}"

    def _advance_rr(self) -> None:
        self.state.rr += 1

    def turn(self):
        if self.state.mode == "round_robin":
            return self.seats[self.state.rr % len(self.seats)]
        if self.state.mode == "simultaneous":
            # Only seats that have not ended the week may act: a move window.
            return [s for s in self.seats if s not in self.state.ended]
        return None

    def observe(self, seat: str) -> dict[str, Any]:
        return {"experiment": self.state.experiment, "mode": self.state.mode,
                "week": self.state.week, "cash": self.state.cash.get(seat),
                "posts": len(self.state.posts)}

    def terminated(self) -> bool:
        return self.state.week >= self.state.weeks


class ShadowObserve(App[BoardState]):
    """Probe: an @action literally named `observe` (not in the reserved hook list)."""

    @action
    def observe(self, seat: str = "") -> str:  # type: ignore[override]
        """Look around."""
        return "action observe ran"
