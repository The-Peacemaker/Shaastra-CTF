"""Heuristic planner for Laggy Tetris: finds 15 windows of <=64 actions to clear 50 lines."""
import copy
import json
import sys
import time

from engine import Game, H, W, MAX_ACTIONS_PER_WINDOW, MAX_WINDOWS, TARGET_LINES, PIECES


def clone(g):
    return copy.deepcopy(g)


def heights(board):
    hs = []
    for x in range(W):
        h = 0
        for y in range(H):
            if board[y][x] != 0:
                h = H - y
                break
        hs.append(h)
    return hs


def board_features(board):
    hs = heights(board)
    agg = sum(hs)
    holes = 0
    for x in range(W):
        seen = False
        for y in range(H):
            if board[y][x] != 0:
                seen = True
            elif seen:
                holes += 1
    bump = sum(abs(hs[i] - hs[i + 1]) for i in range(W - 1))
    maxh = max(hs)
    # count complete rows and near-complete rows
    return agg, holes, bump, maxh, hs


DEFAULT_W = dict(lines=1.2, agg=-0.51, holes=-0.36, bump=-0.18, maxh=-0.05, win=10000.0, lose=-100000.0,
                 rowcomp=0.0)


def eval_state(g, prev_lines, w):
    if g.status == "won":
        return w["win"]
    if g.status == "lost":
        return w["lose"]
    cleared = g.lines - prev_lines
    agg, holes, bump, maxh, hs = board_features(g.board)
    sc = w["lines"] * cleared + w["agg"] * agg + w["holes"] * holes + w["bump"] * bump
    if maxh > 14:
        sc += w["maxh"] * (maxh - 14) * (maxh - 14)
    # penalize deep wells / very uneven profiles
    return sc


ROT_SEQS = ["", "X", "Z", "XX", "ZZ"]


def generate_candidates(g):
    """Return list of (action_seq, resulting_game) for placing current piece."""
    cands = {}
    # dedupe rotation base states by resulting cur (kind, rot, x, y)
    bases = {}
    for rseq in ROT_SEQS:
        c = clone(g)
        ok = True
        for ch in rseq:
            c.act(ch)
            if c.status != "playing":
                ok = False
                break
        if not ok or c.cur.kind != g.cur.kind:
            continue
        key = (c.cur.rot, c.cur.x, c.cur.y)
        if key in bases and len(bases[key][0]) <= len(rseq):
            continue
        bases[key] = (rseq, c)
    for key, (rseq, c) in bases.items():
        # try columns reachable by pure horizontal moves
        for tx in range(-4, W + 4):
            dx = tx - c.cur.x
            if abs(dx) > W:
                continue
            moves = ("L" * (-dx)) if dx < 0 else ("R" * dx)
            c2 = clone(c)
            ok = True
            for ch in moves:
                c2.act(ch)
                if c2.status != "playing":
                    ok = False
                    break
            if not ok or c2.cur.x != tx:
                continue
            c3 = clone(c2)
            c3.act("H")
            seq = rseq + moves + "H"
            # dedupe on resulting board/cur/lines/status
            bkey = (tuple(tuple(r) for r in c3.board), c3.lines, c3.status,
                    (c3.cur.kind, c3.cur.rot, c3.cur.x, c3.cur.y) if c3.status == "playing" else None)
            if bkey not in cands or len(cands[bkey][0]) > len(seq):
                cands[bkey] = (seq, c3)
    return list(cands.values())


def choose(g, w):
    prev = g.lines
    best = None
    for seq, res in generate_candidates(g):
        if res.status == "lost":
            continue
        sc = eval_state(res, prev, w)
        # slight preference for shorter action sequences as tie-break
        sc -= 0.001 * len(seq)
        if best is None or sc > best[0]:
            best = (sc, seq, res)
    if best is None:
        return None
    return best[1]


def plan(seed, weights=None, verbose=False, start_windows=None):
    w = dict(DEFAULT_W)
    if weights:
        w.update(weights)
    g = Game(seed)
    windows = []
    # optional: accept already committed windows and replay them
    if start_windows:
        for win in start_windows:
            g.apply_window(win)
        windows = list(start_windows)
    t0 = time.time()
    while g.status == "playing" and len(windows) < MAX_WINDOWS:
        actions = ""
        while g.status == "playing":
            seq = choose(g, w)
            if seq is None:
                break
            if len(actions) + len(seq) > MAX_ACTIONS_PER_WINDOW:
                break
            for ch in seq:
                g.act(ch)
            actions += seq
        if g.status == "playing":
            # window ends with gravity; if actions empty still allowed
            g.end_window()
        windows.append(actions)
        if verbose:
            print(f"window {len(windows)}: actions={len(actions)} lines={g.lines} status={g.status} "
                  f"{g.reason} locked={g.locked} garbage={g.garbage} elapsed={time.time()-t0:.2f}s")
        if g.status != "playing":
            break
    return windows, g, time.time() - t0


def replay_windows(seed, windows):
    g = Game(seed)
    for win in windows:
        g.apply_window(win)
    return g


if __name__ == "__main__":
    data = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "start.json"))
    from recover import recover
    seed, dt, r = recover(data["scores"], data["deal"])
    print("seed recovery:", r, "%.2fs" % dt, seed.hex() if seed else None)
    assert seed
    wins, g, dt2 = plan(seed, verbose=True)
    print("plan time %.2fs, status=%s lines=%d windows=%d locked=%d garbage=%d reason=%s" %
          (dt2, g.status, g.lines, len(wins), g.locked, g.garbage, g.reason))
    g2 = replay_windows(seed, wins)
    print("replay check:", g2.status, g2.lines, g2.reason)
    json.dump({"windows": wins, "status": g.status, "lines": g.lines}, open("plan.json", "w"))
