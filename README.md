# ☂️ one-umbrella

让 [SillyTavern](https://github.com/SillyTavern/SillyTavern)（酒馆）里的角色，用 [Irodori TTS](https://github.com/Aratako/Irodori-TTS) 开口说日语，同时给你看中文字幕。

*Let SillyTavern characters speak expressive Japanese through Irodori TTS Desktop, with Chinese subtitles. The guide below is in Chinese.*

```
伞很小，雨声很大。
"しょうがないなぁ。ほら、もっとこっち。"（真拿你没办法。来，再靠近一点。）
```

双引号里的日语会被念出来，括号里的中文是给你看的，旁白负责讲故事。

## 它做了什么

- 🎙️ **直接用桌面版的声音**：在桌面版里调好的风格、参考音频和训练过的声音，酒馆里原样沿用
- 🎭 **带着情绪念**：模型会给每句台词写上语气标签，画面上看不见，声音里听得到
- ⏸️ **等你读完旁白**：两句台词之间的停顿，按旁白的字数自动变长变短
- 🧲 **自动纠错**：模型把日语写到引号外面时，会被抓回来
- 🚪 **一键启动**：双击 `start.bat`，桌面版、传声筒和酒馆一起打开

## 需要什么

| 东西 | 说明 |
|---|---|
| Windows 10 或 11 | 其他系统没有试过 |
| NVIDIA 显卡 | 桌面版的要求，生成约需 3 到 6 GB 显存 |
| [Python](https://www.python.org/downloads/) 3.9 以上 | 安装时勾选 **Add python.exe to PATH**，不需要再装别的包 |
| [SillyTavern](https://docs.sillytavern.app/installation/windows/) | 已经能正常聊天，也就是接好了一个语言模型 |
| [Irodori TTS Desktop](https://github.com/normalllll/Irodori-TTS-Desktop) | 带本地 API 的版本，本项目对照 0.3.0 编写。安装方法以它的说明为准 |

## 第一次安装

### 一、桌面版

1. 打开 Irodori TTS Desktop，在**生成**页试几句，直到喜欢上一个声音
2. 在**设置**里打开**本地 API**，端口保持 `7863`

不会训练也没关系，用一句话描述就能捏出声音。试听可以用这句：

```
[fondly exasperated, gentle]しょうがないなぁ。
```

### 二、启动

1. 把本项目解压到一个固定的文件夹
2. 双击 `start.bat`
3. 它会自己找桌面版和酒馆。找不到的话，把对应的文件夹拖进窗口，按回车
4. 第一次会让你选一个声音，输入数字，按回车

看到三个 `[好了]`，就全部接通了。

### 三、酒馆的语音设置

顶栏三个方块的图标 → TTS：

| 设置 | 填什么 |
|---|---|
| 文本转语音服务商 | `OpenAI Compatible` |
| Provider Endpoint | `http://127.0.0.1:8088/v1/audio/speech` |
| Model | `irodori-tts` |
| Available Voices | 随便起一个名字，比如 `umbrella` |
| 已启用 | ✅ 勾上 |
| 自动生成 | ✅ 勾上 |
| 只朗读引号内文本 | ⬜ **不要勾**，不然没办法按旁白算停顿 |

然后在下面的角色列表里，给角色选上刚才起的那个声音。

### 四、正则

同样在三个方块里，找到**正则** → **导入正则**，把 `regex` 文件夹里的两个文件都导入成**全局**：

- `hide-voice-tags.json`：把语气标签从画面上藏起来
- `fix-voice-quotes.json`：把写歪的引号扶正

### 五、请她登场

在**角色管理**里导入 `example/shigure.json`。她叫しぐれ，在深夜的车站看管失物，会借给你一把伞。格式已经写在她的卡里，导入就能聊。

想用自己的角色，要做两件事：

1. 把 `prompt/format.txt` 的内容贴进**作者注释**，位置选聊天中，深度 `0`
2. 写一段**带标签的开场白**。模型最爱模仿开场白，这一步比任何提示词都有用

## 以后每天

双击 `start.bat`。两个最小化的黑窗口和桌面版都不要关。

## 想调一调

第一次启动后，文件夹里会多出 `settings.ini`，用记事本打开就能改停顿、端口和文件夹位置。改完重新启动。更新本项目时，它和 `remembered.json` 都不会被覆盖。

换声音：在文件夹里打开命令行，运行

```
python tavern_voice.py --choose
```

给某个角色单独配声音：在酒馆的 Available Voices 里加一个名字，用英文逗号隔开，比如 `umbrella,yoiko`，再运行

```
python tavern_voice.py yoiko
```

运行前先关掉正在开着的传声筒窗口。

## 遇到问题

| 现象 | 看这里 |
|---|---|
| 桌面版一直没接通 | 设置里的本地 API 没打开，或者端口改过 |
| 端口 8088 被占用 | 已经开着一个传声筒，或者别的语音服务器 |
| 完全没有声音 | 看传声筒窗口里有没有冒出台词。没有就检查酒馆的语音设置 |
| 念得很平 | 看传声筒窗口里的台词前面有没有 `[英文标签]`。没有就换一段带标签的开场白，开始新聊天 |
| 还是没有标签 | 正在用的预设里可能写了不许用英文，改掉那一句 |
| 画面上露出标签 | `hide-voice-tags.json` 还没有导入 |
| 连中文旁白也念出来 | 正在运行的不是本项目的传声筒 |
| 停顿太长或太短 | 改 `settings.ini` 里的**每个字** |

## 它是怎么工作的

```
💬 酒馆收到模型的回复
│
├── 🧲 正则：扶正引号，藏起标签
│
└── 📮 传声筒 tavern_voice.py
    ├── ✂️ 把台词和旁白拆开
    ├── 🧮 数旁白的字，算出停几秒
    ├── 🎙️ 请桌面版一句一句录好
    └── 📼 中间接上一段安静，拼成一个文件，交还给酒馆播放
```

传声筒只在自己的电脑上工作，不连外网，不收集任何东西。

## 关于声音

Irodori 的[模型说明](https://huggingface.co/Aratako/Irodori-TTS-v5-Small)要求：未经本人明确同意，不要克隆声优、名人等任何人的声音。请只使用你有权使用的录音。

本项目不附带任何声音。

## 致谢

- [Irodori-TTS](https://github.com/Aratako/Irodori-TTS)，作者 Aratako，MIT 许可
- [Irodori-TTS-Desktop](https://github.com/normalllll/Irodori-TTS-Desktop)，作者 normalllll，GPL-3.0 许可
- [SillyTavern](https://github.com/SillyTavern/SillyTavern)，AGPL-3.0 许可

本项目与它们没有从属关系，也不包含它们的代码。

由 Rio Aitsuki 构思、试听和调校，代码与 Claude 协作完成。停顿的点子来自一位朋友。

## 许可

[MIT](LICENSE)
