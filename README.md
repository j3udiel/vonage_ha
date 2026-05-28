# Vonage HA Voice Alerts

Custom Home Assistant integration for outbound text-to-speech alert calls through Vonage Voice API.

The goal is to replace ad-hoc `curl` commands in `configuration.yaml` with a proper HACS-installable integration that can be used by Alarmo, automations, scripts, water leak alerts, smoke alarms, and other critical notifications.

## Status

This is an early functional version. It supports:

- UI setup flow.
- HACS custom repository structure.
- Vonage Voice API outbound calls.
- Text-to-speech via NCCO `talk`.
- Default language, numeric voice style, and premium voice mode.
- Default test recipient.
- `vonage_ha.call` service.
- `vonage_ha.test_call` service.
- Test call button.
- Diagnostic sensors for last call status, UUID, recipient, and error.

Future versions should add a proper recipient manager, recipient groups, call escalation, per-recipient language/style, confirmation prompts, and event callbacks.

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

After updating an existing installation, use:

```text
Settings -> Devices & services -> Vonage HA Voice Alerts -> Configure
```

to set the default language, style number, and premium voice mode.

## Vonage requirements

You need a Vonage Voice API application with:

- Voice capability enabled.
- Application ID.
- Private key PEM.
- A Vonage phone number that can place outbound calls.

The integration uses Vonage Voice API outbound calls and a `talk` NCCO. Vonage's current text-to-speech selection uses:

- `language`: BCP-47 language code, for example `es-ES`.
- `style`: numeric voice style for that language, for example `1`.
- `premium`: `true` to request the premium version of that style when available.

Vonage still accepts the older `voiceName` parameter, but it is deprecated and does not include newer styles or languages. Prefer `language` + `style`.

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

`Default voice style`  
Numeric Vonage TTS style for the selected language. Use `0` if you are unsure.

`Use premium voice by default`  
Requests Vonage premium TTS for the selected style. Premium voices are billed by Vonage and only work for styles where Vonage provides a premium variant.

`Legacy voiceName`  
Optional deprecated Vonage `voiceName`, such as `Lucia` or `Conchita`. Leave empty for the modern `language` + `style` path.

## Voice style quick reference

For Spanish/Catalan alerts, these are the useful Vonage style numbers:

| Language | Code | Style | Premium |
| --- | --- | ---: | :---: |
| Spanish Spain | `es-ES` | `0` | No |
| Spanish Spain | `es-ES` | `1` | Yes |
| Spanish Spain | `es-ES` | `2` | No |
| Spanish Spain | `es-ES` | `4` | No |
| Spanish Spain | `es-ES` | `5` | Yes |
| Spanish Spain | `es-ES` | `6` | Yes |
| Spanish Spain | `es-ES` | `8` | Yes |
| Spanish Mexico | `es-MX` | `0` | Yes |
| Spanish US | `es-US` | `0` | No |
| Spanish US | `es-US` | `1` | No |
| Spanish US | `es-US` | `2` | Yes |
| Spanish US | `es-US` | `3` | Yes |
| Spanish US | `es-US` | `4` | Yes |
| Spanish US | `es-US` | `5` | Yes |
| Spanish US | `es-US` | `6` | Yes |
| Catalan / Valencian | `ca-ES` | `2` | No |
| Catalan / Valencian | `ca-ES` | `3` | Yes |

Legacy Spanish/Catalan `voiceName` mapping, kept only for old automations:

| voiceName | Language | Code | Style |
| --- | --- | --- | ---: |
| `Conchita` | Spanish Spain | `es-ES` | `0` |
| `Lucia` | Spanish Spain | `es-ES` | `1` |
| `Empar` | Spanish Spain | `es-ES` | `3` |
| `Enrique` | Spanish Spain | `es-ES` | `4` |
| `Jorge` | Spanish Spain | `es-ES` | `9` |
| `Mia` | Spanish Mexico | `es-MX` | `0` |
| `Penelope` | Spanish US | `es-US` | `0` |
| `Miguel` | Spanish US | `es-US` | `1` |
| `Lupe` | Spanish US | `es-US` | `2` |
| `Montserrat` | Catalan / Valencian | `ca-ES` | `0` |
| `Jordi` | Catalan / Valencian | `ca-ES` | `1` |

Notes:

- If you set `premium: true` for a style without premium support, Vonage falls back to the standard version.
- Some legacy `voiceName` values map to older style numbers that are not part of the newer premium style table.
- Vonage can change available styles over time. The integration exposes `style` as a number up to `99` so new styles can be used without a code update.

## Services

### `vonage_ha.call`

```yaml
service: vonage_ha.call
data:
  to_number: "34600000000"
  recipient_name: "Jeudiel"
  message: "Alarma activada en casa. Revisa Home Assistant."
  language: "es-ES"
  style: 1
  premium: true
```

### `vonage_ha.test_call`

```yaml
service: vonage_ha.test_call
data:
  message: "Llamada de prueba desde Home Assistant."
  language: "es-ES"
  style: 1
  premium: true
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
      style: 1
      premium: true
mode: single
```

## Roadmap

- Recipient editor in the integration options.
- Recipient groups.
- Call sequence / escalation.
- Stop-on-answer behavior.
- Per-recipient language and voice style.
- Webhook callback handling for call status events.
- Template support for message text.
- Reusable notification platform support.
- Optional SMS fallback.

## Security

Phone calls can cost money and can wake people up. Test with conservative automations first. Keep Vonage credentials private and rotate them if exposed.
