import socket
import threading
import sys
import time
import traceback
import select

def receive_messages(sock):
    """Receive and print messages from the server"""
    while True:
        try:
            data = sock.recv(1024)
            if not data:
                print("\nDisconnected from server")
                return
            message = data.decode()
            # Print without adding extra blank lines
            print(f"\nReceived: {message.strip()}")
            print("Enter message: ", end='', flush=True)
        except:
            print("\nDisconnected from server")
            return

def read_line(sock, timeout=None):
    """Read a single line (ending with '\n') from socket"""
    chunks = []
    start = time.time()
    
    while True:
        if timeout is not None:
            elapsed = time.time() - start
            if elapsed >= timeout:
                return None
            timeout_left = timeout - elapsed
        else:
            timeout_left = None

        try:
            rlist, _, _ = select.select([sock], [], [], timeout_left)
            if not rlist:
                return None

            chunk = sock.recv(1024)
            if not chunk:
                return None
            
            chunks.append(chunk)
            if b'\n' in chunk:
                break
                
        except socket.error as e:
            print(f"Socket error in read_line: {e}")
            return None
            
    data = b''.join(chunks)
    line, _sep, _rest = data.partition(b'\n')
    return line.decode().strip()

def handle_login(sock, username):
    """Handle the LOGIN command and response"""
    try:
        # Send LOGIN command
        login_cmd = f"LOGIN {username}\n"
        print(f"Sending: {login_cmd.strip()}")
        sock.sendall(login_cmd.encode())
        
        # Wait for response
        response = read_line(sock, timeout=10)
        if response is None:
            print("No response from server (timeout)")
            return False
            
        print(f"Server response: {response}")
        
        if response == "OK":
            print("Successfully logged in!")
            return True
        elif response.startswith("ERR "):
            print(f"Login failed: {response[4:]}")
            return False
        else:
            print(f"Unexpected response: {response}")
            return False
            
    except Exception as e:
        print(f"Error during login: {e}")
        return False

def main():
    # Connect to server
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
    try:
        print("Connecting to server...")
        client.connect(('localhost', 4000))
        print("Connected! Please login using 'LOGIN <username>'")
    except ConnectionRefusedError:
        print("Error: Could not connect to server. Is it running?")
        return
    except Exception as e:
        print(f"Connection error: {e}")
        return

    logged_in = False
    receiver_thread = None

    try:
        while True:
            try:
                message = input("Enter message: ")
            except EOFError:
                break

            message = message.strip()
            if not message:
                continue
                
            if message.lower() == 'quit':
                break

            # Handle LOGIN command
            if message.startswith("LOGIN "):
                # Try to send LOGIN; if the server closed the socket, try to reconnect once
                if logged_in:
                    print("Already logged in!")
                    continue
                    
                username = message[6:].strip()
                if not username:
                    print("Username cannot be empty")
                    continue
                    
                if handle_login(client, username):
                    logged_in = True
                    # Start receive thread after successful login
                    receiver_thread = threading.Thread(target=receive_messages, args=(client,))
                    receiver_thread.daemon = True
                    receiver_thread.start()
                continue

            # All other commands require login
            if not logged_in:
                print("You must LOGIN first! Use: LOGIN <username>")
                continue

            # Send the message
            try:
                client.sendall(f"{message}\n".encode())
            except Exception as e:
                print(f"Error sending message: {e}")
                break
    except KeyboardInterrupt:
        print("\nDisconnecting...")
    except Exception as e:
        print(f"\nError: {e}")
    finally:
        try:
            client.close()
        except:
            pass
        print("Disconnected from server")

if __name__ == "__main__":
    main()