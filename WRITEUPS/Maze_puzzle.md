# Shaastra CTF Writeup — Maze_puzzle

> **Event:** Shaastra CTF Prelims Round 2  
> **Date solved:** 18 December 2026  
> **Challenge:** misc / Maze_puzzle (83 pts)  
> **Service:** `nc 34.100.195.217 5002`  
> **Flag:** `Shaastra{y0u_3sc4p3d_th3_gl4d3_n0w_run_m4z3_runn3r}`

## Challenge description (as given)

> You wake up inside a dark labyrinth with no map and no binary—only a live terminal to the server. Navigate step by step using w, s, a, and d, and pay close attention to every response you get back.
>
> Some directions are blocked by walls, others let you move forward and backtrack, and certain wrong turns will end your run on the spot. Find a safe route to the exit to claim the flag.
>
> Connect to the live service: nc 34.100.195.217 5002
>
> Flag format: `Shaastra{...}`

## Step 1 — Probe the protocol

```bash
$ nc 34.100.195.217 5002
You wake up inside a dark labyrinth. Navigate using w/s/a/d.
Start. (exits: 1)
Move> w
Blocked by a wall.
Move> a
Blocked by a wall.
Move> s
Blocked by a wall.
Move> d
Moved. (exits: 2)
Move>
```

Only four possible responses matter:

| Response | Meaning |
|---|---|
| `Blocked by a wall.` | No move; position unchanged. |
| `Moved. (exits: N)` | Move succeeded; you are in a new cell with `N` open exits. |
| `You're trapped!` | **Death** — the run ends and the connection closes. |
| `Exit reached! Flag: ...` | Goal cell reached. |

The maze is **deterministic across connections** (same responses to the same
move sequence on reconnect), which is the key enabler: a death just means
"replay the known path from start and don't take that turn again."

## Step 2 — Blind DFS explorer

Since the server gives no coordinates, track them client-side: `w=(0,-1)`,
`s=(0,1)`, `a=(-1,0)`, `d=(1,0)`, start `(0,0)`. Maintain for every visited
cell the state of each direction (`unknown`/`wall`/`open`/`trap`) and a move
stack from start to the current cell. Algorithm:

1. At the current cell, try the first unknown direction.
2. `Blocked` → mark `wall`, stay.
3. `Moved` → mark `open` both ways, push the move, advance.
4. `You're trapped!` → mark that direction `trap` **for that cell**, drop the
   connection, reconnect, and replay the move stack to return to the exact
   cell (deterministic maze ⇒ replay is exact).
5. All four directions known → backtrack one step (reverse move, pop stack).

This is plain depth-first search with death edges recorded per-cell, so each
trap is paid for at most once. Solver: `maze_solver.py` (stdlib `socket`
only, reads until the `Move>` prompt).

## Step 3 — Exploration run

328 moves total (including 9 replayed deaths), 93 cells mapped:

```text
DEATH? step=23  at=(0, 3)  dir=w  "You're trapped!"
DEATH? step=52  at=(4, 7)  dir=w  "You're trapped!"
DEATH? step=70  at=(1, 12) dir=a  "You're trapped!"
DEATH? step=121 at=(10, 9) dir=w  "You're trapped!"
DEATH? step=193 at=(8, 0)  dir=a  "You're trapped!"
DEATH? step=207 at=(6, 0)  dir=d  "You're trapped!"
DEATH? step=247 at=(5, 6)  dir=a  "You're trapped!"
DEATH? step=284 at=(12, 3) dir=s  "You're trapped!"
DEATH? step=319 at=(12, 5) dir=w  "You're trapped!"
FLAG response: Exit reached! Flag: Shaastra{y0u_3sc4p3d_th3_gl4d3_n0w_run_m4z3_runn3r}
```

The final safe route from start `(0,0)` to the exit `(12,11)` is just
23 moves (the DFS stack at goal):

```text
ddssssddddddssddddsssss
```

Replaying it on a fresh connection reaches the exit immediately:

```bash
$ python3 probe.py d d s s s s d d d d d d s s d d d d s s s s s
...
Exit reached! Flag: Shaastra{y0u_3sc4p3d_th3_gl4d3_n0w_run_m4z3_runn3r}
```

Flag submitted on the platform: `Flag successfully submitted!`.

## Dead ends

- Trusting the `exits:` count as a complete local map: it only counts open
  exits at the current cell — trap directions also have to be discovered by
  trying them (once each, thanks to deterministic replay).
- Assuming death loses all progress: because the maze layout is fixed across
  connections, replaying the known path restores the exact cell, so exploration
  state (walls/traps map) survives deaths.

## Flag

```text
Shaastra{y0u_3sc4p3d_th3_gl4d3_n0w_run_m4z3_runn3r}
```
