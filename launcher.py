"""一键启动：Irodori TTS Desktop、传声筒、酒馆。双击 start.bat 就会运行这里。"""
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

from tavern_voice import ANY, HERE, OPENER, VERSION, Problem, read_settings, remember, remembered

NEW_WINDOW = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
ON_ITS_OWN = getattr(subprocess, "DETACHED_PROCESS", 0)
SKIP = {"windows", "$recycle.bin", "system volume information", "node_modules", "programdata"}


def get(port, path="/"):
    """网页内容；还没开就是 None。"""
    try:
        with OPENER.open(f"http://127.0.0.1:{port}{path}", timeout=2) as answer:
            return answer.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        return error.read().decode("utf-8", "replace")
    except (urllib.error.URLError, OSError, ValueError):
        return None


def folders_in(folder):
    try:
        return [Path(item.path) for item in os.scandir(folder) if item.is_dir()]
    except OSError:
        return []


def search(word):
    """在常见的地方找名字里带 word 的文件夹，往下看两层。"""
    home = Path.home()
    roots = [HERE.parent, home, *(home / name for name in ("Desktop", "Downloads", "Documents"))]
    if os.environ.get("LOCALAPPDATA"):
        roots.append(Path(os.environ["LOCALAPPDATA"]))
    roots += [Path(f"{letter}:\\") for letter in "CDEFGHIJKLMNOPQRSTUVWXYZ" if os.name == "nt"]
    for root in roots:
        for first in folders_in(root):
            if first.name.lower() in SKIP:
                continue
            for folder in [first, *folders_in(first)]:
                if word in folder.name.lower():
                    yield folder
                    yield from folders_in(folder)


def tavern_in(folder):
    """这个文件夹是酒馆吗？是就给出 Start.bat。"""
    if (folder / "Start.bat").is_file() and (folder / "server.js").is_file():
        return folder / "Start.bat"
    return None


def desktop_in(folder):
    """这个文件夹里有桌面版吗？有就给出它的程序。"""
    try:
        programs = sorted(folder.glob("Irodori*.exe"))
    except OSError:
        return None
    for program in programs:
        if not any(word in program.name.lower() for word in ("unins", "setup", "install")):
            return program
    return None


def find(name, word, check, settings):
    """依次看：settings.ini 写的，上次找到的，自动搜索的，最后问你。"""
    written = settings.get("文件夹", name).strip().strip('"')
    if written:
        found = check(Path(written))
        if not found:
            raise Problem(f"settings.ini 里写的{name}文件夹不对：{written}")
        return found
    last = remembered()["folders"].get(name)
    found = check(Path(last)) if last else None
    if not found:
        print(f"正在找{name}……")
        found = next(filter(None, map(check, search(word))), None)
    while not found:
        print(f"没找到{name}。请把它的文件夹拖进这个窗口，再按回车。")
        if name == "桌面版":
            print("如果你是从源码运行桌面版的，就先自己打开它，然后直接按回车。")
        answer = input("> ").strip().strip('"')
        if not answer:
            return None
        found = check(Path(answer))
    remember("folders", {name: str(found.parent)})
    print(f"  {name}：{found.parent}")
    return found


def open_window(command, folder, small):
    options = {}
    if small and hasattr(subprocess, "STARTUPINFO"):
        info = subprocess.STARTUPINFO()
        info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        info.wShowWindow = 7  # 最小化，不抢焦点
        options["startupinfo"] = info
    subprocess.Popen(command, cwd=str(folder), creationflags=NEW_WINDOW, **options)


def main():
    print(f"== one-umbrella {VERSION} ==\n")
    settings = read_settings()
    ports = {name: settings.getint("端口", name) for name in settings["端口"]}

    def desktop_ready():
        return "Irodori" in (get(ports["桌面版"], "/v1/status") or "")

    def tavern_ready():
        return "SillyTavern" in (get(ports["酒馆"]) or "")

    def voice_state():
        """ready / other（别的程序占着）/ None"""
        text = get(ports["传声筒"], "/health")
        if text is None:
            return None
        try:
            return "ready" if json.loads(text).get("app") == "one-umbrella" else "other"
        except (ValueError, AttributeError):
            return "other"

    voice = voice_state()
    if voice == "other":
        raise Problem(
            f"端口 {ports['传声筒']} 被别的程序占着，可能是旧的传声筒或语音服务器。\n"
            "关掉它的黑窗口，再双击 start.bat。"
        )
    # 先把要用的都找到，缺一样就什么都不开。
    desktop = tavern = None
    if not desktop_ready():
        desktop = find("桌面版", "irodori", desktop_in, settings)
    tavern_open = tavern_ready()
    if not tavern_open:
        tavern = find("酒馆", "sillytavern", tavern_in, settings)
        if not tavern:
            raise Problem("还不知道酒馆在哪里，没法替你打开。")

    if desktop:
        print("正在打开桌面版……")
        # 和这个窗口脱开，窗口关了它也不受影响。
        subprocess.Popen([str(desktop)], cwd=str(desktop.parent), creationflags=ON_ITS_OWN)
    if not voice:
        chosen = ANY in remembered()["voices"]
        print("正在打开传声筒……" + ("" if chosen else "第一次用，要在它的窗口里选一下声音。"))
        open_window([sys.executable, str(HERE / "tavern_voice.py")], HERE, small=chosen)
    if tavern:
        print("正在打开酒馆……网页会自己跳出来。")
        # 写完整路径：只写 Start.bat 的话，会和 Windows 自带的 start 命令撞名。
        shell = os.environ.get("COMSPEC", "cmd.exe")
        open_window(f'"{shell}" /s /c ""{tavern}""', tavern.parent, small=True)
    print()

    waiting = {
        "桌面版": desktop_ready,
        "传声筒": lambda: voice_state() == "ready",
        "酒馆": tavern_ready,
    }
    began, hinted = time.time(), False
    while waiting:
        for name in [name for name, ready in waiting.items() if ready()]:
            print(f"  [好了] {name}")
            del waiting[name]
        if "桌面版" in waiting and not hinted and time.time() - began > 45:
            print("  桌面版还没接通。看看它的设置里，本地 API 是不是打开的。")
            hinted = True
        if waiting and time.time() - began > 600:
            raise Problem("等了十分钟，还没好的是：" + "、".join(waiting) + "。看看它的窗口里写了什么。")
        if waiting:
            time.sleep(1)
    if tavern_open:
        webbrowser.open(f"http://127.0.0.1:{ports['酒馆']}/")
    print("\n全都准备好了。任务栏里最小化的黑窗口别关，这个窗口会自己消失。")
    time.sleep(6)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n再见。")
    except Problem as problem:
        print(f"\n[停下] {problem}")
        sys.exit(1)
