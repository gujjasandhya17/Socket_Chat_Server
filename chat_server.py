import socket
import threading
import time
import argparse
import traceback
from typing import Dict, Optional

class ChatServer:
    def __init__(self, host: str = '0.0.0.0', port: int = 4000):
        self.host = host
        self.port = port
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # Map socket -> username
        self.clients: Dict[socket.socket, str] = {}
        self.lock = threading.Lock()
        self.running = True
        
    def start(self):
        """Start the chat server"""
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(10)  # Queue up to 10 connection requests
        # Print PID so users can identify and kill stray server processes if needed
        try:
            import os
            print(f"Server started on {self.host}:{self.port} (pid={os.getpid()})")
        except Exception:
            print(f"Server started on {self.host}:{self.port}")
        
        try:
            while self.running:
                try:
                    client_socket, address = self.server_socket.accept()
                except OSError:
                    break
                print(f"New connection from {address}")
                client_thread = threading.Thread(target=self.handle_client, args=(client_socket,))
                client_thread.daemon = True
                client_thread.start()
        finally:
            try:
                self.server_socket.close()
            except Exception:
                pass
            
    def broadcast(self, message: str, exclude: socket.socket = None):
        """Send message to all connected clients except the sender"""
        # Make a stable list of clients to avoid runtime modification issues
        with self.lock:
            recipients = list(self.clients.keys())

        # Debug/logging
        try:
            print(f"Broadcasting: {message.strip()} to {len(recipients) - (1 if exclude in recipients else 0)} recipients")
        except Exception:
            pass

        for client in recipients:
            if client == exclude:
                continue
            try:
                client.sendall(message.encode())
            except Exception as e:
                # If send fails, remove the client to keep state clean
                try:
                    peer = client.getpeername()
                except Exception:
                    peer = '<unknown>'
                print(f"Removing dead client {peer} due to send error: {e}")
                with self.lock:
                    if client in self.clients:
                        dead_username = self.clients.pop(client)
                        # notify remaining users about this disconnection
                        for c in list(self.clients.keys()):
                            try:
                                c.sendall(f"INFO {dead_username} disconnected\n".encode())
                            except Exception:
                                pass
                try:
                    client.close()
                except Exception:
                    pass

    def recv_line(self, sock: socket.socket) -> str:
        """Read a line (terminated by \n) from socket. Returns stripped line or None on EOF/err."""
        chunks = []
        try:
            while True:
                data = sock.recv(4096)
                if not data:
                    return None
                chunks.append(data)
                if b"\n" in data:
                    break
            raw = b"".join(chunks)
            line, _sep, _rest = raw.partition(b"\n")
            try:
                return line.decode(errors='replace').strip()
            except Exception:
                return line.decode('utf-8', 'replace').strip()
        except Exception as e:
            # Any socket error - treat as disconnected
            print(f"recv_line error: {e}")
            return None

    def handle_client(self, client_socket: socket.socket):
        """Handle individual client connections"""
        try:
            peer = client_socket.getpeername()
            print(f"DEBUG: New client connected from {peer}")
            
            # Wait for LOGIN command with detailed logging
            print(f"DEBUG: Waiting for LOGIN from {peer}")
            data = self.recv_line(client_socket)
            print(f"DEBUG: Received raw data: {data!r}")
            
            if not data:
                print(f"DEBUG: Client {peer} disconnected before LOGIN")
                return
            
            if not data.startswith('LOGIN '):
                print(f"DEBUG: Invalid pre-login command from {peer}: {data!r}")
                try:
                    client_socket.sendall("ERR please-login-first\n".encode())
                except Exception:
                    pass
                return

            username = data[6:].strip()
            print(f"DEBUG: Processing LOGIN for username: {username!r}")
            
            if not username:
                print(f"DEBUG: Empty username from {peer}")
                try:
                    client_socket.sendall("ERR invalid-username\n".encode())
                except Exception:
                    pass
                return
                
            # Check if username is taken and register new user
            with self.lock:
                if username in self.clients.values():
                    print(f"DEBUG: Username {username!r} already taken")
                    try:
                        client_socket.sendall("ERR username-taken\n".encode())
                    except Exception:
                        pass
                    return
                
                # Register the new user
                print(f"DEBUG: Registering {username}")
                self.clients[client_socket] = username
                try:
                    client_socket.sendall("OK\n".encode())
                    print(f"DEBUG: Sent OK to {username}")
                except Exception as e:
                    print(f"ERROR: Failed to send OK to {username}: {e}")
                    if client_socket in self.clients:
                        del self.clients[client_socket]
                    return
            
            print(f"DEBUG: {username} successfully logged in")
            self.broadcast(f"INFO {username} connected\n", client_socket)
            
            # Main message loop
            while True:
                data = self.recv_line(client_socket)
                if not data:
                    print(f"Client {username} disconnected")
                    break

                print(f"Received from {username}: {data}")
                
                if data.startswith('MSG '):
                    message = data[4:]
                    if message:
                        self.broadcast(f"{username}: {message}\n", client_socket)
                    else:
                        try:
                            client_socket.sendall("ERR empty-message\n".encode())
                        except Exception:
                            break
                            
                elif data == 'WHO':
                    with self.lock:
                        user_list = ' '.join(self.clients.values())
                    try:
                        client_socket.sendall(f"OK {user_list}\n".encode())
                    except Exception:
                        break
                        
                elif data.startswith('DM '):
                    parts = data[3:].split(' ', 1)
                    if len(parts) == 2:
                        target_user, message = parts
                        with self.lock:
                            for client, name in list(self.clients.items()):
                                if name == target_user:
                                    try:
                                        client.sendall(f"DM {username} {message}\n".encode())
                                        client_socket.sendall("OK\n".encode())
                                    except Exception:
                                        break
                                    break
                            else:
                                try:
                                    client_socket.sendall("ERR user-not-found\n".encode())
                                except Exception:
                                    break
                    else:
                        try:
                            client_socket.sendall("ERR invalid-dm-format\n".encode())
                        except Exception:
                            break
                            
                else:
                    try:
                        client_socket.sendall("ERR unknown-command\n".encode())
                    except Exception:
                        break
        except Exception as e:
            print(f"ERROR: Initial client setup failed: {e}")
            traceback.print_exc()
            return
        finally:
            # Clean up on disconnect
            try:
                with self.lock:
                    if client_socket in self.clients:
                        username = self.clients[client_socket]
                        del self.clients[client_socket]
                        self.broadcast(f"INFO {username} disconnected\n", exclude=None)
                        print(f"User {username} disconnected")
            except Exception:
                pass
            finally:
                try:
                    client_socket.close()
                except Exception:
                    pass

def main():
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Simple TCP Chat Server')
    parser.add_argument('--port', type=int, default=4000, help='Port to listen on')
    parser.add_argument('--host', type=str, default='0.0.0.0', help='Host to bind to')
    args = parser.parse_args()
    
    # Create and start the server
    server = ChatServer(args.host, args.port)
    try:
        server.start()
    except KeyboardInterrupt:
        print("\nServer shutting down...")
    except Exception as e:
        print(f"Server error: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    main()