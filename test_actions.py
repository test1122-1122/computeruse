from actions import coords, derive, suggest


def ev(t, k, **p):
    return dict(t_ms=t, type=k, payload=p)


def click(t, x=0, b="left"):
    return [
        ev(t, "mouse_down", x=0, y=0, button=b),
        ev(t + 10, "mouse_up", x=x, y=0, button=b),
    ]


def test_click():
    assert derive(click(0, 4))[0]["type"] == "click"
    assert derive(click(0, 5))[0]["end"]["x"] == 5
    assert derive(click(0, b="right"))[0]["type"] == "right_click"
    assert derive(click(0) + click(410))[0]["type"] == "double_click"
    assert len(derive(click(0) + click(411))) == 2


def test_scroll():
    d = derive([ev(t, "wheel", delta=dict(dx=0, dy=1)) for t in (0, 240, 481)])
    assert len(d) == 2 and d[0]["delta"]["dy"] == 2


def test_text():
    d = derive(
        [
            ev(0, "key_down", text="a"),
            ev(850, "text_commit", text="中文"),
            ev(900, "key_down", modifiers=["ctrl"], key="v"),
            ev(920, "key_down", redacted=True),
        ]
    )
    assert d[0]["text"] == "a中文" and d[1]["type"] == "hotkey" and len(d) == 2


def test_cuts():
    assert [
        s["a"]
        for s in suggest(click(0) + click(2000) + [ev(3000, "focus_change")], 800, 30)
    ] == [0, 59, 89, 689]


def test_coords():
    assert coords(
        -800,
        450,
        [
            dict(x=0, y=0, width=1920, height=1080),
            dict(x=-1600, y=0, width=1600, height=900, scale=1.5),
        ],
    ) == dict(x=-800, y=450, monitor_id=1, normalized_x=0.5, normalized_y=0.5)

