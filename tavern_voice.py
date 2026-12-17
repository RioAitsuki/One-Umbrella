"""让酒馆直接用 Irodori TTS Desktop 说话。

桌面版负责发声，所以声音、参考音频、风格描述、种子、步数，全都和桌面版里保存的一样。
不用安装东西，也不会改动桌面版的文件。

    python tavern_voice.py            启动
    python tavern_voice.py --choose   重新选默认的声音
    python tavern_voice.py yoiko      酒馆里叫 yoiko 的声音，单独选一个
"""
import configparser
import json
import re
import struct
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

VERSION = "0.1.0"
HERE = Path(__file__).resolve().parent
SETTINGS = HERE / "settings.ini"
REMEMBERED = HERE / "remembered.json"
ANY = "*"  # 没有单独选过声音的名字，都用这一个
DEFAULT_SETTINGS = """\
; one-umbrella 的设置。用记事本改完，保存，再重新打开 start.bat。
; 改乱了就删掉这个文件，下次启动会生成一份新的。

[停顿]
; 两句台词之间没有旁白时，停几秒
最短 = 0.6
; 旁白每多一个字，多停几秒
每个字 = 0.06
; 最多停几秒
最长 = 4.0

[文件夹]
; 留空就自动寻找
酒馆 =
桌面版 =

[端口]
酒馆 = 8000
桌面版 = 7863
传声筒 = 8088
"""


class Problem(Exception):
    pass


def read_settings():
    if not SETTINGS.exists():
        SETTINGS.write_text(DEFAULT_SETTINGS, encoding="utf-8-sig")
    content = SETTINGS.read_bytes()
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("gbk", "replace")  # 旧版记事本存的
    settings = configparser.ConfigParser(interpolation=None)
    settings.read_string(DEFAULT_SETTINGS)
    try:
        settings.read_string(text)
        for name in settings["停顿"]:
            if not 0 <= settings.getfloat("停顿", name) <= 60:
                raise ValueError(f"{name} 要在 0 到 60 之间")
        for name in settings["端口"]:
            settings.getint("端口", name)
    except (configparser.Error, ValueError) as error:
        raise Problem(f"settings.ini 里有一处看不懂：{error}\n改好它，或者删掉它重新生成。") from None
    return settings


def remembered():
    """程序自己记的事：选过的声音，找到的文件夹。"""
    try:
        saved = json.loads(REMEMBERED.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        saved = {}
    if not isinstance(saved, dict):
        saved = {}
    return {key: dict(saved.get(key) or {}) for key in ("voices", "folders")}


def remember(section, values):
    saved = remembered()
    saved[section].update(values)
    REMEMBERED.write_text(json.dumps(saved, ensure_ascii=False, indent=2), encoding="utf-8")


# 本机地址不走代理，开着加速器也能连上。
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
ONE_AT_A_TIME = threading.Lock()
desktop_port = 7863  # main() 里按 settings.ini 改
PAIRS = {'"': '"', "“": "”", "＂": "＂", "「": "」", "『": "』"}
TAG = re.compile(r"\[[^\]]*\]")
# 这些标签自己就有声音，没有台词也可以念。
SOUNDS = re.compile(r"giggl|chuckl|laugh|inhal|exhal|breath\b|sigh|gasp|hum|sniff|sob|yawn|moan|groan", re.I)
KANA = re.compile(r"[ぁ-んァ-ヺ]")
HIRAGANA = re.compile(r"[ぁ-ん]")
HAN = re.compile(r"[一-鿿]")
# 日语里不会出现的字，用来认出中文旁白。
CHINESE = re.compile(r"[她你您这说们吗呢么时对过边还让给话见头发长门间问东车两为样从轻觉听脸颤绕线]")
# 中文旁白里的 "啊"了一声，不是台词。
CRY = re.compile(r"[啊呀嗯哦诶欸唔哎嘿哈哼咦呜噢哇喂好是的\W]*")
TRANSLATION = re.compile(r"\s*[（(](?:[^（()）]|[（(][^（()）]*[)）])*[)）]")
ASIDE = re.compile(r"[（(][^（()）]{0,8}[)）]")  # 台词里的（笑）


def call(path, body=None, raw=False):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(
        f"http://127.0.0.1:{desktop_port}{path}", data=data, headers={"Content-Type": "application/json"}
    )
    with OPENER.open(request, timeout=30) as answer:
        content = answer.read()
    return content if raw else json.loads(content)


def reason(error):
    try:
        return json.loads(error.read()).get("error") or str(error)
    except (ValueError, AttributeError):
        return str(error)


def is_line(words, after, tagged):
    """引号里的这段，是要念的日语台词吗？words 已经去掉了标签。"""
    if CHINESE.search(words) or "（" in words:
        return False
    if not (KANA.search(words) or HAN.search(words)) or CRY.fullmatch(words):
        return False
    if tagged or HIRAGANA.search(words):
        return True
    # 只有片假名或汉字：后面跟着翻译才算台词，招牌上的 "カフェ" 不算。
    ends = re.match(r"\s*\.\s*[\"“＂]|\s*$", after)
    return bool(TRANSLATION.match(after) or ends)


def count(narration):
    """旁白有几个字。标点和空格不算，一个英文单词算两个字。"""
    return sum(2 if word.isascii() else 1 for word in re.findall(r"[A-Za-z0-9']+|[^\W_]", TAG.sub("", narration)))


def split(text):
    """把一整条回复拆成 [(台词, 它前面的旁白字数), ...]"""
    lines, tags, narration, i = [], "", "", 0
    if not any(mark in text for mark in PAIRS):
        # 没有引号：纯日语就念，中文旁白就跳过。
        bare = TAG.sub("", text)
        return [(text.strip(), 0)] if KANA.search(bare) and not CHINESE.search(bare) else []
    while i < len(text):
        end = text.find(PAIRS[text[i]], i + 1) if text[i] in PAIRS else -1
        if end < 0:
            narration += text[i]
            i += 1
            continue
        line, after = ASIDE.sub("", text[i + 1 : end]).strip(), text[end + 1 :]
        spoken = TAG.sub("", line)
        if not re.search(r"\w", spoken):
            tags += "".join(TAG.findall(line))  # 只有标签，留给下一句用
        elif is_line(spoken, after, bool(tags) or spoken != line):
            if line[-1] not in "。！？!?…~～♪♡♥])>":
                line += "。"
            lines.append((tags + line, count(narration)))
            tags, narration = "", ""
        elif len(spoken) > 12:
            # 一大段中文，多半是前面漏了半个引号。只跳过这一个符号，从下一个字重新认。
            i += 1
            continue
        else:
            narration += spoken
        i = end + 1
        translation = TRANSLATION.match(text, i)
        if translation:
            i = translation.end()  # 翻译是边听边看的，不算进停顿
    sounds = "".join(tag for tag in TAG.findall(tags) if SOUNDS.search(tag))
    if sounds and lines:
        lines[-1] = (lines[-1][0] + sounds, lines[-1][1])
    elif sounds:
        lines.append((sounds + "……", 0))
    return lines


def pause_for(words, rules):
    return min(rules["最长"], rules["最短"] + words * rules["每个字"])


def open_wav(content):
    """拆开一个 wav：(格式说明, 声音数据)"""
    if content[:4] != b"RIFF" or content[8:12] != b"WAVE":
        raise Problem("桌面版给的不是 wav 声音")
    form, at = None, 12
    while at + 8 <= len(content):
        name, size = struct.unpack("<4sI", content[at : at + 8])
        body = content[at + 8 : at + 8 + size]
        if name == b"fmt ":
            form = body
        elif name == b"data" and form:
            return form, body
        at += 8 + size + size % 2
    raise Problem("桌面版给的声音文件不完整")


def make_wav(form, sound):
    body = b"WAVEfmt " + struct.pack("<I", len(form)) + form
    body += b"data" + struct.pack("<I", len(sound)) + sound + b"\0" * (len(sound) % 2)
    return b"RIFF" + struct.pack("<I", len(body)) + body


def join(clips, pauses):
    """台词 + 安静 + 台词，接成一个文件。pauses 比 clips 少一个。"""
    form, sound = open_wav(clips[0])
    rate, frame = struct.unpack("<I4xH", form[4:14])
    for clip, seconds in zip(clips[1:], pauses):
        other, more = open_wav(clip)
        if other[:16] != form[:16]:
            raise Problem("几句台词的声音格式不一样，接不起来")
        sound += bytes(round(seconds * rate) * frame) + more
    return make_wav(form, sound)


def silence():
    """没有台词的消息，安静地跳过，不让酒馆弹红色的错误。"""
    return make_wav(struct.pack("<HHIIHH", 1, 1, 48000, 96000, 2, 16), bytes(2 * 48000 // 5))


def record(lines, voice_id, speed=1.0):
    """请桌面版把几句台词一句一句录好，按顺序还回来。"""
    body = {"voice_id": voice_id}
    if speed and abs(speed - 1) > 0.01:
        body["duration_scale"] = min(3, max(0.3, 1 / speed))
    if len(lines) == 1:
        path, body = "/v1/generate", {**body, "text": lines[0], "num_candidates": 1}
    else:
        path, body = "/v1/batch", {**body, "items": lines}
    give_up = time.time() + 300
    while True:
        try:
            task = call(path, body)["task_id"]
            break
        except urllib.error.HTTPError as error:
            if error.code == 409 and time.time() < give_up:
                time.sleep(0.5)  # 桌面版正忙，等它做完
                continue
            raise Problem(reason(error)) from None
    while time.time() < give_up:
        state = call(f"/v1/tasks/{task}")
        if state["status"] == "completed" and len(state.get("records") or []) == len(lines):
            return [call(one["audio_url"], raw=True) for one in state["records"]]
        if state["status"] in ("failed", "stopped", "interrupted", "completed"):
            raise Problem(f"桌面版没有生成成功：{state.get('message')}")
        time.sleep(0.15)
    raise Problem("等了五分钟还没有生成出来")


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def reply(self, status, content, kind="application/json; charset=utf-8"):
        if not isinstance(content, bytes):
            content = json.dumps(content, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        self.reply(200, {"app": "one-umbrella", "version": VERSION, "voices": list(self.server.names)})

    def do_POST(self):
        content = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.headers.get("Origin"):  # 只给酒馆的后台用，不给网页用
            return self.reply(403, {"error": "forbidden"})
        if self.path.rstrip("/") != "/v1/audio/speech":
            return self.reply(404, {"error": "not found"})
        try:
            asked = json.loads(content)
            name, script = str(asked.get("voice")), split(str(asked.get("input") or ""))
            voice_id = self.server.names.get(name, self.server.names[ANY])
            if not script:
                print(f"\n[{name}] 这条没有台词，跳过")
                return self.reply(200, silence(), "audio/wav")
            print(f"\n[{name}] {len(script)} 句")
            pauses = [pause_for(words, self.server.rules) for _, words in script[1:]]
            for number, (line, words) in enumerate(script):
                if number:
                    print(f"      …… 停 {pauses[number - 1]:.1f} 秒（旁白 {words} 字）")
                print(f"  {line}")
            start = time.time()
            with ONE_AT_A_TIME:
                clips = record(
                    [line for line, _ in script],
                    voice_id,
                    float(asked.get("speed") or 1),
                )
            audio = join(clips, pauses) if pauses else clips[0]
            print(f"  好了，用了 {time.time() - start:.1f} 秒")
            self.reply(200, audio, "audio/wav")
        except Problem as problem:
            print(f"  [没成功] {problem}")
            self.reply(500, {"error": str(problem)})
        except (urllib.error.URLError, OSError) as error:
            print(f"  [没成功] 连不上桌面版，看看它是不是关掉了。{error}")
            self.reply(500, {"error": "Irodori TTS Desktop is not reachable"})
        except (ValueError, TypeError, KeyError) as error:
            print(f"  [没成功] {error!r}")
            self.reply(400, {"error": repr(error)})

    def log_message(self, *args):
        pass


class Server(ThreadingHTTPServer):
    # Windows 上开着它的话，两个程序会悄悄抢同一个端口。
    allow_reuse_address = False
    daemon_threads = True


def desktop_voices():
    told = False
    while True:
        try:
            return [v for v in call("/v1/voices")["voices"] if v.get("ready", True)]
        except (urllib.error.URLError, OSError, ValueError):
            if not told:
                print("还连不上桌面版。请打开 Irodori TTS Desktop，在设置里打开 本地 API，")
                print("打开以后这里会自己继续……")
                told = True
            time.sleep(2)


def choose(question, voices):
    print(f"\n{question}\n")
    for number, voice in enumerate(voices, 1):
        print(f"  {number}.  {voice['name']}")
    while True:
        answer = input("\n输入数字，按回车：").strip()
        if answer.isdigit() and 1 <= int(answer) <= len(voices):
            return voices[int(answer) - 1]["id"]
        print("没有这个数字，再试一次。")


def main():
    global desktop_port
    print(f"== one-umbrella {VERSION}  传声筒 ==")
    settings = read_settings()
    desktop_port = settings.getint("端口", "桌面版")
    port = settings.getint("端口", "传声筒")
    try:
        # 先占住端口，占不到就不用选声音了。
        server = Server(("127.0.0.1", port), Handler, bind_and_activate=False)
        server.server_bind()
    except OSError:
        raise Problem(f"端口 {port} 被占用了。看看是不是已经开着一个传声筒，或者旧的语音服务器。") from None
    voices = desktop_voices()
    labels = {voice["id"]: voice["name"] for voice in voices}
    # 桌面版里已经删掉的声音要重新选。
    names = {name: voice for name, voice in remembered()["voices"].items() if voice in labels}
    asked = sys.argv[1:]
    if ANY not in names or "--choose" in asked:
        names[ANY] = choose("酒馆里的角色，用桌面版的哪个声音？", voices)
    for name in asked:
        if not name.startswith("-"):
            names[name] = choose(f"酒馆里的 {name}，用桌面版的哪个声音？", voices)
    remember("voices", names)
    server.names = names
    server.rules = {name: settings.getfloat("停顿", name) for name in settings["停顿"]}
    server.server_activate()
    print(f"\n  默认声音  →  {labels[names[ANY]]}")
    for name, voice in names.items():
        if name != ANY:
            print(f"  {name}  →  {labels[voice]}")
    print("\n准备好了，去酒馆聊天吧。这个窗口和桌面版都要开着。")
    server.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n再见。")
    except Problem as problem:
        print(f"\n[停下] {problem}")
        input("\n按回车关闭。")
        sys.exit(1)
