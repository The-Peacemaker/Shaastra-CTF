# Shaastra CTF Writeup — Laggy Tetris

> **Event:** Shaastra CTF Prelims Round 2  
> **Date solved:** 18 December 2026  
> **Challenge:** web / Laggy Tetris (477 pts)  
> **Target:** `http://34.100.195.217:8081`  
> **Flag:** `Shaastra{n3v3r_g0nn4_g1v3_y0u_4n_I_p13c3}`

## Challenge description (as given)

> The arcade cabinet in the back room has a terrible link to its controller: it only reads your buttons once every two seconds, but it reads everything you pressed. The house rules say clear 50 lines before the cabinet gets bored of you.
>
> Nobody has managed it by hand.
>
> Cabinet: http://34.100.195.217:8081
>
> Attached: `laggy-tetris-dist.tar.gz` (Rust server + engine + web client)
>
> Flag format: `Shaastra{...}`

## Files provided

```text
laggy-tetris/
├── Cargo.toml / Cargo.lock
├── engine/src/lib.rs        # deterministic Tetris rules engine
├── server/src/main.rs       # axum HTTP API: /api/start, /api/play
└── web/                     # index.html, theme.js, theme.css
```

## Step 1 — Understand the game and its time limits

From `engine/src/lib.rs`:

- Board is 10×20, pieces are standard 7-bag randomiser (`I J L O S T Z`).
- `TARGET_LINES = 50`, `MAX_WINDOWS = 15`, `WINDOW_MS = 2000`, `MAX_ACTIONS_PER_WINDOW = 64`.
- Every 2nd window (`GARBAGE_EVERY = 2`), one garbage row with a single random hole is pushed up from the bottom.
- A window applies all queued characters (`L R X Z D H`), then applies one gravity step (`try_move(0,1)`; locks the piece if blocked), increments `windows`, adds garbage when needed, and loses if the window budget is exhausted before reaching 50 lines.
- `H` is a hard drop: it drops the piece to the lowest position and locks it immediately, spawning the next piece.

From `server/src/main.rs`:

- `POST /api/start` with `{}` returns:
  - a signed `token` (`nonce.issued_ms.HMAC`),
  - `deal` — the first **6 bags = 42 pieces** in queue order,
  - `scores` — **4 raw leaked xorshift128+ outputs** (`next() >> 12`) shown as the cabinet's high-score table,
  - rules constants.
- The RNG seed is never returned; it is derived server-side with HMAC from the token and the server's secret.
- `POST /api/play` accepts `{token, windows}`. Windows can be submitted once each 2-second lag period has elapsed (`elapsed + 500 >= len(windows)*2000`), and the whole session expires `15*2000 + 15000 = 45s` after issue.
- Submitted windows are replayed deterministically from scratch (`engine::replay(seed, &windows)`), and previously submitted windows are frozen (prefix must match exactly).
- On `Status::Won`, the response includes the static flag.

Key idea: the game is fully deterministic, and the **opening deal plus the 4 leaked RNG outputs** are enough to recover the RNG state, predict every future piece and garbage-hole position, and plan a winning 15-window action sequence offline.

## Step 2 — Capture a live `/api/start`

```bash
curl -sS -X POST http://34.100.195.217:8081/api/start \
  -H 'Content-Type: application/json' -d '{}'
```

Response (excerpt):

```json
{"deal":"OJTLZISOSIZLTJOILTSZJOLSZIJTTJZIOLSZSLITJO",
 "max_actions":64,"max_windows":15,
 "scores":[3723536139865798,1072503976882569,4051659754534270,29983803772135],
 "target_lines":50,
 "token":"48a4436b3b6c2b8314140ed048fdbbc2.1797606256692.cfe3749b...",
 "window_ms":2000}
```

## Step 3 — Recover the xorshift128+ state from `scores` + `deal`

The engine's RNG is standard xorshift128+:

```rust
pub fn next(&mut self) -> u64 {
    let mut s1 = self.s[0];
    let s0 = self.s[1];
    self.s[0] = s0;
    s1 ^= s1 << 23;
    self.s[1] = s1 ^ s0 ^ (s1 >> 18) ^ (s0 >> 5);
    self.s[1].wrapping_add(s0)
}
pub fn below(&mut self, n: u64) -> u64 {
    ((self.next() >> 11) * n) >> 53
}
```

- `scores` are `next() >> 12` for the first 4 outputs → top **52 bits** of each output are known.
- `deal` is 6 Fisher–Yates bags. Each bag consumes 6 `below(n)` calls with `n = 7,6,5,4,3,2`; the resulting 7-piece permutation constrains the top bits of each output (`((out >> 11) * n) >> 53 == j`).

We encoded both as a z3 `BitVec(64)` model (`solver/recover.py`). Solving from the 4 scores alone is fast (~1–2s) because 4×52 = 208 observed bits exceed the 128-bit state; the recovered state was then verified against the full opening deal. A slower fallback with the full bag-permutation constraints was implemented but not needed.

```python
a0, b0 = BitVec("a0", 64), BitVec("b0", 64)

def step(a, b):
    x  = a ^ (a << 23)
    nb = x ^ b ^ LShR(x, 18) ^ LShR(b, 5)
    return b, nb, nb + b

# 4 leaked scores
for sc in scores:
    a, b, o = step(a, b)
    s.add(LShR(o, 12) == BitVecVal(sc, 64))

# ... plus the 42 opening-bag below(n) constraints (fallback / verification)
```

Recovered seed for the captured session:

```text
a0c9c1eba7896e181c06ac6f7a29a307
```

## Step 4 — Port the engine and verify end-to-end

The rules engine was ported to Python (`solver/engine.py`), mirroring:

- xorshift128+ and `below(n)`,
- piece shapes and SRS kick tables (`KICK_I`, `KICK_JLSTZ`),
- rotation state, wall kicks, hard drop, line clear, locking,
- garbage insertion with random hole, window gravity/accounting, win/loss.

Self-tests from the Rust source passed (`rng_vector`: state `(1,2)` → `8388645`, bag permutations, replay determinism). The port was also validated against the **live server**: a fresh session submitted a trivial `["H"]` window, and the server's returned board and `lines` matched the local replay exactly.

## Step 5 — Plan a winning run

With the RNG state known, every future piece and garbage hole is predictable. A greedy heuristic planner (`solver/planner.py`) simulates the real game engine and, for each current piece, enumerates reachable placements:

- rotations from `["", "X", "Z", "XX", "ZZ"]` (SRS kicks included),
- horizontal moves to target columns `-4 .. W+3` (important: the piece origin may sit outside the 10-wide board, e.g. a vertical `I` in column 0 has origin `x = -2`),
- hard drop `H`,
- deduplicates identical resulting states and evaluates the board with the classic Tetris heuristic:

```python
score = 1.2 * lines_cleared
      - 0.51 * aggregate_height
      - 0.36 * holes
      - 0.18 * bumpiness
```

Placed actions are packed into windows up to 64 actions. Piece placements are never split across a window boundary (gravity at `end_window` would corrupt the intended sequence); if the next placement does not fit in the remaining budget, the window ends and the next one starts fresh. This is deterministic from the seed, so the whole run can be computed before submitting.

On the captured seed the planner won in **9 windows** with 50 lines (136 pieces, 4 garbage rows).

Robustness test on 8 random seeds: 8/8 wins in 8–9 windows.

## Step 6 — Execute the live solve inside the 45s session budget

Because each `/api/start` issues a new random token/seed and the session expires 45s after issue, the live script (`solver/live.py`) performs:

1. `POST /api/start` → token, deal, scores.
2. Recover seed (~2s) and verify against deal.
3. Plan all windows (~4.5–5.5s), replay locally to confirm `won` and `lines >= 50`.
4. Wait until server-side `elapsed >= len(windows)*2000` (+ margin), then `POST /api/play` with `{token, windows}`.
5. If the server responds `425 too_early`, parse the "Wait about N ms" hint and retry; otherwise print the returned flag.

Live run log:

```text
start HTTP 200
recover: sat 2.15s seed 9765ad15f0fd81567ff4e491e3dc1bfc total 2.35s
plan: status=won lines=50 windows=8 locked=121 garbage=3 time=4.52s total 6.87s
elapsed=5889ms need=16000ms wait=10411ms
play attempt 1: HTTP 200
final HTTP 200
status: won lines: 50 windows: 7
FLAG: Shaastra{n3v3r_g0nn4_g1v3_y0u_4n_I_p13c3}
```

Flag submitted on the platform: `Flag successfully submitted!`.

## Why the obvious approaches fail

- **Playing manually / blind**: 50 lines before 15 windows is impossible by hand, and future pieces are unknown to the client (only the first 42-piece deal is returned by `/api/start`; future bags come from hidden RNG state).
- **Skipping RNG recovery**: 42 known pieces alone contribute at most ~16 lines; the 7 garbage rows contribute only 63 cells. Clearing 50 lines requires ~110–140 locked pieces, so future pieces must be predicted.
- **Brute-forcing or tampering with the token**: token is HMAC-SHA256 signed; the seed is derived from HMAC(secret, token body), not exposed. The server re-validates every play request.
- **Submitting windows in the wrong order / editing history**: `/api/play` rejects out-of-order submissions with `425 too_early` and rejects any change to already-submitted windows with `409 history_changed`.
- **Missing off-board piece origins**: the first planner version only tried origin columns `0..9`; it left column-0 wells unreachable and topped out. Allowing origins `-4..13` fixed it (vertical I at `x = -2` lands in column 0).
- **Trying to take too long to recover the seed**: full scores+deal z3 solve took ~17–22s; solving scores-only takes ~1–2s, leaving plenty of the 45s session budget for planning and the 2s/window wait.

## Flag

```text
Shaastra{n3v3r_g0nn4_g1v3_y0u_4n_I_p13c3}
```
