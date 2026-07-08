# Live Captions Clipboard

[中文](README.md) | English

Live Captions Clipboard is a standalone Windows desktop app. It reads text from the **Windows Live Captions** window, accumulates captions until a question boundary is detected, and copies the resulting segment to the system clipboard.

This project does not use Whisper or .NET System.Speech.Recognition. Speech recognition is handled by Windows Live Captions. This app only reads the Live Captions window through Windows UI Automation.

## Features

- Reads an already-open Windows Live Captions window.
- The app itself does not open microphone devices or directly record system audio.
- Works well with local videos, web videos, course recordings, and other audio played by the computer.
- Creates a caption segment from the previous question boundary to the current detected question.
- Supports confirm-copy mode and auto-copy mode.
- Provides a local desktop GUI.
- GUI supports always-on-top mode.
- GUI starts in Chinese by default and includes an English / 中文 language switch.

## Install Dependencies

Run in PowerShell:

```powershell
cd path\to\live-caption-clipboard
.\scripts\setup.ps1
```

This creates `.venv` and installs Python dependencies. It does not download any Whisper model.

## Usage

```powershell
cd path\to\live-caption-clipboard
.\scripts\run_gui.ps1
```

In the GUI, you can:

- Start reading Windows Live Captions
- Stop reading
- Switch between confirm mode and auto-copy mode
- Keep the GUI always on top
- Switch the GUI language between Chinese and English
- View the current live caption
- View generated caption segments
- Click Copy to place a segment on the clipboard
- Click Reject to discard a segment

## Recommended Workflow

1. Open Windows Live Captions and confirm that it can display captions for the audio or video you are playing.
2. Open a video or audio source.
3. Run `.\scripts\run_gui.ps1` to open the desktop GUI.
4. Click Start.
5. Play the video or audio.
6. When a question is detected, the generated segment appears in the segment list.
7. Click Copy after confirming the text, or switch to auto-copy mode.

## Important Limitations

- Windows Live Captions does not provide a stable public caption text API. This app reads the Live Captions window through UI Automation, so Windows updates or different UI languages may require adjustments to the window detection logic.
- Clicking Start only starts the background reading thread. It does not press Win + Ctrl + L, and it does not launch, focus, or move the Windows Live Captions window.
- Whether only system audio is recognized is mainly controlled by Windows Live Captions. Disable microphone-related options in Windows Live Captions settings if you do not want microphone audio to be captioned.

## Troubleshooting

- If the app cannot find the Windows Live Captions window, manually press Win + Ctrl + L to open Live Captions.
- If Live Captions is open but the app cannot read it, the Windows language or control structure may be different. The filtering logic in `live_captions.py` may need adjustment.
- If copying fails, the GUI error field shows the reason.
