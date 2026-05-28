"""Constants for Vonage HA voice alerts."""

from __future__ import annotations

from homeassistant.const import Platform

DOMAIN = "vonage_ha"
NAME = "Vonage HA Voice Alerts"
VERSION = "0.1.2"

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BUTTON,
]

CONF_APPLICATION_ID = "application_id"
CONF_PRIVATE_KEY = "private_key"
CONF_FROM_NUMBER = "from_number"
CONF_DEFAULT_LANGUAGE = "default_language"
CONF_DEFAULT_VOICE = "default_voice"
CONF_DEFAULT_STYLE = "default_style"
CONF_DEFAULT_PREMIUM = "default_premium"
CONF_DEFAULT_RECIPIENT = "default_recipient"

DEFAULT_LANGUAGE = "es-ES"
DEFAULT_VOICE = ""
DEFAULT_STYLE = 0
DEFAULT_PREMIUM = False

SERVICE_CALL = "call"
SERVICE_TEST_CALL = "test_call"

ATTR_TO_NUMBER = "to_number"
ATTR_MESSAGE = "message"
ATTR_LANGUAGE = "language"
ATTR_VOICE = "voice"
ATTR_STYLE = "style"
ATTR_PREMIUM = "premium"
ATTR_RECIPIENT_NAME = "recipient_name"
