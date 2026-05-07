import base64
import hashlib
import json
import logging
import os
import socket
import threading
from datetime import datetime, timezone

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "9000"))
CHAT_KEY = os.getenv("CHAT_KEY", "internship-demo-key-change-me")
LOG_FILE = os.getenv("LOG_FILE", "chat.log")

SALT = b"chat-salt-v1"
NONCE_SIZE = 12


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def derive_key(secret: str) -> bytes:
    return hashlib.scrypt(secret.encode("utf-8"), salt=SALT, n=2**14, r=8, p=1, dklen=32)


AES_KEY = derive_key(CHAT_KEY)
AES = AESGCM(AES_KEY)

clients = {}
clients_lock = threading.Lock()
client_counter = 0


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


def send_encrypted(sock: socket.socket, obj: dict) -> None:
    serialized = json.dumps(obj)
    packet = encrypt_payload(serialized) + "\n"
    sock.sendall(packet.encode("utf-8"))


def broadcast(sender: socket.socket, message_obj: dict) -> None:
    with clients_lock:
        targets = [s for s in clients if s is not sender]

    for target in targets:
        try:
            send_encrypted(target, message_obj)
        except Exception as exc:
            logging.warning("Broadcast failure: %s", exc)


def handle_client(sock: socket.socket, addr: tuple[str, int], client_id: str) -> None:
    logging.info("CONNECT %s from %s:%s", client_id, addr[0], addr[1])

    try:
        send_encrypted(
            sock,
            {
                "type": "system",
                "from": "server",
                "text": f"Welcome {client_id}. Send encrypted messages.",
                "ts": utc_now(),
            },
        )

        buffer = ""
        while True:
            data = sock.recv(4096)
            if not data:
                break

            buffer += data.decode("utf-8", errors="ignore")
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                line = line.strip()
                if not line:
                    continue

                try:
                    decrypted = decrypt_payload(line)
                    inbound = json.loads(decrypted)
                    message_text = str(inbound.get("text", ""))[:1000]
                    message = {
                        "type": "chat",
                        "from": client_id,
                        "text": message_text,
                        "ts": utc_now(),
                    }
                    logging.info("%s: %s", client_id, message_text)
                    broadcast(sock, message)
                except Exception as exc:
                    logging.warning("Invalid encrypted payload from %s: %s", client_id, exc)
    except Exception as exc:
        logging.error("Client error (%s): %s", client_id, exc)
    finally:
        with clients_lock:
            clients.pop(sock, None)
        try:
            sock.close()
        except Exception:
            pass
        logging.info("DISCONNECT %s", client_id)


def main() -> None:
    global client_counter

    logging.basicConfig(
        level=logging.INFO,
        format="[%(asctime)s] %(levelname)s %(message)s",
        handlers=[logging.FileHandler(LOG_FILE), logging.StreamHandler()],
    )

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(20)

    logging.info("Encrypted chat server listening on %s:%s", HOST, PORT)
    logging.info("Logging to %s", LOG_FILE)

    try:
        while True:
            client_sock, client_addr = server.accept()
            with clients_lock:
                client_counter += 1
                client_id = f"client-{client_counter}"
                clients[client_sock] = client_id

            thread = threading.Thread(
                target=handle_client,
                args=(client_sock, client_addr, client_id),
                daemon=True,
            )
            thread.start()
    except KeyboardInterrupt:
        logging.info("Server shutdown requested.")
    finally:
        with clients_lock:
            sockets = list(clients.keys())
            clients.clear()
        for sock in sockets:
            try:
                sock.close()
            except Exception:
                pass
        server.close()


if __name__ == "__main__":
    main()
