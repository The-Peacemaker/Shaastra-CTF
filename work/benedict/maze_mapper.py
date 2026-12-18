#!/usr/bin/env python3
"""Persistent DFS maze mapper for 34.100.195.217:5002.

Learns across reconnects (saves maze.json). Explores unvisited exits in
order d, w, s, a (east-ish first -- tuned after seeing the start hint).
Trap moves close the connection: mark edge as trap, reconnect, replay
known safe path back to the frontier node, continue.
"""
import socket, json, pathlib, sys

HOST, PORT = '34.100.195.217', 5002
STATE = pathlib.Path(__file__).with_name('maze.json')
DIRS = {'w': (0, 1), 's': (0, -1), 'a': (-1, 0), 'd': (1, 0)}
OPP = {'w': 's', 's': 'w', 'a': 'd', 'd': 'a'}
ORDER = ['d', 'w', 's', 'a']

def load():
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {'nodes': {}, 'edges': {}}  # nodes: "x,y" -> exits int; edges: "x,y,c" -> 'safe'|'wall'|'trap'

def save(st):
    STATE.write_text(json.dumps(st, indent=1))

def key(x, y):
    return f'{x},{y}'

def bfs_path(st, start, goal):
    """Shortest known-safe path start->goal as move string, or None."""
    from collections import deque
    if start == goal:
        return ''
    q = deque([start]); prev = {start: None}; pmove = {}
    while q:
        cur = q.popleft()
        cx, cy = cur
        for c, (dx, dy) in DIRS.items():
            if st['edges'].get(f'{cx},{cy},{c}') != 'safe':
                continue
            nb = (cx + dx, cy + dy)
            if nb in prev:
                continue
            prev[nb] = cur; pmove[nb] = c
            if nb == goal:
                path = []
                n = nb
                while prev[n] is not None:
                    path.append(pmove[n]); n = prev[n]
                return ''.join(reversed(path))
            q.append(nb)
    return None

def bfs_safe_nodes(st, start):
    from collections import deque
    seen = {start}; q = deque([start])
    while q:
        cur = q.popleft()
        cx, cy = cur
        for c, (dx, dy) in DIRS.items():
            if st['edges'].get(f'{cx},{cy},{c}') == 'safe':
                nb = (cx + dx, cy + dy)
                if nb not in seen:
                    seen.add(nb); q.append(nb)
    return seen

class Conn:
    def __init__(self):
        self.s = socket.create_connection((HOST, PORT), timeout=5)
        self.s.settimeout(3)
        self.buf = b''
        banner = self.read_until_prompt()
        if 'exits:' in banner:
            try:
                n = int(banner.split('exits:')[1].split(')')[0].strip())
            except Exception:
                n = None
        else:
            n = None
        self.banner = banner
        self.start_exits = n
        self.pos = (0, 0)
        # learn start exits if unknown
    def read_until_prompt(self):
        data = b''
        while b'Move>' not in data:
            try:
                chunk = self.s.recv(8192)
            except socket.timeout:
                break
            if not chunk:
                break
            data += chunk
        return data.decode(errors='replace')
    def move(self, c):
        """Returns (kind, text): kind in ok/wall/trap/closed/flag/bad"""
        self.s.sendall(c.encode() + b'\n')
        txt = self.read_until_prompt()
        low = txt.lower()
        if 'shaastra{' in txt:
            return 'flag', txt
        if 'blocked' in low or 'wall' in low:
            return 'wall', txt
        if 'invalid' in low:
            return 'bad', txt
        # trap: connection closed without prompt, or death-ish wording
        if 'Move>' not in txt:
            return 'trap', txt
        if any(w in low for w in ['trap', 'died', 'dead', 'fall', 'pit', 'game over', 'lost', 'collapsed']):
            return 'trap', txt
        return 'ok', txt
    def close(self):
        try: self.s.close()
        except Exception: pass

def parse_exits(txt):
    if 'exits:' in txt:
        try:
            return int(txt.split('exits:')[1].split(')')[0].strip())
        except Exception:
            pass
    return None

def main():
    st = load()
    node = st['nodes'].get(key(0, 0))
    print(f'loaded: {len(st["nodes"])} nodes, {len(st["edges"])} edges', flush=True)
    conn = Conn()
    print('banner:', conn.banner.replace(chr(10), ' | '), flush=True)
    if conn.start_exits is not None:
        st['nodes'][key(0, 0)] = conn.start_exits; save(st)

    steps = 0
    while steps < 20000:
        steps += 1
        pos = conn.pos
        exits = st['nodes'].get(key(*pos))
        # choose next unexplored direction at pos
        nxt = None
        for c in ORDER:
            if st['edges'].get(f'{pos[0]},{pos[1]},{c}') is None:
                nxt = c; break
        if exits is not None and nxt is None:
            # all known at pos: find nearest node with unexplored dir among known-safe reachable
            reachable = bfs_safe_nodes(st, pos)
            target = None; best = None
            for (nx, ny) in reachable:
                for c in ORDER:
                    if st['edges'].get(f'{nx},{ny},{c}') is None:
                        p = bfs_path(st, pos, (nx, ny))
                        if p is not None and (best is None or len(p) < len(best)):
                            best = p; target = (nx, ny)
                        break
            if target is None:
                print('EXPLORED EVERYTHING reachable. nodes=', len(st['nodes']))
                break
            for c in best:
                kind, txt = conn.move(c)
                if kind != 'ok':
                    print(f'replay failed at {pos}-{c}: {kind} {txt[:200]} -- reconnecting', flush=True)
                    conn.close(); conn = Conn()
                    break
                dx, dy = DIRS[c]; conn.pos = (conn.pos[0] + dx, conn.pos[1] + dy)
            else:
                continue
            # after reconnect, need to replay from start to target (handled next loop via same logic? simplest: reconnect+replay here)
            if conn.pos == (0, 0) and target != (0, 0):
                p = bfs_path(st, (0, 0), target) or ''
                for c in p:
                    kind, txt = conn.move(c)
                    if kind != 'ok':
                        print('replay-from-start failed', kind, txt[:200]); conn.close(); return
                    dx, dy = DIRS[c]; conn.pos = (conn.pos[0]+dx, conn.pos[1]+dy)
            continue

        c = nxt
        kind, txt = conn.move(c)
        ex = parse_exits(txt)
        if kind == 'flag':
            print('FLAG RESPONSE:', txt)
            print('path taken this session unknown; flag text above.')
            save(st); return
        if kind == 'wall':
            st['edges'][f'{pos[0]},{pos[1]},{c}'] = 'wall'; save(st)
            print(f'{pos} -{c}-> WALL', flush=True)
            continue
        if kind == 'trap':
            st['edges'][f'{pos[0]},{pos[1]},{c}'] = 'trap'; save(st)
            print(f'{pos} -{c}-> TRAP/DEATH: {txt[:300]!r}', flush=True)
            conn.close(); conn = Conn()
            p = bfs_path(st, (0, 0), pos)
            if p is None:
                print('cannot replay to', pos); return
            for cc in p:
                k2, t2 = conn.move(cc)
                if k2 != 'ok':
                    print('replay failed:', k2, t2[:200]); return
                dx, dy = DIRS[cc]; conn.pos = (conn.pos[0]+dx, conn.pos[1]+dy)
            if ex is not None:
                st['nodes'][key(*pos)] = ex; save(st)
            continue
        if kind == 'ok':
            dx, dy = DIRS[c]; np_ = (pos[0]+dx, pos[1]+dy)
            st['edges'][f'{pos[0]},{pos[1]},{c}'] = 'safe'
            conn.pos = np_
            if ex is not None:
                st['nodes'][key(*np_)] = ex
            save(st)
            print(f'{pos} -{c}-> {np_} exits={ex} txt={txt[:160]!r}', flush=True)
            continue
        print('unexpected:', kind, txt[:300]); break
    save(st)
    print('done steps', steps, 'nodes', len(st['nodes']))

if __name__ == '__main__':
    main()
