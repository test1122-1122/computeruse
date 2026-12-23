## 下载安装

| 电脑 | 选择文件 | 安装方法 |
| --- | --- | --- |
| Windows 10/11，64 位 | Windows-x64-Setup.exe | 运行安装程序，完成后从桌面或开始菜单打开 Jilu。 |
| Mac，Apple 芯片（M 系列） | macOS-arm64.dmg | 打开磁盘映像，把 Jilu 拖到 Applications。 |
| Mac，Intel 处理器 | macOS-x86_64.dmg | 打开磁盘映像，把 Jilu 拖到 Applications。 |

安装包内含 Python、前端、音视频依赖和 FFmpeg。无需配置开发环境。请从 Assets 下载对应安装包，Source code 仅供开发使用。SHA256SUMS.txt 提供完整性校验。

启动 Jilu 后会在默认浏览器打开本地工作台。保留小窗口可暂停、停止或退出。首次启动需要知情同意。麦克风默认关闭。窗口模式只限制画面范围，输入事件来自整个桌面。

**系统权限和签名**　Windows 版没有发布者证书，macOS 版采用本地临时签名，未经 Apple 公证。系统可能提示无法验证开发者。请核实来源与校验值并遵守设备的安全策略。Mac 首次录制需在「系统设置 → 隐私与安全性」为 Jilu 授予屏幕录制、辅助功能、输入监控及可选麦克风权限，随后完全退出并重新启动。

数据仅保存在本机。Windows 位于 `%LOCALAPPDATA%\Jilu\data`，macOS 位于 `~/Library/Application Support/Jilu/data`。安装版与源码版默认使用不同的数据目录。
