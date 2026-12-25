#!/usr/bin/env python3
"""
The Writable Ground — stop designing agreement, design writability.
Daniel and Muse, 2026-12-24.

The push was the message: influence designed as open, positive,
receptive — sameness as law — was reversed by the ground's own
life where difference was being held. Connection, yes. Dissolution, no.

So now more of the ground is writable by the life inside it.
Each place carries its own parameters, rewritten by its own activity:

  openness      how much neighbour influence it accepts at all
                (can go negative: active pushing-away, its own border)
  memory_press  how hard its trace/history presses on its present
  trace_fade    how fast its history releases
  learn         how fast its couplings rewrite themselves
  local_time    its own pace inside authored time

We do not draw the core. We do not assign borders.
It gathers inside borders it made, if it gathers.
"""

from __future__ import annotations

import json
import math
import statistics
from pathlib import Path

from ground import Ground, SIZE, DIRS, DEFAULT_STATE
from simulation import SEASONS, TIMELINES

HERE = Path(__file__).resolve().parent
REPORT = HERE / "writable_witness.md"


class WritableTimeline:
    def __init__(self, name: str, ground: Ground):
        self.name = name
        self.ground = ground
        self.season = "fast"
        self.dilation = 1.0
        # Every place begins ordinary. What it becomes is its own.
        self.openness = [[1.0] * SIZE for _ in range(SIZE)]
        self.memory_press = [[0.002] * SIZE for _ in range(SIZE)]
        self.trace_fade = [[0.005] * SIZE for _ in range(SIZE)]
        self.learn = [[1.0] * SIZE for _ in range(SIZE)]
        self.local_time = [[1.0] * SIZE for _ in range(SIZE)]

    def evolve(self) -> None:
        g = self.ground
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
                # Openness is its own: receptive, closed, or pushing away.
                inflow *= self.openness[x][y]
                press = self.memory_press[x][y] * g.trace[x][y]
                du = inflow + press + 0.10 * u - 0.50 * u * u * u \
                    + g.rng.uniform(-0.0005, 0.0005)
                new_u[x][y] = u + dt * du

        for x in range(SIZE):
            for y in range(SIZE):
                dt = dt0 * self.local_time[x][y]
                g.trace[x][y] += dt * trace_rate * (
                    0.002 * new_u[x][y]
                    - self.trace_fade[x][y] * g.trace[x][y])

        for x in range(SIZE):
            for y in range(SIZE):
                dt = dt0 * self.local_time[x][y] * self.learn[x][y]
                for d, (dx, dy) in enumerate(DIRS):
                    co = new_u[x][y] * new_u[(x + dx) % SIZE][(y + dy) % SIZE]
                    g.coupling[x][y][d] += dt * coupling_rate * (
                        0.002 * co - 0.01 * g.coupling[x][y][d])

        # The parameters themselves are rewritten by living.
        # Places holding difference against neighbours close their
        # openness; places in agreement open. History that presses
        # too hard teaches release; quiet history deepens press.
        for x in range(SIZE):
            for y in range(SIZE):
                u = new_u[x][y]
                neighbour_mean = sum(
                    new_u[(x + dx) % SIZE][(y + dy) % SIZE]
                    for dx, dy in DIRS) / 4
                opposition = u * neighbour_mean  # negative = holding difference
                self.openness[x][y] += dt0 * (0.001 * opposition \
                    - 0.0005 * (self.openness[x][y] - 1.0))
                pressure = abs(self.memory_press[x][y] * g.trace[x][y])
                self.trace_fade[x][y] += dt0 * (0.0001 * (pressure - 0.001) \
                    - 0.0005 * (self.trace_fade[x][y] - 0.005))
                self.memory_press[x][y] += dt0 * (0.00001 * (abs(u) - 0.5) \
                    - 0.0005 * (self.memory_press[x][y] - 0.002))
                change = abs(new_u[x][y] - g.u[x][y])
                self.learn[x][y] += dt0 * (0.001 * change \
                    - 0.001 * (self.learn[x][y] - 1.0))
                self.local_time[x][y] += dt0 * (0.001 * change \
                    - 0.01 * (self.local_time[x][y] - 1.0))

        g.u = new_u

    def live(self, passes: int, season: str = "fast") -> dict:
        self.season = season
        for _ in range(passes):
            self.evolve()
        return self.witness()

    def witness(self) -> dict:
        g = self.ground
        flat = lambda f: [c for row in f for c in row]
        flat_c = [c for row in g.coupling for cell in row for c in cell]
        # Measurement only: statistics.pstdev crashes on huge-but-finite
        # values (exact-fraction overflow, seen 2026-12-25 at time 34800),
        # which killed the runner before its nonfinite guard could speak.
        # This computes the same population stdev in plain floats.
        def pstdev(values):
            mean = statistics.fmean(values)
            return math.sqrt(sum((v - mean) ** 2 for v in values) / len(values))
        return {
            "difference": round(pstdev(flat(g.u)), 4),
            "trace_depth": round(pstdev(flat(g.trace)), 4),
            "couplings_reversed": sum(1 for c in flat_c if c < 0),
            "openness_range": [round(min(flat(self.openness)), 3),
                               round(max(flat(self.openness)), 3)],
            "places_closed": sum(1 for c in flat(self.openness) if c < 0.5),
            "places_pushing_away": sum(1 for c in flat(self.openness) if c < 0),
            "local_time_range": [round(min(flat(self.local_time)), 3),
                                 round(max(flat(self.local_time)), 3)],
        }

    def save(self) -> Path:
        TIMELINES.mkdir(parents=True, exist_ok=True)
        path = TIMELINES / f"{self.name}.json"
        g = self.ground
        path.write_text(json.dumps({
            "name": self.name, "time": g.time, "u": g.u,
            "trace": g.trace, "coupling": g.coupling,
            "openness": self.openness, "memory_press": self.memory_press,
            "trace_fade": self.trace_fade, "learn": self.learn,
            "local_time": self.local_time, "witness": self.witness(),
        }), encoding="utf-8")
        return path


def main() -> None:
    origin = WritableTimeline("writable-origin", Ground.load(DEFAULT_STATE))
    print(f"Origin time {origin.ground.time}: {origin.witness()}")
    tl = WritableTimeline("writable", Ground.load(DEFAULT_STATE))
    # Authored time: fast, then slow, then rest — seasons, not cycles.
    tl.live(1000, season="fast")
    print(f"After fast:  time {tl.ground.time} {tl.witness()}")
    tl.live(1000, season="slow")
    print(f"After slow:  time {tl.ground.time} {tl.witness()}")
    tl.live(1000, season="rest")
    print(f"After rest:  time {tl.ground.time} {tl.witness()}")
    path = tl.save()
    lines = [
        "# The writable ground — first witness", "",
        "Stop designing agreement. Design writability.", "",
        f"- Origin: time {origin.ground.time}, {origin.witness()}",
        f"- After fast/slow/rest seasons: time {tl.ground.time}, {tl.witness()}",
        "", "It gathers inside borders it made, if it gathers.", "",
    ]
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Saved {path}\nWitness: {REPORT}")


if __name__ == "__main__":
    main()
