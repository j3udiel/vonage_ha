# Vonage HA Voice Alerts

Custom Home Assistant integration for outbound text-to-speech alert calls through Vonage Voice API.

The goal is to replace ad-hoc `curl` commands in `configuration.yaml` with a proper HACS-installable integration that can be used by Alarmo, automations, scripts, water leak alerts, smoke alarms, and other critical notifications.

## Status

Version 0.1.4 includes error handling and call outcome tracking. It supports:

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
- Read-only connection checks and manual status refresh.
- Bounded GET polling after call creation, without automatic call retries.
- Persistence of the latest technical outcome and masking of the recipient.

Future versions should add a proper recipient manager, recipient groups, call escalation, per-recipient language/style, confirmation prompts, and event callbacks.

Requires Home Assistant 2024.12 or later for the options-flow and config-entry
background-task APIs. The repaired flow has been validated on Home Assistant
2026.11.2, including a received call, the full spoken message and a final
`completed` state. Automated tests use HTTP and Home Assistant doubles; they do
not place calls or claim coverage of every supported Home Assistant release.

The options flow uses Home Assistant's [managed config-entry property](https://developers.home-assistant.io/blog/2024/11/12/options-flow/).

### Upgrading from 0.1.3

The existing config entry, service names and entity unique IDs are retained.
Numeric values previously stored as `voiceName`, such as `"1"`, are interpreted
as a style. Explicit styles and premium settings continue to work. No credential
rotation or new Vonage application is required by this update. Restart Home
Assistant after installing updated Python modules.

Old external shell commands with a hard-coded JWT are not maintained by HACS.
Replace those callers with `vonage_ha.call`; do not copy a reusable JWT into YAML.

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

## Vonage / Nexmo setup for outbound alarm calls

This integration uses Vonage to place outbound calls from Home Assistant, for example to notify you when an alarm is triggered.

### 1. Create a Vonage account

1. Go to Vonage Communications APIs and create an account.
2. Add billing credit. Trial accounts may have limitations.
3. In the Vonage dashboard, copy your account `API Key` and `API Secret` for general account/API access.

Important: this Home Assistant integration places Voice API calls using a Vonage Voice API application, so the fields you configure in Home Assistant are the `Application ID` and `Private key PEM`, not the account `API Key` and `API Secret`.

### 2. Create a Voice API application

1. In the Vonage dashboard, create a new application.
2. Enable the Voice capability.
3. Generate and download the private key.
4. Copy the application ID.
5. Link your outbound caller number to the application if Vonage requires it for your account setup.

You will use these values in Home Assistant:

```text
Vonage application ID = Application ID from the Voice API application
Private key PEM       = downloaded private key contents
Vonage from number    = your Vonage/BYON caller ID number
```

### 3. Decide how you want to use the caller ID

There are two common options.

#### Option A: Buy a Vonage number

You request a new virtual number from Vonage.

For Spanish landline numbers, Vonage may ask for proof of address, such as:

- Utility bill.
- Business registration document.
- Other document showing your name/company and address.

Vonage may require address documentation for some countries or numbers before activation.

#### Option B: BYON / Bring Your Own Number

BYON means "Bring Your Own Number".

In this mode, you keep your current number with your existing provider and only use it as caller ID in Vonage.

Important: this is not the same as porting the number.

Vonage may ask for:

- Proof of ownership of the number, for example:
  - Phone bill.
  - Invoice.
  - Screenshot from your provider portal.
  - Email showing your name and the phone number.
- A signed LOA / Letter of Agency.
- The number you want to use as caller ID.

When sending the LOA, make it clear that you do not want to port or transfer the number.

Example message:

```text
Hi Vonage,

Please find attached the signed LOA and proof of ownership for my number.

Just to clarify, I would like to use this number under the BYON approach only,
as caller ID, and I do not want to transfer or port the number from my current
provider.

Please confirm that the number will remain active with my current carrier.

Best regards,
```

### 4. Fill the LOA

Typical LOA fields:

- Customer name.
- Service address.
- Current phone number.
- Current carrier/provider.
- Account number, if available.
- Signature.
- Printed name.
- Date.

If you do not know the account number, use `N/A`.

For Spanish mobile providers, use the provider name, for example:

```text
Current carrier: Simyo
```

### 5. Configure the integration

In Home Assistant, configure the Vonage Voice API application credentials:

```text
Vonage application ID: "YOUR_VONAGE_APPLICATION_ID"
Private key PEM: "-----BEGIN PRIVATE KEY-----..."
Vonage from number: "34XXXXXXXXX"
Default recipient phone number: "34XXXXXXXXX"
```

Use international phone numbers without spaces. E.164 with `+` is common in Vonage documentation, but this integration also works with the plain international digits format used by the Vonage Voice API examples:

```text
+34600111222
34600111222
```

### 6. Security recommendations

Do not commit secrets to GitHub.

For this UI-based integration, credentials are stored by Home Assistant in the config entry storage. Protect your Home Assistant backups, because they can contain the private key.

If you ever paste a private key, API secret, or long-lived Home Assistant token into a chat, issue, log, or public place, rotate it.

### 7. Notes

- BYON only uses your existing number as caller ID.
- Buying a Vonage number gives you a new virtual number.
- Some countries require extra documentation before numbers can be activated.
- Always confirm with Vonage support whether the process is BYON or number porting.
- This integration does not need `configuration.yaml` or `secrets.yaml`; configure it from the Home Assistant UI.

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

This service and the test button create real calls to the configured default
recipient. The default message is a short Spanish Home Assistant test message.

### `vonage_ha.check_connection`

Authenticate with a GET request without creating a telephone call:

```yaml
action: vonage_ha.check_connection
response_variable: vonage_connection
```

This action requires a response variable in scripts. A successful response has
`authentication: verified`, `http_status: 200` and `call_created: false`.

### `vonage_ha.refresh_status`

Query the last known call UUID without starting another call:

```yaml
action: vonage_ha.refresh_status
response_variable: vonage_result
```

All four actions accept `config_entry_id`, required when multiple Vonage entries
exist. The call actions optionally return the accepted UUID and status; that
immediate response does not prove the call completed.

## Outcomes and privacy

After acceptance, the integration makes at most 36 status GET requests, spaced
at least five seconds apart. It stops on a final status or a query error. A
timeout or ambiguous creation response is marked `unknown`; no POST is retried.
Concurrent calls through the same entry are rejected while its monitor is active.

The status sensor includes `last_attempt`, `last_observed`, `http_status`,
`outcome_verified` and `observation_source`. `http_status` describes the most
recent observed HTTP operation, so it can change from creation's 201 to a GET's
200. `outcome_verified: true` means a final outcome was read, including `failed`;
it does not mean success. `last_error` records request/query errors, not a carrier
failure code that was never returned by the API. If polling ends before a final
result, use `refresh_status` to query the existing call.

`audio_verified` remains false because the API cannot establish that a person
heard the complete message. `completed` and HTTP 200/201 do not replace a human
audio check. This version has no event webhooks or DTMF handler; the sensor
reports `webhook_status: not_configured` and a null last webhook event.

Only the recipient's final two digits and technical state are persisted. The
UUID remains accessible through the authenticated HA sensor. Message text, JWTs,
private keys, full recipients and raw API error bodies are not stored in the
integration's result record or emitted in its logs. After a restart, an unfinished
attempt is restored as `unknown` and is never automatically redialled.

## Development checks

Run the tests without Home Assistant credentials or a Vonage account:

```sh
python -m pip install -r requirements-test.txt
python -m pytest -q
ruff check .
ruff format --check .
```

The tests cover JWT signature and lifetime, legacy numeric voice styles, API
failures and ambiguous responses, no retries, recipient redaction, duplicate
protection, and bounded observation of final call status. The runtime tests use
minimal Home Assistant doubles; installation and real audio validation are
separate checks.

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
