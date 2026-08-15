"""Konfiguration der OpenWebif-Receiver (OpenATV)."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_CONFIG_PATHS = (
    Path(os.environ.get("MEDIACLIENT_CONFIG", "")) if os.environ.get("MEDIACLIENT_CONFIG") else None,
    Path.home() / ".config" / "mediaclient" / "receivers.json",
    Path(__file__).resolve().parent / "receivers.json",
)


@dataclass
class Receiver:
    name: str
    host: str
    port: int = 80
    stream_port: int = 8001
    scheme: str = "http"
    user: str | None = None
    password: str | None = None
    model: str | None = None
    image: str | None = None
    default: bool = False

    @property
    def base_url(self) -> str:
        return f"{self.scheme}://{self.host}:{self.port}"

    @property
    def stream_base_url(self) -> str:
        return f"{self.scheme}://{self.host}:{self.stream_port}"


@dataclass
class Config:
    receivers: list[Receiver] = field(default_factory=list)
    source: Path | None = None

    def get(self, name: str | None) -> Receiver:
        if not self.receivers:
            raise LookupError("Keine Receiver konfiguriert.")
        if name is None:
            for receiver in self.receivers:
                if receiver.default:
                    return receiver
            return self.receivers[0]
        for receiver in self.receivers:
            if receiver.name.lower() == name.lower() or receiver.host == name:
                return receiver
        known = ", ".join(r.name for r in self.receivers)
        raise LookupError(f"Unbekannter Receiver {name!r}. Bekannt: {known}")


def load_config(path: str | os.PathLike[str] | None = None) -> Config:
    candidates = [Path(path)] if path else [p for p in DEFAULT_CONFIG_PATHS if p]
    for candidate in candidates:
        if candidate.is_file():
            data = json.loads(candidate.read_text(encoding="utf-8"))
            receivers = [Receiver(**entry) for entry in data.get("receivers", [])]
            return Config(receivers=receivers, source=candidate)
    tried = ", ".join(str(c) for c in candidates)
    raise FileNotFoundError(f"Keine Konfiguration gefunden (gesucht in: {tried})")
