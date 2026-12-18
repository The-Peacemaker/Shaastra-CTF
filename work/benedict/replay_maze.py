import socket, json, pathlib
from collections import deque
st = json.loads(pathlib.Path('scratch/maze.json').read_text())
DIRS = {'w': (0, 1), 's': (0, -1), 'a': (-1, 0), 'd': (1, 0)}
def bfs(start, goal):
    q = deque([start]); prev = {start: None}; mv = {}
    while q:
        cur = q.popleft()
        if cur == goal: break
        for c, (dx, dy) in DIRS.items():
            if st['edges'].get(f'{cur[0]},{cur[1]},{c}') != 'safe': continue
            nb = (cur[0]+dx, cur[1]+dy)
            if nb in prev: continue
            prev[nb] = cur; mv[nb] = c; q.append(nb)
    path = []; n = goal
    while prev.get(n) is not None:
        path.append(mv[n]); n = prev[n]
    return ''.join(reversed(path))

# exit cell is one south of (12,-11) (the final 's' that printed the flag)
# In coords: y decreases south. Exit node = (12,-12) reached via 's' from (12,-11), but that edge was recorded trap (flag close).
# Path to (12,-11) via safe edges, then final 's'.
path = bfs((0, 0), (12, -11))
print('safe path to (12,-11):', path, 'len', len(path))
full = path + 's'
print('full move string:', full)

s = socket.create_connection(('34.100.195.217', 5002), timeout=5)
s.settimeout(3)
def read_prompt():
    data = b''
    while b'Move>' not in data:
        try: chunk = s.recv(8192)
        except socket.timeout: break
        if not chunk: break
        data += chunk
    return data.decode(errors='replace')
print('banner:', read_prompt().replace(chr(10), ' | '))
for i, c in enumerate(full):
    s.sendall(c.encode() + b'\n')
    resp = read_prompt()
    print(f'step {i+1}/{len(full)} {c!r}: {resp[:200]!r}')
    if 'Shaastra{' in resp:
        print('FLAG IN RESPONSE:', resp)
        break
s.close()
