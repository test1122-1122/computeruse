import wave
import tempfile
import sys
from pathlib import Path
import storage as st
import media
from actions import segment


def make():
    st.init()
    sid = "1" * 32
    d = st.folder(sid)
    d.mkdir(parents=True)
    s = dict(
        id=sid,
        name="合成演示",
        platform="windows",
        os_version="synthetic",
        consent_id="synthetic",
        created=st.now(),
        fps=30,
        monitors=[dict(x=0, y=0, width=640, height=360, scale=1)],
        region=dict(left=0, top=0, width=640, height=360),
    )
    media.run(
        "-f",
        "lavfi",
        "-i",
        "color=blue:s=640x360:r=30:d=1",
        "-f",
        "lavfi",
        "-i",
        "color=red:s=640x360:r=30:d=1",
        "-filter_complex",
        "[0:v][1:v]concat=n=2:v=1:a=0",
        "-c:v",
        "libx264",
        d / "video.mp4",
    )
    with wave.open(str(d / "mic.wav"), "wb") as w:
        w.setparams((1, 2, 48000, 0, "NONE", "NONE"))
        w.writeframes(bytes(192000))
    events = [
        dict(t_ms=t, epoch_ms=1700000000000 + t, type=k, payload=p, monitor_id=0)
        for t, k, p in [
            (
                300,
                "mouse_down",
                dict(
                    button="left",
                    x=320,
                    y=180,
                    normalized_x=0.5,
                    normalized_y=0.5,
                    monitor_id=0,
                    target=None,
                    reason="synthetic",
                ),
            ),
            (340, "mouse_up", dict(button="left", x=320, y=180)),
            (600, "text_commit", dict(text="演示", target=None, reason="synthetic")),
            (1250, "text_commit", dict(text="SECRET")),
        ]
    ]
    (d / "events.jsonl").write_text("".join(st.dump(x) + "\n" for x in events), "utf8")
    st.index(sid, events)
    media.finish(s)
    g = s["segments"][0]
    g.update(
        a=3,
        b=30,
        instruction="点击蓝色画面中央并输入演示",
        tags=["测试"],
        accepted=True,
        outcome="success",
    )
    s["segments"] = [g, dict(segment(30, 60), sensitive=True)]
    st.put(s)
    return st.get(sid)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        st.root = Path(temp)
        s = make()
        media.export(s, sys.argv[1], [s["segments"][0]["id"]], True)
