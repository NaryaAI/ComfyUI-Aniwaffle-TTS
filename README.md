# Aniwaffle TTS for ComfyUI

English · [日本語](README.ja.md)

Anime-style Japanese and English character voices for your ComfyUI workflows, from the [Aniwaffle](https://aniwaffle.com) API. One node turns text into ComfyUI audio that you can preview, save, or send to lip-sync and video nodes. Tags in the text direct the performance: emotions, whispers, laughter, and the voice's position in stereo.

![Two characters talking: two Aniwaffle nodes joined with Concatenate Audio](docs/two-characters.jpg)

Speech is generated on Aniwaffle's servers, so you need no GPU or model download. You need an Aniwaffle API key, and speech uses that workspace's credits.

## Install

In ComfyUI Manager, search for **Aniwaffle TTS** and install it. Or clone this repository:

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/NaryaAI/ComfyUI-Aniwaffle-TTS
```

Restart ComfyUI. There are no Python packages to install. Requires ComfyUI 0.16.0 or newer; tested with 0.16.0, 0.47.0 and 0.49.0.

## Add your API key

1. [Create an API key](https://aniwaffle.com/app/keys) in Aniwaffle.
2. In ComfyUI, open **Settings > Aniwaffle**, paste the key and select **Save**. ComfyUI checks the key and loads your workspace's voices.

You can set the `ANIWAFFLE_API_KEY` environment variable before starting ComfyUI instead. It takes priority over a saved key.

## Use it

Add **Aniwaffle Text to Speech** (under `audio/Aniwaffle`), or open one of the examples in the **Templates** browser, in the category named after this folder (`aniwaffle-tts` or `ComfyUI-Aniwaffle-TTS`).

| Input | What it does |
| --- | --- |
| `text` | The words to speak, with [tags](#tags). Up to 500 characters on the Free plan and 20,000 on paid plans. |
| `voice` | Built-in voices, then your workspace's own. Press **R** to refresh the list. |
| `model` | **Waffle Mono**: the most expressive. **Waffle Mono Flash**: half the credits, subtler emotion. **Waffle Stereo**: two channels and position tags. |
| `seed` | Change it to get another take. It is not sent to Aniwaffle, so the same seed does not reproduce a take. |
| `sample_rate` | An advanced input. Free and Starter plans support 24000 only. |

ComfyUI keeps the last result. Running a workflow again spends credits only for the Aniwaffle nodes you changed, so give each line of a dialogue its own node and join them with **Concatenate Audio**.

### Tags

```text
<happy>おかえり！</happy> [laughing] <whispering>ずっと待ってたんだよ。</whispering>
```

- Emotions wrap the words: `<happy>`, `<sad>`, `<angry>`, `<afraid>`, `<disgusted>`, `<surprised>`, `<embarrassed>`, `<aroused>`*.
- Delivery wraps the words: `<whispering>`, `<shouting>`.
- Sounds stand alone: `[sighing]`, `[gasping]`, `[sniffing]`, `[laughing]`, `[groaning]`, `[crying]`, `[coughing]`, `[panting]`*, `[licking]`*.
- Positions wrap the words, with Waffle Stereo only: `<center>`, `<left:near>`, `<left:far>`, `<right:near>`, `<right:far>`.

Nest them in this order: position, emotion, delivery. See the [tag guide](https://aniwaffle.com/docs/emotion-tags).

\* Adult tags. They need a paid plan (Starter includes a few trials) and [adult audio](https://aniwaffle.com/docs/authentication#adult-audio) enabled in the workspace settings.

### Commercial use

Audio from a voice marked **(non-commercial)** in the menu is not for commercial use. Among the built-in voices, Kohana, Miharu and Shiho allow it on a paid plan. The Free plan is for personal use. See [usage and billing](https://aniwaffle.com/docs/api-reference#billing).

## Your key and your text

- The key is never part of a workflow, so it is not saved in workflow files or in the metadata of images, videos and audio.
- A key saved in Settings is stored as plain text in ComfyUI's `user/__aniwaffle` folder, which ComfyUI does not serve over HTTP. The settings page can replace or remove the key but never shows it. Everyone who can open your ComfyUI can generate speech with it.
- The node sends the text, the voice ID, the model, the audio format and your key to `aniwaffle.com`. It contacts no other server and collects no usage data. Aniwaffle can keep generated audio in your workspace's history.

## Troubleshooting

| Problem | What to do |
| --- | --- |
| The node says there is no API key | Add one in **Settings > Aniwaffle**. |
| A new voice is missing from the list | Press **R** in ComfyUI. |
| "Select pcm_24000 for this plan" | Set `sample_rate` to 24000 under the advanced inputs. |
| "... is not a Waffle tag" | Fix the tag, or write `\[` or `\<` to speak the character itself. |
| Cancel reacts only after the current line is finished | This is a bug in ComfyUI 0.48 and 0.49 ([fix in progress](https://github.com/Comfy-Org/ComfyUI/pull/18547)). |

Cancelling stops the workflow, but a request that has already been sent can still use credits.

## Development

```bash
pip install aiohttp requests numpy torch pytest ruff
ruff check .
cd tests && pytest
```

The tests run offline and do not need ComfyUI.

## License

BSD-2-Clause. See [LICENSE](LICENSE). Made by the Aniwaffle team.
