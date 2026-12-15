"""Beginner Tier: Multi-threaded TCP Chat Client.

Connects to the beginner chat server over localhost, sends messages typed by
the user, and concurrently prints incoming timestamped messages from the peer.
"""

from __future__ import annotations

import argparse
from datetime import datetime
import socket
import sys
import threading
from typing import Optional


DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5555


def current_timestamp() -> str:
    """Return local time formatted as [HH:MM]."""
    return datetime.now().strftime("[%H:%M]")


class BeginnerChatClient:
    """Command-line TCP socket chat client using separate send/receive threads."""

    def __init__(
        self,
        host: str = DEFAULT_HOST,
        port: int = DEFAULT_PORT,
        username: Optional[str] = None,
    ) -> None:
        self.host = host
        self.port = port
        self.username = username
        self._sock: Optional[socket.socket] = None
        self._running = threading.Event()

    def run(self) -> None:
        """Connect to the server and run interactive send/receive loops."""
        if not self.username:
            self.username = input("Enter your username: ").strip() or "Guest"

        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            self._sock.connect((self.host, self.port))
        except OSError as exc:
            print(f"[CLIENT] Could not connect to {self.host}:{self.port}: {exc}")
            return

        self._running.set()
        self._sock.sendall((self.username + "\n").encode("utf-8"))

        recv_thread = threading.Thread(target=self._receive_loop, daemon=True)
        recv_thread.start()

        try:
            self._send_loop()
        except (KeyboardInterrupt, EOFError):
            self._send_quit()
        finally:
            self.close()
            recv_thread.join(timeout=1.0)

    def _receive_loop(self) -> None:
        """Continuously read incoming messages from the server."""
        assert self._sock is not None
        try:
            reader = self._sock.makefile("r", encoding="utf-8", errors="replace")
            while self._running.is_set():
                line = reader.readline()
                if not line:
                    if self._running.is_set():
                        print(f"\n{current_timestamp()} * Server closed the connection.")
                    break
                print(line.rstrip("\r\n"), flush=True)
        except OSError:
            if self._running.is_set():
                print(f"\n{current_timestamp()} * Disconnected from server.")
        finally:
            self._running.clear()

    def _send_loop(self) -> None:
        """Read lines from stdin and send them to the server."""
        assert self._sock is not None
        while self._running.is_set():
            try:
                text = input()
            except EOFError:
                self._send_quit()
                break

            if not self._running.is_set():
                break

            cleaned = text.strip()
            if not cleaned:
                continue

            if cleaned.lower() == "/quit":
                self._send_quit()
                break

            try:
                self._sock.sendall((text + "\n").encode("utf-8"))
                print(f"{current_timestamp()} {self.username}: {text}", flush=True)
            except OSError:
                print(f"{current_timestamp()} * Failed to send message (disconnected).")
                break

    def _send_quit(self) -> None:
        """Notify the server of an intentional disconnect."""
        if self._sock is not None and self._running.is_set():
            try:
                self._sock.sendall(b"/quit\n")
            except OSError:
                pass
        self._running.clear()

    def close(self) -> None:
        """Close the underlying socket cleanly."""
        self._running.clear()
        if self._sock is not None:
            try:
                self._sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Beginner CLI Socket Chat Client")
    parser.add_argument("--host", default=DEFAULT_HOST, help="Server address (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Server port (default: 5555)")
    parser.add_argument("--username", default=None, help="Display name for chat")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    client = BeginnerChatClient(
        host=args.host,
        port=args.port,
        username=args.username,
    )
    client.run()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
