import socket

HOST = 'localhost'
PORT = 4000

s = socket.socket()
try:
    s.connect((HOST, PORT))
    print('Connected to server')
    s.sendall(b'LOGIN DebugUser\n')
    s.settimeout(5.0)
    try:
        # Keep receiving until we see OK or timeout
        buf = b''
        while True:
            try:
                chunk = s.recv(4096)
            except socket.timeout:
                break
            if not chunk:
                break
            buf += chunk
            if b'OK\n' in buf or b'ERR' in buf:
                break
        print('Raw recv:', repr(buf))
    except socket.timeout:
        print('No response (timeout)')
finally:
    s.close()
    print('Closed')
