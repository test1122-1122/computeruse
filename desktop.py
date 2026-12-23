import sys
import ctypes
import contextlib

WIN = sys.platform == "win32"
if WIN:
    user = ctypes.windll.user32
    try:
        user.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except Exception:
        pass
    import uiautomation as ui
else:
    import Quartz as Q
    import ApplicationServices as AX
import mss
import sounddevice as sd
import numpy as np


def monitors():
    with mss.MSS() as screen:
        result = []
        for m in screen.monitors[1:]:
            x, y = m["left"], m["top"]
            scale = 1
            if WIN:
                try:
                    from ctypes import wintypes as wt

                    handle = user.MonitorFromPoint(wt.POINT(x, y), 2)
                    dpi = ctypes.c_uint()
                    ctypes.windll.shcore.GetDpiForMonitor(
                        handle, 0, ctypes.byref(dpi), ctypes.byref(ctypes.c_uint())
                    )
                    scale = dpi.value / 96 or 1
                except Exception:
                    pass
            else:
                try:
                    import AppKit

                    scale = AppKit.NSScreen.screens()[len(result)].backingScaleFactor()
                except Exception:
                    pass
            result.append(
                dict(x=x, y=y, width=m["width"], height=m["height"], scale=scale)
            )
        return result


def title(h):
    t = ctypes.create_unicode_buffer(512)
    user.GetWindowTextW(h, t, 512)
    return t.value


def region(h):
    from ctypes import wintypes as wt

    r = wt.RECT()
    if not user.GetWindowRect(h, ctypes.byref(r)) or user.IsIconic(h):
        raise ValueError("窗口已关闭或最小化")
    return dict(left=r.left, top=r.top, width=r.right - r.left, height=r.bottom - r.top)


def windows():
    items = []
    if WIN:

        @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        def add(h, _):
            if user.IsWindowVisible(h) and not user.IsIconic(h) and title(h):
                items.append(dict(id=h, title=title(h)))
            return True

        user.EnumWindows(add, 0)
    return items


def focus():
    if WIN:
        h = user.GetForegroundWindow()
        pid = ctypes.c_ulong()
        user.GetWindowThreadProcessId(h, ctypes.byref(pid))
        buf = ctypes.create_unicode_buffer(1024)
        k = ctypes.windll.kernel32
        proc = k.OpenProcess(4096, False, pid.value)
        if proc:
            k.QueryFullProcessImageNameW(
                proc, 0, buf, ctypes.byref(ctypes.c_ulong(1024))
            )
            k.CloseHandle(proc)
        return dict(
            handle=h,
            title=title(h),
            app=buf.value.split("\\")[-1],
            pid=pid.value,
            **region(h),
        )
    import AppKit

    app = AppKit.NSWorkspace.sharedWorkspace().frontmostApplication()
    wins = Q.CGWindowListCopyWindowInfo(Q.kCGWindowListOptionOnScreenOnly, 0)
    w = next(
        (
            x
            for x in wins
            if x.get("kCGWindowOwnerPID") == app.processIdentifier()
            and x.get("kCGWindowLayer") == 0
        ),
        {},
    )
    rect = w.get("kCGWindowBounds", {})
    return dict(
        app=app.localizedName(),
        title=w.get("kCGWindowName"),
        handle=w.get("kCGWindowNumber"),
        left=int(rect.get("X", 0)),
        top=int(rect.get("Y", 0)),
    )


def context():
    return ui.UIAutomationInitializerInThread() if WIN else contextlib.nullcontext()


def target(p):
    try:
        if WIN:
            c = (
                ui.ControlFromPoint(p["x"], p["y"])
                if "x" in p
                else ui.GetFocusedControl()
            )
            if c.IsPassword:
                return None, "密码控件"
            r = c.BoundingRectangle
            return dict(
                role=c.ControlTypeName,
                name=c.Name[:160],
                bounds=[r.left, r.top, r.right, r.bottom],
            ), None
        system = AX.AXUIElementCreateSystemWide()

        def attr(el, key):
            return AX.AXUIElementCopyAttributeValue(el, key, None)[1]

        c = (
            AX.AXUIElementCopyElementAtPosition(system, p["x"], p["y"], None)[1]
            if "x" in p
            else attr(system, "AXFocusedUIElement")
        )
        if attr(c, "AXSubrole") == "AXSecureTextField":
            return None, "密码控件"
        role = attr(c, "AXRole")
        if role:
            bounds = None
            try:
                _, pt = AX.AXValueGetValue(
                    attr(c, "AXPosition"), AX.kAXValueCGPointType, None
                )
                _, sz = AX.AXValueGetValue(
                    attr(c, "AXSize"), AX.kAXValueCGSizeType, None
                )
                bounds = [pt.x, pt.y, pt.x + sz.width, pt.y + sz.height]
            except Exception:
                pass
            return dict(role=role, name=attr(c, "AXTitle"), bounds=bounds), None
    except Exception:
        pass
    return None, "无辅助功能权限或控件不可用"


def devices():
    try:
        return [
            dict(id=i, name=d["name"])
            for i, d in enumerate(sd.query_devices())
            if d["max_input_channels"]
        ]
    except Exception:
        return []


def level(data):
    return min(
        1,
        float(np.abs(np.frombuffer(data, dtype="<i2").astype(float)).max(initial=0))
        / 12000,
    )


def probe():
    with context():
        access = bool(target({})[0]) if WIN else bool(AX.AXIsProcessTrusted())
    try:
        with mss.MSS() as sc:
            sc.grab((0, 0, 2, 2))
        screen = WIN or bool(Q.CGPreflightScreenCaptureAccess())
    except Exception:
        screen = False
    return dict(
        monitors=monitors(),
        windows=windows(),
        devices=devices(),
        screen=screen,
        access=access,
    )


@contextlib.contextmanager
def composition(emit):
    """Subscribe only during consented capture. Never query field values."""
    if not WIN:
        yield False
        return
    try:
        import comtypes
        from comtypes.gen import UIAutomationClient as client

        finalized = client.TextEditChangeType_CompositionFinalized

        class Handler(comtypes.COMObject):
            _com_interfaces_ = [client.IUIAutomationTextEditTextChangedEventHandler]

            def HandleTextEditTextChangedEvent(self, this, sender, kind, strings):
                try:
                    if (
                        kind == finalized
                        and sender.CurrentHasKeyboardFocus
                        and not sender.CurrentIsPassword
                    ):
                        values = strings[0]
                        if values:
                            emit("text_commit", text="".join(values))
                except Exception:
                    pass
                return 0

        obj = comtypes.CoCreateInstance(
            client.CUIAutomation8._reg_clsid_, interface=client.IUIAutomation3
        )
        root = obj.GetRootElement()
        handler = Handler()
        obj.AddTextEditTextChangedEventHandler(
            root, client.TreeScope_Subtree, finalized, None, handler
        )
    except Exception:
        yield False
        return
    try:
        yield True
    finally:
        obj.RemoveTextEditTextChangedEventHandler(root, handler)
