from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Literal

SendMode = Literal["confirm", "auto"]
SegmentState = Literal["pending", "copied", "rejected", "error"]


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class TranscriptSegment:
    id: str
    text: str
    language: str | None
    started_at: float
    ended_at: float
    question_text: str
    state: SegmentState = "pending"
    dispatch_error: str | None = None
    created_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(slots=True)
class SegmentDraft:
    text: str
    language: str | None
    started_at: float
    ended_at: float
    question_text: str


@dataclass(slots=True)
class CaptureSnapshot:
    running: bool
    mode: SendMode
    caption_source: str
    live_captions_window: str | None
    current_caption: str | None
    current_clipboard_segment_id: str | None
    gui_open: bool
    pending_count: int
    total_count: int
    last_error: str | None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)
