"""Advanced Tier: Multi-room TCP Chat Server with SQLite Auth & History."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime
import socket
import threading
from typing import Any, Optional

from advanced.database import ChatDatabase, DEFAULT_DB_PATH, normalize_room_name
from advanced.emoji_utils import replace_shortcodes
from advanced.protocol import recv_packet, send_packet


DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5556
DEFAULT_ROOM = "general"


def current_timestamp() -> str:
    """Return local time formatted as HH:MM."""
    return datetime.now().strftime("%H:%M")


@dataclass
class ClientSession:
    """Tracks an active client TCP connection and its authenticated identity."""

    sock: socket.socket
    address: tuple[str, int]
    send_lock: threading.Lock
    username: Optional[str] = None
    room: Optional[str] = None


class AdvancedChatServer:
    """Multi-threaded socket server supporting auth, multiple rooms, and history."""

    def __init__(
        self,
        host: str = DEFAULT_HOST,
        port: int = DEFAULT_PORT,
        db_path: str = DEFAULT_DB_PATH,
    ) -> None:
        self.host = host
        self.port = port
        self.db = ChatDatabase(db_path)
        self._server_socket: Optional[socket.socket] = None
        self._sessions: dict[socket.socket, ClientSession] = {}
        self._lock = threading.RLock()
        self._running = threading.Event()

    @property
    def bound_port(self) -> int:
        """Return actual bound TCP port (helpful when initialized with port=0)."""
        if self._server_socket is None:
            return self.port
        return int(self._server_socket.getsockname()[1])

    def start(self) -> None:
        """Bind socket and block serving incoming client connections."""
        self._bind_socket()
        print(f"[ADVANCED SERVER] Listening on {self.host}:{self.bound_port}")
        try:
            self._accept_loop()
        finally:
            self.stop()

    def start_in_background(self) -> threading.Thread:
        """Start the accept loop in a daemon thread and return once bound."""
        ready = threading.Event()

        def _runner() -> None:
            self._bind_socket()
            ready.set()
            try:
                self._accept_loop()
            finally:
                self.stop()

        thread = threading.Thread(target=_runner, daemon=True)
        thread.start()
        ready.wait(timeout=5.0)
        return thread

    def _bind_socket(self) -> None:
        self._server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._server_socket.bind((self.host, self.port))
        self._server_socket.listen()
        self._server_socket.settimeout(0.3)
        self._running.set()

    def _accept_loop(self) -> None:
        assert self._server_socket is not None
        while self._running.is_set():
            try:
                client_sock, address = self._server_socket.accept()
            except socket.timeout:
                continue
            except OSError:
                break

            session = ClientSession(
                sock=client_sock,
                address=address,
                send_lock=threading.Lock(),
            )
            with self._lock:
                self._sessions[client_sock] = session

            threading.Thread(
                target=self._handle_client,
                args=(session,),
                daemon=True,
            ).start()

    def stop(self) -> None:
        """Stop accepting connections, disconnect all clients, and close DB."""
        self._running.clear()
        with self._lock:
            sockets = list(self._sessions.keys())
            self._sessions.clear()

        for sock in sockets:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                sock.close()
            except OSError:
                pass

        if self._server_socket is not None:
            try:
                self._server_socket.close()
            except OSError:
                pass
            self._server_socket = None

        self.db.close()

    def _send_to(self, session: ClientSession, payload: dict[str, Any]) -> bool:
        """Thread-safely send one packet to `session`."""
        try:
            with session.send_lock:
                send_packet(session.sock, payload)
            return True
        except OSError:
            return False

    def _broadcast_all(self, payload: dict[str, Any]) -> None:
        """Send `payload` to every authenticated client."""
        with self._lock:
            targets = [s for s in self._sessions.values() if s.username is not None]
        for session in targets:
            self._send_to(session, payload)

    def _broadcast_room(
        self,
        room: str,
        payload: dict[str, Any],
        exclude: Optional[ClientSession] = None,
    ) -> None:
        """Send `payload` to all authenticated clients currently inside `room`."""
        with self._lock:
            targets = [
                s
                for s in self._sessions.values()
                if s.username is not None and s.room == room and s is not exclude
            ]
        for session in targets:
            self._send_to(session, payload)

    def _broadcast_room_users(self, room: str) -> None:
        """Push the current list of online usernames in `room` to room members."""
        with self._lock:
            users = sorted(
                {
                    s.username
                    for s in self._sessions.values()
                    if s.username is not None and s.room == room
                }
            )
        self._broadcast_room(
            room,
            {"type": "room_users", "room": room, "users": users},
        )

    def _is_username_online(self, username: str) -> bool:
        with self._lock:
            return any(
                s.username is not None and s.username.lower() == username.lower()
                for s in self._sessions.values()
            )

    def _handle_client(self, session: ClientSession) -> None:
        """Process packets for one connected client until disconnect."""
        try:
            while self._running.is_set():
                packet = recv_packet(session.sock)
                if packet is None:
                    break
                msg_type = packet.get("type")

                if msg_type == "register":
                    self._handle_register(session, packet)
                elif msg_type == "login":
                    self._handle_login(session, packet)
                elif session.username is None:
                    self._send_to(
                        session,
                        {"type": "error", "message": "Please log in first."},
                    )
                elif msg_type == "create_room":
                    self._handle_create_room(session, packet)
                elif msg_type == "join_room":
                    self._handle_join_room(session, packet)
                elif msg_type == "message":
                    self._handle_message(session, packet)
                elif msg_type == "logout":
                    break
                else:
                    self._send_to(
                        session,
                        {"type": "error", "message": f"Unknown packet type: {msg_type}"},
                    )
        except (OSError, ValueError):
            pass
        finally:
            self._cleanup_session(session)

    def _handle_register(self, session: ClientSession, packet: dict[str, Any]) -> None:
        username = str(packet.get("username", ""))
        password = str(packet.get("password", ""))
        ok, message = self.db.register_user(username, password)
        self._send_to(
            session,
            {
                "type": "auth_result",
                "action": "register",
                "ok": ok,
                "message": message,
                "username": username.strip() if ok else "",
            },
        )

    def _handle_login(self, session: ClientSession, packet: dict[str, Any]) -> None:
        username = str(packet.get("username", ""))
        password = str(packet.get("password", ""))
        ok, message, canonical = self.db.authenticate_user(username, password)
        if not ok:
            self._send_to(
                session,
                {
                    "type": "auth_result",
                    "action": "login",
                    "ok": False,
                    "message": message,
                },
            )
            return

        with self._lock:
            if self._is_username_online(canonical):
                self._send_to(
                    session,
                    {
                        "type": "auth_result",
                        "action": "login",
                        "ok": False,
                        "message": f"User '{canonical}' is already logged in.",
                    },
                )
                return
            session.username = canonical

        rooms = self.db.list_rooms()
        initial_room = DEFAULT_ROOM if DEFAULT_ROOM in rooms else rooms[0]
        self._send_to(
            session,
            {
                "type": "auth_result",
                "action": "login",
                "ok": True,
                "message": message,
                "username": canonical,
                "rooms": rooms,
                "active_room": initial_room,
            },
        )
        self._switch_room(session, initial_room)

    def _handle_create_room(self, session: ClientSession, packet: dict[str, Any]) -> None:
        assert session.username is not None
        raw_room = str(packet.get("room", ""))
        created, message, slug = self.db.create_room(raw_room, session.username)
        if not slug:
            self._send_to(session, {"type": "error", "message": message})
            return

        if created:
            self._broadcast_all({"type": "room_list", "rooms": self.db.list_rooms()})
        self._switch_room(session, slug)

    def _handle_join_room(self, session: ClientSession, packet: dict[str, Any]) -> None:
        raw_room = str(packet.get("room", ""))
        slug = normalize_room_name(raw_room)
        if not slug or not self.db.room_exists(slug):
            self._send_to(
                session,
                {"type": "error", "message": f"Room '#{slug or raw_room}' does not exist."},
            )
            return
        self._switch_room(session, slug)

    def _switch_room(self, session: ClientSession, target_room: str) -> None:
        assert session.username is not None
        with self._lock:
            previous_room = session.room
            if previous_room == target_room:
                history = self.db.get_room_history(target_room)
                self._send_to(
                    session,
                    {"type": "room_history", "room": target_room, "messages": history},
                )
                self._broadcast_room_users(target_room)
                return
            session.room = target_room

        if previous_room:
            self._broadcast_room(
                previous_room,
                {
                    "type": "system",
                    "room": previous_room,
                    "timestamp": current_timestamp(),
                    "content": f"{session.username} left #{previous_room}.",
                },
            )
            self._broadcast_room_users(previous_room)

        history = self.db.get_room_history(target_room)
        self._send_to(
            session,
            {"type": "room_history", "room": target_room, "messages": history},
        )
        self._broadcast_room(
            target_room,
            {
                "type": "system",
                "room": target_room,
                "timestamp": current_timestamp(),
                "content": f"{session.username} joined #{target_room}.",
            },
        )
        self._broadcast_room_users(target_room)

    def _handle_message(self, session: ClientSession, packet: dict[str, Any]) -> None:
        assert session.username is not None
        raw_text = str(packet.get("content", "")).strip()
        if not raw_text:
            return

        room = normalize_room_name(str(packet.get("room") or session.room or DEFAULT_ROOM))
        if not room or not self.db.room_exists(room):
            self._send_to(session, {"type": "error", "message": "Invalid chat room."})
            return

        rendered = replace_shortcodes(raw_text)
        record = self.db.save_message(
            room_name=room,
            sender=session.username,
            content=rendered,
            timestamp=current_timestamp(),
        )
        outgoing = {
            "type": "chat_message",
            "room": record["room"],
            "sender": record["sender"],
            "content": record["content"],
            "timestamp": record["timestamp"],
        }
        self._broadcast_room(room, outgoing)

        # Notify authenticated users who are currently viewing another room
        with self._lock:
            other_room_users = [
                s
                for s in self._sessions.values()
                if s.username is not None and s.room != room
            ]
        notice = {
            "type": "room_notification",
            "room": record["room"],
            "sender": record["sender"],
            "content": record["content"],
            "timestamp": record["timestamp"],
        }
        for other in other_room_users:
            self._send_to(other, notice)

    def _cleanup_session(self, session: ClientSession) -> None:
        with self._lock:
            self._sessions.pop(session.sock, None)
            username = session.username
            room = session.room
            session.username = None
            session.room = None

        try:
            session.sock.close()
        except OSError:
            pass

        if username and room:
            self._broadcast_room(
                room,
                {
                    "type": "system",
                    "room": room,
                    "timestamp": current_timestamp(),
                    "content": f"{username} disconnected from the chat.",
                },
            )
            self._broadcast_room_users(room)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Advanced Multi-Room Chat Server")
    parser.add_argument("--host", default=DEFAULT_HOST, help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Listen port (default: 5556)")
    parser.add_argument("--db", default=DEFAULT_DB_PATH, help="SQLite DB path (default: chat_app.db)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    server = AdvancedChatServer(host=args.host, port=args.port, db_path=args.db)
    try:
        server.start()
    except KeyboardInterrupt:
        print("\n[ADVANCED SERVER] Shutting down...")
        server.stop()


if __name__ == "__main__":
    main()
