from __future__ import annotations
from datetime import datetime, timedelta
from typing import Dict, Tuple

class ChallengeStore:
    def __init__(self):
        self._store: Dict[str, Tuple[bytes, datetime]] = {}

    def set(self, key: str, challenge: bytes, ttl_seconds: int = 600) -> None:
        expires_at = datetime.utcnow() + timedelta(seconds=ttl_seconds)
        self._store[key] = (challenge, expires_at)

    def get(self, key: str) -> bytes | None:
        item = self._store.get(key)
        if not item:
            return None
        challenge, expires_at = item
        if datetime.utcnow() > expires_at:
            del self._store[key]
            return None
        return challenge

    def pop(self, key: str) -> bytes | None:
        challenge = self.get(key)
        if challenge is not None:
            del self._store[key]
        return challenge
    
challenge_store = ChallengeStore()