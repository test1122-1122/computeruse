<h1 align="center">迹录 · Jilu</h1>

<p align="center"><strong>录下你操作电脑的过程，剪出关键步骤，导出带动作和标注的训练数据。</strong></p>

<p align="center">
  <a href="https://github.com/test1122-1122/computeruse/releases/download/v1.0.0/Jilu-1.0.0-Windows-x64-Setup.exe"><img src="docs/images/windows.svg" width="226" alt="下载 Windows x64 安装程序"></a>
  <a href="https://github.com/test1122-1122/computeruse/releases/download/v1.0.0/Jilu-1.0.0-macOS-arm64.dmg"><img src="docs/images/mac-arm.svg" width="226" alt="下载 macOS Apple 芯片版"></a>
  <a href="https://github.com/test1122-1122/computeruse/releases/download/v1.0.0/Jilu-1.0.0-macOS-x86_64.dmg"><img src="docs/images/mac-intel.svg" width="226" alt="下载 macOS Intel 版"></a>
</p>

<p align="center">
  一键下载 v1.0.0 · 无需登录 · 内置 Python、前端和 FFmpeg<br>
  <a href="https://github.com/test1122-1122/computeruse/releases/latest">最新版本</a> ·
  <a href="https://github.com/test1122-1122/computeruse/releases/download/v1.0.0/SHA256SUMS.txt">SHA-256 校验清单</a> ·
  <a href="#使用教程">使用教程</a> ·
  <a href="docs/DATA_FORMAT.md">数据格式</a> ·
  <a href="docs/DEVELOPMENT.md">开发指南</a>
</p>

![迹录审核工作台。左侧回放筛选订单的过程，下方按时间排列缩略图、音频波形、动作和片段，右侧编辑任务指令与结果。](docs/images/review.jpg)

*图中使用合成订单和模拟操作。选中的第 2 段从 3.9 秒到 9.3 秒，任务是「只显示待发货的订单」。粉色的第 3 段已被排除。*

## 功能介绍

迹录将屏幕画面、键鼠动作和你写的任务说明放在同一条时间轴上。适合为 Computer Use 模型、GUI 智能体和模仿学习项目整理人工示范。数据保存在本机，安装后可离线使用。

| 你要做的事 | 迹录提供的功能 |
| --- | --- |
| 录制桌面操作 | 选择显示器或 Windows 窗口区域，支持 15、24、30 fps。可选录制麦克风旁白，默认关闭。 |
| 定位一次操作 | 点击时间轴上的橙色标记，回看点击、拖拽、滚动、输入或组合键发生时的画面。可用时保存目标控件信息。 |
| 剪出独立任务 | 根据停顿、窗口变化和时长建议分段。可逐帧修剪、拆分、合并、删除，也可撤销或重做。 |
| 整理标注 | 填写任务指令、分步说明、结果、失败原因、标签和备注。修改自动保存，可在会话库按名称、标签或状态查找。 |
| 导出训练样本 | 排除敏感片段，导出每段视频、动作、关键帧和可选音频。写入完成后自动校验文件和时间范围。 |

## 使用教程

下面用一次 15 秒的「筛选待发货订单」示范，走完从录制到导出的过程。

### 1. 安装并打开工作台

- **Windows 10 / 11 x64**　运行顶部的 EXE 安装程序，从桌面或开始菜单打开 **Jilu**。
- **macOS**　在苹果菜单的「关于本机」查看芯片。M 系列选 **Apple Silicon**，Intel 处理器选 **Intel**。打开 DMG，将 **Jilu** 拖入「应用程序」，再从那里打开。

启动后，默认浏览器会打开本地工作台。阅读录制说明并同意后，进入 **设置** 检查权限。Mac 用户需在「系统设置 → 隐私与安全性」为 Jilu 授予屏幕录制、辅助功能和输入监控权限，随后退出并重新打开。需要旁白时再授权麦克风。

> [!NOTE]
> Windows 安装包没有发布者签名，macOS 应用采用临时签名，尚未经过 Apple 公证。系统可能提示无法验证开发者。请核对下载来源和 [校验清单](https://github.com/test1122-1122/computeruse/releases/download/v1.0.0/SHA256SUMS.txt)。详见 [安装与权限说明](docs/RELEASE.md)。

### 2. 录制一次操作

![录制页，可选择录制范围、帧率、会话名称和麦克风，并查看最近的会话。](docs/images/record.jpg)

1. 进入 **录制**，选择显示器或窗口区域，保留默认的 **30 fps**。将会话命名为「筛选待发货订单」。
2. 点击 **开始录制**，看到置顶录制提示后，切换到演示应用。打开订单列表，点击「待发货」，确认列表中只剩待发货订单。
3. 点击 **停止录制**。迹录检查文件后会打开审核页。稍后也可以从 **会话库** 重新打开这次录制。

> [!WARNING]
> **窗口选择只限制视频范围，键鼠事件仍覆盖整个桌面。** 遮挡窗口的内容也可能入镜。请事先取得参与者同意，关闭私人通知，输入密码或查看隐私信息前先暂停。关闭浏览器不会停止录制，请使用置顶小窗口停止或退出。

### 3. 调整片段并填写标注

回到页首截图中的审核工作台，点击橙色动作标记跳转到对应画面。拖动片段两端，让片段从点击「待发货」前开始，在筛选结果稳定后结束。如果一个片段包含两项任务，把播放头移到分界处，按 **S** 拆分。

在右侧填写标注。**任务指令**写目标，**分步说明**写实际操作。

| 字段 | 示例 |
| --- | --- |
| 任务指令（必填） | 只显示待发货的订单 |
| 分步说明 | 点击「待发货」，检查列表中的发货状态。 |
| 操作结果 | 成功 |
| 标签 | 订单管理,筛选 |
| 备注 | 确认所有结果都标为「待发货」。 |

填写指令会接受该候选片段。看到 **已自动保存** 后即可切换到下一段。操作失败或中止时也可以保留样本，选择对应结果并补充原因。

### 4. 排除敏感内容并导出

如果中途查看了收货信息，先在出现前和消失后分别拆分，再选中这段并勾选 **敏感片段，排除导出**。检查相邻画面、旁白和标注中有没有残留信息。排除只影响导出，本机原件仍然保留。

<p align="center"><img src="docs/images/export.jpg" width="650" alt="数据集导出页。第 3 段敏感内容不可选，其余 3 段已勾选。"></p>

点击 **导出数据集**，核对所选片段。已填写指令且结果明确的普通片段默认选中。示例共有 4 段，第 3 段被排除，最终导出 3 段。选择新的输出目录，按需勾选额外帧或麦克风 WAV，点击 **导出 3 个片段**，等待「验证通过」。

## 导出的数据

每个片段在 `dataset.jsonl` 中占一行。视频、动作和关键帧通过同一个片段 ID 关联。移动数据集时，请保留整个目录。

~~~text
export/
├── manifest.json    版本、会话来源、片段数量和原始文件摘要
├── dataset.jsonl    每段的指令、结果、时间范围、动作和媒体路径
├── clips/           按片段裁切的 MP4 视频
├── events/          每段的动作 JSONL
├── frames/          首帧、动作前后关键帧和可选额外帧
└── audio/           可选的麦克风 WAV
~~~

[查看合成数据样例](example/export/) · [阅读 cua-demo-v1 字段、坐标和时间约定](docs/DATA_FORMAT.md)

## 常用快捷键

| 场景 | 快捷键 | 功能 |
| --- | --- | --- |
| 录制 | `Ctrl + Alt + F8` / `Ctrl + Alt + F9` | 暂停或继续 / 停止 |
| 审核 | `空格` / `←` / `→` | 播放或暂停 / 前一帧 / 后一帧 |
| 审核 | `I` / `O` | 将当前帧设为首帧 / 最后一帧 |
| 审核 | `S` / `Delete` | 拆分 / 删除所选片段 |
| 时间轴 | 滚轮 / `Shift` + 拖动 | 缩放 / 平移 |

Mac 上的 `Alt` 对应 `Option`。录制快捷键可在 **设置** 中调整。

## 存储与限制

- **本机存储**　Windows 安装版使用 `%LOCALAPPDATA%\Jilu\data`，macOS 安装版使用 `~/Library/Application Support/Jilu/data`，源码版默认使用 `./data`。文件以明文保存。删除会话不会删除已经导出的副本。
- **录制范围**　Windows 窗口模式录制固定的可见矩形，移动、缩放或最小化目标窗口可能中断录制。macOS 支持整屏录制。
- **人工复核**　输入法提交文本、密码框识别和控件信息受系统权限及目标应用影响。请在共享前检查导出内容。macOS 安装包已通过云端启动与合成数据自检，真实录屏和设备授权仍待实机验证。

## 开发与验证

[源码启动、架构和测试命令](docs/DEVELOPMENT.md) · [MVP 验收报告](docs/REPORT.md) · [持续集成](https://github.com/test1122-1122/computeruse/actions/workflows/ci.yml) · [安装包构建与发布](https://github.com/test1122-1122/computeruse/actions/workflows/release.yml)
