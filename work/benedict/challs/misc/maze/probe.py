import socket, sys, time

HOST, PORT = '34.100.195.217', 5002

def recv_all(s, timeout=1.0):
    s.settimeout(timeout)
    data = b''
    try:
        while True:
            chunk = s.recv(4096)
            if not chunk:
                break
            data += chunk
    except socket.timeout:
        pass
    return data.decode(errors='replace')

s = socket.create_connection((HOST, PORT), timeout=5)
print('--- banner ---')
print(recv_all(s, 2))
for mv in sys.argv[1:]:
    print(f'--- send {mv!r} ---')
    s.sendall((mv + '\n').encode())
    print(recv_all(s, 1.5))
s.close()
