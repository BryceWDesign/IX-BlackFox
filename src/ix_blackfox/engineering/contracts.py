"""Finite static observation contracts shared without importing Zero."""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class Observation:
    episode: str
    ports: tuple[int, ...]
    reference: int | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.episode, str) or not self.episode.isascii() or not 1 <= len(self.episode) <= 128:
            raise ValueError("invalid episode")
        if type(self.ports) is not tuple or len(self.ports) not in (3, 6, 9):
            raise ValueError("invalid port inventory")
        if any(type(x) is not int or x not in (0, 1) for x in self.ports):
            raise ValueError("nonbinary port")
        if self.reference is not None and (type(self.reference) is not int or self.reference not in (0, 1)):
            raise ValueError("invalid reference")



def detached(value: Any) -> Any:
    return json.loads(json.dumps(value, allow_nan=False))

