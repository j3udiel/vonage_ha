"""Config flow for Vonage HA voice alerts."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers import selector

from .const import (
    CONF_APPLICATION_ID,
    CONF_DEFAULT_LANGUAGE,
    CONF_DEFAULT_RECIPIENT,
    CONF_DEFAULT_VOICE,
    CONF_FROM_NUMBER,
    CONF_PRIVATE_KEY,
    DEFAULT_LANGUAGE,
    DEFAULT_VOICE,
    DOMAIN,
)


class VonageAIConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle config flow."""

    VERSION = 1

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> config_entries.FlowResult:
        """Handle setup."""
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_APPLICATION_ID])
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title="Vonage HA Voice Alerts",
                data=user_input,
            )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_APPLICATION_ID): selector.TextSelector(),
                    vol.Required(CONF_PRIVATE_KEY): selector.TextSelector(
                        selector.TextSelectorConfig(
                            multiline=True,
                            type=selector.TextSelectorType.PASSWORD,
                        )
                    ),
                    vol.Required(CONF_FROM_NUMBER): selector.TextSelector(),
                    vol.Required(CONF_DEFAULT_RECIPIENT): selector.TextSelector(),
                    vol.Required(CONF_DEFAULT_LANGUAGE, default=DEFAULT_LANGUAGE): selector.TextSelector(),
                    vol.Optional(CONF_DEFAULT_VOICE, default=DEFAULT_VOICE): selector.TextSelector(),
                }
            ),
        )

