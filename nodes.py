"""The Aniwaffle Text to Speech node."""

from __future__ import annotations

import asyncio

import comfy.model_management
import numpy as np
import torch
from comfy_api.latest import io

from .client import Speech, synthesize
from .settings import api_key, require_api_key
from .voices import DEFAULT, voices

MODELS = {
    "Waffle Mono": "waffle:0.1-preview",
    "Waffle Mono Flash": "waffle:0.1-flash-preview",
    "Waffle Stereo": "waffle:0.1-stereo-preview",
}


class AniwaffleTextToSpeech(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        names = voices.names(api_key())
        return io.Schema(
            node_id="AniwaffleTextToSpeech",
            display_name="Aniwaffle Text to Speech",
            category="audio/Aniwaffle",
            description="Speak text in an anime-style character voice. "
            "Direct the delivery with tags in the text, such as <happy>...</happy>, "
            "<whispering>...</whispering> and [laughing]. "
            "Uses your Aniwaffle API key (Settings > Aniwaffle) and that workspace's credits.",
            search_aliases=["tts", "text to speech", "voice", "speech", "anime voice", "japanese tts", "waffle"],
            inputs=[
                io.String.Input(
                    "text",
                    multiline=True,
                    default="<happy>おかえり！</happy> [laughing] <whispering>ずっと待ってたんだよ。</whispering>",
                    tooltip="The words to speak. Emotions and delivery wrap the words: <happy>Hi!</happy>. "
                    "Sounds stand alone: [laughing]. With Waffle Stereo, <left:near>...</left:near> places the voice. "
                    "Up to 500 characters on the Free plan and 20,000 on paid plans.",
                ),
                io.Combo.Input(
                    "voice",
                    options=names,
                    default=DEFAULT if DEFAULT in names else None,
                    tooltip="Built-in voices, then your workspace's own. Press R to refresh the list. "
                    "Audio from a voice marked (non-commercial) is not for commercial use.",
                ),
                io.Combo.Input(
                    "model",
                    options=list(MODELS),
                    default="Waffle Mono",
                    tooltip="Mono: the most expressive. Mono Flash: half the credits of Mono, with subtler emotion. "
                    "Stereo: two channels and position tags; Free and Starter plans include a few trials.",
                ),
                io.Int.Input(
                    "seed",
                    default=0,
                    min=0,
                    max=0xFFFFFFFF,
                    control_after_generate=io.ControlAfterGenerate.fixed,
                    tooltip="Change it to get another take. Aniwaffle does not receive it, "
                    "so the same seed does not reproduce a take. While nothing changes, "
                    "ComfyUI reuses the last take and no credits are spent.",
                ),
                io.Combo.Input(
                    "sample_rate",
                    options=["24000", "44100", "48000"],
                    default="24000",
                    advanced=True,
                    tooltip="Free and Starter plans support 24000 only.",
                ),
            ],
            outputs=[io.Audio.Output()],
        )

    @classmethod
    def validate_inputs(cls, voice) -> bool | str:
        # Replaces ComfyUI's check against the menu, which may not have loaded yet; execute() explains better.
        return True

    @classmethod
    async def execute(cls, text: str, voice: str, model: str, seed: int, sample_rate: str) -> io.NodeOutput:
        key = require_api_key()
        voice_id = voices.resolve(voice)
        speech = await _until_cancelled(synthesize(key, text, voice_id, MODELS[model], int(sample_rate)))
        return io.NodeOutput(to_audio(speech))


def to_audio(speech: Speech) -> dict:
    """ComfyUI audio: float samples shaped [batch, channels, time]."""
    samples = np.frombuffer(speech.pcm, dtype="<i2").reshape(-1, speech.channels)
    waveform = torch.from_numpy(samples.T.astype(np.float32) / 32768.0)
    return {"waveform": waveform.unsqueeze(0), "sample_rate": speech.sample_rate}


async def _until_cancelled(work):
    """Await *work*, but drop it as soon as the user presses Cancel."""
    task = asyncio.ensure_future(work)
    try:
        while not task.done():
            if comfy.model_management.processing_interrupted():
                raise comfy.model_management.InterruptProcessingException()
            await asyncio.wait({task}, timeout=0.25)
        return task.result()
    finally:
        task.cancel()
