import pytest
from fastapi.testclient import TestClient
import app
import storage as st
import media
from demo import make
from types import SimpleNamespace


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(st, "root", tmp_path)
    with TestClient(
        app.app, base_url="http://" + app.address, headers={"X-Local": "1"}
    ) as c:
        yield c


def test_consent_origin(client):
    assert client.post("/api/start", json={}).status_code == 400
    assert (
        client.post(
            "/api/consent", json={}, headers={"origin": "https://example.com"}
        ).status_code
        == 403
    )
    assert st.setting("consent") is None


def test_disk_and_encoder(client, monkeypatch):
    st.setting("consent", "test")
    import capture

    monkeypatch.setattr(capture.shutil, "disk_usage", lambda _: SimpleNamespace(free=1))
    with pytest.raises(ValueError, match="磁盘"):
        app.rec.start({})
    monkeypatch.setattr(
        capture.shutil, "disk_usage", lambda _: SimpleNamespace(free=10**10)
    )
    monkeypatch.setattr(media, "ff", lambda: "unavailable-encoder-file")
    with pytest.raises(ValueError, match="FFmpeg"):
        app.rec.start({})


def test_reload(client):
    s = make()
    s["segments"][0].update(a=4, instruction="新标注", tags=["中文"])
    assert client.post("/api/save", json=s).is_success
    st.init()
    assert (
        client.post("/api/get", json={"id": s["id"]}).json()["segments"]
        == s["segments"]
    )
    assert (
        client.get(
            "/file/" + s["id"] + "/video.mp4", headers={"Range": "bytes=0-31"}
        ).status_code
        == 206
    )
    s["segments"][0]["b"] = 31
    assert client.post("/api/save", json=s).status_code == 400
    assert client.post("/api/delete", json={"id": s["id"]}).status_code == 400


def test_recovery(client):
    s = make()
    d = st.folder(s["id"])
    s.pop("frames")
    s["status"] = "录制中"
    st.put(s)
    (d / "video.mp4").rename(d / "raw.mp4")
    with (d / "events.jsonl").open("ab") as f:
        f.write(b"{")
    st.init()
    assert st.get(s["id"])["status"] == "不完整"
    assert media.recover(st.get(s["id"]))["frames"] == 60
    assert (d / "events.partial").exists()


def test_atomic_failure(client, monkeypatch, tmp_path):
    s = make()

    def fail(*args):
        raise ValueError("test")

    monkeypatch.setattr(media, "validate", fail)
    with pytest.raises(ValueError):
        media.export(s, tmp_path / "bad", [s["segments"][0]["id"]])
    assert not (tmp_path / "bad").exists()


def test_redaction():
    from actions import derive

    assert not derive([dict(t_ms=2, type="text_commit", payload={"redacted": True})])


def test_permission_denied(client, monkeypatch):
    def deny(*args, **kwargs):
        raise PermissionError()

    monkeypatch.setattr(app.desk.sd, "RawInputStream", deny)
    res = client.post("/api/testmic", json={})
    assert res.status_code == 400 and "麦克风" in res.json()["error"]
