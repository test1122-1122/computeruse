import math
from math import hypot, floor
from uuid import uuid4

DOUBLE, DIST, WHEEL, TEXT, IDLE, LIMIT = 400, 5, 240, 850, 1800, 20000


def coords(x, y, monitors):
    for i, m in enumerate(monitors):
        a, b = x - m["x"], y - m["y"]
        if 0 <= a < m["width"] and 0 <= b < m["height"]:
            return dict(
                x=x,
                y=y,
                monitor_id=i,
                normalized_x=a / m["width"],
                normalized_y=b / m["height"],
            )
    return dict(x=x, y=y, monitor_id=None)


def derive(events):
    down = {}
    out = []
    group = None
    for e in events:
        k, p, t = e["type"], e["payload"], e["t_ms"]
        b = p.get("button")
        if k == "mouse_down":
            down[b] = (t, p.copy())
            continue
        if k == "mouse_move":
            for _, q in down.values():
                if hypot(q["x"] - p["x"], q["y"] - p["y"]) >= DIST:
                    q["_drag"] = True
            continue
        if k == "focus_change":
            group = None
            if p.get("resumed"):
                down.clear()
            continue
        if k == "mouse_up":
            if b not in down:
                continue
            end, p0 = t, p
            t, p = down.pop(b)
            if (
                p.pop("_drag", False)
                or hypot(p["x"] - p0["x"], p["y"] - p0["y"]) >= DIST
            ):
                k = "drag"
                p = dict(
                    p,
                    start={i: p[i] for i in ("x", "y")},
                    end={i: p0[i] for i in ("x", "y")},
                )
            else:
                k = "right_click" if b == "right" else "click"
                if (
                    group
                    and group["type"] in ("click", "double_click")
                    and b == group["button"] == "left"
                    and 0 <= t - group["end_ms"] <= DOUBLE
                    and hypot(p["x"] - group["x"], p["y"] - group["y"]) < DIST
                ):
                    group.update(
                        type="double_click", count=group.get("count", 1) + 1, end_ms=end
                    )
                    continue
        else:
            end = t
            if k == "wheel":
                k = "scroll"
            elif k == "text_commit":
                if not p.get("text") or p.get("redacted"):
                    continue
                k = "type"

            elif k == "key_down":
                if p.get("redacted") or p.get("key") in ("ctrl", "shift", "alt", "cmd"):
                    continue
                k = (
                    "hotkey"
                    if set(p.get("modifiers", [])) - {"shift"}
                    else ("type" if p.get("text") else "key")
                )
            else:
                continue
            if (
                group
                and k == group["type"]
                and t - group["end_ms"] <= {"scroll": WHEEL, "type": TEXT}.get(k, -1)
            ):
                if k == "type":
                    group["text"] += p["text"]
                else:
                    for d in ("dx", "dy"):
                        group["delta"][d] += p["delta"][d]
                group["end_ms"] = t
                continue
        group = dict(p, type=k, t_ms=t, end_ms=end, source="derived")
        if k == "scroll":
            group["delta"] = p["delta"].copy()
        out.append(group)
    return sorted(out, key=lambda a: a["t_ms"])


def segment(a, b):
    return dict(
        id="seg_" + uuid4().hex,
        a=a,
        b=b,
        instruction="",
        step_description="",
        outcome="unknown",
        failure_reason="",
        tags=[],
        notes="",
        sensitive=False,
        accepted=False,
    )


def suggest(events, n, fps):
    cuts = [0]
    last = 0
    for e in events:
        if e["type"] in ("mouse_move", "key_up", "mouse_up"):
            last = e["t_ms"]
            continue
        t = e["t_ms"]
        f = floor(t * fps / 1000) - 1
        if (
            t - last > IDLE
            or e["type"] == "focus_change"
            and f > math.ceil(last * fps / 1000)
        ) and cuts[-1] + fps // 3 < f < n - 2:
            cuts.append(f)
        last = t
    cuts.append(n)
    step = LIMIT * fps // 1000
    return [
        segment(i, min(i + step, b))
        for a, b in zip(cuts, cuts[1:])
        for i in range(a, b, step)
    ]
