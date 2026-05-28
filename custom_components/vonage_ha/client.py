"""Vonage Voice API client."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import logging
from typing import Any
import uuid

import jwt
from aiohttp import ClientSession

_LOGGER = logging.getLogger(__name__)

VONAGE_VOICE_URL = "https://api.nexmo.com/v1/calls"


@dataclass
class VonageCallResult:
    """Vonage outbound call result."""

    uuid: str | None
    status: str
    response: dict[str, Any]


class VonageVoiceClient:
    """Small async client for Vonage outbound text-to-speech calls."""

    def __init__(
        self,
        session: ClientSession,
        application_id: str,
        private_key: str,
        from_number: str,
    ) -> None:
        self._session = session
        self._application_id = application_id
        self._private_key = private_key.replace("\\n", "\n")
        self._from_number = from_number

    async def call(
        self,
        to_number: str,
        message: str,
        language: str,
        voice: str | None = None,
        style: int | None = None,
        premium: bool = False,
    ) -> VonageCallResult:
        """Create an outbound call with a talk NCCO."""
        talk: dict[str, Any] = {
            "action": "talk",
            "text": message,
            "language": language,
        }
        if style is not None:
            talk["style"] = style
        if premium:
            talk["premium"] = True
        if voice and style is None:
            talk["voiceName"] = voice

        payload = {
            "to": [{"type": "phone", "number": to_number}],
            "from": {"type": "phone", "number": self._from_number},
            "ncco": [talk],
        }

        async with self._session.post(
            VONAGE_VOICE_URL,
            json=payload,
            headers={
                "Authorization": f"Bearer {self._jwt()}",
                "Content-Type": "application/json",
            },
        ) as response:
            body = await response.json(content_type=None)
            if response.status >= 400:
                _LOGGER.warning("Vonage call failed: %s %s", response.status, body)
            return VonageCallResult(
                uuid=body.get("uuid"),
                status=str(body.get("status", response.status)),
                response=body,
            )

    def _jwt(self) -> str:
        now = datetime.now(UTC)
        payload = {
            "application_id": self._application_id,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=5)).timestamp()),
            "jti": str(uuid.uuid4()),
        }
        return jwt.encode(payload, self._private_key, algorithm="RS256")
