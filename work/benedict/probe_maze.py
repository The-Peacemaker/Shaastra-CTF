import socket

def session(moves):
    s = socket.create_connection(('34.100.195.217', 5002), timeout=5)
    s.settimeout(3)
    out = b''
    try:
        out += s.recv(8192)
    except Exception as e:
        out += f'<recv err {e}>'.encode()
    print('BANNER:', out.decode(errors='replace').replace(chr(10), ' | '))
    for m in moves:
        print(f'>>> send {m!r}')
        s.sendall(m.encode() + b'\n')
        resp = b''
        try:
            while True:
                s.settimeout(1.5)
                chunk = s.recv(8192)
                if not chunk:
                    print('  [connection closed]')
                    break
                resp += chunk
                if resp.rstrip().endswith(b'Move>'):
                    break
        except socket.timeout:
            pass
        except Exception as e:
            print('  recv err', e)
        out += resp
        print('  resp:', resp.decode(errors='replace').replace(chr(10), ' | ')[:500])
    s.close()
    return out

print('===== bad char =====')
session(['x'])
print()
print('===== w =====')
session(['w'])
print()
print('===== s (probe, may close) =====')
session(['s'])
