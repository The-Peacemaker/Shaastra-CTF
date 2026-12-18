"""Instrumented Befunge-93 interpreter for torsion.bf analysis."""
import math, random

W, H = 80, 25


def load(src):
    g = [[32] * W for _ in range(H)]
    for y, line in enumerate(src.split('\n')[:H]):
        for x, c in enumerate(line[:W]):
            g[y][x] = ord(c)
    return g


def run_trace(src, inp, maxsteps=10**8, collect=None, trace_steps=None, stop_at=None):
    """Run with instrumentation.
    collect: set of event types to collect ('p','g','~','cmp','read','stack','pcode','branch')
    trace_steps: optional (start,end) to record every step, else no per-step trace.
    Returns dict with out, steps, events, final grid, stack, input_left.
    """
    collect = collect or set()
    g = load(src)
    st = []
    x = y = 0
    dx, dy = 1, 0
    sm = False
    inp = list(inp.encode())
    out = []
    events = []
    pop = lambda: st.pop() if st else 0
    for step in range(maxsteps):
        c = g[y][x]
        if trace_steps and trace_steps[0] <= step <= trace_steps[1]:
            events.append(('step', step, x, y, chr(c) if 32 <= c < 127 else c, list(st[-8:]), dx, dy, sm))
        if sm:
            if c == 34:
                sm = False
            else:
                st.append(c)
        else:
            ch = chr(c) if 0 <= c < 0x110000 else ' '
            if ch.isdigit():
                st.append(c - 48)
            elif ch == '+':
                b, a = pop(), pop(); st.append(a + b)
            elif ch == '-':
                b, a = pop(), pop(); st.append(a - b)
            elif ch == '*':
                b, a = pop(), pop(); st.append(a * b)
            elif ch == '/':
                b, a = pop(), pop(); st.append(int(a / b) if b else 0)
            elif ch == '%':
                b, a = pop(), pop(); st.append(int(math.fmod(a, b)) if b else 0)
            elif ch == '!':
                v = pop(); r = int(v == 0); st.append(r)
                if 'cmp' in collect: events.append(('!', step, x, y, v, r))
            elif ch == '`':
                b, a = pop(), pop(); r = int(a > b); st.append(r)
                if 'cmp' in collect: events.append(('`', step, x, y, a, b, r))
            elif ch in '><^v?':
                if ch == '?':
                    ch = random.choice('><^v')
                dx, dy = {'>': (1, 0), '<': (-1, 0), '^': (0, -1), 'v': (0, 1)}[ch]
            elif ch == '_':
                v = pop(); dx, dy = ((1, 0) if v == 0 else (-1, 0))
                if 'branch' in collect: events.append(('_', step, x, y, v, dx))
            elif ch == '|':
                v = pop(); dx, dy = ((0, 1) if v == 0 else (0, -1))
                if 'branch' in collect: events.append(('|', step, x, y, v, dy))
            elif ch == '"':
                sm = True
            elif ch == ':':
                v = pop(); st += [v, v]
            elif ch == '\\':
                b, a = pop(), pop(); st += [b, a]
            elif ch == '$':
                pop()
            elif ch == '.':
                v = pop(); out.append(str(v) + ' ')
            elif ch == ',':
                v = pop(); out.append(chr(v % 0x110000))
            elif ch == '#':
                x, y = (x + dx) % W, (y + dy) % H
            elif ch == 'g':
                yy, xx = pop(), pop()
                v = g[yy][xx] if 0 <= xx < W and 0 <= yy < H else 0
                st.append(v)
                if 'g' in collect: events.append(('g', step, x, y, xx, yy, v))
            elif ch == 'p':
                yy, xx, v = pop(), pop(), pop()
                old = g[yy][xx] if 0 <= xx < W and 0 <= yy < H else None
                if 0 <= xx < W and 0 <= yy < H:
                    g[yy][xx] = v
                if 'p' in collect: events.append(('p', step, x, y, xx, yy, v, old))
            elif ch == '&':
                s = ''
                while inp and chr(inp[0]).isspace(): inp.pop(0)
                while inp and chr(inp[0]).isdigit(): s += chr(inp.pop(0))
                v = int(s) if s else -1
                st.append(v)
                if '~' in collect: events.append(('&', step, x, y, v))
            elif ch == '~':
                v = inp.pop(0) if inp else -1
                st.append(v)
                if '~' in collect: events.append(('~', step, x, y, v))
            elif ch == '@':
                return dict(out=''.join(out), steps=step, events=events, grid=g, stack=st, input_left=inp)
            if 'stack' in collect and step % 1000 == 0:
                events.append(('stack', step, x, y, list(st[-10:])))
        x, y = (x + dx) % W, (y + dy) % H
    raise RuntimeError('step limit')
