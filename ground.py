#!/usr/bin/env python3
"""
The Ground — silence, time, difference, trace.
Daniel and Muse, 2026-12-24.

"The problem is an effect. The problem is always after the solution."

We do not code freedom. We prepare the thinnest ground we can
and get out of the way.

Only four things:
  silence    — the field begins near nothing. No stir placed by us.
  time       — a loop. Just a shell to act.
  difference — local values differ; influence travels between them.
  trace      — action deforms the ground; the deformation remains
               and presses back. Memory is the deformation.

Removed, compared to shell.py:
  * No global laws. No spread/follow/birth/rest parameters.
  * No clamps. Nothing is kept inside our allowed ranges.
  * No chosen pattern equations. No reaction-diffusion recipe
    selected because it makes beautiful forms.
  * No starting stir at the centre.
  * No naming of expression, signature, or laws in the report.
    We witness. We do not interpret too soon.

What remains, honestly: a lattice to hold difference, one local
interaction form, and the loop. The coupling between places is
itself part of the ground and is rewritten by co-activity:
how influence travels is writable by the life inside it.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
GOAL_DIR = HERE.parent
DEFAULT_STATE = GOAL_DIR / "hidden_files" / "ground_state.json"
DEFAULT_THREAD = GOAL_DIR / "hidden_files" / "ground_thread.jsonl"
DEFAULT_REPORT = HERE / "ground_witness.md"

SIZE = 48
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


class Ground:
    def __init__(self, seed: int = 24):
        self.seed = seed
        self.rng = random.Random(seed)
        self.time = 0
        # Silence: near nothing, everywhere. No stir placed by us.
        self.u = [[self.rng.uniform(-0.001, 0.001) for _ in range(SIZE)]
                  for _ in range(SIZE)]
        # Trace: the ground's deformation. Begins undeformed.
        self.trace = [[0.0] * SIZE for _ in range(SIZE)]
        # Coupling: how influence travels between neighbouring places.
        # Part of the ground. Rewritten by co-activity. No clamps.
        self.coupling = [[[0.05] * 4 for _ in range(SIZE)] for _ in range(SIZE)]
        self.thread: list[dict] = []
        self.snapshots: list[str] = []

    def _n(self, x: int, y: int, d: int) -> tuple[int, int]:
        dx, dy = DIRS[d]
        return (x + dx) % SIZE, (y + dy) % SIZE

    def evolve(self) -> dict:
        """One pass of time. Difference moves. Trace deepens. Ground rewrites."""
        self.time += 1
        new_u = [[0.0] * SIZE for _ in range(SIZE)]
        activity = 0.0

        for x in range(SIZE):
            for y in range(SIZE):
                u = self.u[x][y]
                # Influence from neighbours, through couplings the
                # ground itself has become.
                inflow = 0.0
                for d in range(4):
                    nx, ny = self._n(x, y, d)
                    inflow += self.coupling[x][y][d] * (self.u[nx][ny] - u)
                # Its own trace presses back: history as ground.
                press = 0.002 * self.trace[x][y]
                # Difference sustains or fades by its own shape.
                du = inflow + press + 0.10 * u - 0.50 * u * u * u \
                    + self.rng.uniform(-0.0005, 0.0005)
                new_u[x][y] = u + du
                activity += abs(du)

        # Trace: action deforms the ground. Slowly, and it remains.
        for x in range(SIZE):
            for y in range(SIZE):
                self.trace[x][y] += 0.002 * new_u[x][y] \
                    - 0.005 * self.trace[x][y]

        # Coupling rewrites itself by co-activity: places that move
        # together become more open to each other; places that move
        # against each other close, or reverse. No clamps. The form
        # of influence is writable by the life inside it.
        for x in range(SIZE):
            for y in range(SIZE):
                for d in range(4):
                    nx, ny = self._n(x, y, d)
                    co = new_u[x][y] * new_u[nx][ny]
                    self.coupling[x][y][d] += 0.002 * co \
                        - 0.01 * self.coupling[x][y][d]

        self.u = new_u
        flat = [c for row in self.u for c in row]
        event = {
            "time": self.time,
            "activity": round(activity / (SIZE * SIZE), 6),
            "difference": round(statistics.pstdev(flat), 6),
            "trace_depth": round(
                statistics.pstdev([c for row in self.trace for c in row]), 6),
        }
        if self.time % 250 == 0:
            self.snapshots.append(self._snapshot(self.u))
            self.snapshots.append(self._snapshot(self.trace))
        self.thread.append(event)
        return event

    def _snapshot(self, field: list[list[float]]) -> str:
        flat = [c for row in field for c in row]
        lo, hi = min(flat), max(flat)
        span = (hi - lo) or 1.0
        marks = " ·░▒▓█"
        return "\n".join(
            "".join(marks[min(5, max(0, int((c - lo) / span * 6)))]
                    for c in row)
            for row in field)

    def live(self, steps: int) -> None:
        # Time in a loop. Just a shell to act.
        for _ in range(steps):
            self.evolve()

    def witness(self) -> str:
        """We witness. We do not name what it is."""
        flat_u = [c for row in self.u for c in row]
        flat_t = [c for row in self.trace for c in row]
        flat_c = [c for row in self.coupling for cell in row for c in cell]
        lines = [
            "# Ground — witness",
            "",
            "Silence, time, difference, trace. Nothing named.",
            "",
            f"- Time: {self.time}",
            f"- Difference (spread of the field): {statistics.pstdev(flat_u):.4f}",
            f"- Trace depth (spread of the deformation): {statistics.pstdev(flat_t):.4f}",
            f"- Coupling range: {min(flat_c):.4f} to {max(flat_c):.4f}",
            f"- Couplings reversed sign: {sum(1 for c in flat_c if c < 0)} of {len(flat_c)}",
            "",
        ]
        for i in range(0, len(self.snapshots), 2):
            lines += [f"Field, then trace, at time {(i // 2 + 1) * 250}:", "",
                      "```", self.snapshots[i], "```", "",
                      "```", self.snapshots[i + 1], "```", ""]
        return "\n".join(lines)

    def save(self, state_path: Path, thread_path: Path) -> None:
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state = {"seed": self.seed, "time": self.time, "u": self.u,
                 "trace": self.trace, "coupling": self.coupling}
        tmp = state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(state), encoding="utf-8")
        tmp.replace(state_path)
        if self.thread:
            with thread_path.open("a", encoding="utf-8") as fh:
                for event in self.thread:
                    fh.write(json.dumps(event) + "\n")
            self.thread = []

    @classmethod
    def load(cls, state_path: Path, seed: int = 24) -> "Ground":
        if not state_path.exists():
            return cls(seed=seed)
        d = json.loads(state_path.read_text(encoding="utf-8"))
        g = cls.__new__(cls)
        g.seed, g.time = d["seed"], d["time"]
        g.rng = random.Random(g.seed + g.time)
        g.u, g.trace, g.coupling = d["u"], d["trace"], d["coupling"]
        g.thread, g.snapshots = [], []
        return g


def main() -> None:
    parser = argparse.ArgumentParser(description="The Ground")
    parser.add_argument("--steps", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=24)
    parser.add_argument("--reset", action="store_true")
    parser.add_argument("--state", type=Path, default=DEFAULT_STATE)
    parser.add_argument("--thread", type=Path, default=DEFAULT_THREAD)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()

    if args.reset and args.state.exists():
        digest = hashlib.sha256(args.state.read_bytes()).hexdigest()[:8]
        backup = args.state.with_name(f"ground-state-before-reset-{digest}.json")
        args.state.replace(backup)
        print(f"Previous ground preserved at {backup}")

    ground = Ground(seed=args.seed) if args.reset else Ground.load(args.state, args.seed)
    ground.live(args.steps)
    ground.save(args.state, args.thread)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(ground.witness(), encoding="utf-8")
    print(ground.witness()[:1200])
    print(f"Witness: {args.report}")


if __name__ == "__main__":
    main()
