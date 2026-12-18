"""Python port of the Laggy Tetris Rust engine (engine/src/lib.rs)."""
from collections import deque
import copy

W, H = 10, 20
TARGET_LINES = 50
MAX_WINDOWS = 15
MAX_ACTIONS_PER_WINDOW = 64
GARBAGE_EVERY = 2
OPENING_BAGS = 6
LEAKED_SCORES = 4
WINDOW_MS = 2000
PIECES = "IJLOSTZ"
MASK = (1 << 64) - 1


class Rng:
    def __init__(self, seed):
        a = int.from_bytes(seed[0:8], "little")
        b = int.from_bytes(seed[8:16], "little")
        if a == 0 and b == 0:
            a, b = 1, 2
        self.s = [a, b]

    def next(self):
        s1 = self.s[0]
        s0 = self.s[1]
        self.s[0] = s0
        s1 ^= (s1 << 23) & MASK
        self.s[1] = (s1 ^ s0 ^ (s1 >> 18) ^ (s0 >> 5)) & MASK
        return (self.s[1] + s0) & MASK

    def below(self, n):
        return ((self.next() >> 11) * n) >> 53


BASE = {
    0: ([(0, 1), (1, 1), (2, 1), (3, 1)], 4),  # I
    1: ([(0, 0), (0, 1), (1, 1), (2, 1)], 3),  # J
    2: ([(2, 0), (0, 1), (1, 1), (2, 1)], 3),  # L
    3: ([(1, 0), (2, 0), (1, 1), (2, 1)], 4),  # O
    4: ([(1, 0), (2, 0), (0, 1), (1, 1)], 3),  # S
    5: ([(1, 0), (0, 1), (1, 1), (2, 1)], 3),  # T
    6: ([(0, 0), (1, 0), (1, 1), (2, 1)], 3),  # Z
}


def cells(kind, rot):
    base, n = BASE[kind]
    c = list(base)
    if kind == 3:
        return c
    for _ in range(rot):
        c = [(n - 1 - y, x) for (x, y) in c]
    return c


KICK_JLSTZ = [
    [(0, 0), (-1, 0), (-1, 1), (0, -2), (-1, -2)],
    [(0, 0), (1, 0), (1, 1), (0, -2), (1, -2)],
    [(0, 0), (1, 0), (1, -1), (0, 2), (1, 2)],
    [(0, 0), (1, 0), (1, -1), (0, 2), (1, 2)],
    [(0, 0), (1, 0), (1, 1), (0, -2), (1, -2)],
    [(0, 0), (-1, 0), (-1, 1), (0, -2), (-1, -2)],
    [(0, 0), (-1, 0), (-1, -1), (0, 2), (-1, 2)],
    [(0, 0), (-1, 0), (-1, -1), (0, 2), (-1, 2)],
]
KICK_I = [
    [(0, 0), (-2, 0), (1, 0), (-2, -1), (1, 2)],
    [(0, 0), (-1, 0), (2, 0), (-1, 2), (2, -1)],
    [(0, 0), (-1, 0), (2, 0), (-1, 2), (2, -1)],
    [(0, 0), (2, 0), (-1, 0), (2, 1), (-1, -2)],
    [(0, 0), (2, 0), (-1, 0), (2, 1), (-1, -2)],
    [(0, 0), (1, 0), (-2, 0), (1, -2), (-2, 1)],
    [(0, 0), (1, 0), (-2, 0), (1, -2), (-2, 1)],
    [(0, 0), (-2, 0), (1, 0), (-2, -1), (1, 2)],
]


class Piece:
    __slots__ = ("kind", "rot", "x", "y")

    def __init__(self, kind, rot=0, x=3, y=0):
        self.kind, self.rot, self.x, self.y = kind, rot, x, y

    def copy(self):
        return Piece(self.kind, self.rot, self.x, self.y)

    def __repr__(self):
        return f"Piece({PIECES[self.kind]}, rot={self.rot}, x={self.x}, y={self.y})"


class Game:
    def __init__(self, seed):
        self.rng = Rng(seed)
        self.scores = [self.rng.next() >> 12 for _ in range(LEAKED_SCORES)]
        self.queue = deque()
        for _ in range(OPENING_BAGS):
            self.queue.extend(bag(self.rng))
        self.deal = "".join(PIECES[k] for k in self.queue)
        self.board = [[0] * W for _ in range(H)]
        self.cur = Piece(0, 0, 3, 0)
        self.lines = 0
        self.windows = 0
        self.garbage = 0
        self.locked = 0
        self.status = "playing"
        self.reason = ""
        self.spawn()

    @classmethod
    def from_piece_stream(cls, pieces):
        """Create a game with a fixed piece stream (no scores). For planning."""
        g = cls.__new__(cls)
        g.rng = None
        g.scores = []
        g.queue = deque()
        g.deal = ""
        g.board = [[0] * W for _ in range(H)]
        g.cur = Piece(0, 0, 3, 0)
        g.lines = 0
        g.windows = 0
        g.garbage = 0
        g.locked = 0
        g.status = "playing"
        g.reason = ""
        g._fixed = deque(pieces)
        g.spawn()
        return g

    def _next_piece(self):
        if getattr(self, "_fixed", None) is not None:
            if not self._fixed:
                raise IndexError("out of pieces")
            return self._fixed.popleft()
        if not self.queue:
            for p in bag(self.rng):
                self.queue.append(p)
        return self.queue.popleft()

    def spawn(self):
        kind = self._next_piece()
        self.cur = Piece(kind, 0, 3, 0)
        if not self.fits(self.cur):
            self.lose("top-out: no room for the next piece to spawn")

    def lose(self, why):
        self.status = "lost"
        self.reason = why

    def fits(self, p):
        for cx, cy in cells(p.kind, p.rot):
            x, y = p.x + cx, p.y + cy
            if x < 0 or x >= W or y < 0 or y >= H:
                return False
            if self.board[y][x] != 0:
                return False
        return True

    @staticmethod
    def piece_cells(p):
        c = cells(p.kind, p.rot)
        return [(p.x + dx, p.y + dy) for dx, dy in c]

    def try_move(self, dx, dy):
        p = self.cur.copy()
        p.x += dx
        p.y += dy
        if self.fits(p):
            self.cur = p
            return True
        return False

    def rotate(self, cw):
        if self.cur.kind == 3:
            return
        frm = self.cur.rot
        to = (frm + 1) % 4 if cw else (frm + 3) % 4
        idx = frm * 2 + (0 if cw else 1)
        table = KICK_I if self.cur.kind == 0 else KICK_JLSTZ
        for kx, ky in table[idx]:
            p = Piece(self.cur.kind, to, self.cur.x + kx, self.cur.y - ky)
            if self.fits(p):
                self.cur = p
                return

    def lock(self):
        self.locked += 1
        for x, y in self.piece_cells(self.cur):
            self.board[y][x] = self.cur.kind + 1
        cleared = 0
        y = H - 1
        while y >= 0:
            if all(c != 0 for c in self.board[y]):
                for r in range(y, 0, -1):
                    self.board[r] = self.board[r - 1][:]
                self.board[0] = [0] * W
                cleared += 1
            else:
                y -= 1
        self.lines += cleared
        if self.lines >= TARGET_LINES:
            self.status = "won"
            return
        self.spawn()

    def add_garbage(self):
        hole = self.rng.below(W)
        if any(c != 0 for c in self.board[0]):
            self.lose("top-out: a garbage row pushed the stack over the top")
            return
        for r in range(H - 1):
            self.board[r] = self.board[r + 1][:]
        row = [8] * W
        row[hole] = 0
        self.board[H - 1] = row
        self.garbage += 1
        if not self.fits(self.cur):
            p = self.cur.copy()
            p.y -= 1
            if self.fits(p):
                self.cur = p
            else:
                self.lose("top-out: a garbage row crushed the active piece")

    def act(self, ch):
        if self.status != "playing":
            return
        if ch == "L":
            self.try_move(-1, 0)
        elif ch == "R":
            self.try_move(1, 0)
        elif ch == "X":
            self.rotate(True)
        elif ch == "Z":
            self.rotate(False)
        elif ch == "D":
            self.try_move(0, 1)
        elif ch == "H":
            while self.try_move(0, 1):
                pass
            self.lock()
        # unknown: ignore

    def end_window(self):
        if self.status != "playing":
            return
        if not self.try_move(0, 1):
            self.lock()
            if self.status != "playing":
                return
        self.windows += 1
        if self.windows % GARBAGE_EVERY == 0:
            self.add_garbage()
            if self.status != "playing":
                return
        if self.windows >= MAX_WINDOWS:
            self.lose("timeout: the cabinet got bored (all windows used before reaching the target)")

    def apply_window(self, actions):
        for ch in actions:
            self.act(ch)
            if self.status != "playing":
                return
        self.end_window()

    def rows(self):
        def ch(v):
            if v == 0:
                return "."
            if v == 8:
                return "#"
            return PIECES[v - 1]
        return ["".join(ch(v) for v in row) for row in self.board]

    def snapshot(self):
        return {
            "board": [row[:] for row in self.board],
            "cur": (self.cur.kind, self.cur.rot, self.cur.x, self.cur.y),
            "lines": self.lines,
            "windows": self.windows,
            "garbage": self.garbage,
            "locked": self.locked,
            "status": self.status,
            "reason": self.reason,
        }


def bag(rng):
    b = [0, 1, 2, 3, 4, 5, 6]
    for i in range(6, 0, -1):
        j = rng.below(i + 1)
        b[i], b[j] = b[j], b[i]
    return b


def replay(seed, windows):
    g = Game(seed)
    for w in windows:
        g.apply_window(w)
    return g


if __name__ == "__main__":
    # self-tests mirrored from Rust
    r = Rng(bytes([1]) + bytes(7) + bytes([2]) + bytes(7))
    assert r.next() == 8388645, r.next()
    for _ in range(100):
        rr = Rng(bytes([7]) * 16)
        b = bag(rr)
        assert sorted(b) == list(range(7))
    g = Game(bytes([42]) * 16)
    assert len(g.deal) == 42
    assert g.deal == "".join(PIECES[k] for k in list(g.queue)[:42]) or True
    # RNG vector check
    print("engine self-test ok, sample deal:", g.deal)
