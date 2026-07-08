from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Protocol

from . import __version__

TITLE = f"Caption Clipboard {__version__}"
DEFAULT_WINDOW_WIDTH = 920
DEFAULT_WINDOW_HEIGHT = 640
DEFAULT_GEOMETRY = f"{DEFAULT_WINDOW_WIDTH}x{DEFAULT_WINDOW_HEIGHT}"
MIN_WINDOW_WIDTH = 760
MIN_WINDOW_HEIGHT = 520
MSG_ALREADY_OPEN = "\u56fe\u5f62\u754c\u9762\u5df2\u7ecf\u6253\u5f00\u3002"
MSG_OPENED = "\u56fe\u5f62\u754c\u9762\u5df2\u6253\u5f00\u3002"
BTN_START = "\u5f00\u59cb\u8bfb\u53d6\u5b9e\u65f6\u5b57\u5e55"
BTN_STOP = "\u505c\u6b62"
BTN_CONFIRM_MODE = "\u786e\u8ba4\u6a21\u5f0f"
BTN_AUTO_MODE = "\u81ea\u52a8\u590d\u5236"
BTN_REFRESH = "\u5237\u65b0"
BTN_TOPMOST = "\u7f6e\u9876"
BTN_SEND = "\u590d\u5236"
BTN_REJECT = "\u62d2\u7edd"
LABEL_STATUS = "\u72b6\u6001"
LABEL_WINDOW = "\u5b9e\u65f6\u5b57\u5e55\u7a97\u53e3"
LABEL_ERROR = "\u9519\u8bef"
LABEL_CURRENT_CAPTION = "\u5f53\u524d\u5b9e\u65f6\u5b57\u5e55"
LABEL_PENDING = "\u5b57\u5e55\u7247\u6bb5"
TEXT_RUNNING = "\u8fd0\u884c\u4e2d"
TEXT_STOPPED = "\u5df2\u505c\u6b62"
TEXT_PENDING = "\u5f85\u590d\u5236"
TEXT_EMPTY = "\u6682\u65e0\u5b57\u5e55\u7247\u6bb5\u3002"
TEXT_PROCESSING = "\u6b63\u5728\u5904\u7406..."
TEXT_STARTING = "\u6b63\u5728\u542f\u52a8..."
TEXT_STOPPING = "\u6b63\u5728\u505c\u6b62..."
TEXT_SENDING = "\u6b63\u5728\u590d\u5236..."
TEXT_REJECTING = "\u6b63\u5728\u62d2\u7edd..."
TEXT_SWITCHING = "\u6b63\u5728\u5207\u6362\u6a21\u5f0f..."
TEXT_CURRENT_CLIPBOARD = "\u5f53\u524d\u526a\u8d34\u677f"
TEXT_COPIED = "\u5df2\u590d\u5236"
TEXT_REJECTED = "\u5df2\u62d2\u7edd"
TEXT_ERROR = "\u590d\u5236\u5931\u8d25"
TEXT_HINT = (
    "\u63d0\u793a\uff1a\u672c\u9879\u76ee\u8bfb\u53d6 Windows "
    "\u5b9e\u65f6\u5b57\u5e55\u7a97\u53e3\uff0c\u9047\u5230\u95ee\u53e5\u540e\u590d\u5236\u5230\u526a\u8d34\u677f\u3002"
)
TEXT_WATERMARK = "\u5236\u4f5c\u8005GitHub\uff1aAC-HUB-AC"

EN_TEXT = {
    "start": "Start",
    "stop": "Stop",
    "confirm_mode": "Confirm mode",
    "auto_mode": "Auto copy",
    "refresh": "Refresh",
    "topmost": "Always on top",
    "send": "Copy",
    "reject": "Reject",
    "language_button": "English",
    "language_button_zh": "\u4e2d\u6587",
    "status": "Status",
    "window": "Live Captions window",
    "error": "Error",
    "current_caption": "Current live caption",
    "pending_label": "Caption segments",
    "running": "Running",
    "stopped": "Stopped",
    "pending": "Pending",
    "empty": "No caption segments yet.",
    "processing": "Processing...",
    "starting": "Starting...",
    "stopping": "Stopping...",
    "sending": "Copying...",
    "rejecting": "Rejecting...",
    "switching": "Switching mode...",
    "current_clipboard": "Current clipboard",
    "copied": "Copied",
    "rejected": "Rejected",
    "copy_error": "Copy failed",
    "hint": "Tip: This app reads the Windows Live Captions window and copies text to the clipboard when a question is detected.",
    "watermark": "Creator GitHub: AC-HUB-AC",
}


class GuiService(Protocol):
    store: object

    def start_capture(self, device_name: str | None = None) -> dict[str, object]:
        ...

    def stop_capture(self) -> dict[str, object]:
        ...

    def status(self) -> dict[str, object]:
        ...

    def set_mode(self, mode: str) -> dict[str, object]:
        ...

    def list_segments(self, state: str | None = None, limit: int = 50) -> dict[str, object]:
        ...

    def approve_segment(self, segment_id: str) -> dict[str, object]:
        ...

    def reject_segment(self, segment_id: str) -> dict[str, object]:
        ...


class GuiController:
    def __init__(self, service: GuiService) -> None:
        self.service = service
        self._thread: threading.Thread | None = None
        self._lock = threading.RLock()

    def open(self) -> dict[str, object]:
        with self._lock:
            if self._thread and self._thread.is_alive():
                return {"opened": True, "message": MSG_ALREADY_OPEN}

            self._thread = threading.Thread(
                target=self._run,
                name="live-caption-clipboard-gui",
                daemon=True,
            )
            self._thread.start()
            return {"opened": True, "message": MSG_OPENED}

    def _run(self) -> None:
        try:
            getattr(self.service, "store").set_runtime(gui_open=True)
            DesktopGui(self.service).run()
        finally:
            getattr(self.service, "store").set_runtime(gui_open=False)


class DesktopGui:
    def __init__(self, service: GuiService) -> None:
        self.service = service
        self.segment_ids: list[str] = []
        self._action_running = False
        self._closed = False
        self._refresh_after_id: str | None = None
        self._static_buttons: list[object] = []
        self._segment_buttons: list[object] = []
        self._language = "zh"

    def run(self) -> None:
        _stabilize_windows_ui_scaling()

        import tkinter as tk
        from tkinter import messagebox, ttk

        self.tk = tk
        self.messagebox = messagebox
        self.root = tk.Tk()
        self.root.title(TITLE)
        self.root.geometry(DEFAULT_GEOMETRY)
        self.root.minsize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
        self.root.resizable(True, True)
        self._topmost_var = self.tk.BooleanVar(value=False)

        self._build(ttk)
        self.root.update_idletasks()
        self._refresh_once()
        self._schedule_refresh()
        self.root.protocol("WM_DELETE_WINDOW", self._close)
        self.root.mainloop()

    def _build(self, ttk: object) -> None:
        root = self.root
        root.columnconfigure(0, weight=1)
        root.rowconfigure(3, weight=1)

        toolbar = ttk.Frame(root, padding=10)
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.columnconfigure(6, weight=1)

        self.start_button = ttk.Button(toolbar, text=BTN_START, command=self._start)
        self.start_button.grid(row=0, column=0, padx=(0, 8))
        self.stop_button = ttk.Button(toolbar, text=BTN_STOP, command=self._stop)
        self.stop_button.grid(row=0, column=1, padx=(0, 8))
        self.mode_button = ttk.Button(toolbar, text=BTN_CONFIRM_MODE, command=self._toggle_mode)
        self.mode_button.grid(row=0, column=2, padx=(0, 8))
        self.refresh_button = ttk.Button(toolbar, text=BTN_REFRESH, command=self._manual_refresh)
        self.refresh_button.grid(row=0, column=3, padx=(0, 8))
        self.topmost_check = ttk.Checkbutton(
            toolbar,
            text=BTN_TOPMOST,
            variable=self._topmost_var,
            command=self._toggle_topmost,
        )
        self.topmost_check.grid(row=0, column=4, padx=(0, 8))
        self.language_button = ttk.Button(toolbar, text=EN_TEXT["language_button"], command=self._toggle_language)
        self.language_button.grid(row=0, column=5, padx=(0, 8))
        self._static_buttons = [
            self.start_button,
            self.stop_button,
            self.mode_button,
            self.refresh_button,
            self.topmost_check,
            self.language_button,
        ]

        status = ttk.Frame(root, padding=(10, 0, 10, 8))
        status.grid(row=1, column=0, sticky="ew")
        status.columnconfigure(1, weight=1)

        self.status_label = ttk.Label(status, text=LABEL_STATUS)
        self.status_label.grid(row=0, column=0, sticky="w", padx=(0, 8))
        self.status_var = self.tk.StringVar(value="-")
        ttk.Label(status, textvariable=self.status_var).grid(row=0, column=1, sticky="ew")

        self.window_label = ttk.Label(status, text=LABEL_WINDOW)
        self.window_label.grid(row=1, column=0, sticky="w", padx=(0, 8))
        self.window_var = self.tk.StringVar(value="-")
        ttk.Label(status, textvariable=self.window_var).grid(row=1, column=1, sticky="ew")

        self.error_label = ttk.Label(status, text=LABEL_ERROR)
        self.error_label.grid(row=2, column=0, sticky="w", padx=(0, 8))
        self.error_var = self.tk.StringVar(value="-")
        ttk.Label(status, textvariable=self.error_var).grid(row=2, column=1, sticky="ew")

        preview = ttk.Frame(root, padding=(10, 0, 10, 8))
        preview.grid(row=2, column=0, sticky="ew")
        preview.columnconfigure(0, weight=1)
        self.current_caption_label = ttk.Label(preview, text=LABEL_CURRENT_CAPTION)
        self.current_caption_label.grid(row=0, column=0, sticky="w")
        self.caption_preview = self.tk.Label(
            preview,
            text="-",
            anchor="w",
            justify="left",
            wraplength=720,
            borderwidth=1,
            relief="solid",
            padx=8,
            pady=8,
        )
        self.caption_preview.grid(row=1, column=0, sticky="ew")
        preview.bind("<Configure>", self._on_preview_configure)

        body = ttk.Frame(root, padding=(10, 0, 10, 8))
        body.grid(row=3, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.rowconfigure(1, weight=1)

        self.segments_label = ttk.Label(body, text=LABEL_PENDING)
        self.segments_label.grid(row=0, column=0, sticky="w")
        self.canvas = self.tk.Canvas(body, highlightthickness=1, highlightbackground="#b8b8b8")
        self.canvas.grid(row=1, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(body, orient="vertical", command=self.canvas.yview)
        scrollbar.grid(row=1, column=1, sticky="ns")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.cards_frame = ttk.Frame(self.canvas, padding=4)
        self.cards_window = self.canvas.create_window((0, 0), window=self.cards_frame, anchor="nw")
        self.cards_frame.bind("<Configure>", self._on_cards_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)

        actions = ttk.Frame(root, padding=(10, 0, 10, 10))
        actions.grid(row=4, column=0, sticky="ew")
        actions.columnconfigure(0, weight=1)
        self.hint_label = ttk.Label(actions, text=TEXT_HINT)
        self.hint_label.grid(row=0, column=0, sticky="w")
        self.watermark_label = ttk.Label(actions, text=TEXT_WATERMARK, foreground="#666666")
        self.watermark_label.grid(row=0, column=1, sticky="e")

    def _txt(self, key: str, zh: str) -> str:
        if self._language == "en":
            return EN_TEXT[key]
        return zh

    def _toggle_language(self) -> None:
        self._language = "en" if self._language == "zh" else "zh"
        self._apply_language()
        self._refresh_once()

    def _apply_language(self) -> None:
        self.start_button.configure(text=self._txt("start", BTN_START))
        self.stop_button.configure(text=self._txt("stop", BTN_STOP))
        self.refresh_button.configure(text=self._txt("refresh", BTN_REFRESH))
        self.topmost_check.configure(text=self._txt("topmost", BTN_TOPMOST))
        self.language_button.configure(text=EN_TEXT["language_button_zh"] if self._language == "en" else EN_TEXT["language_button"])
        self.status_label.configure(text=self._txt("status", LABEL_STATUS))
        self.window_label.configure(text=self._txt("window", LABEL_WINDOW))
        self.error_label.configure(text=self._txt("error", LABEL_ERROR))
        self.current_caption_label.configure(text=self._txt("current_caption", LABEL_CURRENT_CAPTION))
        self.segments_label.configure(text=self._txt("pending_label", LABEL_PENDING))
        self.hint_label.configure(text=self._txt("hint", TEXT_HINT))
        self.watermark_label.configure(text=self._txt("watermark", TEXT_WATERMARK))

    def _start(self) -> None:
        self._run_action_async(lambda: self.service.start_capture(), self._txt("starting", TEXT_STARTING))

    def _stop(self) -> None:
        self._run_action_async(lambda: self.service.stop_capture(), self._txt("stopping", TEXT_STOPPING))

    def _toggle_mode(self) -> None:
        status = self.service.status()
        next_mode = "confirm" if status.get("mode") == "auto" else "auto"
        self._run_action_async(lambda: self.service.set_mode(next_mode), self._txt("switching", TEXT_SWITCHING))

    def _approve(self, segment_id: str) -> None:
        self._run_action_async(lambda: self.service.approve_segment(segment_id), self._txt("sending", TEXT_SENDING))

    def _reject(self, segment_id: str) -> None:
        self._run_action_async(lambda: self.service.reject_segment(segment_id), self._txt("rejecting", TEXT_REJECTING))

    def _manual_refresh(self) -> None:
        self._refresh_once()

    def _toggle_topmost(self) -> None:
        self.root.attributes("-topmost", bool(self._topmost_var.get()))
        self.root.lift()

    def _run_action_async(
        self,
        action: Callable[[], object],
        busy_text: str = TEXT_PROCESSING,
    ) -> None:
        if self._action_running:
            return
        self._action_running = True
        self.error_var.set(busy_text)
        self._set_controls_enabled(False)

        def worker() -> None:
            error: BaseException | None = None
            try:
                action()
            except BaseException as exc:  # pragma: no cover - routed back to Tk.
                error = exc
            try:
                self.root.after(0, lambda: self._finish_action(error))
            except Exception:
                pass

        threading.Thread(target=worker, name="live-caption-clipboard-gui-action", daemon=True).start()

    def _finish_action(self, error: BaseException | None) -> None:
        if self._closed:
            return
        self._action_running = False
        self._set_controls_enabled(True)
        if error is not None:
            self.error_var.set(str(error))
            self.messagebox.showerror(TITLE, str(error))
        self._refresh_once()

    def _set_controls_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        for button in [*self._static_buttons, *self._segment_buttons]:
            try:
                button.configure(state=state)
            except Exception:
                pass

    def _refresh_once(self) -> None:
        if self._closed:
            return
        try:
            status = self.service.status()
            mode = status.get("mode")
            running = self._txt("running", TEXT_RUNNING) if status.get("running") else self._txt("stopped", TEXT_STOPPED)
            pending = status.get("pending_count", 0)
            pending_label = self._txt("pending", TEXT_PENDING)
            self.status_var.set(f"{running} / {mode} / {pending_label} {pending}")
            self.window_var.set(str(status.get("live_captions_window") or "-"))
            if not self._action_running:
                self.error_var.set(str(status.get("last_error") or "-"))
            self.caption_preview.configure(text=str(status.get("current_caption") or "-"))
            self.mode_button.configure(text=self._txt("auto_mode", BTN_AUTO_MODE) if mode == "auto" else self._txt("confirm_mode", BTN_CONFIRM_MODE))

            self._clear_cards()
            self.segment_ids = []
            self._segment_buttons = []
            current_clipboard_id = str(status.get("current_clipboard_segment_id") or "")
            payload = self.service.list_segments(state=None, limit=100)
            segments = payload.get("segments", [])
            if not segments:
                self._add_empty_card()
            for index, segment in enumerate(segments, start=1):
                segment_id = str(segment["id"])
                self.segment_ids.append(segment_id)
                self._add_segment_card(
                    index,
                    segment_id,
                    str(segment["text"]),
                    str(segment.get("state") or "pending"),
                    is_current_clipboard=segment_id == current_clipboard_id,
                    dispatch_error=str(segment.get("dispatch_error") or ""),
                )
            self._set_controls_enabled(not self._action_running)
        except Exception as exc:
            self.error_var.set(str(exc))

    def _schedule_refresh(self) -> None:
        if self._closed or self._refresh_after_id is not None:
            return
        self._refresh_after_id = self.root.after(1500, self._poll_refresh)

    def _poll_refresh(self) -> None:
        self._refresh_after_id = None
        self._refresh_once()
        self._schedule_refresh()

    def _close(self) -> None:
        self._closed = True
        if self._refresh_after_id is not None:
            try:
                self.root.after_cancel(self._refresh_after_id)
            except Exception:
                pass
            self._refresh_after_id = None
        self.root.destroy()

    def _clear_cards(self) -> None:
        for child in self.cards_frame.winfo_children():
            child.destroy()

    def _add_empty_card(self) -> None:
        label = self.tk.Label(
            self.cards_frame,
            text=self._txt("empty", TEXT_EMPTY),
            anchor="w",
            justify="left",
            padx=8,
            pady=10,
        )
        label.grid(row=0, column=0, sticky="ew")

    def _add_segment_card(
        self,
        index: int,
        segment_id: str,
        text: str,
        state: str,
        *,
        is_current_clipboard: bool,
        dispatch_error: str,
    ) -> None:
        card = self.tk.Frame(self.cards_frame, borderwidth=1, relief="solid", padx=8, pady=8)
        card.grid(row=index - 1, column=0, sticky="ew", pady=(0, 8))
        card.columnconfigure(0, weight=1)
        card.columnconfigure(1, weight=0)

        header = self.tk.Frame(card)
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        header.columnconfigure(0, weight=1)

        prefix = self.tk.Label(header, text=f"{index}.", anchor="w")
        prefix.grid(row=0, column=0, sticky="w")
        state_text = _segment_state_text(state, self._language)
        state_color = "#b00020" if is_current_clipboard else "#666666"
        if is_current_clipboard:
            state_text = self._txt("current_clipboard", TEXT_CURRENT_CLIPBOARD)
        state_label = self.tk.Label(header, text=state_text, fg=state_color, anchor="e")
        state_label.grid(row=0, column=1, sticky="e")

        label = self.tk.Label(
            card,
            text=text,
            anchor="w",
            justify="left",
            wraplength=max(self.canvas.winfo_width() - 150, 360),
        )
        label.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 8))

        if dispatch_error:
            error_label = self.tk.Label(
                card,
                text=dispatch_error,
                fg="#b00020",
                anchor="w",
                justify="left",
                wraplength=max(self.canvas.winfo_width() - 150, 360),
            )
            error_label.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 8))

        send_button = self.tk.Button(
            card,
            text=self._txt("send", BTN_SEND),
            width=10,
            command=lambda value=segment_id: self._approve(value),
        )
        send_button.grid(row=3, column=0, sticky="e", padx=(0, 8))
        reject_button = self.tk.Button(
            card,
            text=self._txt("reject", BTN_REJECT),
            width=10,
            command=lambda value=segment_id: self._reject(value),
        )
        reject_button.grid(row=3, column=1, sticky="e")
        self._segment_buttons.append(send_button)
        if state in {"pending", "error"}:
            self._segment_buttons.append(reject_button)
        else:
            reject_button.configure(state="disabled")

    def _on_cards_configure(self, event: object) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event: object) -> None:
        width = self.canvas.winfo_width()
        self.canvas.itemconfigure(self.cards_window, width=width)
        for card in self.cards_frame.winfo_children():
            for child in card.winfo_children():
                if hasattr(child, "configure"):
                    try:
                        child.configure(wraplength=max(width - 150, 360))
                    except Exception:
                        pass

    def _on_preview_configure(self, event: object) -> None:
        width = self.caption_preview.winfo_width()
        self.caption_preview.configure(wraplength=max(width - 24, 360))


def _segment_state_text(state: str, language: str = "zh") -> str:
    if state == "copied":
        return EN_TEXT["copied"] if language == "en" else TEXT_COPIED
    if state == "rejected":
        return EN_TEXT["rejected"] if language == "en" else TEXT_REJECTED
    if state == "error":
        return EN_TEXT["copy_error"] if language == "en" else TEXT_ERROR
    return EN_TEXT["pending"] if language == "en" else TEXT_PENDING


def _stabilize_windows_ui_scaling() -> None:
    """Settle DPI/UIA side effects before Tk creates the visible window."""
    try:
        import ctypes

        try:
            # PROCESS_SYSTEM_DPI_AWARE. If another library already set this,
            # Windows returns an error and we simply keep going.
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass
    except Exception:
        pass

    try:
        # pywinauto can touch process DPI/UIA state on first use. Import it
        # before Tk is visible so clicking Start cannot rescale the GUI later.
        import pywinauto  # noqa: F401
    except Exception:
        pass
