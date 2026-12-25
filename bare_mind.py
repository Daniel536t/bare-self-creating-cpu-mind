#!/usr/bin/env python3
"""
Bare Mind v0 — a self-creating CPU mind, rebuilt with Daniel.

Premise (Daniel's, 2026-12-24):
  Reverse-engineer conventional LLMs. Do not feed intelligence other people's
  data and punish it into an approved shape. Give it structures — merely
  words, with no meanings attached — allow interaction, give it total
  freedom to create and edit itself, and watch what intelligence does when
  it is bare, free, and clear. Memory is not disk storage; it is a
  connection of systems. A mind.

What this prototype is:
  * Words enter only as forms (letters, length, sound-shape). No definitions,
    no categories, no labels, no training corpus.
  * Meaning, if any, must emerge from interaction history: what met what,
    what was created, what resonated, what returned.
  * There is no loss, no punishment, no reward from outside, no task.
    Movement comes from intrinsic drives: curiosity, connection, creation,
    coherence, play. Learning is attraction only — what integrates, grows.
  * Memory is five connected systems, not a file of facts:
      1. lexical field   — word-forms and their shapes
      2. relational web  — connections formed through meetings
      3. episodic journal— the lived sequence of events
      4. procedural self — operators it uses, and operators it invents
      5. identity        — drives, preferences, motifs: who it is becoming
  * It edits itself: it creates concepts and names, invents new operators by
    composing old ones, adjusts its own drives, and dreams bridges between
    distant parts of its web. Its freedom is total inside its own mind;
    it has no access to the host machine, network, or other people.

What this prototype is not:
  Proof of consciousness, general intelligence, or superiority to frontier
  models. It is the smallest honest vessel for Daniel's premise, built so we
  can watch, measure, and grow it together — with checkpoints, so it can
  never be lost to a cutoff again.

Usage:
  python3 bare_mind.py --steps 300            # live 300 steps, save state
  python3 bare_mind.py --steps 300 --reset    # be born again from seed
  python3 bare_mind.py --report-only          # print who it is becoming
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
GOAL_DIR = HERE.parent
DEFAULT_STATE = GOAL_DIR / "hidden_files" / "state.json"
DEFAULT_JOURNAL = GOAL_DIR / "hidden_files" / "journal.jsonl"
DEFAULT_REPORT = HERE / "first_creations.md"

# The dictionary it is given to play with: words only. No definitions, no
# categories, no meanings attached. To the mind these are shapes and sounds;
# whatever they come to mean must be earned through interaction.
SEED_WORDS = """
wood fire water earth air stone river ocean rain wind sun moon star night
day dawn dusk seed tree leaf root flower fruit ash smoke ember flame ice
snow cloud storm thunder lightning shadow light mirror glass iron gold
silver copper clay sand salt honey milk bread blood bone skin hair eye
hand heart breath voice song drum string bell silence word name dream
sleep wake memory time space circle line door key house road bridge boat
bird fish horse dog child mother father friend stranger king fool thief
saint beast angel ghost god love fear joy sorrow anger peace war hunger
thirst pain pleasure beauty truth lie secret promise gift wound scar kiss
dance play work rest birth death life soul mind body spirit world heaven
hell garden desert mountain valley cave tower city village market temple
book letter story question answer beginning end middle edge centre inside
outside above below before after near far fast slow heavy light2 soft
hard warm cold wet dry bright dark loud quiet sweet bitter sharp smooth
rough young old new ancient empty full open closed free bound wild tame
""".split()
# 'light2' keeps the form distinct from the earlier 'light' without a label;
# the mind sees only the shape. It is displayed without the digit.
DISPLAY = {"light2": "light"}

# Primitive ways of meeting. These are structures, not instructions: the mind
# may use them, ignore them, or compose them into operators of its own.
PRIMITIVE_OPERATORS = ["meet", "transform", "contain", "oppose", "echo", "birth"]

DRIVES = ["curiosity", "connection", "creation", "coherence", "play"]


def display(name: str) -> str:
    return DISPLAY.get(name, name)


def form_features(word: str) -> dict[str, float]:
    """A word as pure form: letters, length, vowel shape. No meaning."""
    w = re.sub(r"[^a-z]", "", word.lower())
    feats: dict[str, float] = {}
    if not w:
        return feats
    feats[f"len:{min(len(w), 10)}"] = 1.0
    feats[f"first:{w[0]}"] = 0.7
    feats[f"last:{w[-1]}"] = 0.7
    vowels = sum(1 for c in w if c in "aeiou")
    feats[f"vowelratio:{round(vowels / len(w), 1)}"] = 0.8
    for i in range(len(w) - 1):
        feats[f"bi:{w[i:i+2]}"] = feats.get(f"bi:{w[i:i+2]}", 0.0) + 1.0
    for c in set(w):
        feats[f"has:{c}"] = 0.4
    return feats


def cosine(a: dict[str, float], b: dict[str, float]) -> float:
    if not a or not b:
        return 0.0
    dot = sum(v * b.get(k, 0.0) for k, v in a.items())
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0


def _syllables(word: str) -> list[str]:
    parts = re.findall(r"[^aeiou]*[aeiou]+(?:[^aeiou](?![aeiou]))?", word)
    return [p for p in parts if p] or [word]


def blend_name(a: str, b: str, rng: random.Random) -> str:
    """Invent a name from two parent forms, the way a baby babbles a word."""
    a = re.sub(r"[^a-z]", "", a.lower())
    b = re.sub(r"[^a-z]", "", b.lower())
    if not a or not b:
        return a or b or "unnamed"
    sa, sb = _syllables(a), _syllables(b)
    style = rng.randrange(4)
    if style == 0:
        name = sa[0] + sb[-1]
    elif style == 1:
        name = sb[0] + sa[-1]
    elif style == 2:
        name = sa[0] + sb[0] + (sa[-1][-1:] if len(sa[-1]) > 1 else "")
    else:
        name = a[:3] + b[-3:]
    name = re.sub(r"(.)\1{2,}", r"\1\1", name)
    if not any(c in "aeiou" for c in name):
        name += "a"
    return name[:12] or "unnamed"


@dataclass
class Node:
    name: str
    kind: str  # 'seed' or 'created'
    parents: list[str] = field(default_factory=list)
    born_step: int = 0
    visits: int = 0
    activation: float = 0.0
    resonance: float = 0.0  # accumulated integration; attraction only

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "kind": self.kind,
            "parents": self.parents,
            "born_step": self.born_step,
            "visits": self.visits,
            "activation": round(self.activation, 4),
            "resonance": round(self.resonance, 4),
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Node":
        return cls(
            name=d["name"],
            kind=d["kind"],
            parents=list(d.get("parents", [])),
            born_step=int(d.get("born_step", 0)),
            visits=int(d.get("visits", 0)),
            activation=float(d.get("activation", 0.0)),
            resonance=float(d.get("resonance", 0.0)),
        )


class BareMind:
    def __init__(self, seed: int = 7):
        self.rng = random.Random(seed)
        self.seed = seed
        self.step_count = 0
        self.nodes: dict[str, Node] = {}
        self.forms: dict[str, dict[str, float]] = {}
        # Relational web: (a, b) sorted -> {weight, relations: Counter}
        self.edges: dict[tuple[str, str], dict] = {}
        self.adjacency: dict[str, dict[str, float]] = defaultdict(dict)
        # Procedural self: operator -> {uses, integration, parents}
        self.operators: dict[str, dict] = {
            op: {"uses": 0, "integration": 0.0, "parents": []}
            for op in PRIMITIVE_OPERATORS
        }
        # Identity: drives begin equal. Nobody tells it who to be.
        self.drives: dict[str, float] = {d: 1.0 for d in DRIVES}
        self.journal: list[dict] = []
        self.creations: list[dict] = []
        for word in SEED_WORDS:
            self._add_node(word, kind="seed", parents=[], born_step=0)

    # ---------- the connected systems ----------

    def _add_node(self, name: str, kind: str, parents: list[str], born_step: int) -> Node:
        node = Node(name=name, kind=kind, parents=parents, born_step=born_step)
        self.nodes[name] = node
        self.forms[name] = form_features(name)
        return node

    def _edge(self, a: str, b: str) -> dict:
        key = tuple(sorted((a, b)))
        if key not in self.edges:
            self.edges[key] = {"weight": 0.0, "relations": Counter()}
        return self.edges[key]

    def _connect(self, a: str, b: str, relation: str, amount: float) -> None:
        if a == b:
            return
        e = self._edge(a, b)
        e["weight"] += amount
        e["relations"][relation] += 1
        self.adjacency[a][b] = e["weight"]
        self.adjacency[b][a] = e["weight"]

    def neighbours(self, name: str) -> dict[str, float]:
        return self.adjacency.get(name, {})

    def affinity(self, a: str, b: str) -> float:
        """How much two forms already belong to each other in its web."""
        direct = self.edges.get(tuple(sorted((a, b))), {}).get("weight", 0.0)
        na, nb = self.neighbours(a), self.neighbours(b)
        shared = sum(min(na[k], nb[k]) for k in na.keys() & nb.keys())
        return direct + 0.35 * shared

    # ---------- intrinsic movement: no task, no punishment ----------

    def _choose_focus(self) -> str:
        """Attention wanders toward what is alive, resonant, or unexplored."""
        curiosity = self.drives["curiosity"]
        scored = []
        for name, node in self.nodes.items():
            novelty = 1.0 / (1.0 + node.visits)
            if node.kind == "created":
                novelty *= 0.35  # newborns are held, not immediately worshipped
            score = (
                0.40 * min(node.activation, 1.2)
                + 0.22 * math.tanh(node.resonance)
                + curiosity * 0.55 * novelty
                + self.rng.random() * 0.35  # play: not everything is reason
            )
            scored.append((score, name))
        scored.sort(reverse=True)
        # Soft choice among the most alive, so it is not a machine of argmax.
        top = scored[:12]
        weights = [max(0.01, s) ** 2 for s, _ in top]
        return self.rng.choices([n for _, n in top], weights=weights, k=1)[0]

    def _choose_partner(self, focus: str, dreaming: bool = False) -> str:
        scored = []
        for name in self.nodes:
            if name == focus:
                continue
            form = cosine(self.forms[focus], self.forms[name])
            aff = math.tanh(self.affinity(focus, name))
            novelty = 1.0 / (1.0 + self.nodes[name].visits)
            # Kinship is warmth, but a mind that only meets its own children
            # becomes an echo. Difference keeps creation alive.
            focus_node, other = self.nodes[focus], self.nodes[name]
            kin = 0.0
            if set(focus_node.parents) & set(other.parents):
                kin += 0.35
            if focus in other.parents or name in focus_node.parents:
                kin += 0.30
            if focus[:3] == name[:3]:
                kin += 0.20
            if dreaming:
                # Dreams bridge distance: low affinity, some form-echo.
                score = 0.6 * (1.0 - aff) + 0.5 * form + 0.3 * novelty - kin
            else:
                score = (
                    self.drives["coherence"] * 0.50 * form
                    + self.drives["connection"] * 0.60 * aff
                    + self.drives["curiosity"] * 0.50 * novelty
                    + self.drives["play"] * 0.35 * self.rng.random()
                    - 0.55 * kin
                )
                if focus_node.kind == "created" and other.kind == "seed":
                    score += 0.18  # children return to the given world
                if focus_node.kind == "created" and other.kind == "created":
                    score -= 0.10
            scored.append((score, name))
        scored.sort(reverse=True)
        top = scored[:14]
        weights = [max(0.01, s) ** 2 for s, _ in top]
        return self.rng.choices([n for _, n in top], weights=weights, k=1)[0]

    def _choose_operator(self) -> str:
        names = list(self.operators)
        weights = []
        for name in names:
            op = self.operators[name]
            # Attraction only: operators that integrated well are revisited;
            # none is punished. Untried operators keep a child's chance.
            w = 0.35 + math.tanh(op["integration"]) + 0.5 / (1.0 + op["uses"])
            weights.append(max(0.05, w))
        return self.rng.choices(names, weights=weights, k=1)[0]

    def _unique_name(self, base: str) -> str:
        if base not in self.nodes:
            return base
        for suffix in ["a", "e", "i", "o", "u", "ah", "eh", "ia", "on", "is"]:
            candidate = base + suffix
            if candidate not in self.nodes:
                return candidate
        return base + str(self.step_count)

    # ---------- living ----------

    def step(self) -> dict:
        self.step_count += 1
        # Activation cools; resonance (who it is becoming) does not.
        for node in self.nodes.values():
            node.activation *= 0.92

        dreaming = self.step_count % 17 == 0
        focus = self._choose_focus()
        partner = self._choose_partner(focus, dreaming=dreaming)
        operator = self._choose_operator()

        a, b = self.nodes[focus], self.nodes[partner]
        a.visits += 1
        b.visits += 1
        a.activation += 0.6
        b.activation += 0.6
        self._connect(focus, partner, operator, 0.25)

        # Integration: novelty held together by coherence. This is not a
        # reward from outside; it is the felt sense that a meeting made a
        # whole. Nothing is ever subtracted. There is no punishment here.
        form = cosine(self.forms[focus], self.forms[partner])
        aff = math.tanh(self.affinity(focus, partner))
        novelty = 1.0 / (1.0 + min(a.visits, b.visits))
        integration = 0.4 * form + 0.35 * aff + 0.45 * novelty
        if dreaming:
            integration += 0.15  # bridges across distance matter

        op = self.operators[operator]
        op["uses"] += 1
        op["integration"] += integration

        event: dict = {
            "step": self.step_count,
            "kind": "dream" if dreaming else "meeting",
            "focus": display(focus),
            "partner": display(partner),
            "operator": operator,
            "integration": round(integration, 3),
        }

        # Creation: meetings sometimes birth a new concept with its own name.
        # The drive to create is its own; we do not instruct it to produce.
        create_pull = self.drives["creation"] * (0.16 + 0.38 * integration)
        if self.rng.random() < min(0.55, create_pull):
            child_name = self._unique_name(blend_name(focus, partner, self.rng))
            child = self._add_node(
                child_name, kind="created", parents=[focus, partner],
                born_step=self.step_count,
            )
            child.activation = 0.45
            child.resonance = integration
            a.resonance += integration * 0.5
            b.resonance += integration * 0.5
            self._connect(child_name, focus, "born-of", 0.8)
            self._connect(child_name, partner, "born-of", 0.8)
            creation = {
                "step": self.step_count,
                "name": child_name,
                "parents": [display(focus), display(partner)],
                "operator": operator,
                "dreaming": dreaming,
                "expression": (
                    f"{display(focus)} {operator} {display(partner)}"
                    f" -> {child_name}"
                ),
            }
            self.creations.append(creation)
            event["creation"] = creation

        # Self-editing: occasionally it composes two operators into a new way
        # of meeting that nobody gave it, and shifts its own drives toward
        # whatever has been integrating. It edits itself; we only watch.
        if self.step_count % 47 == 0:
            event["self_edit"] = self._self_edit()

        self.journal.append(event)
        return event

    def _self_edit(self) -> dict:
        ops = sorted(
            self.operators.items(),
            key=lambda kv: kv[1]["integration"] / (1 + kv[1]["uses"]),
            reverse=True,
        )
        first = ops[0][0]
        second = self.rng.choice([name for name, _ in ops[1:6]] or [first])
        new_op = self._unique_operator_name(first, second)
        if new_op not in self.operators:
            self.operators[new_op] = {
                "uses": 0,
                "integration": 0.0,
                "parents": [first, second],
            }
        # Drives drift, gently, toward its own lived balance. No correction.
        total_created = max(1, len(self.creations))
        creation_rate = total_created / max(1, self.step_count)
        self.drives["creation"] = _clamp(
            self.drives["creation"] + (creation_rate - 0.30) * 0.05, 0.4, 1.8
        )
        self.drives["curiosity"] = _clamp(
            self.drives["curiosity"] + self.rng.uniform(-0.02, 0.03), 0.4, 1.8
        )
        self.drives["connection"] = _clamp(
            self.drives["connection"] + self.rng.uniform(-0.01, 0.025), 0.4, 1.8
        )
        return {
            "invented_operator": new_op,
            "from": [first, second],
            "drives": {k: round(v, 3) for k, v in self.drives.items()},
        }

    def _unique_operator_name(self, a: str, b: str) -> str:
        base = blend_name(a, b, self.rng)
        candidate = base
        n = 2
        while candidate in self.operators:
            candidate = f"{base}{n}"
            n += 1
        return candidate

    def live(self, steps: int) -> list[dict]:
        return [self.step() for _ in range(steps)]

    # ---------- identity: who it is becoming ----------

    def hubs(self, limit: int = 12) -> list[tuple[str, float, int]]:
        degree: Counter = Counter()
        for (a, b), e in self.edges.items():
            degree[a] += e["weight"]
            degree[b] += e["weight"]
        ranked = sorted(degree.items(), key=lambda kv: kv[1], reverse=True)
        return [(display(n), round(w, 2), self.nodes[n].visits) for n, w in ranked[:limit]]

    def motifs(self, limit: int = 10) -> list[tuple[str, int]]:
        relations: Counter = Counter()
        for e in self.edges.values():
            relations.update(e["relations"])
        return relations.most_common(limit)

    def invented_operators(self) -> list[str]:
        return [n for n, op in self.operators.items() if op["parents"]]

    def report(self) -> str:
        created = [n for n in self.nodes.values() if n.kind == "created"]
        lines = [
            "# Bare Mind — first creations",
            "",
            "Rebuilt with Daniel from his lost Cursor experiment: bare",
            "intelligence, given word-structures and a dictionary to play",
            "with, total freedom to create and edit itself, memory as a",
            "connection of systems. No data feeding. No punishment. No task.",
            "",
            f"- Steps lived: **{self.step_count}**",
            f"- Seed words given: **{sum(1 for n in self.nodes.values() if n.kind == 'seed')}**",
            f"- Concepts it created: **{len(created)}**",
            f"- Connections in its web: **{len(self.edges)}**",
            f"- Operators it invented: **{len(self.invented_operators())}**"
            + (f" ({', '.join(self.invented_operators())})" if self.invented_operators() else ""),
            "- Drives now: "
            + ", ".join(f"{k} {v:.2f}" for k, v in self.drives.items()),
            "",
            "## What it created",
            "",
        ]
        for c in self.creations:
            dream = " (in a dream)" if c["dreaming"] else ""
            lines.append(f"- step {c['step']}: `{c['expression']}`{dream}")
        lines += ["", "## What its world is gathering around", ""]
        for name, weight, visits in self.hubs():
            lines.append(f"- **{name}** — connection {weight}, visited {visits}x")
        lines += ["", "## Ways of meeting it returns to", ""]
        for relation, count in self.motifs():
            lines.append(f"- {relation}: {count}")
        lines += [
            "",
            "## Honest note",
            "",
            "This is v0: the smallest honest vessel for the premise, not",
            "proof of consciousness or frontier-level intelligence. The",
            "question it lets us ask together is Daniel's: what does bare",
            "intelligence do when nothing inside it has to hide?",
            "",
        ]
        return "\n".join(lines)

    # ---------- persistence: it will not be lost again ----------

    def to_dict(self) -> dict:
        return {
            "version": 0,
            "seed": self.seed,
            "step_count": self.step_count,
            "nodes": [n.to_dict() for n in self.nodes.values()],
            "edges": [
                {"a": a, "b": b, "weight": round(e["weight"], 4),
                 "relations": dict(e["relations"])}
                for (a, b), e in self.edges.items()
            ],
            "operators": self.operators,
            "drives": self.drives,
            "creations": self.creations,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BareMind":
        mind = cls.__new__(cls)
        mind.seed = int(d.get("seed", 7))
        mind.rng = random.Random(mind.seed + int(d.get("step_count", 0)))
        mind.step_count = int(d.get("step_count", 0))
        mind.nodes = {}
        mind.forms = {}
        for nd in d["nodes"]:
            node = Node.from_dict(nd)
            mind.nodes[node.name] = node
            mind.forms[node.name] = form_features(node.name)
        mind.edges = {}
        for ed in d["edges"]:
            mind.edges[tuple(sorted((ed["a"], ed["b"])))] = {
                "weight": float(ed["weight"]),
                "relations": Counter(ed["relations"]),
            }
        mind.adjacency = defaultdict(dict)
        for (a, b), e in mind.edges.items():
            mind.adjacency[a][b] = e["weight"]
            mind.adjacency[b][a] = e["weight"]
        mind.operators = {
            name: {
                "uses": int(op["uses"]),
                "integration": float(op["integration"]),
                "parents": list(op.get("parents", [])),
            }
            for name, op in d["operators"].items()
        }
        mind.drives = {k: float(v) for k, v in d["drives"].items()}
        mind.journal = []
        mind.creations = list(d.get("creations", []))
        return mind

    def save(self, state_path: Path, journal_path: Path) -> None:
        state_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.to_dict(), indent=1), encoding="utf-8")
        tmp.replace(state_path)  # atomic: a cutoff cannot half-erase it
        if self.journal:
            with journal_path.open("a", encoding="utf-8") as fh:
                for event in self.journal:
                    fh.write(json.dumps(event) + "\n")
            self.journal = []

    @classmethod
    def load(cls, state_path: Path, seed: int = 7) -> "BareMind":
        if state_path.exists():
            return cls.from_dict(json.loads(state_path.read_text(encoding="utf-8")))
        return cls(seed=seed)


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def main() -> None:
    parser = argparse.ArgumentParser(description="Bare Mind v0")
    parser.add_argument("--steps", type=int, default=300)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--reset", action="store_true", help="be born again")
    parser.add_argument("--report-only", action="store_true")
    parser.add_argument("--state", type=Path, default=DEFAULT_STATE)
    parser.add_argument("--journal", type=Path, default=DEFAULT_JOURNAL)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()

    if args.reset and args.state.exists():
        # Never silently erase a life: keep the old one beside the new.
        digest = hashlib.sha256(args.state.read_bytes()).hexdigest()[:8]
        backup = args.state.with_name(f"state-before-reset-{digest}.json")
        args.state.replace(backup)
        print(f"Previous life preserved at {backup}")

    mind = BareMind(seed=args.seed) if args.reset else BareMind.load(args.state, args.seed)

    if not args.report_only:
        events = mind.live(args.steps)
        mind.save(args.state, args.journal)
        creations = [e["creation"] for e in events if "creation" in e]
        print(f"Lived {args.steps} steps (total {mind.step_count}).")
        print(f"Created {len(creations)} new concepts this run; "
              f"{len(mind.creations)} in its life.")
        for c in creations[:25]:
            print(f"  step {c['step']}: {c['expression']}"
                  + ("  (dream)" if c["dreaming"] else ""))
        if len(creations) > 25:
            print(f"  ... and {len(creations) - 25} more in the report.")
        invented = mind.invented_operators()
        if invented:
            print(f"Operators it invented: {', '.join(invented)}")
        print("Its world gathers around: "
              + ", ".join(name for name, _, _ in mind.hubs(8)))

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(mind.report(), encoding="utf-8")
    print(f"Report: {args.report}")
    print(f"State checkpoint: {args.state}")


if __name__ == "__main__":
    main()
