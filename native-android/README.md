# UM AI native calling proof of concept

This experimental Capacitor plugin requests CALL_PHONE and RECORD_AUDIO, places a SIM call with ACTION_CALL, enables speakerphone, and attempts Android SpeechRecognizer + TextToSpeech while the cellular call is active.

IMPORTANT: Android/OEM/Google speech service may suspend or mute microphone capture during a cellular call. Third-party apps cannot access cellular downlink/uplink directly. Therefore live two-way AI conversation is not guaranteed and must be tested on the target phone. The app must disclose that it is an AI assistant and obtain the called person's consent before recording/transcribing or continuing an automated conversation. No covert recording.
