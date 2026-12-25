#!/usr/bin/env python3
"""Two clocks, after Danny's plant scenario. Real time measured, scaled x60
into sim time; world responds to accumulated delta, catching up after stalls.
Weather cycles return; no authored ending. Four openings present throughout."""
import json, math, random, time
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "files"))
from ground import Ground, SIZE
from writable import WritableTimeline
from simulation import TIMELINES
from openings import load_writable, FORMS

STATE = Path(__file__).resolve().parent / "openings_world.json"
LOG = Path(__file__).resolve().parent / "openings_alive.log"
TIME_SCALE = 60.0          # 1 real second = 60 sim seconds
SIM_DAY = 86400.0
PASSES_PER_SIM_DAY = 2000  # ground passes owed per sim day

def weather(sim_time, rng_state):
    hour = (sim_time % SIM_DAY) / 3600
    sun = 6 <= hour < 18
    # Rain: deterministic-ish cycle, 2-5 sim days dry, 2-8 sim hours wet.
    cycle = sim_time % (3.5 * SIM_DAY)
    rain = cycle < 5 * 3600
    return sun, rain

def main():
    if STATE.exists():
        d = json.loads(STATE.read_text())
        elder = load_writable("openings", TIMELINES / "openings.json")
        young = load_writable("openings-young", TIMELINES / "openings-young.json")
        forms, canvas, sim_time, owed = d["forms"], d["canvas"], d["sim_time"], d["owed"]
        last_real = d["last_real"]
    else:
        elder = load_writable("openings", TIMELINES / "openings.json")
        young = load_writable("openings-young", TIMELINES / "openings-young.json")
        rng = random.Random(25)
        forms = [{"form": f, "x": rng.uniform(0, SIZE), "y": rng.uniform(0, SIZE), "joined": []} for f in FORMS]
        canvas = [[0.0]*SIZE for _ in range(SIZE)]
        sim_time, owed, last_real = 0.0, 0.0, time.time()
    elder.dilation = young.dilation = 0.005
    rng = random.Random(99)
    print(f"two clocks start: elder {elder.ground.time} sim_day {sim_time/SIM_DAY:.2f}", flush=True)
    while True:
        now = time.time()
        real_delta = now - last_real
        last_real = now
        sim_delta = real_delta * TIME_SCALE
        sim_time += sim_delta
        owed += sim_delta / SIM_DAY * PASSES_PER_SIM_DAY
        sun, rain = weather(sim_time, rng)
        season = "fast" if sun and rain else "slow" if sun or rain else "rest"
        passes = int(min(owed, 200))  # catch up in bounded chunks, never skip owed time
        owed -= passes
        for step in range(passes):
            elder.live(1, season=season); young.live(1, season=season)
            eu, yu = elder.ground.u, young.ground.u
            for x in range(SIZE):
                flow = 0.01 * max(0.0, min(elder.openness[x][0], young.openness[x][SIZE-1])) * (yu[x][SIZE-1] - eu[x][0])
                eu[x][0] += flow; yu[x][SIZE-1] -= flow
            if step % 10 == 0:
                for x in range(SIZE):
                    for y in range(SIZE):
                        eu[x][y] += 0.0005 * math.sin(elder.ground.time/10 + x/8) * elder.openness[x][y]
                        canvas[x][y] = canvas[x][y]*0.999 + abs(eu[x][y])*0.001
                        eu[x][y] += 0.0002 * canvas[x][y]
            for f in forms:
                x, y = int(f["x"]) % SIZE, int(f["y"]) % SIZE
                f["x"] = (f["x"] + 0.05*eu[x][y] + rng.uniform(-0.02,0.02)) % SIZE
                f["y"] = (f["y"] + 0.05*eu[(x+1)%SIZE][y] + rng.uniform(-0.02,0.02)) % SIZE
            for i, a in enumerate(forms):
                for b in forms[i+1:]:
                    if abs(a["x"]-b["x"]) < 1.5 and abs(a["y"]-b["y"]) < 1.5 and b["form"] not in a["joined"]:
                        a["joined"].append(b["form"]); b["joined"].append(a["form"])
        if not all(math.isfinite(c) for r in elder.ground.u for c in r):
            print("NONFINITE elder", elder.ground.time, flush=True); return
        elder.save(); young.save()
        STATE.write_text(json.dumps({"forms": forms, "canvas": canvas, "sim_time": sim_time,
                                     "owed": owed, "last_real": last_real}))
        with LOG.open("a") as log:
            log.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} sim_day={sim_time/SIM_DAY:.3f} "
                      f"sun={sun} rain={rain} season={season} elder_time={elder.ground.time} "
                      f"{elder.witness()} young_time={young.ground.time} {young.witness()}\n")
        print(f"sim_day {sim_time/SIM_DAY:.3f} {season} elder {elder.ground.time} {elder.witness()}", flush=True)
        time.sleep(20)

if __name__ == "__main__":
    main()
