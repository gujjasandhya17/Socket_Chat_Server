# Simple TCP Chat Server

A simple TCP chat server implementation using Python's standard library. The server supports multiple clients, user authentication, public and private messaging, and various other features.

## Features

- Multiple client support (10+ concurrent users)
- User authentication with unique usernames
- Public messaging  
- Private messaging (DM)
- Active user listing (WHO command)
- Automatic idle timeout (60 seconds)
- PING/PONG heartbeat
- Configurable port (default: 4000)

## Requirements

- Python 3.6 or higher
- No external dependencies required (uses standard library only)

## Usage

### Starting the Server

```bash
# Start with default settings (port 4000)
python chat_server.py

# Start with custom port
python chat_server.py --port 5000
```

### Connecting to the Server

You can use netcat (nc) or telnet to connect to the server:

```bash
nc localhost 4000
```

### Available Commands

1. Login:

```
LOGIN <username>
```

2. Send public message:

```
MSG <message>
```

3. Send private message:

```
DM <username> <message>
```

4. List active users:

```
WHO
```

5. Check server connection:

```
PING
```

## Example Interaction

Here's an example interaction between two clients:

Client 1:

```
$ nc localhost 4000
LOGIN Naman
OK
MSG hi everyone!
MSG how are you?
```

Client 2:

```
$ nc localhost 4000
LOGIN Yudi
OK
MSG hello Naman!
```

Client 1 sees:

```
MSG Yudi hello Naman!
```

Client 2 sees:

```
MSG Naman hi everyone!
MSG Naman how are you?
```

When Client 1 disconnects:

```
INFO Naman disconnected
```

## Error Handling

- If a username is already taken:

```
ERR username-taken
```

- If idle for more than 60 seconds:

```
INFO idle-timeout
```

## Testing the Server

1. Start the server in one terminal:

```bash
python chat_server.py
```

2. Connect multiple clients using separate terminals:

```bash
nc localhost 4000
```

3. Follow the example interaction above to test different features.

## Note

- The server uses threading to handle multiple clients
- All communication is done via plain text
- Messages are newline-terminated
- The server binds to all interfaces (0.0.0.0) by default

## Implementation Details

The server is implemented using Python's standard library:

- `socket` for network communication
- `threading` for handling multiple clients
- `argparse` for command-line arguments
- Built-in synchronization primitives for thread safety
