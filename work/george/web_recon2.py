import urllib.request, urllib.error, socket, ssl

BASE = 'http://34.100.195.217:8083'
HOST = '34.100.195.217'

def req(path, method='GET', data=None, headers=None, timeout=8):
    r = urllib.request.Request(BASE + path, method=method, data=data, headers=headers or {})
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return resp.status, dict(resp.headers), resp.read().decode(errors='replace')
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode(errors='replace')
    except Exception as e:
        return None, {}, str(e)

# 1) retry timeouts with longer timeout, also HEAD
for p in ['/robots.txt', '/static/', '/static/style.css']:
    for m in ['GET', 'HEAD']:
        s, h, b = req(p, method=m, timeout=12)
        print(m, s, p, 'len', len(b), repr(b[:200]))

# 2) method probes on /
for m in ['POST', 'PUT', 'DELETE', 'PATCH']:
    s, h, b = req('/', method=m)
    print(m, s, 'Allow:', h.get('Allow'), repr(b[:200]))

# 3) raw SSL / port checks (brief)
for port in [8083, 443, 80, 5000, 5001, 5002]:
    try:
        sock = socket.create_connection((HOST, port), timeout=4)
        sock.sendall(b'GET / HTTP/1.0\r\nHost: 34.100.195.217\r\n\r\n')
        sock.settimeout(4)
        data = sock.recv(300).decode(errors='replace').replace('\r', '').replace('\n', ' | ')[:220]
        print(f'port {port}: {data}')
        sock.close()
    except Exception as e:
        print(f'port {port}: {e}')

# 4) https on 8083?
try:
    ctx = ssl._create_unverified_context()
    r = urllib.request.Request(BASE.replace('http://', 'https://') + '/')
    with urllib.request.urlopen(r, context=ctx, timeout=6) as resp:
        print('https 8083:', resp.status, resp.read().decode(errors='replace')[:200])
except Exception as e:
    print('https 8083 err:', e)
