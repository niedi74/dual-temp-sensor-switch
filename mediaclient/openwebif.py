"""Minimaler OpenWebif-Client (Enigma2 / OpenATV) auf Basis der Standardbibliothek."""

from __future__ import annotations

import base64
import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from .config import Receiver

# Enigma2-Powerstate-Kommandos (api/powerstate?newstate=N)
POWERSTATE = {
    "toggle": 0,
    "deepstandby": 1,
    "reboot": 2,
    "restart-gui": 3,
    "wakeup": 4,
    "standby": 5,
}


class OpenWebifError(RuntimeError):
    pass


class OpenWebifClient:
    def __init__(self, receiver: Receiver, timeout: float = 10.0):
        self.receiver = receiver
        self.timeout = timeout

    # -- HTTP ---------------------------------------------------------------

    def _request(self, path: str, params: dict[str, Any] | None = None) -> Any:
        url = f"{self.receiver.base_url}{path}"
        if params:
            url = f"{url}?{urllib.parse.urlencode(params)}"
        request = urllib.request.Request(url, headers={"Accept": "application/json"})
        if self.receiver.user:
            token = f"{self.receiver.user}:{self.receiver.password or ''}"
            encoded = base64.b64encode(token.encode("utf-8")).decode("ascii")
            request.add_header("Authorization", f"Basic {encoded}")
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = response.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            raise OpenWebifError(f"HTTP {exc.code} von {url}") from exc
        except urllib.error.URLError as exc:
            raise OpenWebifError(f"{self.receiver.host} nicht erreichbar: {exc.reason}") from exc
        try:
            return json.loads(body)
        except json.JSONDecodeError:
            return body

    # -- API ----------------------------------------------------------------

    def about(self) -> dict[str, Any]:
        return self._request("/api/about")

    def status(self) -> dict[str, Any]:
        return self._request("/api/statusinfo")

    def powerstate(self, state: str) -> dict[str, Any]:
        if state not in POWERSTATE:
            raise ValueError(f"Unbekannter Powerstate {state!r}: {', '.join(POWERSTATE)}")
        return self._request("/api/powerstate", {"newstate": POWERSTATE[state]})

    def is_in_standby(self) -> bool:
        return bool(self._request("/api/powerstate").get("instandby"))

    def services(self, bouquet_ref: str | None = None) -> list[dict[str, Any]]:
        params = {"sRef": bouquet_ref} if bouquet_ref else None
        payload = self._request("/api/getservices", params)
        return payload.get("services", [])

    def bouquets(self) -> list[dict[str, Any]]:
        return self.services()

    def zap(self, service_ref: str) -> dict[str, Any]:
        return self._request("/api/zap", {"sRef": service_ref})

    def message(self, text: str, msg_type: int = 1, timeout: int = 10) -> dict[str, Any]:
        return self._request("/api/message", {"text": text, "type": msg_type, "timeout": timeout})

    def stream_url(self, service_ref: str) -> str:
        return f"{self.receiver.stream_base_url}/{service_ref}"

    def find_service(self, query: str) -> dict[str, Any]:
        """Sucht einen Kanal per Namensfragment über alle Bouquets."""
        needle = query.lower()
        for bouquet in self.bouquets():
            for service in self.services(bouquet.get("servicereference", "")):
                name = (service.get("servicename") or "").lower()
                if needle in name:
                    return service
        raise OpenWebifError(f"Kein Kanal gefunden für {query!r}")
