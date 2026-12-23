# Aniwaffle Text to Speech

Speaks Japanese or English text in an anime-style character voice. Connect the output to **Preview Audio**, **Save Audio**, or any node that takes audio, such as a lip-sync or video node.

Add your API key first: **Settings > Aniwaffle**. Create one at [aniwaffle.com/app/keys](https://aniwaffle.com/app/keys).

## Tags

Write tags in the text to direct the line.

**Emotion**, around the words: `<happy>おかえり！</happy>`
Also `sad`, `angry`, `afraid`, `disgusted`, `surprised`, `embarrassed`.

**Delivery**, around the words: `<whispering>こっちだよ。</whispering>`
Also `shouting`.

**Sounds**, on their own: `[laughing]`
Also `sighing`, `gasping`, `sniffing`, `groaning`, `crying`, `coughing`.

**Position**, around the words, with Waffle Stereo only: `<left:near>ねえ。</left:near>`
Also `left:far`, `right:near`, `right:far`, `center`.

**Adult tags**: `<aroused>` (emotion), `[panting]` and `[licking]` (sounds). They need a paid plan (Starter includes a few trials) and [adult audio](https://aniwaffle.com/docs/authentication#adult-audio) enabled in your workspace settings.

Close every paired tag, and nest them in this order: position, emotion, delivery. For example, `<left:near><happy><whispering>...</whispering></happy></left:near>`. To speak a literal `[` or `<`, write `\[` or `\<`.

## Inputs

- **voice**: built-in voices, then your workspace's own. Press **R** to refresh the list after you add one.
- **model**: *Waffle Mono* is the most expressive. *Waffle Mono Flash* uses half the credits and has subtler emotion. *Waffle Stereo* has two channels and position tags; Free and Starter plans include a few trials.
- **seed**: change it to get another take. It is not sent to Aniwaffle, so the same seed does not reproduce a take.
- **sample_rate** (advanced): Free and Starter plans support 24000 only.

## Credits

Each new take uses credits from the key's workspace. ComfyUI keeps the last result, so running the workflow again without changing this node costs nothing.

## Voices

Audio from a voice marked **(non-commercial)** in the menu is not for commercial use. Among the built-in voices, **Kohana**, **Miharu** and **Shiho** allow it on a paid plan. The Free plan is for personal use.

**Japanese, female**: Chinatsu (cool and clear), Kohana (light and clear), Maki (bright and lively), Miharu (bright and lilting), Nagi (low and even), Reika (smooth and mature), Ritsuka (high and clear), Shiho (calm and even), Yukino (soft and breathy)

**Japanese, male**: Daigo (booming), Gaku (gentle, slightly husky), Itsuki (light and wry), Kenta (low and rough), Kosei (crisp and friendly), Naoto (youthful), Reiji (deep and velvety), Sosuke (calm), Yuma (bright and youthful)

**English**: Ellis (clear and earnest), Indie (soft and airy), Julian (low and smooth), Poppy (warm and gentle)
