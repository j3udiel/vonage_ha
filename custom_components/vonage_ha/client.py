"""Vonage Voice API client. Never retry a request that can create a call."""

from __future__ import annotations

import asyncio
import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from aiohttp import ClientError, ClientSession, ClientTimeout

VONAGE_VOICE_URL = "https://api.nexmo.com/v1/calls"
FINAL_STATUSES = {"completed", "busy", "cancelled", "failed", "rejected", "timeout", "unanswered"}
CALL_STATUSES = FINAL_STATUSES | {"started", "ringing", "answered", "machine"}


class VonageError(Exception):
    """An error containing only controlled, non-sensitive information."""

    def __init__(self, code: str, http_status: int | None = None, *, uncertain: bool = False):
        self.code = code
        self.http_status = http_status
        self.uncertain = uncertain
        super().__init__(code if http_status is None else f"{code} (HTTP {http_status})")


@dataclass
class VonageCallResult:
    uuid: str
    status: str
    response: dict[str, Any]


class VonageVoiceClient:
    def __init__(
        self, session: ClientSession, application_id: str, private_key: str, from_number: str
    ):
        self._session = session
        self._application_id = application_id
        self._private_key = private_key.replace("\\n", "\n")
        self._from_number = from_number

    @staticmethod
    def _number(value: str) -> str:
        number = str(value).removeprefix("+")
        if not re.fullmatch(r"[1-9][0-9]{6,14}", number):
            raise VonageError("invalid_phone_format")
        return number

    def build_payload(
        self,
        to_number: str,
        message: str,
        language: str,
        voice: str | None = None,
        style: int | None = None,
        premium: bool = False,
    ) -> dict[str, Any]:
        if not isinstance(message, str) or not message.strip() or len(message) > 1500:
            raise VonageError("invalid_tts_text")
        if not isinstance(language, str) or not re.fullmatch(r"[a-z]{2,3}(?:-[A-Z]{2})?", language):
            raise VonageError("invalid_language")
        # Old config flows accepted numeric styles in the legacy voiceName field.
        if style is None and voice and str(voice).isdigit():
            style, voice = int(voice), None
        talk: dict[str, Any] = {"action": "talk", "text": message, "language": language}
        if style is not None:
            if isinstance(style, bool) or not isinstance(style, int) or not 0 <= style <= 99:
                raise VonageError("invalid_voice_style")
            talk["style"] = style
        elif voice:
            talk["voiceName"] = voice
        if premium:
            talk["premium"] = True
        return {
            "to": [{"type": "phone", "number": self._number(to_number)}],
            "from": {"type": "phone", "number": self._number(self._from_number)},
            "ncco": [talk],
        }

    async def _request(self, method: str, path: str = "", **kwargs) -> tuple[int, dict]:
        token = self._jwt()
        try:
            async with self._session.request(
                method,
                VONAGE_VOICE_URL + path,
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                timeout=ClientTimeout(total=20),
                allow_redirects=False,
                **kwargs,
            ) as response:
                status = response.status
                if not 200 <= status < 300:
                    # Do not expose response bodies: they can echo phone numbers or input.
                    code = {
                        401: "authentication_failed",
                        403: "forbidden",
                        429: "rate_limited",
                    }.get(status, "api_error")
                    raise VonageError(code, status, uncertain=method == "POST" and status >= 500)
                try:
                    body = await response.json(content_type=None)
                except (ValueError, UnicodeError):
                    raise VonageError(
                        "invalid_api_response", status, uncertain=method == "POST"
                    ) from None
                if not isinstance(body, dict):
                    raise VonageError("invalid_api_response", status, uncertain=method == "POST")
                return status, body
        except (ClientError, asyncio.TimeoutError):
            raise VonageError(
                "network_result_unknown" if method == "POST" else "network_error",
                uncertain=method == "POST",
            ) from None

    async def call(
        self,
        to_number: str,
        message: str,
        language: str,
        voice: str | None = None,
        style: int | None = None,
        premium: bool = False,
    ) -> VonageCallResult:
        payload = self.build_payload(to_number, message, language, voice, style, premium)
        status, body = await self._request("POST", json=payload)
        call_id, call_status = body.get("uuid"), body.get("status")
        try:
            uuid.UUID(call_id)
        except (ValueError, TypeError, AttributeError):
            raise VonageError("missing_call_id_result_unknown", status, uncertain=True) from None
        if not isinstance(call_status, str) or call_status not in CALL_STATUSES:
            raise VonageError("invalid_call_status_result_unknown", status, uncertain=True)
        return VonageCallResult(call_id, call_status, {"http_status": status})

    async def get_call(self, call_id: str) -> VonageCallResult:
        try:
            uuid.UUID(call_id)
        except (ValueError, TypeError, AttributeError):
            raise VonageError("invalid_call_id") from None
        status, body = await self._request("GET", "/" + call_id)
        if (
            body.get("uuid") != call_id
            or not isinstance(body.get("status"), str)
            or body["status"] not in CALL_STATUSES
        ):
            raise VonageError("invalid_api_response", status)
        return VonageCallResult(call_id, body["status"], {"http_status": status})

    async def check_connection(self) -> dict[str, Any]:
        status, body = await self._request("GET", params={"page_size": 1})
        if not isinstance(body.get("_embedded", {}).get("calls"), list):
            raise VonageError("invalid_api_response", status)
        return {"http_status": status, "authentication": "verified", "call_created": False}

    def _jwt(self) -> str:
        now = datetime.now(timezone.utc)
        payload = {
            "application_id": self._application_id,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=5)).timestamp()),
            "jti": str(uuid.uuid4()),
        }
        try:
            return jwt.encode(payload, self._private_key, algorithm="RS256")
        except (ValueError, TypeError, jwt.PyJWTError):
            raise VonageError("invalid_private_key") from None
