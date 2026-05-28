# Vonage HA Voice Alerts

Custom Home Assistant integration for outbound text-to-speech alert calls through Vonage Voice API.

The goal is to replace ad-hoc `curl` commands in `configuration.yaml` with a proper HACS-installable integration that can be used by Alarmo, automations, scripts, water leak alerts, smoke alarms, and other critical notifications.

## Status

This is an early functional version. It supports:

- UI setup flow.
- HACS custom repository structure.
- Vonage Voice API outbound calls.
- Text-to-speech via NCCO `talk`.
- Default language and voice.
- Default test recipient.
- `vonage_ha.call` service.
- `vonage_ha.test_call` service.
- Test call button.
- Diagnostic sensors for last call status, UUID, recipient, and error.

Future versions should add a proper recipient manager, recipient groups, call escalation, per-recipient language/voice, confirmation prompts, and event callbacks.

## HACS

Add this repository as a custom repository:

```text
https://github.com/j3udiel/vonage_ha
```

Category:

```text
Integration
```

## Manual installation

Copy:

```text
custom_components/vonage_ha
```

to:

```text
/config/custom_components/vonage_ha
```

Restart Home Assistant and add the integration from:

```text
Settings -> Devices & services -> Add integration -> Vonage HA Voice Alerts
```

## Vonage requirements

You need a Vonage Voice API application with:

- Voice capability enabled.
- Application ID.
- Private key PEM.
- A Vonage phone number that can place outbound calls.

The integration uses Vonage Voice API outbound calls and a `talk` NCCO. Vonage's `talk` action supports text-to-speech with `language` and voice selection.

## Configuration fields

`Vonage application ID`  
The Application ID from your Vonage Voice API application.

`Private key PEM`  
The private key generated for the Vonage application. Keep it secret.

`Vonage from number`  
Your Vonage/Nexmo phone number in international format, without spaces. Example: `34999999999`.

`Default recipient phone number`  
Phone number used by the test button and `vonage_ha.test_call`.

`Default language`  
BCP-47 language code for text-to-speech. Examples: `es-ES`, `en-US`, `ca-ES`.

`Default voice`  
Optional Vonage voice name. Leave empty to use Vonage default for the language.

## Services

### `vonage_ha.call`

```yaml
service: vonage_ha.call
data:
  to_number: "34600000000"
  recipient_name: "Jeudiel"
  message: "Alarma activada en casa. Revisa Home Assistant."
  language: "es-ES"
  voice: ""
```

### `vonage_ha.test_call`

```yaml
service: vonage_ha.test_call
data:
  message: "Llamada de prueba desde Home Assistant."
```

## Alarmo example

```yaml
alias: Alarmo Vonage call
trigger:
  - platform: state
    entity_id: alarm_control_panel.alarmo
    to: triggered
action:
  - service: vonage_ha.call
    data:
      to_number: "34600000000"
      recipient_name: "Jeudiel"
      message: "Alarma activada en casa. Revisa Home Assistant."
      language: "es-ES"
mode: single
```

## Roadmap

- Recipient editor in the integration options.
- Recipient groups.
- Call sequence / escalation.
- Stop-on-answer behavior.
- Per-recipient language and voice.
- Webhook callback handling for call status events.
- Template support for message text.
- Reusable notification platform support.
- Optional SMS fallback.

## Security

Phone calls can cost money and can wake people up. Test with conservative automations first. Keep Vonage credentials private and rotate them if exposed.
