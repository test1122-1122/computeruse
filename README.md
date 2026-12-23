# 迹录 · 电脑操作示范工作台

[![GitHub Actions](https://github.com/test1122-1122/computeruse/actions/workflows/ci.yml/badge.svg)](https://github.com/test1122-1122/computeruse/actions/workflows/ci.yml)

在本机录制屏幕和操作，在时间轴上用中文描述片段，导出可单独读取的 cua-demo-v1 数据。无账号、无遥测、无云端模型。首次安装依赖需要网络，完成安装和构建后可离线运行。

## 直接安装

打开 [GitHub Releases](https://github.com/test1122-1122/computeruse/releases/latest)，按 [安装说明](docs/RELEASE.md) 选择 Windows x64 安装程序或 Mac 的对应 DMG。安装版无需另装 Python、Node.js 或 FFmpeg。打开 Jilu 后会自动启动工作台，默认使用本机 18765 端口。关闭浏览器后可通过小窗口重新打开或退出应用。

## 源码启动

请在项目根目录执行。建议使用 64 位 Python 3.13（含 Tk 和 pip）及 Node.js 24 与 npm。已在 Windows 11、Python 3.13.14、Node 24.16.0 上安装并构建。无需 Rust 或系统 FFmpeg，imageio-ffmpeg 提供编码程序，PyAV 检查视频、提取帧。系统已安装的 FFmpeg 也可通过 IMAGEIO_FFMPEG_EXE 指定。

Windows 双击 start.bat，或在 PowerShell 运行

~~~powershell
.\start.ps1
# 只启动服务，不自动打开浏览器
.\start.ps1 --no-browser
~~~

macOS 未实机测试。使用带 Tk 的 python.org Python 3.13，确认 python3 指向该版本。终端运行

~~~sh
python3 -m tkinter
# 关闭测试窗口后执行
sh start.sh
~~~

脚本会在缺少环境或前端产物时建立 .venv、安装依赖并构建。需要更新依赖或修改前端后，在 Windows 使用 .venv\Scripts\python.exe，在 Mac 使用 .venv/bin/python，执行 python -m pip install -r requirements.txt、npm ci、npm run build。不要跨系统复制虚拟环境。后端命令为 python app.py start。监听地址为 http://127.0.0.1:8765 。浏览器需支持 H.264，建议使用当前版 Edge 或 Chrome。服务控制台按 Ctrl+C 退出，先停止录制并等待导出完成。关闭网页不会停止采集，置顶窗仍可停止。

## 一分钟上手

1. 阅读同意说明，进入设置，检查屏幕和辅助功能。有旁白需求时，选择输入设备，点击测试音量并说话两秒。测试音频不保留。默认不开麦。
2. 在录制页选择屏幕或 Windows 窗口区域，选择 15、24 或 30 fps，填写可选名称。点击开始后确认置顶红色提示窗出现。可把提示窗拖到画面外。
3. 用 Ctrl + Alt + F8 暂停或恢复，Ctrl + Alt + F9 停止。Mac 上 Alt 对应 Option。功能键可在设置中调整，录制中全局生效。开始须在页面上点击。暂停时保留热键处理，不写入新事件、声音和屏幕。
4. 停止后进入审核。橙色点显示动作，点击跳转，悬停看时间。播放头红线可拖动。滚轮缩放、Shift 拖动平移，拖片段两侧修剪。空格播放，方向键逐帧，I 和 O 设置入点及最后一帧，S 拆分，Delete 删除。可撤销和重做。清空片段后从空白区添加即可完全手工划分。
5. 选择片段，输入任务指令即接受该候选，可填写步骤、结果、失败原因、逗号分隔的标签、备注。敏感片段勾选排除。看到已自动保存后可离开。录制与导出期间避免在其他页面并发编辑同一会话。
6. 点击导出，核对选中片段和目标新目录。已接受、有指令且结果已知的普通片段默认选中。可手选未知结果。MP4 和必要关键帧固定包含，可加选 WAV 及每秒一帧。已有目录可确认后另存新目录，旧目录不会覆盖。完成后显示校验与路径。

## 权限与隐私

- Windows 需要已登录、未锁定的交互桌面。在系统设置的隐私和安全性中允许桌面应用访问麦克风。UI Automation 可能无法读取高权限程序、自绘控件或远程应用。权限探测只说明当前控件的可用性。
- macOS 在系统设置的隐私与安全性中为实际启动终端或 Python 授予屏幕与系统音频录制、辅助功能、输入监控和可选麦克风权限。完全退出终端后重新打开。麦克风需支持 48 kHz 单声道。Mac 采集走 MSS 的 Quartz 路径、pynput 和 PyObjC AX，只提供整屏选择。Retina 使用系统名义坐标与分辨率，可能低于面板物理像素。
- **选择窗口只限制视频区域。** Windows 录制当前矩形内可见像素，遮挡物、置顶提示窗和通知都可能出现，位置或大小变化会中止。键鼠和前台窗口变化覆盖全桌面。请关闭敏感应用，获得参与者许可。不要录入密码、验证码及私人资料。屏幕内容和声音没有自动脱敏。
- 键盘快照遇到密码控件或无法读取目标时去掉键值和文字。辅助功能异步读取，有焦点竞争及第三方控件误报风险。不会读取剪贴板。操作名称、控件名称、窗口标题、视频都可能留有隐私。先暂停，再操作。审核时将风险区间连同前后缓冲切开并排除，检查后续画面是否仍显示相同信息。对已排除段进一步修剪会改变排除范围。
- 数据是本机明文文件。服务仅绑定回环地址，限制 Host、Origin、跨站读资源与嵌入，不提供针对同一用户下其他本地进程的身份防护。只在可信电脑使用，勿做端口转发。会话库两次确认后删除原件与数据库记录。已导出的独立副本、系统备份不随之删除。不保证磁盘取证级擦除。

## 存储和架构

默认 ./data/app.db 为 WAL SQLite，sessions 表中以 JSON 保存片段和标注，events 按会话与毫秒索引，settings 保存同意时间与配置。./data/sessions/<id>/ 中保存 consent.json、session.json、video.mp4、可选 mic.wav、events.jsonl、actions.json 和缩略图。控件快照内嵌于事件。./data/exports 为默认导出父目录。启动前可通过 DEMO_HOME 和 DEMO_PORT 更改数据根和端口。一个根目录只运行一个实例。

- app.py 提供 FastAPI 同源服务、导出任务与静态网页。main.tsx 和 style.css 实现 React 时间轴、会话管理、设置、审核与导出。
- capture.py 的 CaptureBackend 接口提供 start、pause、stop。检查了 openadapt-capture 1.4.0 的安装说明、CaptureSession 和录制入口，常规会话缺少所需暂停恢复控制。因此使用 LocalCapture，未复制其实现。desktop.py 隔离 GDI/Quartz 与 UIA/AX。badge.py 独立显示状态。输入、事件落盘、采集编码、导出走后台线程或独立进程。
- actions.py 管理归并阈值、候选和坐标。media.py 完成检查、恢复、帧级重编码、WAV 切片、JPEG 与原子导出。剪辑先写兄弟临时目录，通过验证后改名。空间不足时释放磁盘后再试。每段会重新解码源并读取事件，长会话建议分次录制。
- 录制中写入碎片化 raw.mp4，正常停止后无损重封装，成功后清除临时视频。强制中断后重启标为不完整，打开会话可尝试恢复已落盘部分。最后一个分片、尚未刷新事件和未完成 WAV 可能丢失。恢复失败时先备份整个会话目录，避免删除。
- 采集用单调时钟和 CFR，来不及采集时重复前帧。没有单独合成硬件指针。焦点约每 200 ms 轮询，极短切换可能漏记。Windows 尝试订阅 UIA CompositionFinalized，控件未发送该事件时可能只看到拼音按键，也可能同时出现拼音与提交文字。Mac 无独立输入法提交事件适配。标签、文字和动作需人工抽查。无语音转写或模型推断。

## 验证

发布版本由根目录 VERSION 管理。将新版本号随代码推送到 main 即触发 Package and release Jilu。也可在 Actions 页面手动触发。构建任务会安装 Windows 程序、挂载 Mac 磁盘映像并复制应用，然后对各自的成品执行启动、页面、状态接口、合成视频与数据集导出自检。全部成功后发布到当前私有仓库的 Releases，附 SHA-256 清单。已有版本不会被覆盖。

推送到 main、发起拉取请求或手动运行 Build and test 时，GitHub Actions 会在 Windows 和 macOS 上安装锁定依赖、构建前端、运行 pytest、校验仓库中的样例，并生成和校验一份新样例。工作流使用模拟输入后端，不调用真实桌面录制脚本。运行页面可下载两个平台的测试报告以及前端构建产物 web-dist，保留 7 天。设备权限、真实录屏和输入同步需单独实机验证。

~~~powershell
.\start.ps1 test
.\start.ps1 validate-export .\example\export
.\.venv\Scripts\python.exe demo.py .\another-example
~~~

~~~sh
sh start.sh test
sh start.sh validate-export example/export
.venv/bin/python demo.py another-example
~~~

仅在专用 Windows 测试桌面且所有人已同意时运行 .venv\Scripts\python.exe smoke.py。它会在临时目录创建测试会话，自动操作鼠标、键盘，录制测试窗口和真实默认麦克风，结束后删除临时目录。需 2560×1600 或足够大的桌面，不要切换焦点。普通 pytest 不会执行该脚本。

详见 [数据格式](docs/DATA_FORMAT.md)、[验收报告](docs/REPORT.md) 和 [合成样例](example/export/dataset.jsonl)。

