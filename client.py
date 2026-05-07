import base64
import hashlib
import json
import os
import socket
import sys
import threading
from datetime import datetime, timezone

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "9000"))
CHAT_KEY = os.getenv("CHAT_KEY", "internship-demo-key-change-me")

SALT = b"chat-salt-v1"
NONCE_SIZE = 12


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def derive_key(secret: str) -> bytes:
    return hashlib.scrypt(secret.encode("utf-8"), salt=SALT, n=2**14, r=8, p=1, dklen=32)


AES_KEY = derive_key(CHAT_KEY)
AES = AESGCM(AES_KEY)


def encrypt_payload(plaintext: str) -> str:
    nonce = os.urandom(NONCE_SIZE)
    encrypted = AES.encrypt(nonce, plaintext.encode("utf-8"), None)
    payload = {
        "nonce": base64.b64encode(nonce).decode("ascii"),
        "data": base64.b64encode(encrypted).decode("ascii"),
    }
    return json.dumps(payload)


def decrypt_payload(payload_str: str) -> str:
    payload = json.loads(payload_str)
    nonce = base64.b64decode(payload["nonce"])
    data = base64.b64decode(payload["data"])
    plaintext = AES.decrypt(nonce, data, None)
    return plaintext.decode("utf-8")


def receive_loop(sock: socket.socket) -> None:
    buffer = ""
    while True:
        try:
            chunk = sock.recv(4096)
            if not chunk:
                print("Disconnected from server.")
                os._exit(0)

            buffer += chunk.decode("utf-8", errors="ignore")
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                line = line.strip()
                if not line:
                    continue
                try:
                    decrypted = decrypt_payload(line)
                    message = json.loads(decrypted)
                    ts = message.get("ts", utc_now())
                    sender = message.get("from", "unknown")
                    text = message.get("text", "")
                    print(f"[{ts}] {sender}: {text}")
                except Exception as exc:
                    print(f"Could not decrypt incoming message: {exc}")
        except Exception as exc:
            print(f"Receive error: {exc}")
            os._exit(1)


def main() -> None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((HOST, PORT))
    print(f"Connected to encrypted chat server at {HOST}:{PORT}")
    print("Type messages and press Enter. Ctrl+C to exit.")

    listener = threading.Thread(target=receive_loop, args=(sock,), daemon=True)
    listener.start()

    try:
        for line in sys.stdin:
            text = line.strip()
            if not text:
                continue
            outbound = json.dumps({"text": text})
            packet = encrypt_payload(outbound) + "\n"
            sock.sendall(packet.encode("utf-8"))
    except KeyboardInterrupt:
        pass
    finally:
        try:
            sock.close()
        except Exception:
            pass


if __name__ == "__main__":
    main()
