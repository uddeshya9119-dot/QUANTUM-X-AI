# QUANTUM X AI

Next Generation Advanced Mobile AI.

## Features currently in the repository
- AI chat backend with configured provider fallback
- Multi-agent planning, drafting and review
- Live web reference lookup
- Android voice input plugin and app launcher plugin
- Local browser conversation memory
- Optional background draft queue (requires a separately deployed worker and persistent storage)

## Integrations not yet enabled
- Gmail and Google Calendar are **not connected to this app**. A ChatGPT connector connection does not grant this Render service access.
- Google OAuth client credentials, a secure per-user token store, and an authenticated integration UI/API are still required before Gmail or Calendar actions can be enabled.
- Browser automation is not implemented. The agent-task endpoint drafts and reviews tasks; it does not control a remote browser or phone.
- Cloud memory is not enabled.

## Background worker
The API can report a worker as running only when `background_worker.py` is launched as a separate process and its heartbeat file is fresh. Configure `UM_TASK_DB` on persistent storage and `UM_WORKER_TOKEN` for the API/worker. A free Render web service does not automatically start a second worker process.

## Android build
The GitHub Actions workflow builds a debug APK. A successful build does not prove microphone behavior on every physical phone; test the APK on-device before release.

## Mission
Build a powerful, permission-based AI assistant with honest capability reporting.
