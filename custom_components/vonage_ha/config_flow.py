"""Config flow for Vonage HA voice alerts."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector

from .const import (
    CONF_APPLICATION_ID,
    CONF_DEFAULT_LANGUAGE,
    CONF_DEFAULT_PREMIUM,
    CONF_DEFAULT_RECIPIENT,
    CONF_DEFAULT_STYLE,
    CONF_DEFAULT_VOICE,
    CONF_FROM_NUMBER,
    CONF_PRIVATE_KEY,
    DEFAULT_LANGUAGE,
    DEFAULT_PREMIUM,
    DEFAULT_STYLE,
    DEFAULT_VOICE,
    DOMAIN,
)


class VonageAIConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle config flow."""

    VERSION = 1

    @staticmethod
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        """Create the options flow."""
        return VonageAIOptionsFlow()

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
                    vol.Required(
                        CONF_DEFAULT_LANGUAGE, default=DEFAULT_LANGUAGE
                    ): selector.TextSelector(),
                    vol.Required(
                        CONF_DEFAULT_STYLE, default=DEFAULT_STYLE
                    ): selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=0, max=99, mode=selector.NumberSelectorMode.BOX
                        )
                    ),
                    vol.Required(
                        CONF_DEFAULT_PREMIUM, default=DEFAULT_PREMIUM
                    ): selector.BooleanSelector(),
                    vol.Optional(
                        CONF_DEFAULT_VOICE, default=DEFAULT_VOICE
                    ): selector.TextSelector(),
                }
            ),
        )


class VonageAIOptionsFlow(config_entries.OptionsFlow):
    """Handle options for default TTS settings."""

    async def async_step_init(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> config_entries.FlowResult:
        """Manage Vonage HA options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        data = self.config_entry.data
        options = self.config_entry.options
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_DEFAULT_LANGUAGE,
                        default=options.get(
                            CONF_DEFAULT_LANGUAGE, data.get(CONF_DEFAULT_LANGUAGE, DEFAULT_LANGUAGE)
                        ),
                    ): selector.TextSelector(),
                    vol.Required(
                        CONF_DEFAULT_STYLE,
                        default=options.get(
                            CONF_DEFAULT_STYLE, data.get(CONF_DEFAULT_STYLE, DEFAULT_STYLE)
                        ),
                    ): selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=0, max=99, mode=selector.NumberSelectorMode.BOX
                        )
                    ),
                    vol.Required(
                        CONF_DEFAULT_PREMIUM,
                        default=options.get(
                            CONF_DEFAULT_PREMIUM, data.get(CONF_DEFAULT_PREMIUM, DEFAULT_PREMIUM)
                        ),
                    ): selector.BooleanSelector(),
                    vol.Optional(
                        CONF_DEFAULT_VOICE,
                        default=options.get(
                            CONF_DEFAULT_VOICE, data.get(CONF_DEFAULT_VOICE, DEFAULT_VOICE)
                        ),
                    ): selector.TextSelector(),
                }
            ),
        )
