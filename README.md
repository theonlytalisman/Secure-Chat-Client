# 🔒 Secure Multi-Client Chat App

A Python-based multi-client chat application with a Tkinter GUI client and a multithreaded socket server. All traffic between client and server is encrypted using **Fernet (symmetric encryption)**, and chat history is also encrypted at rest on disk.

## ✨ Features

- **Multi-client support** — handles many simultaneous connections using threads
- **End-to-end transit encryption** — every message, login, and event sent over the socket is encrypted with `cryptography.fernet.Fernet`
- **Encryption at rest** — stored chat history (`messages.json`) is encrypted, not plaintext
- **User authentication** — login system backed by SHA-256 hashed passwords (`users.json`)
- **Group chat** — broadcast messages to everyone connected
- **Private messaging** — send a direct message with `@username message`
- **Live typing indicator** — see when someone else is typing
- **Online users list** — updated in real time as clients join/leave
- **Chat history on login** — last 50 messages are sent to a client when they log in
- **GUI client** — built with Tkinter: colored usernames, timestamps, char counter, message counter, clear chat, etc.

## 🗂️ Project Structure

```
.
├── server.py        # Chat server (handles clients, auth, broadcast, storage)
├── client.py         # Tkinter GUI chat client
├── users.json        # Auto-generated: stores username/hashed-password pairs
├── messages.json     # Auto-generated: stores encrypted chat history
└── README.md
```

> `users.json` and `messages.json` are created automatically the first time you run the server.

## ⚙️ Requirements

- Python 3.8+
- [`cryptography`](https://pypi.org/project/cryptography/) package

Install dependencies:

```bash
pip install cryptography
```

> `tkinter` ships with most standard Python installs. On Linux, if it's missing, install it via your package manager, e.g. `sudo apt install python3-tk`.

## 🚀 Getting Started

### 1. Start the server

```bash
python server.py
```

By default the server listens on `127.0.0.1:5555`. On first run it creates `users.json` with three demo accounts:

| Username | Password   |
|----------|------------|
| awad     | awad123    |
| haadi    | haadi456   |
| sohaib   | sohaib789  |

### 2. Start one or more clients

```bash
python client.py
```

In the login window, enter the server address/port (defaults to `127.0.0.1` / `5555`) and log in with one of the demo accounts above (or register a new one).

### 3. Chat!

- Type a message and hit **Enter** / click **Send** to broadcast it to everyone online.
- Send a private message with the format:
  ```
  @username your message here
  ```
- The right-hand panel shows who's currently online.

## 🔐 How the Encryption Works

1. On connection, the server generates a single Fernet key for that session and sends it to the client in the clear (over a local/trusted network — see note below).
2. Every subsequent payload (login credentials, chat messages, typing events, user lists) is JSON-encoded and encrypted with that key before being sent over the socket.
3. Chat messages are also encrypted before being written to `messages.json`, so the stored history isn't plaintext on disk.
4. Passwords are never stored or transmitted in plaintext on disk — they're hashed with SHA-256 in `users.json` (though they do need to be sent once during login, protected only by the transit encryption above).

> ⚠️ **Security note:** This project is intended as a learning/demo exercise, not a production-grade secure messenger. The encryption key exchange has no authentication step (no TLS/certificates), so it's vulnerable to a man-in-the-middle attack on an untrusted network. Don't use this to send anything sensitive over the public internet without hardening it first (e.g. TLS, proper key exchange, per-user keys, bcrypt/argon2 instead of raw SHA-256).

## 🛠️ Possible Improvements

- Replace the shared server-wide key with per-user or per-session keys
- Add TLS for the initial key handshake
- Switch password hashing to `bcrypt` or `argon2` with salting
- Add message delivery receipts / read status
- Persist user list across server restarts
- Dockerize client/server for easier setup

## 📄 License

This project is open source — feel free to use, modify, and learn from it.
