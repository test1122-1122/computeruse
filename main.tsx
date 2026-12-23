import React, { useState as use, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  Monitor,
  Mic,
  MicOff,
  Settings2,
  Library,
  Video,
  ChevronRight,
  CircleStop,
  Pause,
  Play,
  FolderOpen,
  ShieldCheck,
  Trash2,
  Pencil,
  Download,
  Plus,
  Scissors,
  Undo2,
  Redo2,
  ChevronLeft,
  Layers,
  Check,
  MousePointer2,
  HardDrive,
  ArrowLeft,
  AudioLines,
  SquareMousePointer,
  RefreshCw,
  ZoomIn,
  ZoomOut,
  Maximize2,
} from "lucide-react";
import "./style.css";
const $ = (id: string) => document.getElementById(id);
const duration = (n = 0) =>
  [Math.floor(n / 60), Math.floor(n % 60)]
    .map((x) => String(x).padStart(2, "0"))
    .join(":");
const uid = () => "seg_" + crypto.randomUUID().replaceAll("-", "");
const outcomes = {
  unknown: "未确定",
  success: "成功",
  failure: "失败",
  aborted: "中止",
};
const labels = {
  click: "点击",
  double_click: "双击",
  right_click: "右击",
  drag: "拖拽",
  type: "输入",
  hotkey: "组合键",
  key: "按键",
  scroll: "滚动",
};
let notify = (s: string) => {};
async function api(cmd, p: any = {}) {
  const res = await fetch("/api/" + cmd, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Local": "1" },
    body: JSON.stringify(p),
    keepalive: cmd === "save" && JSON.stringify(p).length < 50000,
  });
  const data = await res.json();
  if (!res.ok) throw Error(data.error || "请求失败");
  return data;
}
window.onunhandledrejection = (e) => {
  notify(e.reason.message);
  e.preventDefault();
};
function PathInput({ path, set }) {
  return (
    <div className="line">
      <input value={path} onChange={(e) => set(e.target.value)} />
      <button
        onClick={async () => {
          const p = await api("choose");
          if (p) set(p);
        }}
      >
        <FolderOpen />
        浏览
      </button>
    </div>
  );
}
function App() {
  const [page, go] = use("录制"),
    [info, infoSet] = use<any>(),
    [hw, hardware] = use<any>({ monitors: [], windows: [], devices: [] }),
    [state, status] = use<any>({ state: "准备", job: {} }),
    [opt, options] = use<any>({ monitor: 0, mic: false, fps: 30, name: "" }),
    [s, load] = use<any>(),
    [msg, message] = use(""),
    [filter, filterSet] = use(""),
    [search, query] = use(""),
    [meter, volume] = use(0),
    [testing, test] = use(false);
  const current = useRef(""),
    polling = useRef(false);
  notify = message;
  const refresh = async () => {
    const data = await api("info");
    infoSet(data);
    return data;
  };
  const probe = async () => hardware(await api("probe"));
  const open = async (id, view = "审核") => {
    let item = await api("get", { id });
    if (
      !item.frames &&
      item.status == "不完整" &&
      confirm("尝试从已写入的视频分片和事件恢复？")
    ) {
      message("正在恢复文件…");
      item = await api("recover", { id });
      message("已恢复可用部分，请核查边界和内容");
    }
    if (!item.frames) {
      message(item.error || "暂无可审核视频");
      return;
    }
    load(item);
    go(view);
  };
  useEffect(() => {
    refresh().then((data) => {
      if (data.consent) probe();
    });
    const poll = async () => {
      if (polling.current) return;
      polling.current = true;
      try {
        const x = await api("status");
        status(x);
        if (x.state != "准备") current.current = x.sid;
        if (x.state == "准备" && current.current) {
          current.current = "";
          await refresh();
          if (x.error) {
            message(x.error);
            go("会话库");
          } else await open(x.sid);
        }
      } catch {
        message("无法连接本地服务，请检查启动窗口");
      } finally {
        polling.current = false;
      }
    };
    poll();
    const id = setInterval(poll, 500);
    return () => clearInterval(id);
  }, []);
  if (!info)
    return <div className="loading">{msg || "正在打开本地工作台…"}</div>;
  const busy = state.state != "准备";
  const nav = async (p) => {
    await pending.catch(() => {});
    await refresh();
    go(p);
  };
  const update = (v) => options({ ...opt, ...v });
  const sessions = info.sessions.filter(
    (x) =>
      (!filter || x.status == filter) &&
      (!search ||
        [x.name, ...x.segments.flatMap((g) => g.tags)]
          .join(" ")
          .includes(search)),
  );
  const device = (
    <select
      disabled={busy}
      value={opt.device ?? ""}
      onChange={(e) =>
        update({ device: e.target.value === "" ? null : +e.target.value })
      }
    >
      <option value="">系统默认麦克风</option>
      {hw.devices.map((x) => (
        <option value={x.id} key={x.id}>
          {x.name}
        </option>
      ))}
    </select>
  );
  const micTest = (
    <div className="line">
      {device}
      <button
        disabled={testing || busy}
        onClick={async () => {
          test(true);
          try {
            const n = await api("testmic", opt);
            volume(n);
            message("测试完成，峰值 " + Math.round(n * 100) + "%");
          } finally {
            test(false);
          }
        }}
      >
        <AudioLines />
        {testing ? "请说话…" : "测试音量"}
      </button>
    </div>
  );
  const meterBar = (
    <div className="meter">
      <div style={{ width: 100 * (busy ? state.level : meter) + "%" }} />
    </div>
  );
  return (
    <>
      <header inert={!info.consent}>
        <div className="brand">
          <span>
            <SquareMousePointer size={24} />
          </span>
          迹录
        </div>
        <nav>
          {[
            ["录制", Video],
            ["会话库", Library],
            ["设置", Settings2],
          ].map(([p, I]: any) => (
            <button
              className={page == p ? "active" : ""}
              key={p}
              onClick={() => nav(p)}
            >
              <I />
              {p}
            </button>
          ))}
        </nav>
        <div className="grow" />
        {busy ? (
          <button className="live" onClick={() => go("录制")}>
            ● {state.state}　{duration(state.elapsed)}
          </button>
        ) : (
          <small>
            <HardDrive />
            仅本机存储
          </small>
        )}
      </header>
      {msg && (
        <div role="alert" onClick={() => message("")}>
          {msg}　×
        </div>
      )}
      <main inert={!info.consent}>
        {page == "录制" && (
          <>
            <div className="title">
              <div>
                <h1>录制操作示范</h1>
                <p>选择录制范围，完成操作后即可裁剪、标注和导出。</p>
              </div>
              <button onClick={probe}>
                <RefreshCw />
                刷新设备
              </button>
            </div>
            <div className="grid">
              <section className="setup">
                <h3>
                  <Monitor />
                  录制设置
                </h3>
                <fieldset disabled={busy}>
                  <label>录制范围</label>
                  <select
                    value={opt.window ? "w" + opt.window : "m" + opt.monitor}
                    onChange={(e) => {
                      const v = e.target.value;
                      update(
                        v.startsWith("w")
                          ? { window: +v.slice(1) }
                          : { window: null, monitor: +v.slice(1) },
                      );
                    }}
                  >
                    {hw.monitors.map((m, i) => (
                      <option key={i} value={"m" + i}>
                        显示器 {i + 1}　{m.width} × {m.height}
                      </option>
                    ))}
                    {hw.windows.map((w) => (
                      <option key={w.id} value={"w" + w.id}>
                        窗口区域 · {w.title}
                      </option>
                    ))}
                  </select>
                  {opt.window && (
                    <p>
                      固定屏幕区域，遮挡物也会录入。移动或缩放窗口将停止录制。
                    </p>
                  )}
                  <label>帧率</label>
                  <div className="tabs">
                    {[15, 24, 30].map((f) => (
                      <button
                        key={f}
                        className={opt.fps == f ? "on" : ""}
                        onClick={() => update({ fps: f })}
                      >
                        {f} fps
                      </button>
                    ))}
                  </div>
                  <label>会话名称</label>
                  <input
                    placeholder="例如，在表格中筛选订单（选填）"
                    value={opt.name}
                    onChange={(e) => update({ name: e.target.value })}
                  />
                  <div className="line mic">
                    {opt.mic ? <Mic /> : <MicOff />} 麦克风{" "}
                    <div className="grow" />
                    <small>{opt.mic ? "已开启" : "已关闭"}</small>
                    <input
                      type="checkbox"
                      role="switch"
                      checked={opt.mic}
                      onChange={(e) => update({ mic: e.target.checked })}
                    />
                  </div>
                  {opt.mic && (
                    <>
                      {micTest}
                      {meterBar}
                    </>
                  )}
                </fieldset>
              </section>
              <section className="console">
                <div className={"visual " + (busy ? "running" : "")}>
                  <svg viewBox="0 0 600 260" preserveAspectRatio="none">
                    {Array.from({ length: 30 }, (_, i) => (
                      <path
                        key={i}
                        d={
                          "M-5 " +
                          (130 + i * 6) +
                          " C180 " +
                          (-80 + i * 10) +
                          " 300 " +
                          (420 - i * 8) +
                          " 610 " +
                          (35 + i * 6)
                        }
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="1.2"
                      />
                    ))}
                  </svg>
                  <span className="chip">
                    ●　{state.state == "准备" ? "准备就绪" : state.state}
                  </span>
                  <b>{duration(busy ? state.elapsed : 0)}</b>
                  <span>
                    {busy
                      ? state.count + " 条输入事件"
                      : opt.window
                        ? "窗口区域"
                        : "显示器 " + (1 + opt.monitor)}
                    　·　{opt.fps} fps　·　麦克风{opt.mic ? "开" : "关"}
                  </span>
                </div>
                <div className="controls">
                  {!busy ? (
                    <button
                      className="primary big"
                      disabled={!hw.monitors.length}
                      onClick={async () => {
                        current.current = await api("start", opt);
                      }}
                    >
                      <i />
                      开始录制
                    </button>
                  ) : (
                    <>
                      <button
                        disabled={!["录制中", "已暂停"].includes(state.state)}
                        onClick={() => api("pause")}
                      >
                        <Pause />
                        {state.state == "已暂停" ? "继续" : "暂停"}
                      </button>
                      <button
                        className="red"
                        disabled={state.state == "处理中"}
                        onClick={() => api("stop")}
                      >
                        <CircleStop />
                        {state.state == "处理中" ? "正在检查文件…" : "停止录制"}
                      </button>
                    </>
                  )}
                </div>
                <small>
                  暂停 / 继续　
                  <kbd>Ctrl + Alt + {info.keys[0].toUpperCase()}</kbd>　停止　
                  <kbd>Ctrl + Alt + {info.keys[1].toUpperCase()}</kbd>
                </small>
              </section>
            </div>
            <div className="title recent">
              <h2>最近会话</h2>
              <button className="link" onClick={() => nav("会话库")}>
                查看全部 <ChevronRight />
              </button>
            </div>
          </>
        )}
        {page == "会话库" && (
          <>
            <div className="title">
              <h1>会话库</h1>
              <button className="primary" onClick={() => go("录制")}>
                <Plus />
                新建录制
              </button>
            </div>
            <div className="line filters">
              <input
                value={search}
                placeholder="搜索名称或标签"
                onChange={(e) => query(e.target.value)}
              />
              <select
                value={filter}
                onChange={(e) => filterSet(e.target.value)}
              >
                <option value="">全部状态</option>
                {["草稿", "已标注", "已导出", "不完整", "录制中"].map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            </div>
          </>
        )}
        {["会话库", "录制"].includes(page) && (
          <section className="list">
            {(page == "录制" ? info.sessions.slice(0, 3) : sessions).map(
              (x) => (
                <div key={x.id} className="item">
                  <button className="name" onClick={() => open(x.id)}>
                    <span className="icon">
                      <Video />
                    </span>
                    <div>
                      {x.name}
                      <small>
                        {new Date(x.created).toLocaleString()} · {x.platform}
                      </small>
                    </div>
                  </button>
                  <span>{duration(x.seconds)}</span>
                  <span>{x.count} 动作</span>
                  <span>
                    {
                      x.segments.filter(
                        (g) => g.accepted && g.instruction.trim(),
                      ).length
                    }{" "}
                    已标注
                  </span>
                  <em>{x.status}</em>
                  <button
                    title="重命名"
                    onClick={async () => {
                      let name = prompt("会话名称", x.name);
                      if (name?.trim()) {
                        await api("rename", { id: x.id, name });
                        refresh();
                      }
                    }}
                  >
                    <Pencil />
                  </button>
                  <button title="导出" onClick={() => open(x.id, "导出")}>
                    <Download />
                  </button>
                  <button
                    title="删除"
                    onClick={async () => {
                      if (
                        confirm("删除「" + x.name + "」？") &&
                        confirm(
                          "将永久删除原视频、音频、事件和标注。确定删除？",
                        )
                      ) {
                        await api("delete", { id: x.id, confirm: x.id });
                        refresh();
                      }
                    }}
                  >
                    <Trash2 />
                  </button>
                </div>
              ),
            )}
            {!(page == "录制" ? info.sessions : sessions).length && (
              <div className="empty">
                <Layers />
                暂无会话{page == "录制" ? "，完成录制后会显示在这里" : ""}
              </div>
            )}
          </section>
        )}
        {page == "设置" && (
          <section className="settings">
            <h2>设备与权限</h2>
            <p>
              屏幕采集　{hw.screen ? "可用" : "请开启屏幕录制"}　 ·　辅助功能　
              {hw.access ? "可用" : "当前控件不可访问"}　 ·　麦克风　
              {hw.devices.length ? "已发现设备，请测试授权" : "暂无设备"}
            </p>
            <p>
              Windows
              请在「隐私和安全性」允许桌面应用访问麦克风，避免操作高权限窗口。macOS
              请为启动终端开启屏幕录制、辅助功能、输入监控和麦克风权限，然后重启应用。
            </p>
            {micTest}
            {meterBar}
            <label>默认导出父目录</label>
            <PathInput
              path={info.dest}
              set={(dest) => infoSet({ ...info, dest })}
            />
            {info.keys.map((k, i) => (
              <div className="line mic" key={i}>
                {i ? "停止录制" : "暂停或继续"}　 Ctrl + Alt +{" "}
                <select
                  value={k}
                  onChange={(e) =>
                    infoSet({
                      ...info,
                      keys: info.keys.map((x, j) =>
                        i == j ? e.target.value : x,
                      ),
                    })
                  }
                >
                  {Array.from({ length: 12 }, (_, j) => (
                    <option key={j} value={"f" + (j + 1)}>
                      F{j + 1}
                    </option>
                  ))}
                </select>
              </div>
            ))}
            <button
              className="primary"
              onClick={async () => {
                await api("settings", info);
                message("设置已保存，下次录制生效");
              }}
            >
              保存设置
            </button>
          </section>
        )}
        {page == "审核" && (
          <Editor
            key={s.id}
            s={s}
            back={() => nav("会话库")}
            next={async () => {
              await pending;
              await open(s.id, "导出");
            }}
          />
        )}
        {page == "导出" && (
          <Export
            s={s}
            path={info.dest}
            job={state.job}
            back={() => open(s.id)}
          />
        )}
      </main>
      {!info.consent && (
        <div className="overlay" role="dialog" aria-modal="true">
          <section>
            <span className="icon">
              <ShieldCheck />
            </span>
            <h2>开始前，了解录制范围</h2>
            <p>
              点击开始后，迹录会录制选定的画面，并在全桌面记录键盘输入、鼠标操作、窗口标题和可访问的控件信息。麦克风默认关闭。
            </p>
            <p>
              数据只保存在本机。请确保参与者知情同意，输入密码或处理隐私信息前请暂停。导出前可标记敏感片段。
            </p>
            <button
              className="primary big"
              onClick={async () => {
                await api("consent");
                refresh();
                probe();
              }}
            >
              我已了解并同意 <ChevronRight />
            </button>
          </section>
        </div>
      )}
    </>
  );
}
let pending = Promise.resolve<any>(true);

function Editor({ s, back, next }) {
  const [gs, set] = use<any[]>(s.segments),
    [idx, pick] = use(0),
    [frame, pos] = use(0),
    [zoom, scale] = use(1),
    [saved, status] = use("已自动保存"),
    [playing, play] = use(false);
  const video = useRef<HTMLVideoElement>(null),
    audio = useRef<HTMLAudioElement>(null),
    timeline = useRef<HTMLDivElement>(null),
    undo = useRef<any[]>([]),
    redo = useRef<any[]>([]),
    rev = useRef(0);
  const f = s.fps,
    n = s.frames,
    g = gs[idx],
    url = "/file/" + s.id + "/";
  function commit(list, i = idx, history = true) {
    if (history) {
      undo.current.push([gs, idx]);
      redo.current = [];
    }
    set(list);
    pick(Math.max(0, Math.min(i, list.length - 1)));
    status("保存中…");
    const version = ++rev.current;
    pending = pending
      .catch(() => {})
      .then(() => api("save", { id: s.id, segments: list }));
    pending.then(
      () => {
        if (version == rev.current) status("已自动保存");
      },
      (e) => {
        status("保存失败");
        notify(e.message);
      },
    );
  }
  function change(v) {
    commit(gs.map((x, i) => (i == idx ? { ...x, ...v } : x)));
  }
  function restore(a, b) {
    if (a.current.length) {
      b.current.push([gs, idx]);
      const [l, i] = a.current.pop();
      commit(l, i, false);
    }
  }
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  function seek(x) {
    let j = clamp(Math.round(x), 0, n - 1);
    pos(j);
    video.current.pause();
    video.current.currentTime = (j + 0.05) / f;
    if (audio.current) audio.current.currentTime = j / f;
  }
  function select(i) {
    if (gs[i]) {
      pick(i);
      seek(gs[i].a);
      const el = timeline.current.parentElement;
      const x = (gs[i].a / n) * el.scrollWidth;
      if (x < el.scrollLeft || x > el.scrollLeft + el.clientWidth)
        el.scrollLeft = x - el.clientWidth / 3;
    }
  }
  function split() {
    if (!g || frame <= g.a || frame >= g.b)
      return notify("请将播放头移至所选片段内部");
    const l = gs.slice();
    l.splice(idx, 1, { ...g, b: frame }, { ...g, id: uid(), a: frame });
    commit(l, idx + 1);
  }
  function merge() {
    const h = gs[idx + 1];
    if (!h) return;
    if (
      g.b != h.a &&
      !confirm("合并将包含中间的空白时间，请确认其中没有敏感内容。是否继续？")
    )
      return;
    if (h.instruction && !confirm("合并后保留前一段标注，继续？")) return;
    const l = gs.slice();
    l.splice(idx, 2, { ...g, b: h.b, sensitive: g.sensitive || h.sensitive });
    commit(l);
  }
  function add() {
    let i = gs.findIndex((x) => x.a > frame);
    if (i < 0) i = gs.length;
    if ((gs[i - 1]?.b || 0) > frame)
      return notify("请在空白区添加，或在已有片段内按 S 拆分");
    let list = gs.slice();
    list.splice(i, 0, {
      id: uid(),
      a: frame,
      b: gs[i]?.a || n,
      instruction: "",
      tags: [],
      step_description: "",
      failure_reason: "",
      outcome: "unknown",
      notes: "",
      accepted: true,
      sensitive: false,
    });
    commit(list, i);
  }
  const remove = () => g && commit(gs.filter((x) => x != g));
  const trim = (left, x) =>
    g &&
    change(
      left
        ? { a: clamp(x, gs[idx - 1]?.b || 0, g.b - 1) }
        : { b: clamp(x, g.a + 1, gs[idx + 1]?.a || n) },
    );
  function toggle() {
    const v = video.current;
    v.paused ? v.play() : v.pause();
  }
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (
        /INPUT|TEXTAREA|SELECT/.test((e.target as HTMLElement).tagName) ||
        e.ctrlKey ||
        e.altKey ||
        e.metaKey
      )
        return;
      const fn = {
        " ": toggle,
        arrowleft: () => seek(frame - 1),
        arrowright: () => seek(frame + 1),
        s: split,
        i: () => trim(true, frame),
        o: () => trim(false, frame + 1),
        delete: remove,
      }[e.key.toLowerCase()];
      if (fn) {
        e.preventDefault();
        fn();
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  });
  useEffect(() => {
    const v = video.current;
    let id;
    function tick() {
      if (!v.paused) {
        pos(Math.min(n - 1, Math.floor(v.currentTime * f)));
        if (
          audio.current &&
          Math.abs(audio.current.currentTime - v.currentTime) > 0.1
        )
          audio.current.currentTime = v.currentTime;
      }
      id = requestAnimationFrame(tick);
    }
    tick();
    const el = timeline.current.parentElement;
    const wheel = (e) => {
      e.preventDefault();
      scale((z) => clamp(z * (e.deltaY < 0 ? 1.3 : 0.77), 1, 30));
    };
    el.addEventListener("wheel", wheel, { passive: false });
    return () => {
      cancelAnimationFrame(id);
      el.removeEventListener("wheel", wheel);
    };
  }, []);
  function drag(e, i = -1, side = "") {
    e.stopPropagation();
    e.preventDefault();
    const el = timeline.current,
      rect = el.getBoundingClientRect(),
      at = (x) => Math.round(((x - rect.left) / rect.width) * n),
      start = e.clientX,
      scroll = el.parentElement.scrollLeft;
    let l = gs;
    const move = (x) => {
      if (e.shiftKey || e.button == 1) {
        el.parentElement.scrollLeft = scroll + start - x;
        return;
      }
      if (i < 0) {
        seek(at(x));
        return;
      }
      let a = gs[i];
      let bound =
        side == "a"
          ? clamp(at(x), gs[i - 1]?.b || 0, a.b - 1)
          : clamp(at(x), a.a + 1, gs[i + 1]?.a || n);
      l = gs.map((v, j) => (i == j ? { ...a, [side]: bound } : v));
      set(l);
      pick(i);
      seek(bound - (side == "b" ? 1 : 0));
    };
    if (i < 0) move(start);
    document.onpointermove = (x) => move(x.clientX);
    document.onpointerup = () => {
      document.onpointermove = document.onpointerup = null;
      if (l != gs) commit(l, i);
    };
  }
  const pct = (x) => (100 * x) / n + "%";
  const field = (k, title, area = false) => {
    const Tag = area ? "textarea" : "input";
    return (
      <>
        <label>{title}</label>
        <Tag
          aria-label={title}
          value={g[k] || ""}
          onChange={(e) => change({ [k]: e.target.value, accepted: true })}
        />
      </>
    );
  };
  return (
    <>
      <div className="title">
        <button onClick={back}>
          <ArrowLeft />
          会话库
        </button>
        <h2>{s.name}</h2>
        <div className="grow" />
        <small>{saved}</small>
        <button className="primary" onClick={next}>
          <Download />
          导出数据集
        </button>
      </div>
      <div className="work">
        <section className="player">
          <video
            onError={() =>
              notify("无法播放视频，请检查文件或更换支持 H.264 的浏览器")
            }
            ref={video}
            src={url + "video.mp4"}
            onClick={toggle}
            onPlay={() => {
              play(true);
              if (audio.current) {
                audio.current.currentTime = video.current.currentTime;
                audio.current.play();
              }
            }}
            onPause={() => {
              play(false);
              audio.current?.pause();
            }}
          />
          {!!s.wave.length && <audio ref={audio} src={url + "mic.wav"} />}
          <div className="tools">
            <button title="播放 / 暂停" onClick={toggle}>
              {playing ? <Pause /> : <Play />}
            </button>
            {[-f, -1, 1, f].map((x) => (
              <button key={x} onClick={() => seek(frame + x)}>
                {x > 0 ? "+" : "−"}1{Math.abs(x) == 1 ? "帧" : "秒"}
              </button>
            ))}
            <b>{Math.round((frame * 1000) / f)} ms</b>
            <div className="grow" />
            <select
              defaultValue="1"
              onChange={(e) => {
                video.current.playbackRate = +e.target.value;
                if (audio.current) audio.current.playbackRate = +e.target.value;
              }}
            >
              {[0.25, 0.5, 1, 1.5, 2].map((x) => (
                <option key={x} value={x}>
                  {x}×
                </option>
              ))}
            </select>
          </div>
          <div className="tools">
            <button title="撤销" onClick={() => restore(undo, redo)}>
              <Undo2 />
            </button>
            <button title="重做" onClick={() => restore(redo, undo)}>
              <Redo2 />
            </button>
            <button onClick={split}>
              <Scissors />
              拆分
            </button>
            <button onClick={merge} disabled={!gs[idx + 1]}>
              向后合并
            </button>
            <button onClick={add}>
              <Plus />
              添加
            </button>
            <button title="删除片段" onClick={remove}>
              <Trash2 />
            </button>
            <div className="grow" />
            <button title="缩小" onClick={() => scale(Math.max(1, zoom / 1.5))}>
              <ZoomOut />
            </button>
            <button
              title="放大"
              onClick={() => scale(Math.min(30, zoom * 1.5))}
            >
              <ZoomIn />
            </button>
            <button title="适应窗口" onClick={() => scale(1)}>
              <Maximize2 />
            </button>
          </div>
          <div className="scroll">
            <div
              className="timeline"
              ref={timeline}
              style={{ width: zoom * 100 + "%" }}
              onPointerDown={(e) => drag(e)}
            >
              <div className="ruler">
                {Array.from({ length: Math.floor(zoom * 6) }, (_, i) => (
                  <span key={i}>
                    {((s.seconds * i) / Math.floor(zoom * 6)).toFixed(1)}s
                  </span>
                ))}
              </div>
              <div className="thumbs">
                {s.thumbs.map((x) => (
                  <img
                    style={{ width: 100 / s.thumbs.length + "%" }}
                    key={x}
                    src={url + x}
                  />
                ))}
              </div>
              <div className="wave">
                {s.wave.length
                  ? s.wave.map((v, i) => (
                      <i
                        key={i}
                        style={{ height: Math.min(100, 3 + 300 * v) + "%" }}
                      />
                    ))
                  : "未录制音频"}
              </div>
              <div className="marks">
                {s.actions.map((a, i) => (
                  <button
                    key={i}
                    title={labels[a.type] + " · " + a.t_ms + " ms"}
                    style={{ left: pct((a.t_ms * f) / 1000) }}
                    onPointerDown={(e) => {
                      e.stopPropagation();
                      seek(Math.floor((a.t_ms * f) / 1000));
                    }}
                  />
                ))}
              </div>
              <div className="segments">
                {gs.map((x, i) => (
                  <div
                    key={x.id}
                    className={
                      (idx == i ? "chosen " : "") +
                      (x.sensitive ? "private" : "")
                    }
                    style={{ left: pct(x.a), width: pct(x.b - x.a) }}
                    onPointerDown={(e) => {
                      e.stopPropagation();
                      select(i);
                    }}
                  >
                    <i onPointerDown={(e) => drag(e, i, "a")} />
                    {i + 1} · {x.sensitive ? "排除" : x.instruction || "候选"}
                    <i onPointerDown={(e) => drag(e, i, "b")} />
                  </div>
                ))}
              </div>
              <div className="head" style={{ left: pct(frame) }} />
            </div>
          </div>
          <p>
            空格 播放　← → 逐帧　I / O 入出点　S 拆分　Delete
            删除　滚轮缩放　Shift 拖动平移
          </p>
        </section>
        <section className="form">
          <div className="line">
            <h3>片段标注</h3>
            <div className="grow" />
            <button
              title="上一段"
              disabled={!idx}
              onClick={() => select(idx - 1)}
            >
              <ChevronLeft />
            </button>
            {g ? idx + 1 : 0} / {gs.length}
            <button
              title="下一段"
              disabled={!gs[idx + 1]}
              onClick={() => select(idx + 1)}
            >
              <ChevronRight />
            </button>
          </div>
          {g ? (
            <>
              <div className="tabs">
                <button onClick={() => seek(g.a)}>
                  入点 {Math.round((g.a * 1000) / f)} ms
                </button>
                <button onClick={() => seek(g.b - 1)}>
                  出点 {Math.round((g.b * 1000) / f)} ms
                </button>
              </div>
              {!g.accepted && (
                <button
                  className="link"
                  onClick={() => change({ accepted: true })}
                >
                  <Check />
                  接受候选，或直接填写指令
                </button>
              )}
              {field("instruction", "任务指令 *", true)}
              {field("step_description", "分步说明")}
              <label>操作结果</label>
              <select
                value={g.outcome}
                onChange={(e) => change({ outcome: e.target.value })}
              >
                {Object.entries(outcomes).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
              </select>
              {["failure", "aborted"].includes(g.outcome) &&
                field("failure_reason", "失败或中止原因")}
              <label>标签（逗号分隔）</label>
              <input
                value={g.tags.join(",")}
                onChange={(e) =>
                  change({ tags: e.target.value.split(/[,，]/) })
                }
              />
              {field("notes", "备注")}
              <label className="check">
                <input
                  type="checkbox"
                  checked={g.sensitive}
                  onChange={(e) => change({ sensitive: e.target.checked })}
                />
                敏感片段，排除导出
              </label>
            </>
          ) : (
            <p>请在时间轴空白处定位并点击添加。</p>
          )}
        </section>
      </div>
    </>
  );
}
function Export({ s, path, job, back }) {
  const valid = (g) => !g.sensitive && g.accepted && g.instruction.trim();
  const [ids, choose] = use(
      s.segments
        .filter((g) => valid(g) && g.outcome != "unknown")
        .map((x) => x.id),
    ),
    [dest, set] = use(path + "/export"),
    [audio, mic] = use(false),
    [extra, more] = use(false),
    [sent, send] = use(false);
  const run = async () => {
    let target = dest;
    const existing = await api("exists", { dest });
    if (existing) {
      if (!confirm("同名目录已存在，是否保留原目录并另存为带时间戳的新目录？"))
        return;
      target += "-" + Date.now();
      set(target);
    }
    await api("export", { id: s.id, dest: target, ids, audio, extra });
    send(true);
  };
  return (
    <section className="settings">
      <button onClick={back}>
        <ArrowLeft />
        返回审核
      </button>
      <h2>导出数据集</h2>
      <p>
        {s.name} · 每段包含
        MP4、动作、关键帧与标注。未填写指令及敏感片段不可选。
      </p>
      {s.segments.map((g, i) => (
        <label key={g.id} className="check">
          <input
            type="checkbox"
            disabled={!valid(g)}
            checked={ids.includes(g.id)}
            onChange={(e) =>
              choose(
                e.target.checked
                  ? [...ids, g.id]
                  : ids.filter((x) => x != g.id),
              )
            }
          />
          {i + 1}　
          {g.sensitive ? "敏感 · 已排除" : g.instruction || "缺少任务指令"}　
          {outcomes[g.outcome]}
        </label>
      ))}
      <label>输出目录</label>
      <PathInput path={dest} set={set} />
      <label className="check">
        <input type="checkbox" checked={extra} onChange={() => more(!extra)} />
        每秒额外提取一帧
      </label>
      {!!s.wave.length && (
        <label className="check">
          <input type="checkbox" checked={audio} onChange={() => mic(!audio)} />
          包含麦克风 WAV
        </label>
      )}
      <button
        className="primary"
        disabled={job.busy || !ids.length || !dest.trim()}
        onClick={run}
      >
        <Download />
        导出 {ids.length} 个片段
      </button>
      {(sent || job.id == s.id) && (
        <p>
          {job.busy
            ? "正在导出和验证 " + job.progress + "%"
            : job.error ||
              (job.path
                ? "验证通过 · " + job.total + " 个片段 · " + job.path
                : "正在准备")}
        </p>
      )}
    </section>
  );
}
createRoot($("root")).render(<App />);

