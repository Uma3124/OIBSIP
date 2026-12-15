# Real-Time Python Chat Application

A real-time messaging project implemented in pure Python standard library (`socket`, `threading`, `tkinter`, `sqlite3`, `hashlib`, `json`, `struct`) with **both** tiers included:

1. **Beginner Tier (`beginner/`)** — Two-user command-line chat using raw TCP sockets and threads.
2. **Advanced Tier (`advanced/`)** — Multi-room desktop GUI (`tkinter`) chat app with SQLite authentication, room creation/switching, persistent message history, emoji shortcode rendering, and unfocused-window notifications.

---

## Project Structure

```text
chat application/
├── beginner/
│   ├── __init__.py
│   ├── server.py          # Beginner TCP socket server (localhost:5555)
│   └── client.py          # Beginner CLI socket client
├── advanced/
│   ├── __init__.py
│   ├── protocol.py        # 4-byte length-prefixed JSON framing helpers
│   ├── emoji_utils.py     # Shortcode (:smile:) -> Unicode emoji converter
│   ├── database.py        # SQLite auth (PBKDF2), rooms, and message history
│   ├── server.py          # Multi-room TCP socket server (localhost:5556)
│   └── client_gui.py      # Tkinter desktop chat GUI
├── tests/
│   ├── __init__.py
│   ├── test_beginner.py   # Beginner server integration tests
│   └── test_advanced.py   # Advanced DB, emoji, protocol, server, and GUI tests
└── README.md
```

---

## Beginner Tier (CLI Socket Chat)

### Features
- TCP server listening on `127.0.0.1:5555` (`--host`, `--port`, `--max-clients` flags supported).
- Concurrent send and receive loops using Python `threading`.
- Real-time bidirectional message exchange between two connected clients.
- `[HH:MM]` timestamp prefix on every message (e.g., `[14:35] Alice: Hello`).
- Graceful disconnect handling via `/quit`, `Ctrl+C`, or closed sockets, notifying the other connected client.

### How to Run (Beginner)
Open **three** terminals in this folder:

1. **Start the server:**
   ```bash
   python -m beginner.server
   ```
2. **Start Client 1 (Alice):**
   ```bash
   python -m beginner.client --username Alice
   ```
3. **Start Client 2 (Bob):**
   ```bash
   python -m beginner.client --username Bob
   ```
Type messages in either client terminal and press `Enter`. Type `/quit` to leave cleanly.

---

## Advanced Tier (Tkinter GUI + SQLite)

### Features
- **GUI Chat Window (`tkinter`)**: Clean login/register view and dark-themed chat interface with room sidebar, online user list, and formatted message transcript.
- **User Registration & Login**: Accounts stored in SQLite (`chat_app.db` by default).
- **Multiple Chat Rooms**: Ships with `#general` and `#random`; users can create new named rooms and switch between rooms at any time.
- **Persistent Message History**: Past messages in a room are loaded from SQLite when a user joins or switches to that room.
- **Notifications**:
  - **Unfocused / minimized window**: Unread count in the window title (`(2) PyChat — #general`), system bell, Windows taskbar flash (`FlashWindowEx`), and a corner desktop toast popup.
  - **In-app notifications**: Unread count badges next to room names in the sidebar plus an in-app notification banner when messages arrive in other rooms.
- **Emoji Support**: Common shortcodes (e.g., `:smile:`, `:heart:`, `:rocket:`, `:thumbsup:`, `:fire:`, `:tada:`, `:100:`) are automatically rendered as Unicode emojis, alongside a clickable `😊` emoji picker in the GUI.

### How to Run (Advanced)
Open **three** terminals in this folder:

1. **Start the advanced server:**
   ```bash
   python -m advanced.server
   ```
2. **Launch GUI Client 1:**
   ```bash
   python -m advanced.client_gui
   ```
3. **Launch GUI Client 2:**
   ```bash
   python -m advanced.client_gui
   ```
Register two separate usernames (e.g., `Alice` and `Bob`), create or join rooms, and test notifications by minimizing or clicking outside one window while sending a message from the other.

### Supported Emoji Shortcodes (Sample)
`:smile:` 😄 · `:grin:` 😁 · `:joy:` 😂 · `:wink:` 😉 · `:heart:` ❤️ · `:thumbsup:` 👍 · `:clap:` 👏 · `:fire:` 🔥 · `:rocket:` 🚀 · `:tada:` 🎉 · `:thinking:` 🤔 · `:sunglasses:` 😎 · `:cry:` 😢 · `:coffee:` ☕ · `:100:` 💯 · `:check:` ✅

See `advanced/emoji_utils.py` for the full dictionary.

---

## Security & End-to-End Encryption Transparency

This application is designed as an educational localhost / LAN Python networking project. It is important to be explicit about what **is** protected and what **is not encrypted**:

### What IS Protected
- **Passwords at Rest (`users` table in SQLite)**: Passwords are **never** stored in plaintext. During registration (`advanced/database.py`), each user receives a unique 16-byte random salt (`secrets.token_hex(16)`), and the password is derived using **PBKDF2-HMAC-SHA256** (`120,000` iterations). Login verification uses constant-time comparison (`hmac.compare_digest`).

### What is NOT Encrypted
1. **Transport Layer (No TLS / SSL)**: Both `beginner/` and `advanced/` communicate over plain TCP sockets (`socket.AF_INET`, `socket.SOCK_STREAM`). Registration passwords, login credentials, room names, and chat messages travel in **plaintext** over the socket. Any observer able to sniff network traffic (if run outside `127.0.0.1` on an untrusted network) could read credentials and messages.
2. **Messages at Rest (`messages` table in SQLite)**: Chat messages are stored as **plaintext UTF-8 strings** inside `chat_app.db` so the server can return room history when any user joins a room. Anyone with filesystem read access to `chat_app.db` can inspect all stored chat history.
3. **No End-to-End Encryption (E2EE)**: The server reads, transforms (`:shortcode:` replacement), persists, and relays message contents. Clients do not exchange per-user or per-room cryptographic keys, so the server has full visibility into all messages.

### Hardening Recommendations for Production Use
- Wrap client/server sockets in TLS using Python's `ssl.SSLContext` (`PROTOCOL_TLS_SERVER` / `PROTOCOL_TLS_CLIENT`) with valid certificates to encrypt credentials and messages in transit.
- For true E2EE, encrypt message payloads client-side before sending (e.g., X25519 key agreement + AES-GCM/ChaCha20-Poly1305) so the server only stores and relays ciphertext.
- Restrict database file permissions (`chmod 600 chat_app.db`) or use encrypted storage volumes.

---

## Running Tests

Run the automated test suite (covering both Beginner and Advanced tiers):

```bash
python -m unittest discover -s tests -v
```
