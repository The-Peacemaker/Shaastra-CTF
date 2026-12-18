# Shaastra CTF Writeup — Torsion

> **Event:** Shaastra CTF Prelims Round 2  
> **Date solved:** 18 December 2026  
> **Challenge:** misc / Torsion (453 pts)  
> **Flag:** `Shaastra{s3lf_r3wr1t1ng_0pc0d3s}`

## Challenge description (as given)

> A flag checker written in Befunge-93, running on an 80x25 torus. The reference interpreter is included.
>
> `python3 befunge.py torsion.bf`, type your guess, press Enter. It says Correct! or Nope.
>
> Patching it is up to you. It might not like that.
>
> Flag format: `Shaastra{...}` (case-sensitive)

## Files provided

```text
torsion.zip
├── README.md
├── befunge.py      # reference interpreter (80x25 torus, unbounded ints, ~ = -1 on EOF, g/p OOB = 0/no-op, / and % truncate toward zero)
└── torsion.bf      # the checker (1067 bytes, 21 rows used)
```

## Step 1 — Black-box behaviour

```bash
python3 befunge.py torsion.bf
> Shaastra{test}
Nope
```

Every test input (empty, short, long, wrong) prints `Nope` in exactly the same
number of steps. The program reads its input, transforms it in place, then
compares the transformed buffer against two 32-char tables on rows 2/3 and
prints either `Correct!` or `Nope`. There is no early exit on a wrong prefix,
so prefix-guessing gives no oracle.

## Step 2 — Map the grid

Dumping `torsion.bf` with coordinates shows the program's layout:

- Row 0: `064p` — stores `0` into cell `(6,4)` (the input counter).
- Row 1: empty — becomes the 32-byte input buffer (cells `(1..32, 1)`).
- Rows 2/3: two 32-char uppercase tables (cols 1..32) — the encoded targets.
- Row 4: scratch registers (cols 1..7). Initially `(6,4)=0`; row 7 sets
  `(1,4)=0` and `(2,4)=137` before the main loop.
- Rows 5–19: code. Rows 6–13 are the input read + transform loop;
  rows 14–19 contain loop back-edges and the final comparison.
- Row 20: `@,,,,"Nope"_"!tcerroC",,,,,,,,@` — prints `Nope` (4 chars) or
  `Correct!` (8 chars) depending on the fail flag in `(7,4)`.

Instrumenting the interpreter (logging every `p`/`g`/`~` and the stack) with a
32-char test input shows:

- Exactly 32 `~` reads, stored into buffer cells `(1..32, 1)`.
- Then **128 transform iterations** (4 passes × 32). Each iteration also
  rewrites two code cells: `(8,10)` (a digit) and `(4,11)` (`+` or `-`) —
  the program self-modifies, which is why "patching it is up to you. It might
  not like that" is a hint, not a warning.

## Step 3 — Extract the per-iteration formula

Tracing one iteration stack-by-stack (rows 9→12) gives the exact update.
Notation for iteration `n = 0..127`, `it = n % 32`, `q = n // 32`, buffer `buf[0..31]`:

- `L = buf[it-1]` (wrap: `buf[31]` for `it=0`) — predecessor, already rewritten this pass.
- `R = buf[(it+1) % 32]` — successor, still last pass's value.
- `C = buf[it]` — current cell before overwrite.
- `A = cell(2,4)`, starts at 137.

The `A` update (row 10) does **not** depend on the buffer at all:

```text
M1   = (A + 3*it + q) % 79
r    = A % 3
Yrow = 6 if r==0 else 7 if r==1 else 9
G    = grid[Yrow][M1]            # reads a code cell on rows 6/7/9 — static table
A'   = (7*A + G) % 251
```

The new buffer value (rows 10–11) is:

```text
B = (d*C + sign*L*R + A' + 63001) % 251
```

where `d`/`sign` come from the previous iteration's `B`:
`d = (Bprev % 9) + 1` (written as a digit into `(8,10)` and executed as an
instruction on the next pass down row 10) and `sign = -1` if `Bprev` is odd
else `+1` (written into `(4,11)` as `-`/`+`). For `n=0`, `d=3`, `sign=+1`.
The `63001` constant is built by `99*5+9*3+9*7+9*1++` on row 11, and the
`%251` by `39*9*8+%`. After computing `B`, the program stores it to
`cell(3,4)`, overwrites `buf[it]`, patches the digit/opcode cells, and
increments the counter in `cell(1,4)`.

The final check (rows 16–17), for each `i = 0..31`, reads `V = buf[i]`,
`T1 = row2[i]`, `T2 = row3[i]` and tests:

```text
V == 16*(T1 - 65) + (T2 - 65)
```

i.e. each table letter `A`–`P` encodes a nibble. Any mismatch sets the
fail flag `(7,4)=1`; at the end `_` on row 19 branches to `Nope` or `Correct!`.

Because `A'` depends only on `A` (which starts at the constant 137), the
whole `A` sequence — and therefore every `A'` — is precomputable without
knowing the flag. Verified against instrumentation: first `A'` values are
`73, 41, 148, 64, 229, 129, 182, ...`.

## Step 4 — Invert the four passes modulo 251

All arithmetic in the transform is modulo the prime 251, and `d ∈ 1..9` is
invertible. Write one pass as input vector `X` → output vector `Y`. For
position `i ≥ 1`, `d_i`/`sign_i` come from `Y[i-1]`, `L_i = Y[i-1]`, and
`R_i = X[i+1]` (except `i=31`, where `R = Y[0]`). So:

- `i=31`: `X[31] = (Y[31] - const - sign*Y[30]*Y[0]) / d  (mod 251)` — direct.
- `i=30..1`: `X[i] = (Y[i] - const - sign*Y[i-1]*X[i+1]) / d` — backward substitution.
- `i=0`: `d/sign` and `L` use `X[31]` (the previous pass's last output),
  `R = X[1]`, so `X[0]` follows directly. (Pass 0 is the exception: it uses
  the initial `d=3`, `sign=+1` instead.)

Inverting pass 3 (output = the 32 target values from rows 2/3) gives the
pass-2 buffer; inverting passes 2 and 1 gives the pass-0 output; inverting
pass 0 gives the original input bytes. Solver (`solve_torsion.py`):

```python
targets = [16*(ord(row2[i])-65) + (ord(row3[i])-65) for i in range(32)]

# Anew sequence (input-independent)
A, Anew_seq = 137, []
for n in range(128):
    it, q = n % 32, n // 32
    M1 = (A + 3*it + q) % 79
    Yrow = 6 if A % 3 == 0 else (7 if A % 3 == 1 else 9)
    A = (7*A + grid[Yrow][M1]) % 251
    Anew_seq.append(A)

def invert_pass(Y, n_start, first=None):
    consts = [Anew_seq[n_start+i] + 63001 for i in range(32)]
    X = [None]*32
    def ds(prevB): return (prevB % 9) + 1, (-1 if prevB % 2 else 1)
    d, s = ds(Y[30])
    X[31] = ((Y[31] - consts[31] - s*Y[30]*Y[0]) * pow(d, -1, 251)) % 251
    for i in range(30, 0, -1):
        d, s = ds(Y[i-1])
        X[i] = ((Y[i] - consts[i] - s*Y[i-1]*X[i+1]) * pow(d, -1, 251)) % 251
    d, s = first if first else ds(X[31])   # pass 0: first=(3, +1)
    X[0] = ((Y[0] - consts[0] - s*X[31]*X[1]) * pow(d, -1, 251)) % 251
    return X

S = invert_pass(invert_pass(invert_pass(invert_pass(targets, 96), 64), 32), 0, first=(3, 1))
print(bytes(S).decode())
```

Output:

```text
Shaastra{s3lf_r3wr1t1ng_0pc0d3s}
```

## Step 5 — Verify

Forward-simulating the recovered input with the extracted model reproduces
all 32 targets, and the original interpreter agrees:

```bash
$ python3 befunge.py torsion.bf
> Shaastra{s3lf_r3wr1t1ng_0pc0d3s}
Correct!
```

## Dead ends

- Patching `torsion.bf` to print the buffer (the README teases this): the
  transform loop overwrites `(8,10)` and `(4,11)` every iteration, and the
  torus wrap makes naive patches unreliable — but instrumentation
  (logging `p`/`g` instead of patching) reveals everything cleanly.
- Treating the digit at `(8,10)` as data: it is *executed* as an instruction
  when the IP walks row 10 right-to-left, so it is part of the computation,
  not just a stored constant.
- Solving with a generic SMT encoding: unnecessary — the pass structure is
  triangular and inverts directly modulo 251.

## Flag

```text
Shaastra{s3lf_r3wr1t1ng_0pc0d3s}
```
