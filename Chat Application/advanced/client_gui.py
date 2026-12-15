"""Advanced Tier: Tkinter GUI Chat Client.

Features:
- User registration and login against SQLite-backed server
- Multiple named chat rooms (create and switch/join rooms)
- Automatic loading of past room messages on join
- Common emoji shortcode support + interactive emoji picker
- Unfocused-window desktop toast, taskbar flash, bell, and unread title badge
- In-app banner notifications for activity in other rooms
"""

from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
import queue
import socket
import sys
import threading
import tkinter as tk
from tkinter import messagebox
from typing import Any, Optional

from advanced.database import normalize_room_name
from advanced.emoji_utils import QUICK_EMOJIS
from advanced.protocol import recv_packet, send_packet


DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5556

BG_DARK = "#1e1f29"
BG_SIDEBAR = "#252736"
BG_PANEL = "#2b2d3e"
BG_INPUT = "#34374c"
FG_TEXT = "#f1f3f8"
FG_MUTED = "#9aa0b8"
ACCENT = "#5b8def"
ACCENT_HOVER = "#4778db"
SUCCESS = "#4cd98e"
WARNING = "#f5b942"
ERROR_COLOR = "#ff6b6b"
SELF_COLOR = "#6ec1ff"
OTHER_COLOR = "#a6e3a1"


def _flash_windows_taskbar(hwnd: int) -> None:
    """Flash the Windows taskbar button once when the chat window is unfocused."""
    if sys.platform != "win32" or hwnd <= 0:
        return
    try:
        class FLASHWINFO(ctypes.Structure):
            _fields_ = [
                ("cbSize", wintypes.UINT),
                ("hwnd", wintypes.HWND),
                ("dwFlags", wintypes.DWORD),
                ("uCount", wintypes.UINT),
                ("dwTimeout", wintypes.DWORD),
            ]

        # FLASHW_ALL (0x03) | FLASHW_TIMERNOFG (0x0C)
        info = FLASHWINFO(
            cbSize=ctypes.sizeof(FLASHWINFO),
            hwnd=hwnd,
            dwFlags=0x03 | 0x0C,
            uCount=3,
            dwTimeout=0,
        )
        ctypes.windll.user32.FlashWindowEx(ctypes.byref(info))
    except Exception:
        pass


class ChatAppGUI:
    """Tkinter desktop chat application client."""

    def __init__(
        self,
        host: str = DEFAULT_HOST,
        port: int = DEFAULT_PORT,
    ) -> None:
        self.default_host = host
        self.default_port = port

        self.root = tk.Tk()
        self.root.title("PyChat — Login")
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        win_w = min(880, max(640, screen_w - 80))
        win_h = min(560, max(440, screen_h - 120))
        self.root.geometry(f"{win_w}x{win_h}")
        self.root.minsize(600, 400)
        self.root.configure(bg=BG_DARK)

        self._sock: Optional[socket.socket] = None
        self._send_lock = threading.Lock()
        self._recv_thread: Optional[threading.Thread] = None
        self._incoming: queue.Queue[dict[str, Any]] = queue.Queue()
        self._connected = False
        self._pending_auto_login: Optional[tuple[str, str]] = None

        self.username: Optional[str] = None
        self.active_room: str = "general"
        self.rooms: list[str] = []
        self.unread_by_room: dict[str, int] = {}
        self.unread_total = 0
        self.window_focused = True
        self.notifications_enabled = tk.BooleanVar(value=True)

        self._toast_window: Optional[tk.Toplevel] = None
        self._emoji_popup: Optional[tk.Toplevel] = None
        self._banner_job: Optional[str] = None

        self._auth_frame: Optional[tk.Frame] = None
        self._chat_frame: Optional[tk.Frame] = None

        self.root.bind("<FocusIn>", self._on_focus_in)
        self.root.bind("<FocusOut>", self._on_focus_out)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_auth_screen()
        self.root.after(50, self._poll_queue)

    def run(self) -> None:
        """Start the Tkinter event loop."""
        self.root.mainloop()

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------

    def _build_auth_screen(self) -> None:
        if self._chat_frame is not None:
            self._chat_frame.destroy()
            self._chat_frame = None

        self.root.title("PyChat — Login")
        self._auth_frame = tk.Frame(self.root, bg=BG_DARK)
        self._auth_frame.pack(fill=tk.BOTH, expand=True)

        card = tk.Frame(self._auth_frame, bg=BG_PANEL, padx=32, pady=28)
        card.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

        tk.Label(
            card,
            text="PyChat",
            font=("Segoe UI", 22, "bold"),
            bg=BG_PANEL,
            fg=FG_TEXT,
        ).pack(anchor="w")
        tk.Label(
            card,
            text="Sign in or create an account to join chat rooms",
            font=("Segoe UI", 10),
            bg=BG_PANEL,
            fg=FG_MUTED,
        ).pack(anchor="w", pady=(2, 16))

        server_row = tk.Frame(card, bg=BG_PANEL)
        server_row.pack(fill=tk.X, pady=(0, 10))

        tk.Label(
            server_row, text="Host", font=("Segoe UI", 9), bg=BG_PANEL, fg=FG_MUTED
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            server_row, text="Port", font=("Segoe UI", 9), bg=BG_PANEL, fg=FG_MUTED
        ).grid(row=0, column=1, sticky="w", padx=(10, 0))

        self.host_var = tk.StringVar(value=self.default_host)
        self.port_var = tk.StringVar(value=str(self.default_port))

        tk.Entry(
            server_row,
            textvariable=self.host_var,
            width=22,
            bg=BG_INPUT,
            fg=FG_TEXT,
            insertbackground=FG_TEXT,
            relief=tk.FLAT,
            font=("Segoe UI", 10),
        ).grid(row=1, column=0, ipady=6, sticky="ew")
        tk.Entry(
            server_row,
            textvariable=self.port_var,
            width=8,
            bg=BG_INPUT,
            fg=FG_TEXT,
            insertbackground=FG_TEXT,
            relief=tk.FLAT,
            font=("Segoe UI", 10),
        ).grid(row=1, column=1, ipady=6, padx=(10, 0), sticky="ew")

        tk.Label(
            card, text="Username", font=("Segoe UI", 9), bg=BG_PANEL, fg=FG_MUTED
        ).pack(anchor="w", pady=(6, 2))
        self.user_var = tk.StringVar()
        user_entry = tk.Entry(
            card,
            textvariable=self.user_var,
            width=32,
            bg=BG_INPUT,
            fg=FG_TEXT,
            insertbackground=FG_TEXT,
            relief=tk.FLAT,
            font=("Segoe UI", 11),
        )
        user_entry.pack(fill=tk.X, ipady=6)

        tk.Label(
            card, text="Password", font=("Segoe UI", 9), bg=BG_PANEL, fg=FG_MUTED
        ).pack(anchor="w", pady=(10, 2))
        self.pass_var = tk.StringVar()
        pass_entry = tk.Entry(
            card,
            textvariable=self.pass_var,
            show="*",
            width=32,
            bg=BG_INPUT,
            fg=FG_TEXT,
            insertbackground=FG_TEXT,
            relief=tk.FLAT,
            font=("Segoe UI", 11),
        )
        pass_entry.pack(fill=tk.X, ipady=6)
        pass_entry.bind("<Return>", lambda _e: self._submit_auth("login"))

        self.auth_status_var = tk.StringVar(value="")
        self.auth_status_label = tk.Label(
            card,
            textvariable=self.auth_status_var,
            font=("Segoe UI", 9),
            bg=BG_PANEL,
            fg=ERROR_COLOR,
            wraplength=280,
            justify=tk.LEFT,
        )
        self.auth_status_label.pack(anchor="w", pady=(10, 6))

        btn_row = tk.Frame(card, bg=BG_PANEL)
        btn_row.pack(fill=tk.X, pady=(6, 0))

        tk.Button(
            btn_row,
            text="Login",
            command=lambda: self._submit_auth("login"),
            bg=ACCENT,
            fg="#ffffff",
            activebackground=ACCENT_HOVER,
            activeforeground="#ffffff",
            relief=tk.FLAT,
            font=("Segoe UI", 10, "bold"),
            padx=18,
            pady=7,
            cursor="hand2",
        ).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 6))

        tk.Button(
            btn_row,
            text="Register",
            command=lambda: self._submit_auth("register"),
            bg=BG_INPUT,
            fg=FG_TEXT,
            activebackground="#434761",
            activeforeground=FG_TEXT,
            relief=tk.FLAT,
            font=("Segoe UI", 10),
            padx=18,
            pady=7,
            cursor="hand2",
        ).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(6, 0))

        user_entry.focus_set()

    def _build_chat_screen(self) -> None:
        if self._auth_frame is not None:
            self._auth_frame.destroy()
            self._auth_frame = None

        self._chat_frame = tk.Frame(self.root, bg=BG_DARK)
        self._chat_frame.pack(fill=tk.BOTH, expand=True)

        # Left Sidebar
        sidebar = tk.Frame(self._chat_frame, bg=BG_SIDEBAR, width=230)
        sidebar.pack(side=tk.LEFT, fill=tk.Y)
        sidebar.pack_propagate(False)

        user_bar = tk.Frame(sidebar, bg="#1b1c26", padx=12, pady=12)
        user_bar.pack(fill=tk.X)
        tk.Label(
            user_bar,
            text=f"● {self.username}",
            font=("Segoe UI", 11, "bold"),
            bg="#1b1c26",
            fg=SUCCESS,
        ).pack(side=tk.LEFT)
        tk.Button(
            user_bar,
            text="Logout",
            command=self._logout,
            bg=BG_INPUT,
            fg=FG_TEXT,
            relief=tk.FLAT,
            font=("Segoe UI", 8),
            padx=8,
            pady=2,
            cursor="hand2",
        ).pack(side=tk.RIGHT)

        tk.Label(
            sidebar,
            text="CHAT ROOMS",
            font=("Segoe UI", 9, "bold"),
            bg=BG_SIDEBAR,
            fg=FG_MUTED,
        ).pack(anchor="w", padx=12, pady=(12, 4))

        self.room_listbox = tk.Listbox(
            sidebar,
            bg=BG_SIDEBAR,
            fg=FG_TEXT,
            selectbackground=ACCENT,
            selectforeground="#ffffff",
            relief=tk.FLAT,
            highlightthickness=0,
            font=("Segoe UI", 10),
            height=6,
            activestyle="none",
        )
        self.room_listbox.pack(fill=tk.X, padx=8)
        self.room_listbox.bind("<<ListboxSelect>>", self._on_room_selected)

        create_row = tk.Frame(sidebar, bg=BG_SIDEBAR)
        create_row.pack(fill=tk.X, padx=10, pady=(8, 10))
        self.new_room_var = tk.StringVar()
        room_entry = tk.Entry(
            create_row,
            textvariable=self.new_room_var,
            bg=BG_INPUT,
            fg=FG_TEXT,
            insertbackground=FG_TEXT,
            relief=tk.FLAT,
            font=("Segoe UI", 9),
        )
        room_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=5)
        room_entry.bind("<Return>", lambda _e: self._create_room())
        tk.Button(
            create_row,
            text="+ Room",
            command=self._create_room,
            bg=ACCENT,
            fg="#ffffff",
            relief=tk.FLAT,
            font=("Segoe UI", 9, "bold"),
            padx=8,
            pady=4,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=(6, 0))

        tk.Label(
            sidebar,
            text="ONLINE IN ROOM",
            font=("Segoe UI", 9, "bold"),
            bg=BG_SIDEBAR,
            fg=FG_MUTED,
        ).pack(anchor="w", padx=12, pady=(6, 4))

        self.users_listbox = tk.Listbox(
            sidebar,
            bg=BG_SIDEBAR,
            fg=FG_MUTED,
            relief=tk.FLAT,
            highlightthickness=0,
            font=("Segoe UI", 9),
            height=4,
            activestyle="none",
        )
        self.users_listbox.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 10))

        # Main Right Area
        main_area = tk.Frame(self._chat_frame, bg=BG_DARK)
        main_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        header = tk.Frame(main_area, bg=BG_PANEL, padx=16, pady=10)
        header.pack(side=tk.TOP, fill=tk.X)

        self.room_title_var = tk.StringVar(value=f"#{self.active_room}")
        tk.Label(
            header,
            textvariable=self.room_title_var,
            font=("Segoe UI", 14, "bold"),
            bg=BG_PANEL,
            fg=FG_TEXT,
        ).pack(side=tk.LEFT)

        tk.Checkbutton(
            header,
            text="Desktop Alerts",
            variable=self.notifications_enabled,
            bg=BG_PANEL,
            fg=FG_MUTED,
            selectcolor=BG_INPUT,
            activebackground=BG_PANEL,
            activeforeground=FG_TEXT,
            font=("Segoe UI", 9),
            relief=tk.FLAT,
        ).pack(side=tk.RIGHT)

        # In-app notification banner (for messages in other rooms or notices)
        self.banner_frame = tk.Frame(main_area, bg="#364266", padx=12, pady=6)
        self.banner_var = tk.StringVar(value="")
        self.banner_label = tk.Label(
            self.banner_frame,
            textvariable=self.banner_var,
            bg="#364266",
            fg="#ffffff",
            font=("Segoe UI", 9, "bold"),
            anchor="w",
        )
        self.banner_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Pack compose bar FIRST at BOTTOM so it is never pushed off-screen
        compose = tk.Frame(main_area, bg=BG_PANEL, padx=12, pady=10)
        compose.pack(side=tk.BOTTOM, fill=tk.X, padx=12, pady=(0, 12))

        tk.Button(
            compose,
            text="😊",
            command=self._toggle_emoji_picker,
            bg=BG_INPUT,
            fg=FG_TEXT,
            relief=tk.FLAT,
            font=("Segoe UI", 11),
            padx=8,
            pady=3,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=(0, 8))

        self.message_var = tk.StringVar()
        self.message_entry = tk.Entry(
            compose,
            textvariable=self.message_var,
            bg=BG_INPUT,
            fg=FG_TEXT,
            insertbackground=FG_TEXT,
            relief=tk.FLAT,
            font=("Segoe UI", 11),
        )
        self.message_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=7)
        self.message_entry.bind("<Return>", lambda _e: self._send_message())
        self.message_entry.focus_set()

        tk.Button(
            compose,
            text="Send",
            command=self._send_message,
            bg=ACCENT,
            fg="#ffffff",
            activebackground=ACCENT_HOVER,
            activeforeground="#ffffff",
            relief=tk.FLAT,
            font=("Segoe UI", 10, "bold"),
            padx=16,
            pady=6,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=(8, 0))

        # Chat transcript display fills remaining space between header and compose
        text_wrap = tk.Frame(main_area, bg=BG_DARK)
        text_wrap.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=12, pady=(10, 6))

        self.chat_text = tk.Text(
            text_wrap,
            bg=BG_DARK,
            fg=FG_TEXT,
            font=("Segoe UI", 10),
            wrap=tk.WORD,
            height=8,
            state=tk.DISABLED,
            relief=tk.FLAT,
            padx=8,
            pady=8,
            spacing3=4,
        )
        scrollbar = tk.Scrollbar(text_wrap, command=self.chat_text.yview)
        self.chat_text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.chat_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.chat_text.tag_configure("timestamp", foreground=FG_MUTED, font=("Consolas", 9))
        self.chat_text.tag_configure("self_sender", foreground=SELF_COLOR, font=("Segoe UI", 10, "bold"))
        self.chat_text.tag_configure("other_sender", foreground=OTHER_COLOR, font=("Segoe UI", 10, "bold"))
        self.chat_text.tag_configure("system", foreground=FG_MUTED, font=("Segoe UI", 9, "italic"))
        self.chat_text.tag_configure("body", foreground=FG_TEXT, font=("Segoe UI", 10))

        self._refresh_room_list()
        self._update_window_title()

    # ------------------------------------------------------------------
    # Networking
    # ------------------------------------------------------------------

    def _connect_if_needed(self) -> bool:
        if self._connected and self._sock is not None:
            return True

        host = self.host_var.get().strip() or DEFAULT_HOST
        try:
            port = int(self.port_var.get().strip())
        except ValueError:
            self._set_auth_status("Port must be a valid integer.", error=True)
            return False

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.connect((host, port))
        except OSError as exc:
            sock.close()
            self._set_auth_status(f"Connection failed ({host}:{port}): {exc}", error=True)
            return False

        self._sock = sock
        self._connected = True
        self._recv_thread = threading.Thread(target=self._receive_loop, daemon=True)
        self._recv_thread.start()
        return True

    def _send_packet(self, payload: dict[str, Any]) -> bool:
        if not self._connected or self._sock is None:
            return False
        try:
            with self._send_lock:
                send_packet(self._sock, payload)
            return True
        except OSError:
            self._incoming.put({"type": "_disconnected"})
            return False

    def _receive_loop(self) -> None:
        assert self._sock is not None
        try:
            while self._connected:
                packet = recv_packet(self._sock)
                if packet is None:
                    break
                self._incoming.put(packet)
        except (OSError, ValueError):
            pass
        finally:
            self._incoming.put({"type": "_disconnected"})

    def _disconnect_socket(self) -> None:
        self._connected = False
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

    # ------------------------------------------------------------------
    # Actions & Event Handlers
    # ------------------------------------------------------------------

    def _set_auth_status(self, text: str, error: bool = False) -> None:
        if self._auth_frame is None:
            return
        self.auth_status_label.configure(fg=ERROR_COLOR if error else SUCCESS)
        self.auth_status_var.set(text)

    def _submit_auth(self, action: str) -> None:
        username = self.user_var.get().strip()
        password = self.pass_var.get()
        if not username or not password:
            self._set_auth_status("Please enter both username and password.", error=True)
            return

        if not self._connect_if_needed():
            return

        self._set_auth_status(
            "Creating account..." if action == "register" else "Signing in...",
            error=False,
        )
        if action == "register":
            self._pending_auto_login = (username, password)
        else:
            self._pending_auto_login = None

        self._send_packet(
            {"type": action, "username": username, "password": password}
        )

    def _logout(self) -> None:
        self._send_packet({"type": "logout"})
        self._disconnect_socket()
        self.username = None
        self.rooms = []
        self.unread_by_room.clear()
        self.unread_total = 0
        self._build_auth_screen()

    def _on_room_selected(self, _event: tk.Event[Any]) -> None:
        selection = self.room_listbox.curselection()
        if not selection:
            return
        idx = int(selection[0])
        if idx < 0 or idx >= len(self.rooms):
            return
        target = self.rooms[idx]
        if target != self.active_room:
            self._send_packet({"type": "join_room", "room": target})

    def _create_room(self) -> None:
        raw = self.new_room_var.get().strip()
        slug = normalize_room_name(raw)
        if not slug:
            messagebox.showwarning("Invalid Room", "Enter a valid room name (letters/numbers).")
            return
        self.new_room_var.set("")
        self._send_packet({"type": "create_room", "room": slug})

    def _send_message(self) -> None:
        text = self.message_var.get().strip()
        if not text:
            return
        self.message_var.set("")
        self._send_packet(
            {"type": "message", "room": self.active_room, "content": text}
        )

    def _toggle_emoji_picker(self) -> None:
        if self._emoji_popup is not None and self._emoji_popup.winfo_exists():
            self._emoji_popup.destroy()
            self._emoji_popup = None
            return

        popup = tk.Toplevel(self.root)
        popup.title("Emojis")
        popup.configure(bg=BG_PANEL)
        popup.resizable(False, False)
        popup.transient(self.root)

        x = self.root.winfo_rootx() + 240
        y = self.root.winfo_rooty() + max(100, self.root.winfo_height() - 230)
        popup.geometry(f"+{x}+{y}")

        for idx, (code, char) in enumerate(QUICK_EMOJIS):
            r, c = divmod(idx, 4)
            btn = tk.Button(
                popup,
                text=f"{char}",
                command=lambda sc=code: self._insert_emoji_shortcode(sc),
                bg=BG_INPUT,
                fg=FG_TEXT,
                relief=tk.FLAT,
                font=("Segoe UI", 13),
                width=3,
                pady=2,
                cursor="hand2",
            )
            btn.grid(row=r, column=c, padx=3, pady=3)

        self._emoji_popup = popup

    def _insert_emoji_shortcode(self, shortcode: str) -> None:
        current = self.message_var.get()
        spacer = " " if current and not current.endswith(" ") else ""
        self.message_var.set(f"{current}{spacer}{shortcode} ")
        self.message_entry.icursor(tk.END)
        self.message_entry.focus_set()
        if self._emoji_popup is not None and self._emoji_popup.winfo_exists():
            self._emoji_popup.destroy()
            self._emoji_popup = None

    # ------------------------------------------------------------------
    # Packet Dispatch & Rendering
    # ------------------------------------------------------------------

    def _poll_queue(self) -> None:
        while True:
            try:
                packet = self._incoming.get_nowait()
            except queue.Empty:
                break
            self._handle_packet(packet)
        self.root.after(50, self._poll_queue)

    def _handle_packet(self, packet: dict[str, Any]) -> None:
        ptype = packet.get("type")

        if ptype == "_disconnected":
            if self._connected:
                self._disconnect_socket()
                if self._chat_frame is not None:
                    self._append_system(
                        "",
                        "Connection to server lost. Please log in again.",
                    )
                    messagebox.showwarning(
                        "Disconnected",
                        "Disconnected from chat server.",
                    )
                    self._build_auth_screen()
                else:
                    self._set_auth_status("Disconnected from server.", error=True)
            return

        if ptype == "auth_result":
            action = packet.get("action")
            ok = bool(packet.get("ok"))
            msg = str(packet.get("message", ""))
            if action == "register":
                if ok and self._pending_auto_login:
                    uname, pwd = self._pending_auto_login
                    self._pending_auto_login = None
                    self._set_auth_status("Registered! Logging in...", error=False)
                    self._send_packet({"type": "login", "username": uname, "password": pwd})
                else:
                    self._pending_auto_login = None
                    self._set_auth_status(msg, error=not ok)
            elif action == "login":
                if not ok:
                    self._set_auth_status(msg, error=True)
                    return
                self.username = str(packet.get("username", ""))
                self.rooms = list(packet.get("rooms", ["general"]))
                self.active_room = str(packet.get("active_room", "general"))
                self._build_chat_screen()
            return

        if ptype == "room_list":
            self.rooms = list(packet.get("rooms", []))
            self._refresh_room_list()
            return

        if ptype == "room_history":
            room = str(packet.get("room", "general"))
            self.active_room = room
            self.unread_by_room.pop(room, None)
            if room not in self.rooms:
                self.rooms.append(room)
            self.room_title_var.set(f"#{room}")
            self._refresh_room_list()
            self._update_window_title()

            self._clear_chat()
            messages = packet.get("messages", [])
            if messages:
                self._append_system("", f"Loaded {len(messages)} past message(s) in #{room}.")
                for m in messages:
                    self._append_chat_message(
                        str(m.get("timestamp", "")),
                        str(m.get("sender", "")),
                        str(m.get("content", "")),
                    )
            else:
                self._append_system("", f"No earlier messages in #{room}. Say hello!")
            return

        if ptype == "room_users":
            if str(packet.get("room")) == self.active_room and self._chat_frame is not None:
                self.users_listbox.delete(0, tk.END)
                for u in packet.get("users", []):
                    label = f"{u} (you)" if u == self.username else str(u)
                    self.users_listbox.insert(tk.END, label)
            return

        if ptype == "system":
            if str(packet.get("room")) == self.active_room and self._chat_frame is not None:
                self._append_system(
                    str(packet.get("timestamp", "")),
                    str(packet.get("content", "")),
                )
            return

        if ptype == "chat_message":
            room = str(packet.get("room", ""))
            sender = str(packet.get("sender", ""))
            content = str(packet.get("content", ""))
            ts = str(packet.get("timestamp", ""))
            if room == self.active_room and self._chat_frame is not None:
                self._append_chat_message(ts, sender, content)
                if sender != self.username:
                    self._notify_if_unfocused(f"#{room} — {sender}", content)
            return

        if ptype == "room_notification":
            room = str(packet.get("room", ""))
            sender = str(packet.get("sender", ""))
            content = str(packet.get("content", ""))
            if self._chat_frame is not None and room != self.active_room:
                self.unread_by_room[room] = self.unread_by_room.get(room, 0) + 1
                self._refresh_room_list()
                self._show_in_app_banner(f"New message in #{room} from {sender}: {content}")
                self._notify_if_unfocused(f"#{room} — {sender}", content)
            return

        if ptype == "error":
            err = str(packet.get("message", "Unknown error"))
            if self._chat_frame is not None:
                self._append_system("", f"Error: {err}")
            else:
                self._set_auth_status(err, error=True)

    # ------------------------------------------------------------------
    # Chat Feed & Room Helpers
    # ------------------------------------------------------------------

    def _refresh_room_list(self) -> None:
        if self._chat_frame is None:
            return
        self.room_listbox.delete(0, tk.END)
        active_idx = None
        for idx, room in enumerate(self.rooms):
            unread = self.unread_by_room.get(room, 0)
            label = f"# {room} ({unread})" if unread > 0 else f"# {room}"
            self.room_listbox.insert(tk.END, label)
            if room == self.active_room:
                active_idx = idx
        if active_idx is not None:
            self.room_listbox.selection_set(active_idx)

    def _clear_chat(self) -> None:
        self.chat_text.configure(state=tk.NORMAL)
        self.chat_text.delete("1.0", tk.END)
        self.chat_text.configure(state=tk.DISABLED)

    def _append_system(self, timestamp: str, text: str) -> None:
        self.chat_text.configure(state=tk.NORMAL)
        prefix = f"[{timestamp}] " if timestamp else ""
        self.chat_text.insert(tk.END, f"{prefix}* {text}\n", "system")
        self.chat_text.see(tk.END)
        self.chat_text.configure(state=tk.DISABLED)

    def _append_chat_message(self, timestamp: str, sender: str, content: str) -> None:
        self.chat_text.configure(state=tk.NORMAL)
        if timestamp:
            self.chat_text.insert(tk.END, f"[{timestamp}] ", "timestamp")
        sender_tag = "self_sender" if sender == self.username else "other_sender"
        self.chat_text.insert(tk.END, f"{sender}: ", sender_tag)
        self.chat_text.insert(tk.END, f"{content}\n", "body")
        self.chat_text.see(tk.END)
        self.chat_text.configure(state=tk.DISABLED)

    # ------------------------------------------------------------------
    # Notifications & Window Focus
    # ------------------------------------------------------------------

    def _is_window_unfocused(self) -> bool:
        try:
            if self.root.state() == "iconic":
                return True
        except tk.TclError:
            pass
        return not self.window_focused or self.root.focus_displayof() is None

    def _notify_if_unfocused(self, title: str, body: str) -> None:
        if not self._is_window_unfocused():
            return

        self.unread_total += 1
        self._update_window_title()

        if not self.notifications_enabled.get():
            return

        try:
            self.root.bell()
        except tk.TclError:
            pass

        try:
            _flash_windows_taskbar(int(self.root.winfo_id()))
        except Exception:
            pass

        self._show_desktop_toast(title, body)

    def _show_in_app_banner(self, text: str) -> None:
        if self._chat_frame is None:
            return
        self.banner_var.set(text[:120])
        self.banner_frame.pack(fill=tk.X, padx=12, pady=(8, 0), before=self.chat_text.master)
        if self._banner_job is not None:
            self.root.after_cancel(self._banner_job)
        self._banner_job = self.root.after(4500, self._hide_in_app_banner)

    def _hide_in_app_banner(self) -> None:
        self._banner_job = None
        if self._chat_frame is not None:
            self.banner_frame.pack_forget()

    def _show_desktop_toast(self, title: str, body: str) -> None:
        if self._toast_window is not None and self._toast_window.winfo_exists():
            self._toast_window.destroy()

        toast = tk.Toplevel(self.root)
        toast.overrideredirect(True)
        toast.attributes("-topmost", True)
        toast.configure(bg="#2b2d3e", padx=14, pady=10)

        preview = body if len(body) <= 70 else body[:67] + "..."
        tk.Label(
            toast,
            text=title,
            bg="#2b2d3e",
            fg=ACCENT,
            font=("Segoe UI", 9, "bold"),
            anchor="w",
        ).pack(fill=tk.X)
        tk.Label(
            toast,
            text=preview,
            bg="#2b2d3e",
            fg=FG_TEXT,
            font=("Segoe UI", 9),
            anchor="w",
            wraplength=260,
            justify=tk.LEFT,
        ).pack(fill=tk.X, pady=(2, 0))

        toast.update_idletasks()
        width = max(260, toast.winfo_reqwidth())
        height = toast.winfo_reqheight()
        screen_w = toast.winfo_screenwidth()
        screen_h = toast.winfo_screenheight()
        pos_x = screen_w - width - 20
        pos_y = screen_h - height - 60
        toast.geometry(f"{width}x{height}+{pos_x}+{pos_y}")

        def _focus_main(_e: tk.Event[Any]) -> None:
            try:
                self.root.deiconify()
                self.root.lift()
                self.root.focus_force()
            except tk.TclError:
                pass
            if toast.winfo_exists():
                toast.destroy()

        toast.bind("<Button-1>", _focus_main)
        toast.after(4000, lambda: toast.destroy() if toast.winfo_exists() else None)
        self._toast_window = toast

    def _update_window_title(self) -> None:
        if self.username:
            prefix = f"({self.unread_total}) " if self.unread_total > 0 else ""
            self.root.title(f"{prefix}PyChat — #{self.active_room}")
        else:
            self.root.title("PyChat — Login")

    def _on_focus_in(self, event: tk.Event[Any]) -> None:
        if event.widget is self.root:
            self.window_focused = True
            if self.unread_total > 0:
                self.unread_total = 0
                self._update_window_title()

    def _on_focus_out(self, event: tk.Event[Any]) -> None:
        if event.widget is self.root:
            self.window_focused = False

    def _on_close(self) -> None:
        if self._connected:
            self._send_packet({"type": "logout"})
        self._disconnect_socket()
        self.root.destroy()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Advanced Tkinter Chat GUI Client")
    parser.add_argument("--host", default=DEFAULT_HOST, help="Server host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Server port (default: 5556)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    app = ChatAppGUI(host=args.host, port=args.port)
    app.run()


if __name__ == "__main__":
    main()
