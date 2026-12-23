"""Interactive Windows test. Keep the test window focused throughout."""

import tkinter as tk
import tempfile
import time
import threading
from pathlib import Path
import storage as st
from capture import LocalCapture, desk, mouse, keyboard, media


def smoke():
    win = tk.Tk()
    win.title("DemoCaptureTest")
    win.geometry("1920x1080+220+160")
    box = tk.Text(win, font=("Arial", 25))
    box.pack(fill="both", expand=True)
    box.insert("1.0", "Demo recording test\n" * 80)
    win.deiconify()
    win.update()
    desk.user.SetForegroundWindow(win.winfo_id())
    h = next(x["id"] for x in desk.windows() if x["title"] == "DemoCaptureTest")
    cap = LocalCapture()

    def work():
        try:
            st.init()
            st.setting("consent", st.now())
            cap.start(dict(window=h, mic=True))
            while cap.state == "启动中":
                time.sleep(0.1)
            m = mouse.Controller()
            k = keyboard.Controller()
            for i in range(16):
                if cap.state != "录制中":
                    break
                if desk.focus()["handle"] != h:
                    from ctypes.wintypes import POINT

                    m.position = (550, 420)
                    if (
                        desk.user.GetAncestor(
                            desk.user.WindowFromPoint(POINT(550, 420)), 2
                        )
                        == h
                    ):
                        m.click(mouse.Button.left)
                    time.sleep(0.4)
                if desk.focus()["handle"] != h:
                    print("lost focus", desk.focus()["app"])
                    break
                m.position = (550, 420)
                m.click(mouse.Button.left, 1 + i % 2)
                time.sleep(0.15)
                if desk.focus()["handle"] != h:
                    print("lost focus", desk.focus()["app"])
                    break
                k.type("demo ")
                time.sleep(0.2)
                m.press(mouse.Button.left)
                for j in range(20):
                    m.move(8, 1)
                    time.sleep(0.015)
                m.release(mouse.Button.left)
                m.scroll(0, -2)
                if i == 4:
                    cap.pause()
                    time.sleep(0.5)
                    cap.pause()
                time.sleep(1.25)
        finally:
            start = time.perf_counter()
            cap.stop()
            while cap.state != "准备":
                time.sleep(0.1)
            print("stop", time.perf_counter() - start, cap.status())
            s = st.get(cap.sid)
            print(
                {
                    k: s.get(k)
                    for k in [
                        "frames",
                        "duplicate_frames",
                        "count",
                        "width",
                        "height",
                        "seconds",
                    ]
                },
                set(x["type"] for x in s.get("actions", [])),
            )
            if s.get("frames"):
                g = s["segments"][0]
                g.update(
                    accepted=True, instruction="测试", outcome="success", tags=["演示"]
                )
                st.put(s)
                print("mic offset", s["mic_offset_ms"], "wave", len(s["wave"]))
                media.export(st.get(cap.sid), st.root / "export", [g["id"]], True)
                print("validated", media.validate(st.root / "export"))
                st.delete(cap.sid)
                print("deleted", not st.folder(cap.sid).exists())
            win.after(0, win.destroy)

    win.after(500, lambda: threading.Thread(target=work, daemon=True).start())
    win.mainloop()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        st.root = Path(d)
        smoke()
