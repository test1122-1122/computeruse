import hashlib
import subprocess
import wave
import tempfile
import math
import shutil
from pathlib import Path
import av
import imageio_ffmpeg
import numpy as np
from PIL import Image
import storage as st
from actions import derive, suggest

VERSION = Path(__file__).with_name("VERSION").read_text("ascii").strip()
SCHEMA = "cua-demo-v1"


def ff():
    return imageio_ffmpeg.get_ffmpeg_exe()


def run(*args):
    r = subprocess.run(
        [ff(), "-loglevel", "error", "-nostdin", *map(str, args)],
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        timeout=600,
    )
    if r.returncode:
        raise ValueError("FFmpeg 处理失败，请检查磁盘、编码器及原始视频")


def inspect(path):
    with av.open(str(path)) as c:
        v = c.streams.video[0]
        n = sum(1 for p in c.demux(v) if p.size)
        if not n:
            raise ValueError("视频中没有可用帧")
        return (
            n,
            v.codec_context.width,
            v.codec_context.height,
            float(v.average_rate or 0),
        )


def finish(s):
    d = st.folder(s["id"])
    n, w, h, f = inspect(d / "video.mp4")
    if abs(f - s["fps"]) > 0.1:
        raise ValueError("源视频帧率异常")
    events = st.lines(d / "events.jsonl")
    actions = derive(events)
    s.update(
        frames=n,
        width=w,
        height=h,
        seconds=n / s["fps"],
        actions=actions,
        count=len(actions),
        segments=suggest(events, n, s["fps"]),
        status="草稿",
        wave=[],
        thumbs=[],
    )
    if (d / "mic.wav").exists():
        with wave.open(str(d / "mic.wav")) as a:
            for _ in range(240):
                data = np.frombuffer(
                    a.readframes(max(1, a.getnframes() // 240)), dtype="<i2"
                )
                s["wave"].append(
                    float(np.max(np.abs(data.astype(float)), initial=0) / 32768)
                )
    with av.open(str(d / "video.mp4")) as c:
        v = c.streams.video[0]
        for i in range(min(12, n)):
            c.seek(int(i * n / min(12, n) / f / v.time_base), stream=v)
            target = i * n // min(12, n)
            im = next(
                frame for frame in c.decode(v) if round(frame.time * f) >= target
            ).to_image()
            im.thumbnail((192, 108))
            name = f"t{i}.jpg"
            im.save(d / name)
            s["thumbs"].append(name)
    st.save(
        d / "session.json",
        {k: v for k, v in s.items() if k not in ("segments", "actions")},
    )
    st.save(d / "actions.json", actions)
    st.put(s)


def recover(s):
    import json

    d = st.folder(s["id"])
    initial = json.loads((d / "session.json").read_text("utf8"))
    initial.update(name=s["name"])
    if not (d / "video.mp4").exists():
        run("-i", d / "raw.mp4", "-c", "copy", d / "recover.mp4", "-y")
        (d / "recover.mp4").replace(d / "video.mp4")
    events = d / "events.jsonl"
    if not events.exists():
        events.touch()
    try:
        st.lines(events)
    except (ValueError, UnicodeError):
        shutil.copy2(events, d / "events.partial")
        data = events.read_bytes()
        events.write_bytes(data[: data.rfind(b"\n") + 1])
    finish(initial)
    initial.update(status="不完整", error="已恢复部分数据，请检查视频和事件边界")
    st.put(initial)
    return initial


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def validate(path):
    import json

    d = Path(path)
    m = json.loads((d / "manifest.json").read_text("utf8"))
    rows = st.lines(d / "dataset.jsonl")

    def require(ok):
        if not ok:
            raise ValueError("数据字段、媒体时长或时间范围校验失败")

    require(m["schema_version"] == SCHEMA and len(rows) == m["segment_count"] > 0)
    for r in rows:
        require(
            set(
                "sample_id session_id os_version platform consent_id task_instruction step_description outcome tags failure_reason start_ms end_ms video monitors actions keyframes source".split()
            )
            <= r.keys()
        )
        require(
            r["schema_version"] == SCHEMA
            and r["task_instruction"].strip()
            and r["session_id"] in m["sessions"]
        )
        require(
            r["platform"] in ("windows", "macos")
            and r["consent_id"]
            and r["outcome"] in ("success", "failure", "aborted", "unknown")
            and isinstance(r["tags"], list)
        )
        require(r["start_ms"] >= 0 and r["end_ms"] > r["start_ms"] and r["monitors"])
        v = r["video"]
        n, w, h, f = inspect(d / v["path"])
        duration = r["end_ms"] - r["start_ms"]
        require(
            (w, h) == (v["width"], v["height"])
            and abs(f - v["fps"]) < 0.01
            and abs(n * 1000 / f - duration) < 1
        )
        require(st.lines(d / "events" / (r["sample_id"] + ".jsonl")) == r["actions"])
        for a in r["actions"]:
            require(
                a["type"]
                in (
                    "click",
                    "right_click",
                    "double_click",
                    "drag",
                    "scroll",
                    "type",
                    "hotkey",
                    "key",
                    "wait",
                )
                and a["source"] in ("derived", "recorded")
            )
            require(0 <= a["t_ms"] <= a["end_ms"] < duration)
        require(r["keyframes"] and r["keyframes"][0]["t_ms"] == 0)
        for frame in r["keyframes"]:
            require(0 <= frame["t_ms"] < duration)
            with Image.open(d / frame["path"]) as im:
                im.verify()
        if "audio" in r:
            with wave.open(str(d / r["audio"])) as a:
                require(abs(a.getnframes() * 1000 / a.getframerate() - duration) < 1)
    return len(rows)


def sample(d, s, g, audio, extra):
    src = st.folder(s["id"])
    sid = g["id"]
    f = s["fps"]
    a, b = g["a"], g["b"]
    start, end = a * 1000 / f, b * 1000 / f
    clip = f"clips/{sid}.mp4"
    run(
        "-i",
        src / "video.mp4",
        "-vf",
        f"trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        17,
        "-movflags",
        "+faststart",
        d / clip,
    )
    row = dict(
        schema_version=SCHEMA,
        sample_id=sid,
        session_id=s["id"],
        task_instruction=g["instruction"].strip(),
        failure_reason=g["failure_reason"] or None,
        start_ms=start,
        end_ms=end,
        video=dict(path=clip, fps=f, width=s["width"], height=s["height"]),
        source="human_demonstration",
        actions=[],
        keyframes=[],
    )
    for k in ("platform", "os_version", "monitors", "consent_id", "region"):
        row[k] = s[k]
    for k in ("step_description", "outcome", "tags", "notes"):
        row[k] = g[k]
    points = {0}
    before = set()
    if extra:
        points.update(range(0, b - a, f))
    for x in derive(
        e for e in st.lines(src / "events.jsonl") if start <= e["t_ms"] < end
    ):
        if start <= x["t_ms"] <= x["end_ms"] < end:
            y = dict(x, t_ms=x["t_ms"] - start, end_ms=x["end_ms"] - start)
            row["actions"].append(y)
            before.add(max(0, math.ceil(y["t_ms"] * f / 1000) - 1))
            points.add(min(b - a - 1, math.floor(y["end_ms"] * f / 1000) + 1))
    (d / "events" / f"{sid}.jsonl").write_text(
        "".join(st.dump(x) + "\n" for x in row["actions"]), "utf8"
    )
    (d / "frames" / sid).mkdir(parents=True)
    with av.open(str(d / clip)) as c:
        previous = stable = None
        selected = set()

        def write_frame(i, frame):
            if i in selected:
                return
            selected.add(i)
            p = f"frames/{sid}/{i:06}.jpg"
            frame.to_image().save(d / p, quality=93)
            row["keyframes"].append(dict(t_ms=i * 1000 / f, path=p))

        for i, frame in enumerate(c.decode(video=0)):
            if before:
                gray = (
                    frame.reformat(width=64, height=36, format="gray")
                    .to_ndarray()
                    .astype(float)
                )
                if previous is not None and np.abs(gray - previous).mean() < 1.5:
                    stable = (i, frame)
                previous = gray
            if i in before and stable and i - stable[0] <= f // 2:
                write_frame(*stable)
            if i in points or i in before:
                write_frame(i, frame)
    row["keyframes"].sort(key=lambda k: k["t_ms"])
    if audio and (src / "mic.wav").exists():
        row["audio"] = f"audio/{sid}.wav"
        with (
            wave.open(str(src / "mic.wav")) as inp,
            wave.open(str(d / row["audio"]), "wb") as out,
        ):
            out.setparams(inp.getparams())
            i, j = round(a * 48000 / f), round(b * 48000 / f)
            inp.setpos(min(i, inp.getnframes()))
            out.writeframes(inp.readframes(j - i).ljust(2 * (j - i), b"\0"))
    return row


def export(s, dest, ids, audio=False, extra=False, progress=lambda x: None):
    st.check(s, s["segments"])
    chosen = [g for g in s["segments"] if g["id"] in ids]
    if not chosen or any(
        g["sensitive"] or not g["accepted"] or not g["instruction"].strip()
        for g in chosen
    ):
        raise ValueError("请确认片段、填写指令并取消选择敏感片段")
    dest = Path(dest).expanduser().resolve()
    if dest.exists():
        raise ValueError("目录已存在，请选择新目录")
    if dest.is_relative_to(st.root / "sessions"):
        raise ValueError("不能导出到原始会话目录")
    dest.parent.mkdir(parents=True, exist_ok=True)
    d = Path(tempfile.mkdtemp(dir=dest.parent))
    try:
        for name in ["clips", "audio", "events"]:
            (d / name).mkdir()
        with (d / "dataset.jsonl").open("w", encoding="utf8") as out:
            for i, g in enumerate(chosen):
                out.write(st.dump(sample(d, s, g, audio, extra)) + "\n")
                progress(int(90 * (i + 1) / len(chosen)))
        st.save(
            d / "manifest.json",
            dict(
                schema_version=SCHEMA,
                app_version=VERSION,
                exported_at=st.now(),
                segment_count=len(chosen),
                sessions=[s["id"]],
                sha256={
                    p.name: sha(p)
                    for p in st.folder(s["id"]).iterdir()
                    if p.is_file() and p.suffix != ".jpg"
                },
            ),
        )
        validate(d)
        d.rename(dest)
    except Exception:
        shutil.rmtree(d, ignore_errors=True)
        raise
    return str(dest)
