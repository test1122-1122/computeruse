import sys
import threading
import queue
import tkinter as tk

q = queue.Queue()


def read():
    for line in sys.stdin:
        q.put(line.strip())
    q.put(None)


root = tk.Tk()
root.title("示范录制")
root.attributes("-topmost", True)
root.geometry("+20+40")
root.resizable(False, False)
root.protocol("WM_DELETE_WINDOW", lambda: print("stop", flush=True))
label = tk.Label(
    root,
    text="准备录制",
    bg="#bd2949",
    fg="white",
    font=("", 12, "bold"),
    padx=14,
    pady=8,
)
label.pack(side="left")
for text, cmd in [("暂停 / 继续", "pause"), ("停止", "stop")]:
    tk.Button(root, text=text, command=lambda c=cmd: print(c, flush=True)).pack(
        side="left", fill="y"
    )


def tick():
    while not q.empty():
        v = q.get()
        if v is None:
            return root.destroy()
        label.config(text=v, bg="#936321" if "暂停" in v else "#bd2949")
    root.after(100, tick)


threading.Thread(target=read, daemon=True).start()
tick()
root.update()
print("ready", flush=True)
root.mainloop()
