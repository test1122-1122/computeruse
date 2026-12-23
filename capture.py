from abc import ABC, abstractmethod
import platform
import sys
import queue
import subprocess
import shutil
import threading
import time
import wave
from uuid import uuid4
from pathlib import Path
import desktop as desk
from pynput import keyboard, mouse
import storage as st
import media
from actions import coords


class CaptureBackend(ABC):
    @abstractmethod
    def start(self, options): ...
    @abstractmethod
    def pause(self): ...
    @abstractmethod
    def stop(self): ...


class LocalCapture(CaptureBackend):
    desktop_ui = None

    def __init__(self):
        self.state = "准备"
        self.error = ""
        self.sid = None
        self.lock = threading.RLock()
        self.level = self.elapsed = self.count = 0
        self.hooks = []

    def status(self):
        return dict(
            state=self.state,
            error=self.error,
            sid=self.sid,
            elapsed=self.elapsed,
            count=self.count,
            level=self.level,
        )

    def start(self, options):
        with self.lock:
            if self.state != "准备":
                raise ValueError("已有录制任务")
            consent = st.setting("consent")
            if not consent:
                raise ValueError("请先阅读并同意录制说明")
            if shutil.disk_usage(st.root).free < 300 * 1024**2:
                raise ValueError("磁盘可用空间不足 300 MB")
            try:
                if not Path(media.ff()).is_file() and not shutil.which(media.ff()):
                    raise OSError()
            except Exception:
                raise ValueError("未找到 FFmpeg，请重新安装 imageio-ffmpeg")
            self.state = "启动中"
            self.error = ""
            self.sid = uuid4().hex
            self.level = self.elapsed = self.count = 0
            self.events = queue.Queue()
            self.done = threading.Event()
            self.mods = set()
            self.hooks = []
            self.opts = options
            self.consent = consent
            threading.Thread(target=self.run, daemon=True).start()
            return self.sid

    def ms(self):
        return round(((self.paused or time.perf_counter()) - self.base) * 1000, 3)

    def pause(self):
        with self.lock:
            if self.state == "录制中":
                self.paused = time.perf_counter()
                self.state = "已暂停"
                self.mods.clear()
            elif self.state == "已暂停":
                self.base += time.perf_counter() - self.paused
                self.paused = None
                self.state = "录制中"
                self.emit("focus_change", resumed=True)

    def stop(self):
        with self.lock:
            if self.state in ("准备", "处理中"):
                return
            self.state = "处理中"
            self.done.set()
            for h in self.hooks:
                h.stop()

    def emit(self, kind, **p):
        if self.state != "录制中":
            return
        t = self.ms()
        if "x" in p:
            p.update(coords(int(p["x"]), int(p["y"]), self.mon))
        self.events.put(
            dict(
                type=kind,
                t_ms=t,
                epoch_ms=round(time.time() * 1000, 3),
                monitor_id=p.get("monitor_id"),
                payload=p,
            )
        )
        self.count += 1

    def key(self, k, press):
        name = getattr(k, "name", None)
        char = getattr(k, "char", None)
        key = (
            (name or char or str(getattr(k, "vk", "")))
            .removesuffix("_l")
            .removesuffix("_r")
            if name
            else char or str(getattr(k, "vk", ""))
        )
        if key in ("ctrl", "shift", "alt", "cmd"):
            (self.mods.add if press else self.mods.discard)(key)
        if press and {"ctrl", "alt"} <= self.mods and key in self.keys:
            if key == self.keys[0]:
                self.pause()
            else:
                self.stop()
            return
        p = dict(key=key, modifiers=sorted(self.mods))
        if press and not self.mods - {"shift"}:
            if char and char.isprintable():
                p["text"] = char
            elif key == "space":
                p["text"] = " "
        self.emit("key_down" if press else "key_up", **p)

    def listen(self):
        self.keys = st.setting("keys") or ["f8", "f9"]
        self.hooks = [
            mouse.Listener(
                on_move=lambda x, y, *_: self.emit("mouse_move", x=x, y=y),
                on_click=lambda x, y, b, down, *_: self.emit(
                    "mouse_down" if down else "mouse_up", x=x, y=y, button=b.name
                ),
                on_scroll=lambda x, y, dx, dy, *_: self.emit(
                    "wheel", x=x, y=y, delta=dict(dx=dx, dy=dy)
                ),
            ),
            keyboard.Listener(
                on_press=lambda k, *_: self.key(k, True),
                on_release=lambda k, *_: self.key(k, False),
            ),
        ]
        for h in self.hooks:
            h.start()

    def writer(self, d):
        try:
            with (
                desk.context(),
                desk.composition(self.emit) as ime,
                (d / "events.jsonl").open("a", encoding="utf8", buffering=1) as log,
            ):
                self.ime = ime
                batch = []
                while True:
                    try:
                        e = self.events.get(timeout=0.2)
                    except queue.Empty:
                        e = False
                    if e:
                        p = e["payload"]
                        if e["type"] not in ("mouse_move", "focus_change"):
                            if self.state != "录制中" or self.ms() - e["t_ms"] > 350:
                                p["target"], p["reason"] = None, "事件积压或已暂停"
                            else:
                                p["target"], p["reason"] = desk.target(p)
                            if (
                                e["type"].startswith("key")
                                or e["type"] == "text_commit"
                            ) and not p["target"]:
                                p.pop("text", None)
                                p.update(key=None, redacted=True)
                        log.write(st.dump(e) + "\n")
                        batch.append(e)
                    if batch and (not e or len(batch) >= 64):
                        st.index(self.sid, batch)
                        batch = []
                    if e is None:
                        break
        except Exception:
            self.error = "事件写入失败，请检查磁盘与辅助功能权限"
            self.stop()

    def watch(self, badge):
        for line in badge.stdout:
            if line.strip() == "pause":
                self.pause()
            if line.strip() == "stop":
                self.stop()
        if not self.done.is_set():
            self.error = "录制指示窗已关闭"
            self.stop()

    def run(self):
        d = st.folder(self.sid)
        badge = proc = writer = stream = wav = None
        s = dict(
            id=self.sid,
            name=self.opts.get("name") or "示范 " + time.strftime("%m-%d %H%M"),
            created=st.now(),
            consent_id=self.consent,
            platform="windows" if desk.WIN else "macos",
            os_version=platform.platform(),
            status="录制中",
            segments=[],
            count=0,
            seconds=0,
        )
        try:
            d.mkdir(parents=True)
            st.put(s)
            st.save(d / "consent.json", dict(consent_id=self.consent))
            self.mon = desk.monitors()
            m = self.mon[self.opts.get("monitor", 0)]
            h = self.opts.get("window")
            r = (
                desk.region(h)
                if h
                else dict(left=m["x"], top=m["y"], width=m["width"], height=m["height"])
            )
            fps = self.opts.get("fps", 30)
            if fps not in (15, 24, 30):
                raise ValueError("请选择有效帧率")
            s.update(monitors=self.mon, region=r, fps=fps, mic_offset_ms=None)
            st.save(d / "session.json", s)
            if self.desktop_ui:
                self.desktop_ui.show_indicator()
            else:
                badge = subprocess.Popen(
                    [sys.executable, "-u", str(Path(__file__).with_name("badge.py"))],
                    stdin=-1,
                    stdout=-1,
                    text=True,
                    encoding="utf8",
                    env={**st.os.environ, "PYTHONIOENCODING": "utf8"},
                )
                if badge.stdout.readline().strip() != "ready":
                    raise ValueError("无法显示录制提示窗，请安装 Tk")
                threading.Thread(target=self.watch, args=(badge,), daemon=True).start()
            if not desk.WIN and not desk.Q.CGPreflightScreenCaptureAccess():
                desk.Q.CGRequestScreenCaptureAccess()
                raise ValueError("请允许屏幕录制并重启终端")
            if not desk.WIN and not desk.AX.AXIsProcessTrusted():
                raise ValueError("请在系统设置授权辅助功能与输入监控")
            if self.opts.get("mic"):
                try:
                    stream = desk.sd.RawInputStream(
                        device=self.opts.get("device"),
                        samplerate=48000,
                        channels=1,
                        dtype="int16",
                        callback=self.audio,
                    )
                    wav = wave.open(str(d / "mic.wav"), "wb")
                    wav.setparams((1, 2, 48000, 0, "NONE", "NONE"))
                    self.wav = wav
                    self.samples = 0
                except Exception:
                    raise ValueError("无法打开麦克风，请检查权限和 48 kHz 支持")
            with desk.mss.MSS() as screen:
                try:
                    img = screen.grab(r)
                except Exception:
                    raise ValueError("无法采集屏幕，请检查录屏权限和显示器状态")
                w, height = img.width, img.height
                proc = subprocess.Popen(
                    [
                        media.ff(),
                        "-loglevel",
                        "error",
                        "-f",
                        "rawvideo",
                        "-pix_fmt",
                        "bgra",
                        "-s",
                        f"{w}x{height}",
                        "-r",
                        str(fps),
                        "-i",
                        "-",
                        "-vf",
                        "pad=ceil(iw/2)*2:ceil(ih/2)*2",
                        "-pix_fmt",
                        "yuv420p",
                        "-c:v",
                        "libx264",
                        "-preset",
                        "ultrafast",
                        "-tune",
                        "zerolatency",
                        "-g",
                        str(fps),
                        "-crf",
                        "18",
                        "-movflags",
                        "frag_keyframe+empty_moov+default_base_moof",
                        str(d / "raw.mp4"),
                    ],
                    stdin=-1,
                    stderr=subprocess.DEVNULL,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                writer = threading.Thread(target=self.writer, args=(d,), daemon=True)
                writer.start()
                with self.lock:
                    if self.done.is_set():
                        raise ValueError("启动已取消")
                    self.listen()
                    self.base = time.perf_counter()
                    self.paused = None
                    self.state = "录制中"
                if stream:
                    stream.start()
                    s["mic_offset_ms"] = self.ms()
                last = None
                update = -1
                previous = img.raw
                n = duplicates = 0
                while not self.done.is_set():
                    clock = time.perf_counter()
                    if clock - update > 0.2:
                        update = clock
                        self.elapsed = self.ms() / 1000
                        if badge:
                            badge.stdin.write(
                                f"● {self.state}  {self.elapsed:.1f}s  麦克风{'开' if stream else '关'}\n"
                            )
                            badge.stdin.flush()
                        if not all(i.is_alive() for i in self.hooks):
                            raise ValueError("输入监听意外中断，请检查输入监控权限")
                        if shutil.disk_usage(d).free < 100 * 1024**2:
                            raise ValueError("磁盘空间不足，已中止")
                        if self.state == "录制中":
                            try:
                                focus = desk.focus()
                            except Exception:
                                focus = {}
                            if focus != last:
                                mid = coords(
                                    focus.get("left", 0), focus.get("top", 0), self.mon
                                )["monitor_id"]
                                self.emit("focus_change", monitor_id=mid, **focus)
                                last = focus
                    if stream and not stream.active:
                        raise ValueError("麦克风已断开")
                    if self.paused or n > self.ms() * fps / 1000:
                        self.done.wait(0.003)
                        continue
                    if h and r != desk.region(h):
                        raise ValueError("窗口位置或大小改变，已停止以防误录")
                    frame = screen.grab(r).raw
                    due = int(self.ms() * fps / 1000)
                    if self.paused or self.done.is_set():
                        continue
                    while n < due and n:
                        proc.stdin.write(previous)
                        duplicates += 1
                        n += 1
                    proc.stdin.write(frame)
                    previous = frame
                    n += 1
                s.update(
                    duplicate_frames=duplicates,
                    ime_subscription=getattr(self, "ime", False),
                )
        except Exception as ex:
            self.error = (
                str(ex)
                if isinstance(ex, ValueError)
                else "采集失败，请检查屏幕权限、FFmpeg、磁盘与设备。"
                + type(ex).__name__
            )
        finally:
            self.stop()
            if stream:
                try:
                    stream.stop()
                    stream.close()
                except Exception:
                    self.error = "音频设备中断"
            if wav:
                try:
                    wav.close()
                except Exception:
                    self.error = "音频写入未完成"
            if badge:
                try:
                    badge.stdin.close()
                    badge.wait(2)
                except Exception:
                    badge.kill()
            if writer:
                self.events.put(None)
                writer.join(8)
                if writer.is_alive():
                    self.error = "辅助功能响应超时"
            if proc:
                try:
                    proc.stdin.close()
                    proc.wait(15)
                except Exception:
                    proc.kill()
                    self.error = "编码中断，已保留分片视频"
            try:
                if proc and (d / "raw.mp4").exists():
                    media.run(
                        "-i",
                        d / "raw.mp4",
                        "-c",
                        "copy",
                        "-movflags",
                        "+faststart",
                        d / "video.mp4",
                    )
                    media.finish(s)
                    (d / "raw.mp4").unlink()
                else:
                    self.error = self.error or "没有生成视频"
            except Exception:
                self.error = self.error or "完整性检查失败，请检查原始视频和事件"
            if self.error:
                s.update(status="不完整", error=self.error)
                try:
                    st.put(s)
                except Exception:
                    pass
            self.state = "准备"

    def audio(self, data, frames, clock, status):
        if self.state != "录制中":
            return
        self.level = desk.level(data)
        expected = round(self.ms() * 48)
        pad = max(0, expected - self.samples - frames)
        if pad > 2400 or not self.samples:
            self.wav.writeframesraw(bytes(2 * pad))
            self.samples += pad
        self.wav.writeframesraw(bytes(data))
        self.samples += frames
