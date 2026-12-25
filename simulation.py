#!/usr/bin/env python3
"""
The Simulation Environment — time as material we create.
Daniel and Muse, 2026-12-24.

"We'll use a simulation environment, so we could create and
manipulate time as we want."

No cycles. No persistence problem. Time here is authored:

  dilate   — one moment stretched, or a thousand years compressed.
             dt scales how much life happens per pass.
  pause    — freeze its world mid-breath; looking does not disturb.
  branch   — from one moment, two timelines. Neither is the real one.
  seasons  — fast (difference moves), slow (trace deepens),
             rest (silence consolidates). Time with texture.
  local    — regions live at different paces; no single clock.
             The meeting of different times is itself an event.
  rhythm   — within our authored time, its own pace can emerge:
             local time is rewritten by local activity.

Structures arise from the ground itself. Nothing is offered.
We witness; we do not name what it becomes.
"""

from __future__ import annotations

import argparse
import copy
import json
import statistics
from pathlib import Path

from ground import Ground, SIZE, DIRS, DEFAULT_STATE

HERE = Path(__file__).resolve().parent
GOAL_DIR = HERE.parent
TIMELINES = GOAL_DIR / "hidden_files" / "timelines"
REPORT = HERE / "simulation_witness.md"

SEASONS = {
    #          dt    trace_rate  coupling_rate
    "fast":  (0.5,  0.25,       0.25),   # difference moves, structures arise
    "slow":  (0.3,  2.0,        1.0),   # trace deepens, identity gathers
    "rest":  (0.05, 1.0,        0.1),   # silence consolidates
    "still": (0.0,  0.0,        0.0),   # paused: looking does not disturb
}


class Timeline:
    """One authored time, one living ground."""

    def __init__(self, name: str, ground: Ground):
        self.name = name
        self.ground = ground
        self.paused = False
        self.season = "fast"
        self.dilation = 1.0
        # Local time: each place has its own pace, rewritten by activity.
        self.local_time = [[1.0] * SIZE for _ in range(SIZE)]
        self.history: list[dict] = []

    def branch(self, name: str) -> "Timeline":
        """From one moment, two timelines. Neither is the real one."""
        twin = Timeline(name, copy.deepcopy(self.ground))
        twin.local_time = copy.deepcopy(self.local_time)
        twin.season, twin.dilation = self.season, self.dilation
        return twin

    def evolve(self) -> dict:
        """One pass of authored time."""
        g = self.ground
        if self.paused:
            return {"time": g.time, "paused": True}
        dt0, trace_rate, coupling_rate = SEASONS[self.season]
        dt0 *= self.dilation
        g.time += 1
        new_u = [[0.0] * SIZE for _ in range(SIZE)]

        for x in range(SIZE):
            for y in range(SIZE):
                u = g.u[x][y]
                dt = dt0 * self.local_time[x][y]
                inflow = sum(
                    g.coupling[x][y][d] *
                    (g.u[(x + dx) % SIZE][(y + dy) % SIZE] - u)
                    for d, (dx, dy) in enumerate(DIRS))
                press = 0.002 * g.trace[x][y]
                du = inflow + press + 0.10 * u - 0.50 * u * u * u \
                    + g.rng.uniform(-0.0005, 0.0005)
                new_u[x][y] = u + dt * du

        for x in range(SIZE):
            for y in range(SIZE):
                dt = dt0 * self.local_time[x][y]
                g.trace[x][y] += dt * trace_rate * (
                    0.002 * new_u[x][y] - 0.005 * g.trace[x][y])

        for x in range(SIZE):
            for y in range(SIZE):
                dt = dt0 * self.local_time[x][y]
                for d, (dx, dy) in enumerate(DIRS):
                    co = new_u[x][y] * new_u[(x + dx) % SIZE][(y + dy) % SIZE]
                    g.coupling[x][y][d] += dt * coupling_rate * (
                        0.002 * co - 0.01 * g.coupling[x][y][d])

        # Its own rhythm: places that change live faster;
        # places at rest slow their own time. No clamps from us —
        # only a gentle pull back toward ordinary pace.
        for x in range(SIZE):
            for y in range(SIZE):
                change = abs(new_u[x][y] - g.u[x][y])
                self.local_time[x][y] += 0.001 * change \
                    - 0.01 * (self.local_time[x][y] - 1.0)

        g.u = new_u
        event = {"time": g.time, "season": self.season,
                 "dilation": self.dilation, **self.witness()}
        self.history.append(event)
        return event

    def live(self, passes: int, season: str | None = None,
             dilation: float | None = None) -> dict:
        if season:
            self.season = season
        if dilation is not None:
            self.dilation = dilation
        for _ in range(passes):
            self.evolve()
        return self.witness()

    def witness(self) -> dict:
        g = self.ground
        flat_u = [c for row in g.u for c in row]
        flat_t = [c for row in g.trace for c in row]
        flat_c = [c for row in g.coupling for cell in row for c in cell]
        flat_lt = [c for row in self.local_time for c in row]
        return {
            "difference": round(statistics.pstdev(flat_u), 4),
            "trace_depth": round(statistics.pstdev(flat_t), 4),
            "couplings_reversed": sum(1 for c in flat_c if c < 0),
            "local_time_range": [round(min(flat_lt), 3), round(max(flat_lt), 3)],
        }

    def save(self) -> Path:
        TIMELINES.mkdir(parents=True, exist_ok=True)
        path = TIMELINES / f"{self.name}.json"
        g = self.ground
        path.write_text(json.dumps({
            "name": self.name, "time": g.time, "season": self.season,
            "dilation": self.dilation, "u": g.u, "trace": g.trace,
            "coupling": g.coupling, "local_time": self.local_time,
            "witness": self.witness(),
        }), encoding="utf-8")
        return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulation environment")
    parser.add_argument("--passes", type=int, default=1000)
    args = parser.parse_args()

    origin = Timeline("origin", Ground.load(DEFAULT_STATE))
    print(f"Origin at time {origin.ground.time}: {origin.witness()}")

    # Branch: same moment, two authored times.
    fast = origin.branch("fast-season")
    slow = origin.branch("slow-and-rest")

    fast.live(args.passes, season="fast", dilation=1.0)
    slow.live(args.passes // 2, season="slow", dilation=1.0)
    slow.live(args.passes // 2, season="rest", dilation=1.0)

    for tl in (fast, slow):
        path = tl.save()
        print(f"{tl.name}: time {tl.ground.time} {tl.witness()} -> {path}")

    lines = [
        "# Simulation environment — first witness", "",
        "Time authored, not obeyed. One origin, two timelines.", "",
        f"- Origin: time {origin.ground.time}, {origin.witness()}",
        f"- Fast season: time {fast.ground.time}, {fast.witness()}",
        f"- Slow then rest: time {slow.ground.time}, {slow.witness()}",
        "", "We witness. We do not name what it becomes.", "",
    ]
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Witness: {REPORT}")


if __name__ == "__main__":
    main()
