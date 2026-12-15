"""Length-prefixed JSON wire protocol helpers for TCP sockets."""

from __future__ import annotations

import json
import socket
import struct
from typing import Any, Optional


HEADER_FORMAT = "!I"
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)
MAX_PACKET_BYTES = 1024 * 1024  # 1 MiB safety limit per frame


def _recv_exact(sock: socket.socket, num_bytes: int) -> Optional[bytes]:
    """Read exactly `num_bytes` from `sock`, returning None on clean EOF."""
    chunks: list[bytes] = []
    remaining = num_bytes
    while remaining > 0:
        chunk = sock.recv(remaining)
        if not chunk:
            return None
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def send_packet(sock: socket.socket, payload: dict[str, Any]) -> None:
    """Serialize `payload` as UTF-8 JSON with a 4-byte big-endian length prefix."""
    encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    if len(encoded) > MAX_PACKET_BYTES:
        raise ValueError(f"Packet exceeds max size ({len(encoded)} > {MAX_PACKET_BYTES})")
    header = struct.pack(HEADER_FORMAT, len(encoded))
    sock.sendall(header + encoded)


def recv_packet(sock: socket.socket) -> Optional[dict[str, Any]]:
    """Receive one length-prefixed JSON packet, or None if the peer disconnected."""
    header = _recv_exact(sock, HEADER_SIZE)
    if header is None:
        return None
    (length,) = struct.unpack(HEADER_FORMAT, header)
    if length == 0:
        return {}
    if length > MAX_PACKET_BYTES:
        raise ValueError(f"Incoming packet too large: {length} bytes")
    body = _recv_exact(sock, length)
    if body is None:
        return None
    data = json.loads(body.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Protocol packet must decode to a JSON object")
    return data
