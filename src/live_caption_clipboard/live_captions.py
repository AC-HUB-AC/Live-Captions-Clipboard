from __future__ import annotations

import ctypes
import os
import time
from dataclasses import dataclass
from typing import Iterable

MAX_FALLBACK_DELTA_WORDS = 80

LIVE_CAPTIONS_TITLES = (
    "live captions",
    "\u5b9e\u65f6\u5b57\u5e55",
    "\u5b9e\u65f6\u8f85\u52a9\u5b57\u5e55",
    "\u5373\u6642\u5b57\u5e55",
)

LIVE_CAPTIONS_CLASSES = (
    "LiveCaptionsDesktopWindow",
)

IGNORED_WINDOW_TITLE_MARKERS = (
    "live captions clipboard",
    "caption clipboard",
)

CAPTION_TEXT_AUTOMATION_IDS = (
    "CaptionsTextBlock",
    "CaptionsScrollViewer",
)

IGNORED_CAPTION_TEXT = {
    "live captions",
    "settings",
    "caption language",
    "ready to caption",
    "no speech detected",
    "\u5b9e\u65f6\u5b57\u5e55",
    "\u8bbe\u7f6e",
    "\u5b57\u5e55\u8bed\u8a00",
}


@dataclass(slots=True)
class CaptionSnapshot:
    text: str
    visible_text: str
    window_title: str
    captured_at: float


class CaptionDeduplicator:
    def __init__(self) -> None:
        self._last_text = ""

    def delta(self, text: str) -> str:
        current = _normalize_caption_text(text)
        previous = self._last_text
        self._last_text = current

        if not current or current == previous:
            return ""
        if previous and current.startswith(previous):
            return current[len(previous) :].strip()
        if previous and previous in current:
            return current.split(previous, 1)[1].strip()
        if previous and current in previous:
            return ""
        return _overlap_delta(previous, current)

    def reset(self) -> None:
        self._last_text = ""

    def seed(self, text: str) -> None:
        self._last_text = _normalize_caption_text(text)


class LiveCaptionsClient:
    """Starts and reads Windows Live Captions through UI Automation."""

    def __init__(self, *, startup_wait_seconds: float = 2.0) -> None:
        self.startup_wait_seconds = startup_wait_seconds

    def start_live_captions(self) -> None:
        if self._find_live_captions_window() is not None:
            return
        _press_win_ctrl_l()
        time.sleep(self.startup_wait_seconds)

    def read_snapshot(self) -> CaptionSnapshot | None:
        window = self._find_live_captions_window()
        if window is None:
            return None

        title = _safe_window_text(window)
        raw_text = _extract_caption_text(window, preserve_lines=True)
        text = _normalize_caption_text(raw_text)
        if not text:
            return None
        return CaptionSnapshot(
            text=text,
            visible_text=_visible_caption_tail(raw_text),
            window_title=title,
            captured_at=time.time(),
        )

    def _find_live_captions_window(self) -> object | None:
        from pywinauto import Desktop

        desktop = Desktop(backend="uia")
        current_pid = os.getpid()
        candidates = desktop.windows(visible_only=True)
        for window in candidates:
            title = _safe_window_text(window).lower()
            class_name = _safe_class_name(window)
            if _safe_process_id(window) == current_pid:
                continue
            if any(marker in title for marker in IGNORED_WINDOW_TITLE_MARKERS):
                continue
            if class_name in LIVE_CAPTIONS_CLASSES:
                return window
            if any(marker in title for marker in LIVE_CAPTIONS_TITLES):
                return window
        return None


def _press_win_ctrl_l() -> None:
    user32 = ctypes.windll.user32
    keyeventf_keyup = 0x0002
    vk_lwin = 0x5B
    vk_control = 0x11
    vk_l = 0x4C

    for key in (vk_lwin, vk_control, vk_l):
        user32.keybd_event(key, 0, 0, 0)
    for key in (vk_l, vk_control, vk_lwin):
        user32.keybd_event(key, 0, keyeventf_keyup, 0)


def _extract_caption_text(window: object, *, max_items: int = 80, preserve_lines: bool = False) -> str:
    pieces: list[str] = []
    preferred = list(_iter_caption_controls(window, max_items=max_items))
    if preferred:
        for item in preferred:
            raw = _safe_window_text(item)
            clean = _normalize_caption_text(raw)
            if clean:
                pieces.append(raw.strip() if preserve_lines else clean)
        separator = "\n" if preserve_lines else " "
        return separator.join(_dedupe_preserve_order(pieces)).strip()

    for item in _iter_text_controls(window, max_items=max_items):
        raw = _safe_window_text(item)
        clean = _normalize_caption_text(raw)
        if not clean:
            continue
        if clean.lower() in IGNORED_CAPTION_TEXT:
            continue
        pieces.append(raw.strip() if preserve_lines else clean)
    separator = "\n" if preserve_lines else " "
    return separator.join(_dedupe_preserve_order(pieces)).strip()


def _iter_caption_controls(window: object, *, max_items: int) -> Iterable[object]:
    count = 0
    for automation_id in CAPTION_TEXT_AUTOMATION_IDS:
        try:
            controls = window.descendants(auto_id=automation_id)
        except Exception:
            controls = []
        for item in controls:
            yield item
            count += 1
            if count >= max_items:
                return


def _iter_text_controls(window: object, *, max_items: int) -> Iterable[object]:
    count = 0
    for control_type in ("Text", "Document", "Edit"):
        try:
            controls = window.descendants(control_type=control_type)
        except Exception:
            controls = []
        for item in controls:
            yield item
            count += 1
            if count >= max_items:
                return


def _safe_window_text(item: object) -> str:
    try:
        return str(item.window_text() or "")
    except Exception:
        return ""


def _safe_class_name(item: object) -> str:
    try:
        return str(item.element_info.class_name or "")
    except Exception:
        return ""


def _safe_process_id(item: object) -> int | None:
    try:
        value = getattr(item.element_info, "process_id", None)
        return int(value) if value is not None else None
    except Exception:
        return None


def _dedupe_preserve_order(values: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        result.append(value)
    return result


def _normalize_caption_text(text: str) -> str:
    return " ".join(text.replace("\r", " ").replace("\n", " ").split()).strip()


def _visible_caption_tail(text: str, *, line_count: int = 2, word_limit: int = 32) -> str:
    lines = [line.strip() for line in text.replace("\r", "\n").split("\n") if line.strip()]
    if lines:
        tail = " ".join(lines[-line_count:])
    else:
        tail = _normalize_caption_text(text)
    words = tail.split()
    if len(words) > word_limit:
        tail = " ".join(words[-word_limit:])
    return _normalize_caption_text(tail)


def _overlap_delta(previous: str, current: str) -> str:
    if not previous:
        return _tail_words(current)

    previous_words = previous.split()
    current_words = current.split()
    max_overlap = min(len(previous_words), len(current_words))
    for size in range(max_overlap, 2, -1):
        if previous_words[-size:] == current_words[:size]:
            return " ".join(current_words[size:]).strip()
    return _tail_words(current)


def _tail_words(text: str, *, limit: int = MAX_FALLBACK_DELTA_WORDS) -> str:
    words = text.split()
    if len(words) <= limit:
        return text
    return " ".join(words[-limit:])
