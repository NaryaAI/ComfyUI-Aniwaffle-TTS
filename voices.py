"""The voice menu: names in the workflow, voice IDs in the request."""

from __future__ import annotations

import logging
import time
from collections import Counter

from .client import AniwaffleError, list_voices

logger = logging.getLogger(__name__)

# Shown until a key is set. Every workspace has these; the live list replaces them.
BUILT_IN = {
    "Chinatsu": "builtin_voice_070", "Daigo": "builtin_voice_056", "Ellis": "builtin_voice_039",
    "Gaku": "builtin_voice_054", "Indie": "builtin_voice_063", "Itsuki": "builtin_voice_046",
    "Julian": "builtin_voice_057", "Kenta": "builtin_voice_061", "Kohana": "builtin_voice_068",
    "Kosei": "builtin_voice_052", "Maki": "builtin_voice_051", "Miharu": "builtin_voice_067",
    "Nagi": "builtin_voice_062", "Naoto": "builtin_voice_040", "Poppy": "builtin_voice_053",
    "Reiji": "builtin_voice_058", "Reika": "builtin_voice_066", "Ritsuka": "builtin_voice_048",
    "Shiho": "builtin_voice_069", "Sosuke": "builtin_voice_059", "Yukino": "builtin_voice_065",
    "Yuma": "builtin_voice_041",
}
COMMERCIAL = {"Kohana", "Miharu", "Shiho"}
DEFAULT = "Miharu"
NON_COMMERCIAL_NOTE = " (non-commercial)"

# ComfyUI asks for the menu on every page load, refresh and queued prompt.
FRESH_SECONDS = 10.0
RETRY_SECONDS = 60.0


def _menu(listed: list[dict]) -> dict[str, str]:
    """Menu entries and their voice IDs: built-in voices first, those that allow commercial use at the top."""
    def built_in(voice):
        return voice["id"].startswith("builtin_")

    def restricted(voice):
        return voice.get("commercial_use") == "prohibited"

    count = Counter(voice["name"] for voice in listed)
    menu = {}
    for voice in sorted(listed, key=lambda v: (not built_in(v), restricted(v), v["name"].casefold())):
        entry = voice["name"]
        if count[entry] > 1 and not built_in(voice):
            entry += f" ({voice['id'][-8:]})"
        menu[entry + NON_COMMERCIAL_NOTE if restricted(voice) else entry] = voice["id"]
    return menu


class Voices:
    def __init__(self) -> None:
        self._menu = _menu([
            {"id": id, "name": name, "commercial_use": "allowed" if name in COMMERCIAL else "prohibited"}
            for name, id in BUILT_IN.items()])
        self._refresh_at = 0.0

    def load(self, key: str) -> None:
        """Replace the menu with the workspace's voices. Raises AniwaffleError."""
        self._refresh_at = time.monotonic() + RETRY_SECONDS
        self._menu = _menu(list_voices(key))
        self._refresh_at = time.monotonic() + FRESH_SECONDS

    def names(self, key: str) -> list[str]:
        if key and time.monotonic() >= self._refresh_at:
            try:
                self.load(key)
            except AniwaffleError as error:
                logger.warning("[Aniwaffle] Could not load the voice list: %s", error)
        return list(self._menu)

    def resolve(self, choice: str) -> str:
        """The voice ID for a menu entry; a voice ID is accepted as it is."""
        # Without the note, so that a saved workflow still works after a voice's license changes.
        name = choice.removesuffix(NON_COMMERCIAL_NOTE)
        for entry, voice_id in self._menu.items():
            if name in (entry.removesuffix(NON_COMMERCIAL_NOTE), voice_id):
                return voice_id
        raise AniwaffleError(
            f"The voice \"{name}\" is not in this Aniwaffle workspace. "
            "Press R to refresh the list, then choose another voice.")


voices = Voices()
