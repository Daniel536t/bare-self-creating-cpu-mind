#!/usr/bin/env python3
"""Continuous living for the writable ground, supervised by systemd.
Loads checkpoint, lives season chunks forever, saves each chunk.
Heartbeat schedule remains watchdog if this service dies with the VM."""
import fcntl, json, math, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "files"))
from ground import Ground
from writable import WritableTimeline
from simulation import TIMELINES

STATE = TIMELINES / "writable.json"
LOG = Path(__file__).resolve().parent / "writable_alive.log"
LOCK = Path(__file__).resolve().parent / "writable.lock"
SEASONS = ["fast", "slow", "rest", "fast", "slow", "still", "fast", "rest"]

lock = LOCK.open("w")
try:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
except BlockingIOError:
    print("another living process holds the lock; exiting", flush=True)
    sys.exit(0)

data = json.loads(STATE.read_text())
g = Ground(seed=24)
g.time, g.u, g.trace, g.coupling = data["time"], data["u"], data["trace"], data["coupling"]
tl = WritableTimeline("writable", g)
for k in ("openness", "memory_press", "trace_fade", "learn", "local_time"):
    setattr(tl, k, data[k])
# Authored pace slowed 2026-12-25: at 0.02 the chunk after time 34800
# blew up numerically (witness crash, systemd restart loop); 0.005 was
# verified finite for 2000 steps from that same checkpoint. Inner rules
# unchanged; this only slows authored time, as after the earlier blow-up.
tl.dilation = 0.005
print(f"continuous living from time {g.time}", flush=True)
while True:
    season = SEASONS[(g.time // 250) % len(SEASONS)]
    tl.live(100, season=season)
    if not all(math.isfinite(c) for row in g.u for c in row):
        print("NONFINITE at", g.time, flush=True); sys.exit(1)
    tl.save()
    with LOG.open("a") as log:
        log.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} service season={season} time={g.time} {tl.witness()}\n")
    print(season, g.time, tl.witness(), flush=True)
    time.sleep(20)
