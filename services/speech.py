from __future__ import annotations

import importlib.util


def speech_capabilities() -> dict[str, bool]:
    return {
        "speech_recognition": importlib.util.find_spec("speech_recognition") is not None,
        "gtts": importlib.util.find_spec("gtts") is not None,
        "pyttsx3": importlib.util.find_spec("pyttsx3") is not None,
    }
