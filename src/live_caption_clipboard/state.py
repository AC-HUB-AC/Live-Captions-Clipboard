from __future__ import annotations

import threading
import uuid
from collections import OrderedDict
from typing import Iterable

from .dispatcher import ClipboardDispatcher
from .models import CaptureSnapshot, SegmentDraft, SendMode, TranscriptSegment


class SegmentStore:
    def __init__(self, dispatcher: ClipboardDispatcher | None = None, max_segments: int = 500) -> None:
        self._lock = threading.RLock()
        self._segments: OrderedDict[str, TranscriptSegment] = OrderedDict()
        self._mode: SendMode = "confirm"
        self._dispatcher = dispatcher or ClipboardDispatcher()
        self._max_segments = max_segments
        self._running = False
        self._caption_source = "Windows Live Captions"
        self._live_captions_window: str | None = None
        self._current_caption: str | None = None
        self._current_clipboard_segment_id: str | None = None
        self._gui_open = False
        self._last_error: str | None = None

    def set_runtime(
        self,
        *,
        running: bool | None = None,
        caption_source: str | None = None,
        live_captions_window: str | None = None,
        current_caption: str | None = None,
        gui_open: bool | None = None,
        last_error: str | None = None,
    ) -> None:
        with self._lock:
            if running is not None:
                self._running = running
            if caption_source is not None:
                self._caption_source = caption_source
            if live_captions_window is not None:
                self._live_captions_window = live_captions_window
            if current_caption is not None:
                self._current_caption = current_caption
            if gui_open is not None:
                self._gui_open = gui_open
            if last_error is not None:
                self._last_error = last_error or None

    def clear_error(self) -> None:
        with self._lock:
            self._last_error = None

    def set_mode(self, mode: str) -> SendMode:
        if mode not in {"confirm", "auto"}:
            raise ValueError("mode must be 'confirm' or 'auto'")
        with self._lock:
            self._mode = mode  # type: ignore[assignment]
            return self._mode

    def mode(self) -> SendMode:
        with self._lock:
            return self._mode

    def add_draft(self, draft: SegmentDraft) -> TranscriptSegment:
        with self._lock:
            segment = TranscriptSegment(
                id=str(uuid.uuid4()),
                text=draft.text,
                language=draft.language,
                started_at=draft.started_at,
                ended_at=draft.ended_at,
                question_text=draft.question_text,
            )
            self._segments[segment.id] = segment
            self._trim_locked()
            mode = self._mode

        if mode == "auto":
            self.approve(segment.id)
        return segment

    def clear_segments(self) -> None:
        with self._lock:
            self._segments.clear()
            self._current_clipboard_segment_id = None

    def approve(self, segment_id: str) -> TranscriptSegment:
        with self._lock:
            segment = self._require_segment(segment_id)
            if segment.state == "rejected":
                raise ValueError("Rejected segments cannot be approved.")
            text = segment.text
            dispatcher = self._dispatcher

        result = dispatcher.dispatch(text)

        with self._lock:
            segment = self._require_segment(segment_id)
            if result.ok:
                segment.state = "copied"
                segment.dispatch_error = None
                self._current_clipboard_segment_id = segment.id
                self._last_error = None
            else:
                segment.state = "error"
                segment.dispatch_error = result.message
                self._last_error = result.message
            return segment

    def reject(self, segment_id: str) -> TranscriptSegment:
        with self._lock:
            segment = self._require_segment(segment_id)
            segment.state = "rejected"
            if self._current_clipboard_segment_id == segment.id:
                self._current_clipboard_segment_id = None
            return segment

    def list_segments(self, state: str | None = None, limit: int = 50) -> list[TranscriptSegment]:
        with self._lock:
            values: Iterable[TranscriptSegment] = reversed(self._segments.values())
            if state:
                values = (segment for segment in values if segment.state == state)
            return list(values)[: max(1, limit)]

    def status(self) -> CaptureSnapshot:
        with self._lock:
            pending = sum(1 for segment in self._segments.values() if segment.state == "pending")
            return CaptureSnapshot(
                running=self._running,
                mode=self._mode,
                caption_source=self._caption_source,
                live_captions_window=self._live_captions_window,
                current_caption=self._current_caption,
                current_clipboard_segment_id=self._current_clipboard_segment_id,
                gui_open=self._gui_open,
                pending_count=pending,
                total_count=len(self._segments),
                last_error=self._last_error,
            )

    def _require_segment(self, segment_id: str) -> TranscriptSegment:
        try:
            return self._segments[segment_id]
        except KeyError as exc:
            raise KeyError(f"Unknown segment id: {segment_id}") from exc

    def _trim_locked(self) -> None:
        while len(self._segments) > self._max_segments:
            segment_id, _segment = self._segments.popitem(last=False)
            if self._current_clipboard_segment_id == segment_id:
                self._current_clipboard_segment_id = None
