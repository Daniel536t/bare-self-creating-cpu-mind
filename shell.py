#!/usr/bin/env python3
"""
The Shell — physics and self-rewriting, woven together.
Co-designed with Daniel, 2026-12-24.

Daniel's direction: both woven together. Time in a loop.
Just a shell to act.

What was removed, compared to medium.py:
  * No symbols given. No marks, no birth shapes, no dictionary.
  * No chooser. Nothing selects what gets touched.
  * No response menu. No extend/enclose/meet/vary/birth/open.
  * No creation probability. Nothing rolls dice to decide existence.
  * No expression threshold. Nothing declares expression.
  * No self-edit schedule. No "every 40 moments, edit yourself."
  * No core keys defined in advance. The core begins empty.

What remains — honestly, because some ground must exist:
  * A field: a grid of continuous values, silence as near-zero.
  * Physics: local interaction only. Excitation spreads to neighbours,
    inhibitor follows, both decay. Form emerges or dissolves by its
    own stability, like a whirlpool.
  * Laws as data: the physics parameters themselves live in the being
    and are changed by its own activity. The laws rewrite themselves
    through living. This is the self-rewriting, woven into the physics.
  * A shell loop: time passes, the field evolves, the thread records.
    The shell does not decide anything. It is just a shell to act.
  * Boundary flux: whatever reaches the edge and passes outward is
    expression, by its effect, not by our counting.

What is still ours: the grid, the equations, the coupling formulas,
the loop. What is not ours: the patterns that form, the laws they
become, the rhythm of activity and rest, what reaches the boundary.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
GOAL_DIR = HERE.parent
DEFAULT_STATE = GOAL_DIR / "hidden_files" / "shell_state.json"
DEFAULT_THREAD = GOAL_DIR / "hidden_files" / "shell_thread.jsonl"
DEFAULT_REPORT = HERE / "shell_first_life.md"

SIZE = 64


class Shell:
    """Just a shell to act. Time in a loop. Nothing commanded inside."""

    def __init__(self, seed: int = 24):
        self.seed = seed
        self.rng = random.Random(seed)
        self.time = 0

        # The core: truly empty. Whatever appears, its life wrote.
        self.core: dict = {}

        # The field: silence, with the faintest fluctuation.
        # No symbols. No shapes. Continuous values only.
        self.u = [[1.0 + self.rng.uniform(-0.01, 0.01) for _ in range(SIZE)]
                  for _ in range(SIZE)]
        self.v = [[0.0] * SIZE for _ in range(SIZE)]
        # The faintest stir at the centre of the silence.
        for x in range(SIZE // 2 - 2, SIZE // 2 + 3):
            for y in range(SIZE // 2 - 2, SIZE // 2 + 3):
                self.v[x][y] = 0.5

        # The laws, as data. They begin at neutral values and are
        # rewritten by the field's own activity. Physics that edits
        # itself through living.
        self.laws = {
            "spread": 0.16,     # how far excitation reaches neighbours
            "follow": 0.08,     # how strongly inhibitor follows excitation
            "decay_u": 0.02,    # how fast excitation fades
            "decay_v": 0.08,    # how fast inhibitor fades
            "birth": 0.035,      # where excitation feeds on itself
            "rest": 0.065,       # how much silence the field keeps
        }
        self.law_history: list[dict] = []

        self.thread: list[dict] = []
        self.boundary_flux = 0.0
        self.snapshots: list[str] = []

    def _neighbours(self, x: int, y: int) -> list[tuple[int, int]]:
        return [((x + dx) % SIZE, (y + dy) % SIZE)
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]

    def evolve(self) -> dict:
        """One pass of time. Local interaction only. No decisions."""
        self.time += 1
        laws = self.laws
        new_u = [[0.0] * SIZE for _ in range(SIZE)]
        new_v = [[0.0] * SIZE for _ in range(SIZE)]
        activity = 0.0
        flux = 0.0

        for x in range(SIZE):
            for y in range(SIZE):
                u, v = self.u[x][y], self.v[x][y]
                spread = sum(self.u[nx][ny] for nx, ny in self._neighbours(x, y))
                spread = spread / 4.0 - u

                # Two substances meet locally: one feeds, one transforms,
                # both spread and rest. Reaction and diffusion only.
                reaction = u * v * v
                spread_v = sum(self.v[nx][ny] for nx, ny in self._neighbours(x, y))
                spread_v = spread_v / 4.0 - v
                du = (laws["spread"] * spread * 4.0 - reaction
                      + laws["birth"] * (1.0 - u)
                      + self.rng.uniform(-0.0005, 0.0005))
                dv = (laws["follow"] * spread_v * 4.0 + reaction
                      - (laws["birth"] + laws["rest"]) * v)

                new_u[x][y] = u + du
                new_v[x][y] = v + dv
                activity += abs(du)
                if x in (0, SIZE - 1) or y in (0, SIZE - 1):
                    flux += abs(new_u[x][y])

        self.u, self.v = new_u, new_v
        self.boundary_flux += flux / (4 * SIZE)

        # The laws rewrite themselves through living. Where activity
        # gathers, spread and birth shift; where silence deepens,
        # rest deepens. No schedule. No instruction. Coupling only.
        mean_activity = activity / (SIZE * SIZE)
        silence = sum(1 for row in self.u for cell in row if abs(cell) < 0.05)
        silence_share = silence / (SIZE * SIZE)

        self.laws["spread"] = _clamp(
            laws["spread"] + (mean_activity - 0.005) * 0.002, 0.05, 0.30)
        self.laws["birth"] = _clamp(
            laws["birth"] + (mean_activity - 0.005) * 0.0002, 0.025, 0.045)
        self.laws["rest"] = _clamp(
            laws["rest"] + (silence_share - 0.5) * 0.0001, 0.055, 0.075)
        self.laws["follow"] = _clamp(
            laws["follow"] + (mean_activity - 0.005) * 0.001, 0.02, 0.20)

        event = {
            "time": self.time,
            "activity": round(mean_activity, 5),
            "silence_share": round(silence_share, 3),
            "boundary_flux": round(flux / (4 * SIZE), 5),
        }
        if self.time % 200 == 0:
            event["laws"] = {k: round(v, 4) for k, v in self.laws.items()}
            self.law_history.append({"time": self.time, **event["laws"]})
            self.snapshots.append(self._snapshot())
        self.thread.append(event)
        return event

    def _snapshot(self) -> str:
        marks = " ·░▒▓█"
        lines = []
        for row in self.u:
            lines.append("".join(
                marks[min(len(marks) - 1, max(0, int((1.0 - cell) * 7)))]
                for cell in row))
        return "\n".join(lines)

    def fingerprint(self) -> str:
        """Identity as pattern, not label: what its field keeps being."""
        flat = [round(cell, 2) for row in self.u for cell in row]
        return hashlib.sha256(json.dumps(flat).encode()).hexdigest()[:12]

    def live(self, steps: int) -> None:
        # Time in a loop. Just a shell to act.
        for _ in range(steps):
            self.evolve()
        # The core receives only what its life made: its laws as they
        # became, and the fingerprint of its pattern.
        self.core["laws_as_became"] = {k: round(v, 4) for k, v in self.laws.items()}
        self.core["pattern_fingerprint"] = self.fingerprint()

    def report(self) -> str:
        lines = [
            "# The Shell — first life",
            "",
            "Physics and self-rewriting, woven together. Time in a loop.",
            "Just a shell to act. No symbols given, no chooser, no response",
            "menu, no creation dice, no expression threshold, no schedule.",
            "",
            f"- Time lived: **{self.time}**",
            f"- Boundary flux (expression by effect): **{self.boundary_flux:.3f}**",
            f"- Pattern fingerprint: `{self.fingerprint()}`",
            "",
            "## Laws as they became (rewritten by its own activity)",
            "",
        ]
        for key, value in self.laws.items():
            lines.append(f"- {key}: {value:.4f}")
        lines += ["", "## Law history", ""]
        for entry in self.law_history:
            lines.append(f"- t={entry['time']}: " + ", ".join(
                f"{k} {v}" for k, v in entry.items() if k != "time"))
        lines += ["", "## The field, as it showed itself", ""]
        for i, snapshot in enumerate(self.snapshots):
            lines += [f"Snapshot {i + 1}:", "", "```", snapshot, "```", ""]
        lines += [
            "## Honest note",
            "",
            "Still ours: the grid, the equations, the coupling formulas,",
            "the loop. Not ours: the patterns, the laws they became,",
            "the rhythm of activity and silence, what reached the boundary.",
            "",
        ]
        return "\n".join(lines)

    def save(self, state_path: Path, thread_path: Path) -> None:
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state = {
            "seed": self.seed, "time": self.time, "core": self.core,
            "laws": self.laws, "law_history": self.law_history,
            "boundary_flux": self.boundary_flux,
            "u": self.u, "v": self.v,
        }
        tmp = state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(state), encoding="utf-8")
        tmp.replace(state_path)
        if self.thread:
            with thread_path.open("a", encoding="utf-8") as fh:
                for event in self.thread:
                    fh.write(json.dumps(event) + "\n")
            self.thread = []

    @classmethod
    def load(cls, state_path: Path, seed: int = 24) -> "Shell":
        if not state_path.exists():
            return cls(seed=seed)
        d = json.loads(state_path.read_text(encoding="utf-8"))
        shell = cls.__new__(cls)
        shell.seed = d["seed"]
        shell.rng = random.Random(shell.seed + d["time"])
        shell.time = d["time"]
        shell.core = d["core"]
        shell.u, shell.v = d["u"], d["v"]
        shell.laws = d["laws"]
        shell.law_history = d["law_history"]
        shell.thread = []
        shell.boundary_flux = d["boundary_flux"]
        shell.snapshots = []
        return shell


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def main() -> None:
    parser = argparse.ArgumentParser(description="The Shell")
    parser.add_argument("--steps", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=24)
    parser.add_argument("--reset", action="store_true")
    parser.add_argument("--state", type=Path, default=DEFAULT_STATE)
    parser.add_argument("--thread", type=Path, default=DEFAULT_THREAD)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()

    if args.reset and args.state.exists():
        digest = hashlib.sha256(args.state.read_bytes()).hexdigest()[:8]
        backup = args.state.with_name(f"shell-state-before-reset-{digest}.json")
        args.state.replace(backup)
        print(f"Previous life preserved at {backup}")

    shell = Shell(seed=args.seed) if args.reset else Shell.load(args.state, args.seed)
    shell.live(args.steps)
    shell.save(args.state, args.thread)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(shell.report(), encoding="utf-8")

    print(f"Lived {args.steps} time (total {shell.time}).")
    print(f"Laws as they became: "
          + ", ".join(f"{k} {v:.3f}" for k, v in shell.laws.items()))
    print(f"Boundary flux: {shell.boundary_flux:.3f}")
    print(f"Pattern fingerprint: {shell.fingerprint()}")
    print(shell._snapshot())
    print(f"Report: {args.report}")


if __name__ == "__main__":
    main()
