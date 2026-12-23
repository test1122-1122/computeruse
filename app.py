import threading
import sys
import subprocess
import webbrowser
import os
from contextlib import asynccontextmanager
from pathlib import Path
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
import storage as st
import media

if __name__ == "__main__" and sys.argv[1:2] == ["validate-export"]:
    print("验证通过", media.validate(sys.argv[2]))
    sys.exit(0)
if __name__ == "__main__" and sys.argv[1:2] == ["test"]:
    sys.exit(subprocess.call([sys.executable, "-m", "pytest", "-q"]))
from capture import LocalCapture, desk

port = int(os.getenv("DEMO_PORT", "8765"))
address = f"127.0.0.1:{port}"
rec = LocalCapture()
job = {}
lock = threading.RLock()


@asynccontextmanager
async def lifespan(app):
    st.init()
    yield
    rec.stop()
    import asyncio

    for _ in range(200):
        if rec.state == "准备":
            break
        await asyncio.sleep(0.1)


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def guard(req: Request, next_call):
    if (
        req.headers.get("host") != address
        or req.headers.get("origin", f"http://{address}") != f"http://{address}"
        or (req.method == "POST" and req.headers.get("x-local") != "1")
    ):
        return JSONResponse({}, 403)
    res = await next_call(req)
    res.headers.update(
        {
            "X-Frame-Options": "DENY",
            "Cross-Origin-Resource-Policy": "same-origin",
            "Cache-Control": "no-store",
            "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'",
        }
    )
    return res


@app.get("/file/{sid}/{name}")
def file(sid: str, name: str):
    if name not in ["video.mp4", "mic.wav"] + [f"t{i}.jpg" for i in range(12)]:
        return JSONResponse({}, 404)
    return FileResponse(st.folder(sid) / name)


def export_worker(s, p):
    try:
        path = media.export(
            s,
            p["dest"],
            p["ids"],
            p.get("audio"),
            p.get("extra"),
            lambda x: job.update(progress=x),
        )
        s["status"] = "已导出"
        st.put(s)
        job.update(progress=100, path=path, total=len(p["ids"]))
    except Exception as ex:
        job.update(
            error=str(ex)
            if isinstance(ex, ValueError)
            else "导出失败，请检查输出权限、可用空间及文件完整性 " + type(ex).__name__
        )
    finally:
        job.update(busy=False)


@app.post("/api/{cmd}")
def api(cmd: str, p: dict):
    try:
        if cmd == "status":
            return dict(**rec.status(), job=job.copy())
        if cmd == "info":
            return dict(
                consent=st.setting("consent"),
                keys=st.setting("keys") or ["f8", "f9"],
                dest=st.setting("dest") or str(st.root / "exports"),
                sessions=st.listing(),
            )
        if cmd == "exists":
            return Path(p["dest"]).expanduser().exists()
        if cmd == "probe":
            return desk.probe()
        if cmd == "consent":
            return st.setting("consent", st.now())
        if cmd == "settings":
            if len(set(p["keys"])) != 2 or not all(
                k in [f"f{i}" for i in range(1, 13)] for k in p["keys"]
            ):
                raise ValueError("请设置两个不同的功能键")
            st.setting("keys", p["keys"])
            st.setting("dest", p["dest"])
            return True
        if cmd == "choose":
            if rec.desktop_ui:
                return rec.desktop_ui.choose()
            return subprocess.check_output(
                [
                    sys.executable,
                    "-c",
                    "import tkinter as t;from tkinter import filedialog;r=t.Tk();r.withdraw();r.attributes('-topmost',True);print(filedialog.askdirectory(parent=r))",
                ],
                encoding="utf8",
                env={**os.environ, "PYTHONIOENCODING": "utf8"},
                timeout=180,
            ).strip()
        if cmd == "testmic":
            try:
                with desk.sd.RawInputStream(
                    device=p.get("device"), channels=1, samplerate=48000, dtype="int16"
                ) as mic:
                    return max(desk.level(mic.read(4800)[0]) for _ in range(20))
            except Exception:
                raise ValueError("无法访问麦克风，请在系统隐私设置中授权或更换输入设备")
        if cmd == "start":
            return rec.start(p)
        if cmd == "pause":
            return rec.pause()
        if cmd == "stop":
            return rec.stop()
        with lock:
            sid = p["id"]
            s = st.get(sid)
            if cmd == "get":
                return s
            if (job.get("busy") and job["id"] == sid) or (
                rec.sid == sid and rec.state != "准备"
            ):
                raise ValueError("会话处理中")
            if cmd == "recover" and s["status"] == "不完整" and not s.get("frames"):
                return media.recover(s)
            if cmd == "delete" and p.get("confirm") == sid:
                return st.delete(sid)
            if cmd == "rename":
                s.update(name=p["name"])
            elif cmd == "save":
                st.check(s, p["segments"])
                s["segments"] = p["segments"]
                if s["status"] != "不完整":
                    s["status"] = (
                        "已标注"
                        if any(
                            g["accepted"] and g["instruction"].strip()
                            for g in s["segments"]
                        )
                        else "草稿"
                    )
            elif cmd == "export":
                if job.get("busy"):
                    raise ValueError("已有导出任务")
                job.clear()
                job.update(progress=0, busy=True, id=sid)
                threading.Thread(target=export_worker, args=(s, p), daemon=True).start()
                return True
            else:
                raise ValueError("操作无效")
            st.put(s)
            return True
    except Exception as e:
        return JSONResponse(
            dict(
                error=str(e)
                if isinstance(e, ValueError)
                else "操作失败，请检查权限、设备和数据目录 " + type(e).__name__
            ),
            400,
        )


app.mount(
    "/",
    StaticFiles(directory=Path(__file__).with_name("dist"), html=True, check_dir=False),
    name="static",
)

if __name__ == "__main__":
    import socket

    with socket.socket() as check:
        if check.connect_ex(("127.0.0.1", port)) == 0:
            print("端口已占用，请检查是否已启动或设置 DEMO_PORT")
            sys.exit(1)
    if "--no-browser" not in sys.argv:
        threading.Timer(1.3, lambda: webbrowser.open("http://" + address)).start()
    uvicorn.run(app, host="127.0.0.1", port=port, access_log=False)
