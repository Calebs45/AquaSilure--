"""
In-memory token denylist (MVP).

Suffisant pour un seul processus uvicorn. En multi-instances / prod scale,
remplacer par Redis avec TTL = durée de vie résiduelle du JWT.
"""

from __future__ import annotations

import threading
import time
from typing import Dict, Optional


class TokenDenylist:
    """jti → unix expiry. Entries auto-purged lazily."""

    def __init__(self) -> None:
        self._entries: Dict[str, float] = {}
        self._lock = threading.Lock()

    def revoke(self, jti: str, exp_unix: Optional[float] = None) -> None:
        if not jti:
            return
        expires = exp_unix if exp_unix is not None else time.time() + 86400 * 8
        with self._lock:
            self._entries[jti] = float(expires)
            self._purge_unlocked()

    def is_revoked(self, jti: Optional[str]) -> bool:
        if not jti:
            return False
        now = time.time()
        with self._lock:
            exp = self._entries.get(jti)
            if exp is None:
                return False
            if exp <= now:
                self._entries.pop(jti, None)
                return False
            return True

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()

    def size(self) -> int:
        with self._lock:
            self._purge_unlocked()
            return len(self._entries)

    def _purge_unlocked(self) -> None:
        now = time.time()
        dead = [k for k, exp in self._entries.items() if exp <= now]
        for k in dead:
            del self._entries[k]


token_denylist = TokenDenylist()
