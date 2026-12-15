"""Beginner Tier: Multi-threaded TCP Chat Server.

Listens on localhost (127.0.0.1:5555 by default) for incoming client
connections, relays timestamped messages in real time between connected
clients, and notifies remaining clients when someone disconnects.
"""

from __future__ import annotations

import argparse
from datetime import datetime
import socket
import threading
from typing import Optional


DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5555


def current_timestamp() -> str:
    """Return local time formatted as [HH:MM]."""
    return datetime.now().strftime("[%H:%M]")


class BeginnerChatServer:
    """Simple multi-threaded TCP socket server for real-time CLI chat."""

    def __init__(
        self,
        host: str = DEFAULT_HOST,
        port: int = DEFAULT_PORT,
        max_clients: int = 2,
    ) -> None:
        self.host = host
        self.port = port
        self.max_clients = max_clients
        self._server_socket: Optional[socket.socket] = None
        self._clients: dict[socket.socket, str] = {}
        self._lock = threading.Lock()
        self._running = threading.Event()

    @property
    def bound_port(self) -> int:
        """Return the actual bound port (useful when port=0)."""
        if self._server_socket is None:
            return self.port
        return int(self._server_socket.getsockname()[1])

    def start(self) -> None:
        """Bind, listen, and accept incoming client connections."""
        self._server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._server_socket.bind((self.host, self.port))
        self._server_socket.listen()
        self._server_socket.settimeout(0.5)
        self._running.set()

        print(f"[SERVER] Listening on {self.host}:{self.bound_port}")

        try:
            while self._running.is_set():
                try:
                    client_sock, address = self._server_socket.accept()
                except socket.timeout:
                    continue
                except OSError:
                    break

                thread = threading.Thread(
                    target=self._handle_client,
                    args=(client_sock, address),
                    daemon=True,
                )
                thread.start()
        finally:
            self.stop()

    def start_in_background(self) -> threading.Thread:
        """Start the server loop in a daemon thread and wait until bound."""
        ready = threading.Event()

        def _runner() -> None:
            self._server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self._server_socket.bind((self.host, self.port))
            self._server_socket.listen()
            self._server_socket.settimeout(0.2)
            self._running.set()
            ready.set()

            try:
                while self._running.is_set():
                    try:
                        client_sock, address = self._server_socket.accept()
                    except socket.timeout:
                        continue
                    except OSError:
                        break
                    threading.Thread(
                        target=self._handle_client,
                        args=(client_sock, address),
                        daemon=True,
                    ).start()
            finally:
                self.stop()

        thread = threading.Thread(target=_runner, daemon=True)
        thread.start()
        ready.wait(timeout=5.0)
        return thread

    def stop(self) -> None:
        """Close all connected client sockets and stop listening."""
        self._running.clear()
        with self._lock:
            clients = list(self._clients.keys())
            self._clients.clear()

        for sock in clients:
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

    def _broadcast(self, message: str, exclude: Optional[socket.socket] = None) -> None:
        """Send a line-delimited message to all clients except `exclude`."""
        payload = (message + "\n").encode("utf-8")
        dead_sockets: list[socket.socket] = []

        with self._lock:
            targets = [sock for sock in self._clients if sock is not exclude]

        for sock in targets:
            try:
                sock.sendall(payload)
            except OSError:
                dead_sockets.append(sock)

        for sock in dead_sockets:
            self._remove_client(sock)

    def _remove_client(self, client_sock: socket.socket) -> None:
        """Remove a disconnected client and notify remaining clients."""
        username: Optional[str] = None
        with self._lock:
            username = self._clients.pop(client_sock, None)

        try:
            client_sock.close()
        except OSError:
            pass

        if username:
            notice = f"{current_timestamp()} * {username} disconnected from the chat."
            print(f"[SERVER] {notice}")
            self._broadcast(notice)

    def _handle_client(
        self, client_sock: socket.socket, address: tuple[str, int]
    ) -> None:
        """Handle registration, message relay, and graceful disconnect for one client."""
        username: Optional[str] = None
        try:
            reader = client_sock.makefile("r", encoding="utf-8", errors="replace")
            raw_name = reader.readline()
            if not raw_name:
                client_sock.close()
                return

            username = raw_name.strip() or f"User-{address[1]}"

            with self._lock:
                if self.max_clients > 0 and len(self._clients) >= self.max_clients:
                    try:
                        client_sock.sendall(
                            (
                                f"{current_timestamp()} * Server is full "
                                f"(max {self.max_clients} users).\n"
                            ).encode("utf-8")
                        )
                    except OSError:
                        pass
                    client_sock.close()
                    return
                self._clients[client_sock] = username

            welcome = f"{current_timestamp()} * Connected as {username}. Type /quit to exit."
            client_sock.sendall((welcome + "\n").encode("utf-8"))

            join_notice = f"{current_timestamp()} * {username} joined the chat."
            print(f"[SERVER] {join_notice} ({address[0]}:{address[1]})")
            self._broadcast(join_notice, exclude=client_sock)

            while self._running.is_set():
                line = reader.readline()
                if not line:
                    break
                text = line.rstrip("\r\n")
                if not text:
                    continue
                if text.strip().lower() == "/quit":
                    break

                formatted = f"{current_timestamp()} {username}: {text}"
                print(f"[CHAT] {formatted}")
                self._broadcast(formatted, exclude=client_sock)

        except OSError:
            pass
        finally:
            self._remove_client(client_sock)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Beginner CLI Socket Chat Server")
    parser.add_argument("--host", default=DEFAULT_HOST, help="Bind address (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Port to listen on (default: 5555)")
    parser.add_argument(
        "--max-clients",
        type=int,
        default=2,
        help="Maximum concurrent clients (default: 2; use 0 for unlimited)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    server = BeginnerChatServer(
        host=args.host,
        port=args.port,
        max_clients=args.max_clients,
    )
    try:
        server.start()
    except KeyboardInterrupt:
        print("\n[SERVER] Shutting down...")
        server.stop()


if __name__ == "__main__":
    main()
