"""Unit and integration tests for Advanced Tier modules and server."""

from __future__ import annotations

import os
import socket
import tempfile
import unittest

from advanced.database import ChatDatabase, normalize_room_name
from advanced.emoji_utils import replace_shortcodes
from advanced.protocol import recv_packet, send_packet
from advanced.server import AdvancedChatServer


class TestEmojiUtils(unittest.TestCase):
    def test_replace_common_shortcodes(self) -> None:
        rendered = replace_shortcodes("Hello :smile: :heart: :rocket: :unknown_code:")
        self.assertEqual(rendered, "Hello 😄 ❤️ 🚀 :unknown_code:")

    def test_case_insensitive_shortcode(self) -> None:
        self.assertEqual(replace_shortcodes(":SMILE: :ThumbsUp:"), "😄 👍")


class TestDatabase(unittest.TestCase):
    def setUp(self) -> None:
        self.db = ChatDatabase(":memory:")

    def tearDown(self) -> None:
        self.db.close()

    def test_register_and_authenticate_user(self) -> None:
        ok, msg = self.db.register_user("Alice", "secret123")
        self.assertTrue(ok, msg)

        # Duplicate blocked (case-insensitive)
        dup_ok, _ = self.db.register_user("alice", "otherpass")
        self.assertFalse(dup_ok)

        # Valid login
        auth_ok, _, canonical = self.db.authenticate_user("alice", "secret123")
        self.assertTrue(auth_ok)
        self.assertEqual(canonical, "Alice")

        # Invalid password rejected
        bad_ok, _, _ = self.db.authenticate_user("Alice", "wrongpass")
        self.assertFalse(bad_ok)

    def test_rooms_and_message_history(self) -> None:
        self.assertIn("general", self.db.list_rooms())
        created, _, slug = self.db.create_room("#Project Alpha", "Alice")
        self.assertTrue(created)
        self.assertEqual(slug, "project-alpha")
        self.assertTrue(self.db.room_exists("project-alpha"))

        self.db.save_message("project-alpha", "Alice", "First message", "14:00")
        self.db.save_message("project-alpha", "Bob", "Second message 😄", "14:01")

        history = self.db.get_room_history("project-alpha")
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["sender"], "Alice")
        self.assertEqual(history[1]["content"], "Second message 😄")

    def test_normalize_room_name(self) -> None:
        self.assertEqual(normalize_room_name(" #Dev Chat! "), "dev-chat")


class TestProtocol(unittest.TestCase):
    def test_packet_round_trip(self) -> None:
        left, right = socket.socketpair()
        try:
            payload = {"type": "chat_message", "content": "Hi 🚀", "count": 3}
            send_packet(left, payload)
            received = recv_packet(right)
            self.assertEqual(received, payload)
        finally:
            left.close()
            right.close()


class TestAdvancedServerIntegration(unittest.TestCase):
    def setUp(self) -> None:
        fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.server = AdvancedChatServer(
            host="127.0.0.1",
            port=0,
            db_path=self.db_path,
        )
        self.server.start_in_background()
        self.port = self.server.bound_port

    def tearDown(self) -> None:
        self.server.stop()
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def _connect(self) -> socket.socket:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3.0)
        sock.connect(("127.0.0.1", self.port))
        return sock

    def _recv_until(self, sock: socket.socket, predicate) -> dict:
        for _ in range(20):
            pkt = recv_packet(sock)
            self.assertIsNotNone(pkt)
            if predicate(pkt):
                return pkt
        self.fail("Did not receive expected packet before limit")

    def test_auth_rooms_history_emoji_and_disconnect(self) -> None:
        alice = self._connect()
        bob = self._connect()
        try:
            # Register and login Alice
            send_packet(alice, {"type": "register", "username": "Alice", "password": "pw12"})
            reg_a = recv_packet(alice)
            self.assertTrue(reg_a["ok"])

            send_packet(alice, {"type": "login", "username": "Alice", "password": "pw12"})
            login_a = recv_packet(alice)
            self.assertTrue(login_a["ok"])
            self.assertEqual(login_a["active_room"], "general")
            self._recv_until(alice, lambda p: p["type"] == "room_history")

            # Register and login Bob
            send_packet(bob, {"type": "register", "username": "Bob", "password": "pw34"})
            self.assertTrue(recv_packet(bob)["ok"])
            send_packet(bob, {"type": "login", "username": "Bob", "password": "pw34"})
            self.assertTrue(recv_packet(bob)["ok"])
            self._recv_until(bob, lambda p: p["type"] == "room_history")

            # Alice creates room #study and posts an emoji message
            send_packet(alice, {"type": "create_room", "room": "study"})
            self._recv_until(alice, lambda p: p["type"] == "room_history")
            send_packet(alice, {"type": "message", "room": "study", "content": "Ready :rocket:"})

            # Bob (still in #general) gets a room_notification for #study
            notice = self._recv_until(bob, lambda p: p["type"] == "room_notification")
            self.assertEqual(notice["room"], "study")
            self.assertEqual(notice["content"], "Ready 🚀")

            # Bob joins #study and receives persisted history
            send_packet(bob, {"type": "join_room", "room": "study"})
            hist = self._recv_until(bob, lambda p: p["type"] == "room_history")
            self.assertEqual(hist["room"], "study")
            self.assertEqual(len(hist["messages"]), 1)
            self.assertEqual(hist["messages"][0]["sender"], "Alice")
            self.assertEqual(hist["messages"][0]["content"], "Ready 🚀")
            self._recv_until(
                bob,
                lambda p: p["type"] == "system" and "Bob joined #study" in p["content"],
            )

            # Alice disconnects -> Bob receives system disconnect notice
            alice.close()
            sys_msg = self._recv_until(
                bob,
                lambda p: p["type"] == "system" and "Alice disconnected" in p["content"],
            )
            self.assertIn("Alice disconnected", sys_msg["content"])
        finally:
            alice.close()
            bob.close()


class TestChatAppGUI(unittest.TestCase):
    def test_gui_packet_rendering_and_unfocused_notification(self) -> None:
        from advanced.client_gui import ChatAppGUI

        gui = ChatAppGUI()
        try:
            gui.root.withdraw()
            gui.notifications_enabled.set(False)  # Avoid spawning a toast popup in tests
            gui._handle_packet(
                {
                    "type": "auth_result",
                    "action": "login",
                    "ok": True,
                    "username": "Alice",
                    "rooms": ["general", "random"],
                    "active_room": "general",
                }
            )
            self.assertEqual(gui.username, "Alice")
            self.assertIsNotNone(gui._chat_frame)
            gui.root.update_idletasks()
            compose = gui.message_entry.master
            compose_bottom = compose.winfo_y() + compose.winfo_height()
            self.assertGreater(gui.message_entry.winfo_height(), 0)
            self.assertLessEqual(compose_bottom, gui.root.winfo_height())

            gui._handle_packet(
                {
                    "type": "room_history",
                    "room": "general",
                    "messages": [
                        {
                            "room": "general",
                            "sender": "Bob",
                            "content": "Welcome 😄",
                            "timestamp": "10:00",
                        }
                    ],
                }
            )
            transcript = gui.chat_text.get("1.0", "end")
            self.assertIn("Welcome 😄", transcript)

            # Simulate unfocused window receiving a message from Bob
            gui.window_focused = False
            gui._handle_packet(
                {
                    "type": "chat_message",
                    "room": "general",
                    "sender": "Bob",
                    "content": "Ping!",
                    "timestamp": "10:05",
                }
            )
            self.assertEqual(gui.unread_total, 1)
            self.assertIn("(1) PyChat", gui.root.title())
        finally:
            gui.root.destroy()


if __name__ == "__main__":
    unittest.main()
