"""The main set stays closed until PROTOCOL.md is approved and its hash is recorded."""

from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ProtocolNotLocked(RuntimeError):
    pass


def require_locked_protocol(root: Path = ROOT) -> str:
    protocol, record = root / "PROTOCOL.md", root / "configs" / "protocol.sha256"
    if not protocol.exists() or not record.exists():
        raise ProtocolNotLocked("The main set needs PROTOCOL.md and configs/protocol.sha256 (Gate 2).")
    digest = hashlib.sha256(protocol.read_bytes()).hexdigest()
    if digest != record.read_text().split()[0]:
        raise ProtocolNotLocked("PROTOCOL.md does not match the hash recorded at Gate 2.")
    return digest
