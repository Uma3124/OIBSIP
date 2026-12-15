"""Integration tests for Beginner Tier CLI socket server."""

from __future__ import annotations

import re
import socket
import unittest

from beginner.server import BeginnerChatServer


class TestBeginnerChatServer(unittest.TestCase):
    def setUp(self) -> None:
        self.server = BeginnerChatServer(host="127.0.0.1", port=0, max_clients=2)
        self.server.start_in_background()
        self.port = self.server.bound_port

    def tearDown(self) -> None:
        self.server.stop()

    def _connect_client(self, username: str) -> tuple[socket.socket, object]:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3.0)
        sock.connect(("127.0.0.1", self.port))
        sock.sendall((username + "\n").encode("utf-8"))
        reader = sock.makefile("r", encoding="utf-8", errors="replace")
        return sock, reader

    def test_bidirectional_messages_timestamps_and_disconnect(self) -> None:
        alice_sock, alice_reader = self._connect_client("Alice")
        try:
            welcome_a = alice_reader.readline().strip()
            self.assertIn("Connected as Alice", welcome_a)
            self.assertRegex(welcome_a, r"^\[\d{2}:\d{2}\]")

            bob_sock, bob_reader = self._connect_client("Bob")
            try:
                welcome_b = bob_reader.readline().strip()
                self.assertIn("Connected as Bob", welcome_b)

                join_notice = alice_reader.readline().strip()
                self.assertIn("Bob joined the chat.", join_notice)

                # Alice -> Bob
                alice_sock.sendall(b"Hello Bob!\n")
                msg_for_bob = bob_reader.readline().strip()
                self.assertRegex(
                    msg_for_bob,
                    r"^\[\d{2}:\d{2}\] Alice: Hello Bob!$",
                )

                # Bob -> Alice
                bob_sock.sendall(b"Hi Alice!\n")
                msg_for_alice = alice_reader.readline().strip()
                self.assertRegex(
                    msg_for_alice,
                    r"^\[\d{2}:\d{2}\] Bob: Hi Alice!$",
                )

                # Graceful disconnect notification
                alice_sock.sendall(b"/quit\n")
                disconnect_notice = bob_reader.readline().strip()
                self.assertRegex(
                    disconnect_notice,
                    r"^\[\d{2}:\d{2}\] \* Alice disconnected from the chat\.$",
                )
            finally:
                bob_sock.close()
        finally:
            alice_sock.close()

    def test_max_two_clients_enforced(self) -> None:
        c1, r1 = self._connect_client("User1")
        c2, r2 = self._connect_client("User2")
        c3, r3 = self._connect_client("User3")
        try:
            r1.readline()
            r2.readline()
            rejection = r3.readline().strip()
            self.assertIn("Server is full", rejection)
        finally:
            c1.close()
            c2.close()
            c3.close()


if __name__ == "__main__":
    unittest.main()
