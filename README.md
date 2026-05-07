# Encrypted TCP Chat (Python Internship Task)

This project implements a client/server chat over TCP with symmetric AES encryption in Python.

## Features

- TCP socket communication with Python `socket`
- AES-256-GCM encryption/decryption on every message
- Pre-shared key handling via `CHAT_KEY` environment variable
- Safe IV/nonce usage: random 12-byte nonce generated per message
- Multi-client concurrency using server threads
- Message and connection logging to `chat.log`

## Requirements

- Python 3.9+ recommended
- `cryptography` package

Install dependency:

```bash
python3 -m pip install cryptography
```

## Run

1. Start server:

```bash
CHAT_KEY="replace-with-strong-shared-secret" python3 server.py
```

2. Start one or more clients (separate terminals):

```bash
CHAT_KEY="replace-with-strong-shared-secret" python3 client.py
```

Use the same `CHAT_KEY` value on server and all clients.

## Quick Helper Script

You can use `run.sh` to avoid repeating environment activation commands.

1. One-time setup:

```bash
./run.sh setup
```

2. Start server:

```bash
CHAT_KEY="replace-with-strong-shared-secret" ./run.sh server
```

3. Start clients in other terminals:

```bash
CHAT_KEY="replace-with-strong-shared-secret" ./run.sh client
```

Optional host/port:

```bash
CHAT_KEY="replace-with-strong-shared-secret" ./run.sh server 127.0.0.1 9000
CHAT_KEY="replace-with-strong-shared-secret" ./run.sh client 127.0.0.1 9000
```

## Optional Environment Variables

- `HOST` (default: `127.0.0.1`)
- `PORT` (default: `9000`)
- `LOG_FILE` (server only, default: `chat.log`)

## Security Notes

- AES-GCM gives confidentiality + integrity (authenticated encryption).
- A fresh random nonce is generated for every encrypted message to prevent nonce reuse.
- The pre-shared secret is expanded to a 32-byte AES key using `hashlib.scrypt`.
- This is a training implementation; production systems should add replay protection, key rotation, and stronger key exchange (for example ECDH).
