# Changelog

## 0.1.4

- Distinguish an accepted request from a completed telephone call. Observe the
  final outcome through bounded GET polling and persist the latest technical state.
- Report controlled HTTP/authentication errors and ambiguous results without
  exposing response bodies, credentials or full recipient numbers. Never retry
  call creation automatically.
- Interpret legacy numeric voice values as styles and preserve explicit style
  and premium selections.
- Use the current Home Assistant options-flow property instead of assigning it.
- Add read-only `check_connection` and `refresh_status` actions, retaining the
  existing call services, configuration and entity IDs.
- Keep fresh five-minute RS256 JWTs and verified TLS. No credential migration is
  required by the update.
- Require Home Assistant 2024.12 or newer for the APIs used by this version.
- Add offline regression tests and documentation of outcome/audio limitations.
