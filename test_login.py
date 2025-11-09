import socket
import time

HOST = 'localhost'
PORT = 4000

s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
try:
    s.connect((HOST, PORT))
    print('Connected to server')
    # Send LOGIN with newline
    s.sendall(b'LOGIN AutomatedTest\n')
    # Wait for response
    s.settimeout(5.0)
    try:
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
        if buf:
            print('Server response:', repr(buf.decode(errors='replace')))
        else:
            print('No response from server (timeout)')
    except Exception as e:
        print('Error while receiving:', e)
finally:
    s.close()
    print('Closed')
