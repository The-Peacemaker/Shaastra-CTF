import socket, re, json, sys, time

HOST, PORT = '34.100.195.217', 5002
DIRS = {'w': (0, -1), 's': (0, 1), 'a': (-1, 0), 'd': (1, 0)}
REV = {'w': 's', 's': 'w', 'a': 'd', 'd': 'a'}


class Conn:
    def __init__(self):
        self.s = socket.create_connection((HOST, PORT), timeout=5)
        self.buf = b''
        self.banner = self.read_prompt()

    def read_prompt(self, timeout=3):
        self.s.settimeout(timeout)
        data = b''
        try:
            while b'Move>' not in data:
                chunk = self.s.recv(4096)
                if not chunk:
                    break
                data += chunk
        except socket.timeout:
            pass
        return data.decode(errors='replace')

    def move(self, ch):
        self.s.sendall((ch + '\n').encode())
        return self.read_prompt(timeout=2)

    def close(self):
        try: self.s.close()
        except Exception: pass


def exits_of(text):
    m = re.search(r'exits:\s*(\d+)', text)
    return int(m.group(1)) if m else None


def flag_in(text):
    m = re.search(r'Shaastra\{[^}]+\}', text)
    return m.group(0) if m else None


def main():
    conn = Conn()
    print('banner:', conn.banner.strip())
    nodes = {}  # coord -> {'exits': int|None, 'dirs': {dir: state}}
    traps = []

    def node(c):
        return nodes.setdefault(c, {'exits': None, 'dirs': {}})

    cur = (0, 0)
    node(cur)['exits'] = exits_of(conn.banner)
    stack = []  # moves from start to cur
    steps = 0

    def replay():
        nonlocal conn
        conn.close()
        conn = Conn()
        node((0, 0))['exits'] = exits_of(conn.banner)
        for mv in stack:
            resp = conn.move(mv)
            f = flag_in(resp)
            if f:
                print('FLAG during replay:', f)
                raise SystemExit(0)
            if 'Moved' not in resp:
                print('REPLAY FAILED at', mv, 'resp:', repr(resp))
                raise SystemExit(1)
        # cur coord remains as tracked

    while steps < 50000:
        steps += 1
        nd = node(cur)
        # choose unknown direction
        nxt = None
        for ch in 'wsad':
            if nd['dirs'].get(ch, 'unknown') == 'unknown':
                nxt = ch
                break
        if nxt is None:
            if not stack:
                print('all explored, no flag. nodes:', len(nodes))
                break
            # backtrack
            back = REV[stack[-1]]
            resp = conn.move(back)
            f = flag_in(resp)
            if f:
                print('FLAG:', f)
                break
            if 'Moved' in resp:
                stack.pop()
                dx, dy = DIRS[back]
                cur = (cur[0] + dx, cur[1] + dy)
                node(cur)['exits'] = exits_of(resp)
            else:
                print('backtrack failed', back, repr(resp)); break
            continue

        resp = conn.move(nxt)
        f = flag_in(resp) or (resp if 'Shaastra' in resp else None)
        if f:
            print('FLAG response:', resp)
            break
        if 'Blocked' in resp:
            nd['dirs'][nxt] = 'wall'
            continue
        if 'Moved' in resp:
            nd['dirs'][nxt] = 'open'
            dx, dy = DIRS[nxt]
            ncur = (cur[0] + dx, cur[1] + dy)
            node(ncur)['dirs'][REV[nxt]] = 'open'
            node(ncur)['exits'] = exits_of(resp)
            stack.append(nxt)
            cur = ncur
            if steps % 50 == 0:
                print(f'steps={steps} cur={cur} nodes={len(nodes)} exits={node(cur)["exits"]} resp={resp.strip()[:60]!r}')
            continue
        # died / connection closed / other
        print(f'DEATH? step={steps} at={cur} dir={nxt} resp={resp!r}')
        nd['dirs'][nxt] = 'trap'
        traps.append((cur, nxt, resp))
        replay()
        # after replay we are back at cur
        continue

    print('final steps', steps, 'nodes', len(nodes), 'cur', cur)
    print('traps:', traps)
    json.dump({'nodes': {f'{x},{y}': v for (x, y), v in nodes.items()}, 'traps': traps, 'path': ''.join(stack)},
              open('maze_map.json', 'w'), indent=1)
    conn.close()


if __name__ == '__main__':
    main()
