import urllib.request, urllib.error, json, base64

BASE = 'http://34.100.195.217:8083'

def req(path, method='GET', data=None, headers=None):
    r = urllib.request.Request(BASE + path, method=method, data=data, headers=headers or {})
    try:
        with urllib.request.urlopen(r, timeout=6) as resp:
            body = resp.read().decode(errors='replace')
            return resp.status, dict(resp.headers), body
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode(errors='replace')
    except Exception as e:
        return None, {}, str(e)

# decode the anonymous session cookie payload (first segment)
s, h, b = req('/')
cookie = h.get('Set-Cookie', '')
print('Set-Cookie:', cookie[:200])
seg = cookie.split('session=')[1].split(';')[0] if 'session=' in cookie else ''
print('cookie:', seg)
parts = seg.split('.')
for p in parts[:2]:
    pad = '=' * (-len(p) % 4)
    try:
        print(' seg:', base64.urlsafe_b64decode(p + pad))
    except Exception as e:
        print(' seg err', e)

paths = ['/', '/api', '/api/', '/robots.txt', '/sitemap.xml', '/.git/HEAD', '/.git/config',
         '/.env', '/admin', '/login', '/console', '/debug', '/flag', '/secret',
         '/api/docs', '/docs', '/openapi.json', '/swagger', '/api/openapi.json',
         '/api/employees', '/employees', '/api/users', '/users', '/api/profile',
         '/profile', '/api/me', '/me', '/health', '/api/health', '/metrics',
         '/api/v1', '/api/v1/employees', '/static/', '/.well-known/security.txt']
for path in paths:
    status, headers, body = req(path)
    snippet = body.replace('\n', ' ')[:180]
    print(f'{status} {path} len={len(body)} :: {snippet}')
