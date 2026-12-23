"""Installed application entry point. All Tk operations stay on the main thread."""

import json
import multiprocessing
import os
from pathlib import Path
import queue
import socket
import sys
import tempfile
import threading
import time
import traceback
import webbrowser
from urllib.request import Request, urlopen


def user_folder():
    if sys.platform == "win32":
        return Path(os.environ["LOCALAPPDATA"]) / "Jilu" / "data"
    return Path.home() / "Library" / "Application Support" / "Jilu" / "data"


class Panel:
    def __init__(self, root, module, server):
        import tkinter as tk
        from tkinter import ttk

        self.root = root
        self.app = module
        self.server = server
        self.tasks = queue.Queue()
        self.stopping = False
        root.title("迹录")
        root.resizable(False, False)
        root.protocol("WM_DELETE_WINDOW", self.quit)
        self.label = tk.Label(
            root,
            text="正在启动迹录…",
            fg="white",
            bg="#5046e5",
            font=("", 13, "bold"),
            padx=20,
            pady=12,
        )
        self.label.pack(fill="x")
        bar = ttk.Frame(root, padding=10)
        bar.pack()
        ttk.Button(bar, text="打开工作台", command=self.open).pack(side="left")
        self.pause = ttk.Button(bar, text="暂停 / 继续", command=module.rec.pause)
        self.pause.pack(side="left", padx=6)
        self.stop = ttk.Button(bar, text="停止录制", command=module.rec.stop)
        self.stop.pack(side="left")
        ttk.Button(bar, text="退出", command=self.quit).pack(side="left", padx=6)
        self.tick()

    def open(self):
        if self.server.started:
            webbrowser.open("http://" + self.app.address)

    def quit(self):
        from tkinter import messagebox

        if self.app.job.get("busy"):
            messagebox.showinfo("迹录", "请等待导出完成后退出。")
            return
        if self.app.rec.state != "准备":
            if not messagebox.askokcancel("迹录", "停止当前录制并保存后退出？"):
                return
            self.app.rec.stop()
        self.stopping = True
        self.server.should_exit = True

    def tick(self):
        while not self.tasks.empty():
            self.tasks.get_nowait()()
        rec = self.app.rec
        busy = rec.state != "准备"
        if busy:
            if self.root.state() in ("iconic", "withdrawn"):
                self.root.deiconify()
            text = f"● {rec.state}   {rec.elapsed:.1f} 秒   麦克风{'开' if rec.opts.get('mic') else '关'}"
        else:
            text = "迹录  ·  工作台已就绪" if self.server.started else "正在启动迹录…"
        self.root.attributes("-topmost", busy)
        self.label.configure(
            text="正在安全退出…" if self.stopping else text,
            bg="#a45c13" if rec.state == "已暂停" else "#bf244c" if busy else "#5046e5",
        )
        self.pause.configure(
            state="normal" if rec.state in ("已暂停", "录制中") else "disabled"
        )
        self.stop.configure(state="normal" if busy else "disabled")
        self.root.after(120, self.tick)

    def show_indicator(self):
        ready = threading.Event()

        def show():
            self.root.deiconify()
            self.root.attributes("-topmost", True)
            self.root.lift()
            self.root.update_idletasks()
            ready.set()

        self.tasks.put(show)
        if not ready.wait(10):
            raise ValueError("无法显示录制提示窗")

    def choose(self):
        from tkinter import filedialog

        result = queue.Queue()

        def ask():
            self.root.deiconify()
            self.root.lift()
            result.put(filedialog.askdirectory(parent=self.root))

        self.tasks.put(ask)
        return result.get(timeout=180)


def verify(module):
    import demo
    import media
    import storage

    base = "http://" + module.address
    with urlopen(base, timeout=10) as response:
        assert "迹录" in response.read().decode()
    req = Request(
        base + "/api/status",
        data=b"{}",
        headers={"X-Local": "1", "Content-Type": "application/json"},
    )
    with urlopen(req, timeout=10) as response:
        assert json.load(response)["state"] == "准备"
    assert Path(media.ff()).is_file()
    if getattr(sys, "frozen", False):
        assert (
            Path(media.ff())
            .resolve()
            .is_relative_to(Path(sys._MEIPASS).resolve().parent)
        )
    session = demo.make()
    dest = storage.root / "export"
    media.export(session, dest, [session["segments"][0]["id"]], audio=True)
    assert media.validate(dest) == 1
    storage.delete(session["id"])


def run(test):
    import tkinter as tk
    import uvicorn
    import app

    root = tk.Tk()
    root.withdraw()
    sock = socket.socket()
    try:
        sock.bind(("127.0.0.1", 0 if test else app.port))
    except OSError:
        if not test:
            try:
                with urlopen("http://" + app.address, timeout=2) as response:
                    if "迹录 · 操作示范工作台" in response.read().decode():
                        webbrowser.open("http://" + app.address)
                        return
            except OSError:
                pass
        raise RuntimeError("本机端口被占用，请关闭重复运行的应用后再试。")
    app.port = sock.getsockname()[1]
    app.address = f"127.0.0.1:{app.port}"
    config = uvicorn.Config(
        app.app,
        host="127.0.0.1",
        port=app.port,
        access_log=False,
        log_config=None,
        loop="asyncio",
        http="h11",
        ws="none",
    )
    server = uvicorn.Server(config)
    panel = Panel(root, app, server)
    app.rec.desktop_ui = panel
    thread = threading.Thread(
        target=server.run, kwargs={"sockets": [sock]}, daemon=True
    )
    thread.start()
    deadline = time.monotonic() + 25
    while not server.started:
        if not thread.is_alive() or time.monotonic() > deadline:
            raise RuntimeError("工作台未能启动，请检查数据目录权限。")
        root.update()
        time.sleep(0.03)
    if test:
        try:
            verify(app)
        finally:
            server.should_exit = True
            thread.join(10)
            root.destroy()
        return
    root.deiconify()
    root.after(180, panel.open)

    def monitor():
        if thread.is_alive() or app.rec.state != "准备":
            root.after(200, monitor)
        else:
            root.destroy()

    monitor()
    root.mainloop()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    testing = sys.argv[1:] == ["--self-test"]
    os.environ.setdefault("DEMO_PORT", "18765")
    try:
        if testing:
            with tempfile.TemporaryDirectory() as directory:
                os.environ["DEMO_HOME"] = directory
                run(True)
        else:
            os.environ.setdefault("DEMO_HOME", str(user_folder()))
            run(False)
    except Exception as exc:
        if testing:
            Path("self-test-error.log").write_text(
                traceback.format_exc(), encoding="utf8"
            )
        else:
            from tkinter import messagebox

            messagebox.showerror("迹录启动失败", str(exc))
        sys.exit(1)
