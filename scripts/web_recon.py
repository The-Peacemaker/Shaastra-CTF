#!/usr/bin/env python3
"""First-look web recon for a CTF target: headers, title, cookies, robots, common files.

Examples:
  python scripts/web_recon.py https://target.ctf
  python scripts/web_recon.py http://target:8080 --probe
  python scripts/web_recon.py https://target.ctf --probe --wordlist words.txt --save artifacts/recon
  python scripts/web_recon.py https://target.ctf -H "X-Forwarded-For: 127.0.0.1" -b "session=abc"

Notes:
  - `--probe` sends a small number of sequential GET requests with a delay (0.15 s default).
  - 404/400 responses are hidden unless --show-all is passed.
  - Redirects are followed, but the redirect chain is printed.
"""
import argparse
import hashlib
import html
import os
import re
import secrets
import sys
import time
import urllib.parse

try:
    import requests
    from requests.exceptions import RequestException
except ImportError:  # pragma: no cover
    requests = None

DEFAULT_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) ShaastraCTF-Recon/1.0'

COMMON_PATHS = [
    'robots.txt', 'sitemap.xml', '.git/HEAD', '.git/config', '.env', '.env.bak',
    '.DS_Store', '.svn/entries', '.hg/requires',
    'backup.zip', 'backup.tar.gz', 'www.zip', 'site.zip', 'src.zip', 'source.zip',
    'index.php.bak', 'index.html.bak', 'index.php~', '.index.php.swp',
    'Dockerfile', 'docker-compose.yml', 'composer.json', 'composer.lock',
    'package.json', 'package-lock.json', 'yarn.lock', 'web.config', '.htaccess',
    'phpinfo.php', 'info.php', 'server-status', 'crossdomain.xml',
    'swagger.json', 'openapi.json', 'api-docs', 'api-docs.json',
    'admin', 'admin/', 'login', 'debug', 'console', 'flag', 'flag.txt', 'flag.php',
    'api', 'api/', 'graphql', 'actuator', 'actuator/env', 'health',
    'README.md', 'README.txt', 'LICENSE',
]


def safe_slug(s: str) -> str:
    s = s.strip('/').replace('/', '_') or 'root'
    return re.sub(r'[^A-Za-z0-9_.-]', '_', s)[:80]


def save_response(save_dir: str, tag: str, resp):
    if not save_dir:
        return
    os.makedirs(save_dir, exist_ok=True)
    base = os.path.join(save_dir, safe_slug(tag))
    try:
        with open(base + '.body', 'wb') as fh:
            fh.write(resp.content)
        with open(base + '.txt', 'w', encoding='utf-8', errors='replace') as fh:
            fh.write(f'URL: {resp.url}\nSTATUS: {resp.status_code}\n')
            for k, v in resp.headers.items():
                fh.write(f'{k}: {v}\n')
    except OSError as exc:
        print(f'warning: could not save {tag}: {exc}', file=sys.stderr)


def get(session, url, timeout, max_bytes=2 * 1024 * 1024):
    resp = session.get(url, timeout=timeout, stream=True, allow_redirects=True)
    chunks = []
    total = 0
    for chunk in resp.iter_content(chunk_size=65536):
        if not chunk:
            continue
        chunks.append(chunk)
        total += len(chunk)
        if total >= max_bytes:
            break
    resp._content = b''.join(chunks)  # noqa: SLF001 - small bounded read
    resp._content_consumed = True  # noqa: SLF001
    return resp


def extract_title(body: bytes):
    try:
        text = body.decode('utf-8', errors='replace')
    except Exception:  # noqa: BLE001
        return None, []
    m = re.search(r'<title[^>]*>(.*?)</title>', text, re.I | re.S)
    title = html.unescape(re.sub(r'\s+', ' ', m.group(1)).strip()) if m else None
    comments = []
    for c in re.findall(r'<!--(.*?)-->', text, re.S):
        c = re.sub(r'\s+', ' ', c).strip()
        if c and c not in comments:
            comments.append(c[:200])
    return title, comments[:10]


def print_headers(resp):
    for k, v in resp.headers.items():
        print(f'  {k}: {v}')


def describe(resp, show_headers=True):
    print(f'  status : {resp.status_code} {resp.reason}')
    print(f'  url    : {resp.url}')
    if resp.history:
        chain = ' -> '.join(f'{h.status_code} {h.url}' for h in resp.history)
        print(f'  chain  : {chain} -> {resp.status_code} {resp.url}')
    print(f'  length : {len(resp.content)} bytes downloaded')
    if show_headers:
        print('  headers:')
        print_headers(resp)


def probe_path(session, base, path, timeout):
    url = base.rstrip('/') + '/' + path.lstrip('/')
    try:
        r = get(session, url, timeout, max_bytes=65536)
    except RequestException as exc:
        return None, exc
    return r, None


def snippet(resp, limit=140):
    raw = resp.content[:limit]
    if raw and all(32 <= b < 127 or b in (9, 10, 13) for b in raw):
        text = raw.decode('ascii', errors='replace')
        text = re.sub(r'\s+', ' ', text).strip()
        return text[:limit]
    return f'<{len(resp.content)} bytes>'


def main(argv=None) -> int:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='backslashreplace')

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('url', help='target base URL (scheme optional)')
    ap.add_argument('--probe', action='store_true', help='probe common sensitive paths')
    ap.add_argument('--wordlist', action='append', default=[], metavar='FILE',
                    help='extra paths (one per line) to probe; implies probing')
    ap.add_argument('--show-all', action='store_true', help='show 404/400 probe responses too')
    ap.add_argument('--delay', type=float, default=0.15, help='delay between probe requests (s)')
    ap.add_argument('--timeout', type=float, default=10.0)
    ap.add_argument('--insecure', action='store_true', help='skip TLS verification')
    ap.add_argument('-H', '--header', action='append', default=[], help='extra header "Name: Value"')
    ap.add_argument('-b', '--cookie', help='raw Cookie header value')
    ap.add_argument('--save', metavar='DIR', help='save responses (body + headers) to DIR')
    ap.add_argument('--no-html', action='store_true', help='skip title/comment extraction')
    args = ap.parse_args(argv)

    if requests is None:
        print('error: requests is not installed (pip install requests)', file=sys.stderr)
        return 2

    url = args.url.strip()
    if not re.match(r'^https?://', url, re.I):
        url = 'http://' + url
    parsed = urllib.parse.urlsplit(url)
    base = f'{parsed.scheme}://{parsed.netloc}'

    session = requests.Session()
    session.headers['User-Agent'] = DEFAULT_UA
    for h in args.header:
        if ':' in h:
            k, v = h.split(':', 1)
            session.headers[k.strip()] = v.strip()
        else:
            print(f'warning: ignoring malformed header {h!r}', file=sys.stderr)
    if args.cookie:
        session.headers['Cookie'] = args.cookie
    if args.insecure:
        requests.packages.urllib3.disable_warnings()  # type: ignore[attr-defined]
        session.verify = False

    # --- base page ---
    print(f'[*] GET {url}')
    try:
        resp = get(session, url, args.timeout)
    except RequestException as exc:
        print(f'error: request failed: {exc}', file=sys.stderr)
        return 1
    describe(resp)
    save_response(args.save, 'base', resp)

    if not args.no_html and resp.content:
        title, comments = extract_title(resp.content)
        if title:
            print(f'  title  : {title}')
        gen = re.search(rb'<meta[^>]+name=["\']generator["\'][^>]+content=["\']([^"\']+)', resp.content, re.I)
        if gen:
            print(f'  generator: {gen.group(1).decode("utf-8", "replace")}')
        if comments:
            print('  comments:')
            for c in comments:
                print(f'    - {c}')
        if 'text' in resp.headers.get('Content-Type', '').lower():
            text = resp.content.decode('utf-8', errors='replace')
            links = []
            for m in re.finditer(r'(?:src|href)=["\']([^"\']{1,200})["\']', text, re.I):
                link = m.group(1)
                if link not in links:
                    links.append(link)
            if links:
                print('  links  :')
                for link in links[:25]:
                    print(f'    - {link}')
                if len(links) > 25:
                    print(f'    ... {len(links) - 25} more')

    # --- robots / sitemap ---
    seen_paths = set()
    for special in ('robots.txt', 'sitemap.xml'):
        seen_paths.add(special)
        try:
            r = get(session, base + '/' + special, args.timeout, max_bytes=256 * 1024)
        except RequestException as exc:
            print(f'[*] /{special}: error {exc}')
            continue
        print(f'[*] /{special} -> {r.status_code} ({len(r.content)} bytes)')
        save_response(args.save, special, r)
        if r.status_code == 200:
            body = r.content[:2000].decode('utf-8', errors='replace')
            lines = body.splitlines()
            for line in lines[:30]:
                print(f'    {line[:160]}')
            if len(lines) > 30:
                print(f'    ... ({len(lines) - 30} more lines)')

    # --- probing ---
    paths = []
    if args.probe:
        paths.extend(COMMON_PATHS)
    for wl in args.wordlist:
        try:
            with open(wl, 'r', encoding='utf-8', errors='ignore') as fh:
                for line in fh:
                    p = line.strip()
                    if p and not p.startswith('#'):
                        paths.append(p)
        except OSError as exc:
            print(f'warning: cannot read wordlist {wl}: {exc}', file=sys.stderr)

    if paths:
        # de-dup, preserve order, skip already fetched
        uniq = []
        for p in paths:
            p = p.lstrip('/')
            if p and p not in uniq and p not in seen_paths:
                uniq.append(p)

        # soft-404 baseline: a random missing path + the base page body
        soft_baselines = set()
        if resp.status_code == 200:
            soft_baselines.add((resp.status_code, hashlib.sha256(resp.content).hexdigest()))
        try:
            r_missing = get(session, f'{base}/.ctf-missing-{secrets.token_hex(4)}', args.timeout, max_bytes=65536)
            soft_baselines.add((r_missing.status_code, hashlib.sha256(r_missing.content).hexdigest()))
        except RequestException:
            pass

        print(f'[*] probing {len(uniq)} path(s) on {base} (delay {args.delay}s)')
        hidden_soft = 0
        for p in uniq:
            r, err = probe_path(session, base, p, args.timeout)
            if err is not None:
                print(f'  ERR   /{p}  ({err.__class__.__name__})')
                continue
            digest = hashlib.sha256(r.content).hexdigest()
            is_soft = (r.status_code, digest) in soft_baselines
            if is_soft and not args.show_all:
                hidden_soft += 1
                continue
            if r.status_code == 404 and not args.show_all:
                continue
            if r.status_code == 400 and not args.show_all:
                continue
            save_response(args.save, 'probe_' + p, r)
            loc = r.headers.get('Location', '')
            extra = f' -> {loc}' if loc else ''
            line = f'  {r.status_code:<3} {len(r.content):>7}  /{p}{extra}'
            if r.status_code == 200:
                snip = snippet(r)
                if snip:
                    line += f'   | {snip}'
            if is_soft:
                line += '   [same as base/404 baseline]'
            print(line)
            if args.delay:
                time.sleep(args.delay)
        if hidden_soft:
            print(f'  ({hidden_soft} response(s) identical to the base page or 404 baseline hidden; use --show-all)')

    if args.save:
        print(f'[*] saved responses under {args.save}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
