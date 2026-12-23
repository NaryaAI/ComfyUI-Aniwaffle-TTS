"""Aniwaffle text to speech for ComfyUI."""

from comfy_api.latest import ComfyExtension

from . import settings  # noqa: F401  (registers the API key routes)
from .nodes import AniwaffleTextToSpeech

WEB_DIRECTORY = "./web"


class AniwaffleExtension(ComfyExtension):
    async def get_node_list(self):
        return [AniwaffleTextToSpeech]


async def comfy_entrypoint():
    return AniwaffleExtension()
