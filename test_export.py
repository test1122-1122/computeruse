import pytest
import av
from demo import make, st, media
from PIL import Image


@pytest.fixture
def session(tmp_path, monkeypatch):
    monkeypatch.setattr(st, "root", tmp_path / "store")
    return make()


def test_export(session, tmp_path):
    s = session
    d = tmp_path / "export"
    assert s["segments"][0]["a"] == 3 and s["segments"][0]["tags"] == ["测试"]
    with pytest.raises(ValueError):
        media.export(s, d, [g["id"] for g in s["segments"]])
    media.export(s, d, [s["segments"][0]["id"]], True)
    assert media.validate(d) == 1 and "SECRET" not in (d / "dataset.jsonl").read_text(
        "utf8"
    )
    r = st.lines(d / "dataset.jsonl")[0]
    assert len(r["actions"]) == 2
    with av.open(str(d / r["video"]["path"])) as c:
        for f in c.decode(video=0):
            assert f.to_image().getpixel((10, 10))[2] > 240
    for k in r["keyframes"]:
        with Image.open(d / k["path"]) as im:
            assert im.getpixel((10, 10))[2] > 240
    (d / k["path"]).unlink()
    with pytest.raises(FileNotFoundError):
        media.validate(d)
    st.delete(s["id"])
    assert not st.folder(s["id"]).exists() and not st.listing()
    with st.db() as c:
        assert not c.execute("select * from events").fetchall()


def test_range(session, tmp_path):
    d = tmp_path / "out"
    media.export(session, d, [session["segments"][0]["id"]])
    r = st.lines(d / "dataset.jsonl")[0]
    assert "audio" not in r
    r["actions"][0]["t_ms"] = -1
    st.save(d / "dataset.jsonl", r)
    (d / "events" / (r["sample_id"] + ".jsonl")).write_text(
        "\n".join(map(st.dump, r["actions"])), "utf8"
    )
    with pytest.raises(ValueError):
        media.validate(d)


def test_thumbnail_boundary_and_seek(session):
    d = st.folder(session["id"])
    with Image.open(d / "t5.jpg") as blue, Image.open(d / "t6.jpg") as red:
        assert blue.getpixel((0, 0))[2] > 240
        assert red.getpixel((0, 0))[0] > 240
    assert session["frames"] == 60
    assert session["actions"][0]["t_ms"] == 300


def test_exact_boundary(session, tmp_path):
    d = tmp_path / "exact"
    session["segments"][0]["a"] = 29
    media.export(session, d, [session["segments"][0]["id"]])
    row = st.lines(d / "dataset.jsonl")[0]
    assert not row["actions"] and len(row["keyframes"]) == 1
    assert media.inspect(d / row["video"]["path"])[0] == 1
