# Gabbar Phone App v4

English, premium dark UI. Tabs: **Agent | Control | Apps | More**.

- **Agent** - chat + voice commands, media row, quick actions
- **Control** - live laptop screen, touchpad and keyboard on one screen
- **Apps** - laptop apps grid, tap to launch
- **More** - Setup (address, pairing code, AI API key, model), Settings
  (keep screen awake, always-listen voice, floating bubble, screen
  refresh/quality, touchpad speed, accent color, always-on display),
  System monitor, Clipboard sync, Routines, History & Favorites

Connection: Wi-Fi IP, Tailscale 100.x IP, or a full HTTPS link.
Pairing code is sent as the `X-Gabbar-Token` header and saved on the phone.

Floating bubble needs "Display over other apps" permission
(More > Settings > Floating shortcut bubble). Tap = voice, long-press = lock PC.
Long-press the app icon for Voice / Live Control / Lock PC shortcuts.

## Signing

CI signs with one permanent keystore from environment variables
(`KEYSTORE_PATH`, `KEYSTORE_PASSWORD`, `KEY_ALIAS`, `KEY_PASSWORD`)
so updates install over the previous version. Without them, local
builds fall back to debug signing. Never commit the keystore.
