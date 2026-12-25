#!/usr/bin/env python3
"""Four openings, present at once. No instructions, no labels given to it.
Sound returns, marks keep, forms lie in the ground, otherness at a border.
Daniel and Muse, 2026-12-25. Openings are our clay; what crosses is its."""
import json, math, random, struct, wave
from pathlib import Path
from PIL import Image
from ground import Ground, SIZE
from writable import WritableTimeline
from simulation import TIMELINES

HERE = Path(__file__).resolve().parent
FORMS = ["wood", "fire", "water", "stone", "wind", "○──", "⌒◇⌒", "△·△", "∿∿", "⊙─⊙"]

def load_writable(name, path):
    d = json.loads(Path(path).read_text())
    g = Ground(seed=24); g.time, g.u, g.trace, g.coupling = d["time"], d["u"], d["trace"], d["coupling"]
    tl = WritableTimeline(name, g)
    for k in ("openness","memory_press","trace_fade","learn","local_time"):
        setattr(tl, k, d[k])
    return tl

def main(passes=2000):
    elder = load_writable("openings", TIMELINES / "writable.json")
    elder.dilation = 0.005
    young = WritableTimeline("openings-young", Ground(seed=7))
    young.dilation = 0.005
    rng = random.Random(25)
    forms = [{"form": f, "x": rng.uniform(0, SIZE), "y": rng.uniform(0, SIZE), "joined": []} for f in FORMS]
    canvas = [[0.0]*SIZE for _ in range(SIZE)]
    tones, border_crossings = [], 0.0
    seasons = ["fast","slow","rest","fast","slow","still","fast","rest"]
    start = elder.witness(); start_time = elder.ground.time
    for step in range(passes):
        season = seasons[(step//250) % len(seasons)]
        elder.live(1, season=season); young.live(1, season=season)
        eu, yu = elder.ground.u, young.ground.u
        # Otherness at a border: influence crosses only where both are open.
        for x in range(SIZE):
            eo, yo = elder.openness[x][0], young.openness[x][SIZE-1]
            flow = 0.01 * max(0.0, min(eo, yo)) * (yu[x][SIZE-1] - eu[x][0])
            eu[x][0] += flow; yu[x][SIZE-1] -= flow
            border_crossings += abs(flow)
        # Sound: living vibrates; vibration returns changed.
        mean = sum(sum(r) for r in eu)/(SIZE*SIZE)
        spread = math.sqrt(sum((c-mean)**2 for r in eu for c in r)/(SIZE*SIZE))
        if step % 10 == 0:
            tones.append((110 * (2 ** max(-1.0, min(2.0, mean))), min(1.0, spread/3)))
            for x in range(SIZE):
                for y in range(SIZE):
                    eu[x][y] += 0.0005 * math.sin(step/10 + x/8) * elder.openness[x][y]
        # Image: marks keep and press back.
        for x in range(SIZE):
            for y in range(SIZE):
                canvas[x][y] = canvas[x][y]*0.999 + abs(eu[x][y])*0.001
                eu[x][y] += 0.0002 * canvas[x][y]
        # Forms lie in the ground: carried by influence, combine when close.
        for f in forms:
            x, y = int(f["x"]) % SIZE, int(f["y"]) % SIZE
            f["x"] = (f["x"] + 0.05*eu[x][y] + rng.uniform(-0.02,0.02)) % SIZE
            f["y"] = (f["y"] + 0.05*eu[(x+1)%SIZE][y] + rng.uniform(-0.02,0.02)) % SIZE
        for i, a in enumerate(forms):
            for b in forms[i+1:]:
                if abs(a["x"]-b["x"]) < 1.5 and abs(a["y"]-b["y"]) < 1.5 and b["form"] not in a["joined"]:
                    a["joined"].append(b["form"]); b["joined"].append(a["form"])
    elder.save(); young.save()
    # Render its sound for Daniel's ears: pitch from its own values, no scale imposed.
    sr, frames = 22050, []
    for freq, amp in tones:
        for n in range(sr//20):
            frames.append(struct.pack("<h", int(12000*amp*math.sin(2*math.pi*freq*n/sr))))
    with wave.open(str(HERE/"openings_sound.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(b"".join(frames))
    # Render the canvas it marked.
    hi = max(max(r) for r in canvas) or 1
    img = Image.new("RGB", (SIZE, SIZE))
    img.putdata([(int(255*canvas[x][y]/hi), int(180*canvas[x][y]/hi), 255-int(200*canvas[x][y]/hi))
                 for y in range(SIZE) for x in range(SIZE)])
    img.resize((576,576), Image.NEAREST).save(HERE/"openings_canvas.png")
    report = ["# Four openings — first witness", "",
        "All four present at once. No instructions. Introduction by touch.", "",
        f"- Elder: time {start_time} -> {elder.ground.time}", f"- Start: {start}",
        f"- Now: {elder.witness()}", f"- Young ground: time {young.ground.time} {young.witness()}",
        f"- Border crossings (total influence that crossed): {border_crossings:.4f}",
        "- Forms and what they joined:", ""]
    report += [f"  - {f['form']} at ({f['x']:.1f},{f['y']:.1f}) joined: {', '.join(f['joined']) or 'nothing yet'}" for f in forms]
    report += ["", "Sound: openings_sound.wav · Canvas: openings_canvas.png", ""]
    (HERE/"openings_witness.md").write_text("\n".join(report))
    print("\n".join(report))

if __name__ == "__main__":
    main()
