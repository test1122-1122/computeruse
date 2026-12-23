# cua-demo-v1

所有文本均为 UTF-8。时间区间左闭右开。会话文件的 t_ms 从采集起点按单调时钟计时，扣除暂停时间。epoch_ms 是事件发生时的 UTC Unix 毫秒，包含暂停经过的墙钟时间，所以不能简单相减来还原媒体时间。consent_id 使用用户确认时的 UTC ISO 时间。session.json 记录平台、区域、显示器、帧率、媒体信息、重复帧数和可选 mic_offset_ms。后者为开始音频流调用返回时相对起点的时间，不表示声学实测延迟。

## 原始层

events.jsonl 每行一个事件。SQLite events 表包含 sid、t、kind、doc，doc 与事件行同构。输入类型有 mouse_down、mouse_up、mouse_move、wheel、key_down、key_up、text_commit、focus_change。窗口变化携带可获取的 app、title、handle、pid、位置和显示器。恢复时有 resumed 标志。动作控件 target 包含 role、name、bounds，矩形为左、上、右、下，缺失时为 null，reason 解释原因。键值被隐去时 redacted 为 true。示意如下。

~~~json
{"t_ms":300.0,"epoch_ms":1700000000300,"type":"mouse_down","monitor_id":0,"payload":{"button":"left","x":320,"y":180,"monitor_id":0,"normalized_x":0.5,"normalized_y":0.5,"target":null,"reason":"synthetic"}}
~~~

monitor_id 是 monitors 数组的零基下标。全局坐标 x 向右、y 向下，主屏左上为原点，副屏可有负偏移。Windows 进程请求逐显示器 DPI 感知，使用物理像素。Mac 使用 Quartz 名义点。scale 是显示缩放，已在相同单位下的坐标无需再次缩放。normalized_x = (x − monitor.x) / monitor.width，y 同理。窗口内视频坐标需减 region.left 与 region.top。奇数宽高视频在右或下补一像素以适应 YUV420。范围外事件不强制钳制到画面边缘。

## 派生层与标注

actions.json 以会话为基准。短距离按下释放产生 click（含中键）或 right_click。左键连续 400 ms 内、距离小于 5 像素产生 double_click，count 表示多击次数。移出 5 像素即 drag，含 start、end。wheel 在 240 ms 内累加 delta.dx、dy，单位为系统回调步数。文本 850 ms 内并为 type，功能键为 key，组合键为 hotkey 并保留 modifiers。派生动作标记 source 为 derived。候选基于 1800 ms 空闲、焦点与 20 秒上限，边界尽量提前一帧。候选没有自动任务语义。

SQLite sessions.doc.segments 保存片段数组。a 是首帧号，b 是第一帧未纳入的帧号。每段至少一帧，禁止交叠。accepted 标记用户确认，sensitive 为排除。instruction 不能为空才可导出。其他字段为 step_description、outcome、failure_reason、tags 和 notes。outcome 枚举为 success、failure、aborted、unknown。按 I 设当前帧为 a，按 O 设当前帧加一为 b。

## 导出层

- manifest.json 记录 schema_version、app_version、exported_at、segment_count、sessions 和源文件 SHA-256。摘要供持有原件者核验溯源，导出包不包含整场原件。
- dataset.jsonl 每行一个样本。sample_id 是片段 ID，session_id 是会话 ID。platform、os_version、consent_id、monitors、region 描述来源。instruction 映射到 task_instruction，其余描述字段保留。source 使用 human_demonstration。交付示例以 synthetic 标记 os_version、consent_id，仅作格式测试。
- start_ms 和 end_ms 为 a、b 乘 1000 再除 fps 的会话时间。video 包含 path、fps、width、height。视频路径为 clips/<sample_id>.mp4。若选择音频且有原件，audio 指向 audio/<sample_id>.wav，PCM 48 kHz、单声道、16 bit，尾部不足补零。
- actions 与 events/<sample_id>.jsonl 一致，事件在片段内重新归并。动作和 keyframes 的 t_ms 均从剪辑起点算起，动作 end_ms 表示最后一次输入时间。跨边界且缺少按下或释放的点击和拖动不导出。时间可用 start_ms 加回会话基准。
- frames/<sample_id>/ 包含首帧、动作前和结束后帧，边缘钳制在片段内部。额外查找动作前半秒内最后一个相邻灰度缩略图平均绝对差小于 1.5 的帧。每个文件名为六位相对帧号。可选每秒增加一帧。

以下脚本按相对路径重读样本。完整 JSON 见 [example/export/dataset.jsonl](../example/export/dataset.jsonl)。

~~~python
import json
from pathlib import Path
import av

root = Path("example/export")
for line in (root / "dataset.jsonl").read_text("utf8").splitlines():
    row = json.loads(line)
    path = root / "events" / (row["sample_id"] + ".jsonl")
    assert row["actions"] == list(map(json.loads, path.read_text("utf8").splitlines()))
    with av.open(str(root / row["video"]["path"])) as clip:
        frames = sum(1 for _ in clip.decode(video=0))
    print(row["sample_id"], frames, len(row["actions"]))
~~~

