# Live Captions Clipboard

[English](README.en.md) | 中文

这是一个独立的 Windows 桌面程序。它读取 **Windows 实时字幕（Live Captions）** 窗口中的识别文本，持续累积到问句节点，然后把这段文本复制到系统剪贴板。

当前版本不使用 Whisper，也不使用 .NET System.Speech.Recognition。语音识别由 Windows 实时字幕负责，本程序只通过 Windows UI Automation 读取实时字幕窗口里的文字。

## 功能

- 读取已经打开的 Windows 本地实时字幕窗口，音频识别由 Windows 负责。
- 程序本身不打开麦克风设备，也不直接录制系统音频。
- 适合播放本地视频、网页视频、课程录音等电脑播放声音的场景。
- 识别到问句节点后，将从上一个节点到当前问句之间的文字生成一个待复制片段。
- 支持确认复制和自动复制两种模式。
- 提供本地桌面图形界面。
- GUI 支持置顶，方便边看字幕边确认复制。

## 安装依赖

在 PowerShell 中运行：

~~~powershell
cd path\to\live-caption-clipboard
.\scripts\setup.ps1
~~~

这会创建 .venv 并安装 Python 依赖。不会下载 Whisper 模型。

## 使用方式

~~~powershell
cd path\to\live-caption-clipboard
.\scripts\run_gui.ps1
~~~
![alt text](image.png)
图形界面里可以：

- 开始读取 Windows 实时字幕
- 停止读取
- 切换确认模式 / 自动复制
- 勾选置顶，让 GUI 固定在屏幕最上方
- 查看当前实时字幕
- 查看待复制片段
- 点击复制，把片段放入剪贴板
- 点击拒绝，丢弃片段

## 推荐流程

1. 打开 Windows 实时字幕，并确认它能显示正在播放的视频或音频字幕。
2. 打开一个会播放声音的视频或音频。
3. 运行 .\scripts\run_gui.ps1 打开桌面 GUI。
4. 点击“开始读取实时字幕”。
5. 播放视频。
6. 出现问句后，待复制片段会显示在列表中。
7. 确认无误后点击“复制”，或切换到自动复制模式。

## 重要限制

- Windows 实时字幕没有稳定公开的字幕文本 API。本程序通过 UI Automation 读取实时字幕窗口，因此 Windows 更新或不同语言界面可能需要调整窗口识别逻辑。
- 点击“开始读取实时字幕”只会启动后台读取线程，不会自动按 Win + Ctrl + L，也不会启动、聚焦或移动 Windows 实时字幕窗口。
- “只识别电脑本地音频”主要由 Windows 实时字幕本身决定。请在 Windows 实时字幕设置中关闭麦克风音频相关选项，避免麦克风声音被实时字幕捕获。

## 故障排查

- 如果一直显示没有读取到 Windows 实时字幕窗口，请手动按 Win + Ctrl + L 打开 Windows 实时字幕。
- 如果字幕窗口打开了但程序读不到，可能是 Windows 语言或控件结构不同，需要调整 live_captions.py 中的窗口标题或文本控件筛选逻辑。
- 如果复制失败，GUI 的错误栏会显示原因。
