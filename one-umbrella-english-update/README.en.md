# ☂️ one-umbrella

[中文](README.md)

Let your [SillyTavern](https://github.com/SillyTavern/SillyTavern) characters speak Japanese out loud with [Irodori TTS](https://github.com/Aratako/Irodori-TTS), while you read along in your own language.

```
The umbrella is small, and the rain is loud.
"しょうがないなぁ。ほら、もっとこっち。" (You really are hopeless. Here, come closer.)
```

The Japanese in quotes is spoken, the translation in parentheses is for you, and the narration tells the story.

> **Good to know first:** the project was made in Chinese. The program windows and the example character are in Chinese. English subtitles work with the English prompt below, and there is a small phrase table for the windows.

## What it does

- 🎙️ **Uses your Irodori TTS Desktop voices as they are**, including saved styles, reference audio and voices you trained
- 🎭 **Speaks with feeling.** The model adds a delivery tag to every line. You hear it, but you don't see it
- ⏸️ **Waits while you read.** The pause between two lines grows with the length of the narration between them
- 🧲 **Repairs slips.** When the model puts Japanese outside the quotes, it is moved back in
- 🚪 **Starts everything at once.** Double-click `start.bat`

## What you need

| | |
|---|---|
| Windows 10 or 11 | Other systems are untested |
| NVIDIA GPU | Required by the desktop app, about 3 to 6 GB of VRAM while generating |
| [Python](https://www.python.org/downloads/) 3.9 or newer | Tick **Add python.exe to PATH** in the installer. No extra packages needed |
| [SillyTavern](https://docs.sillytavern.app/installation/windows/) | Already connected to a language model |
| [Irodori TTS Desktop](https://github.com/normalllll/Irodori-TTS-Desktop) | A version with the local API. Written against 0.3.0. Follow its own guide to install it |

## Setup

### 1. The desktop app

Find or design a voice you like on the generation page. Then open the settings and turn on the **local API**, port `7863`.

### 2. Start

Unzip this project somewhere permanent and double-click `start.bat`. It looks for both programs by itself. If it can't find one, drag that folder into the window and press Enter. The first time, type the number of the voice you want.

Three lines with `[好了]` mean that everything is connected.

| In the window | Meaning |
|---|---|
| 桌面版 / 传声筒 / 酒馆 | desktop app / voice bridge / SillyTavern |
| `[好了]` | ready |
| `[停下]` | stopped, the reason follows |
| 输入数字，按回车 | type a number and press Enter |
| 没找到… | not found, drag its folder into the window |

### 3. TTS settings in SillyTavern

Extensions → TTS:

| Setting | Value |
|---|---|
| TTS Provider | `OpenAI Compatible` |
| Provider Endpoint | `http://127.0.0.1:8088/v1/audio/speech` |
| Model | `irodori-tts` |
| Available Voices | any name, for example `umbrella` |
| Enabled | ✅ on |
| Auto Generation | ✅ on |
| Only narrate "quotes" | ⬜ **off**, or the pauses can't follow the narration |

Then pick that voice for your character in the list below.

### 4. Regex

Extensions → Regex → Import. Add both files from the `regex` folder as **global** scripts:

- `hide-voice-tags.json` hides the delivery tags on screen
- `fix-voice-quotes.json` repairs misplaced quotes

### 5. Your character

1. Paste `prompt/format.en.txt` into the **Author's Note**, placed **In-chat** at depth `0`
2. Write a first message that **already uses the tags**. Models copy the first message more faithfully than any instruction:

```
The last train is gone, and only the lost-and-found is still lit.
"[calm, gentle]いらっしゃいませ。何か、お探しですか？" (Welcome. Are you looking for something?)
She glances at your empty hands, then at the rain.
"[playful, teasing]……傘、ですよね。" (...An umbrella, isn't it?)
```

## Every day

Double-click `start.bat`. Keep the two minimized windows and the desktop app open.

## Adjusting

`settings.ini` appears after the first start. Open it in Notepad, save, and restart.

| Key | Meaning | Default |
|---|---|---|
| 最短 | shortest pause, in seconds | `0.6` |
| 每个字 | extra seconds per Chinese character. One English word counts as two | `0.06` |
| 最长 | longest pause, in seconds | `4.0` |

To choose another voice, close the bridge window and run:

```
python tavern_voice.py --choose
```

## Troubleshooting

| Problem | Look here |
|---|---|
| `HTTP 500: Internal server error` in SillyTavern | The bridge isn't running, or it is still waiting for you to choose a voice |
| The desktop app never becomes ready | Turn on its local API |
| Port 8088 is taken | Another bridge or voice server is already open |
| The voice sounds flat | Check the bridge window. If the lines have no `[tags]`, use a tagged first message and start a new chat |
| Tags are visible in the chat | `hide-voice-tags.json` isn't imported yet |

## About voices

The [Irodori model page](https://huggingface.co/Aratako/Irodori-TTS-v5-Small) asks you not to clone anyone's voice, including voice actors and celebrities, without their explicit consent. Please use only recordings that you have the right to use. No voices are included here.

The bridge runs only on your own computer. It collects nothing and sends nothing to the internet.

## Credits

- [Irodori-TTS](https://github.com/Aratako/Irodori-TTS) by Aratako, MIT
- [Irodori-TTS-Desktop](https://github.com/normalllll/Irodori-TTS-Desktop) by normalllll, GPL-3.0
- [SillyTavern](https://github.com/SillyTavern/SillyTavern), AGPL-3.0

This project is independent of them and contains none of their code.

Imagined, listened to and tuned by Rio Aitsuki. Code written together with Claude. The idea for the pauses came from a friend.

## License

[MIT](LICENSE)
