"""Live client for Laggy Tetris: start -> recover seed -> plan -> submit within session budget."""
import json
import os
import re
import sys
import time
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from engine import Game, replay, PIECES  # noqa: E402
from recover import recover, verify_seed  # noqa: E402
from planner import plan, replay_windows  # noqa: E402

BASE = "http://34.100.195.217:8081"
START_URL = BASE + "/api/start"
PLAY_URL = BASE + "/api/play"


def now_ms():
    return int(time.time() * 1000)


def start():
    r = requests.post(START_URL, json={}, timeout=10)
    print("start HTTP", r.status_code)
    r.raise_for_status()
    data = r.json()
    json.dump(data, open(os.path.join(HERE, "last_start.json"), "w"))
    return data


def play(token, windows):
    body = {"token": token, "windows": windows}
    for attempt in range(6):
        r = requests.post(PLAY_URL, json=body, timeout=15)
        print(f"play attempt {attempt+1}: HTTP {r.status_code}")
        try:
            data = r.json()
        except Exception:
            print("non-json:", r.text[:500])
            return r.status_code, None
        if r.status_code == 425:
            err = data.get("error", "")
            m = re.search(r"Wait about (\d+) ms", err)
            wait = int(m.group(1)) + 400 if m else 1000
            print("  too early:", err, "-> sleeping", wait, "ms")
            time.sleep(wait / 1000.0)
            continue
        return r.status_code, data
    return 425, data


def solve_live():
    t_start = time.time()
    data = start()
    token = data["token"]
    issued = int(token.split(".")[1])
    seed, dt_rec, res = recover(data["scores"], data["deal"], timeout_ms=5000)
    print("recover:", res, "%.2fs" % dt_rec, "seed", seed.hex() if seed else None,
          "total %.2fs" % (time.time() - t_start))
    if not seed or not verify_seed(seed, data["scores"], data["deal"]):
        print("recovery failed / verify failed")
        return None
    wins, g, dt_plan = plan(seed, verbose=False)
    print("plan: status=%s lines=%d windows=%d locked=%d garbage=%d time=%.2fs total=%.2fs" %
          (g.status, g.lines, len(wins), g.locked, g.garbage, dt_plan, time.time() - t_start))
    g2 = replay_windows(seed, wins)
    if g2.status != "won" or g2.lines < 50:
        print("local replay check failed:", g2.status, g2.lines, g2.reason)
        return None
    # wait until server-side elapsed is enough for len(wins) windows
    need = len(wins) * 2000
    elapsed = now_ms() - issued
    wait = need + 300 - elapsed
    print("elapsed=%dms need=%dms wait=%dms" % (elapsed, need, wait))
    if wait > 0:
        time.sleep(wait / 1000.0)
    code, resp = play(token, wins)
    json.dump({"response": resp, "windows": wins, "token": token, "seed": seed.hex()},
              open(os.path.join(HERE, "last_play.json"), "w"))
    print("final HTTP", code)
    if resp:
        print("status:", resp.get("status"), "lines:", resp.get("lines"), "windows:", resp.get("windows"))
        if "reason" in resp:
            print("reason:", resp["reason"])
        if "flag" in resp:
            print("FLAG:", resp["flag"])
        elif "error" in resp:
            print("error:", resp["error"], resp.get("code"))
    return resp


def check_live():
    data = start()
    token = data["token"]
    issued = int(token.split(".")[1])
    seed, dt_rec, res = recover(data["scores"], data["deal"], timeout_ms=5000)
    print("recover:", res, "%.2fs" % dt_rec, seed.hex() if seed else None)
    if not seed:
        return
    wins = ["H"]
    g = replay(seed, wins)
    print("local rows after ['H']:", g.rows())
    elapsed = now_ms() - issued
    wait = 2000 + 300 - elapsed
    if wait > 0:
        time.sleep(wait / 1000.0)
    code, resp = play(token, wins)
    print("check HTTP", code)
    if resp:
        print("server status:", resp.get("status"), "lines:", resp.get("lines"))
        print("server board:")
        for row in resp.get("board", []):
            print(row)
        print("match:", resp.get("board") == g.rows(), "lines match:", resp.get("lines") == g.lines)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "solve"
    if mode == "check":
        check_live()
    else:
        solve_live()
