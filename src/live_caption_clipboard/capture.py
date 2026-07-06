from __future__ import annotations

import threading
import time
from dataclasses import dataclass

from .live_captions import CaptionDeduplicator, LiveCaptionsClient
from .segmenter import QuestionSegmenter
from .state import SegmentStore


@dataclass(slots=True)
class CaptureConfig:
    poll_seconds: float = 0.6
    start_live_captions: bool = False


class CaptureController:
    def __init__(
        self,
        store: SegmentStore,
        *,
        live_captions: LiveCaptionsClient | None = None,
        config: CaptureConfig | None = None,
    ) -> None:
        self.store = store
        self.config = config or CaptureConfig()
        self.live_captions = live_captions or LiveCaptionsClient()
        self.segmenter = QuestionSegmenter()
        self.deduplicator = CaptionDeduplicator()
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._lock = threading.RLock()

    def start(self, device_name: str | None = None) -> dict[str, object]:
        with self._lock:
            if self._thread and self._thread.is_alive():
                return self.store.status().to_dict()

            self._stop_event = threading.Event()
            self.deduplicator.reset()
            self.segmenter.reset()
            self.store.clear_segments()
            self.store.clear_error()
            self.store.set_runtime(
                running=True,
                caption_source="Windows Live Captions",
                current_caption="",
            )
            self._thread = threading.Thread(
                target=self._run,
                name="live-caption-clipboard-live-captions",
                daemon=True,
            )
            self._thread.start()
            return self.store.status().to_dict()

    def stop(self) -> dict[str, object]:
        with self._lock:
            self._stop_event.set()
            thread = self._thread

        if thread and thread.is_alive():
            thread.join(timeout=5)

        self.store.set_runtime(running=False)
        return self.store.status().to_dict()

    def list_devices(self) -> list[dict[str, object]]:
        return [
            {
                "id": "windows-live-captions",
                "name": "Windows Live Captions",
                "is_default": True,
                "note": "\u97f3\u9891\u6765\u6e90\u7531 Windows \u5b9e\u65f6\u5b57\u5e55\u51b3\u5b9a\uff1b\u672c\u9879\u76ee\u4e0d\u6253\u5f00\u9ea6\u514b\u98ce\u8bbe\u5907\u3002",
            }
        ]

    def _run(self) -> None:
        seeded = False
        try:
            if self.config.start_live_captions:
                self.live_captions.start_live_captions()

            while not self._stop_event.is_set():
                snapshot = self.live_captions.read_snapshot()
                if snapshot is None:
                    self.store.set_runtime(
                        last_error="\u6ca1\u6709\u8bfb\u53d6\u5230 Windows \u5b9e\u65f6\u5b57\u5e55\u7a97\u53e3\u3002\u8bf7\u5148\u624b\u52a8\u6253\u5f00\u5b9e\u65f6\u5b57\u5e55\uff1b\u672c\u7a0b\u5e8f\u4e0d\u4f1a\u81ea\u52a8\u542f\u52a8\u6216\u805a\u7126\u5b9e\u65f6\u5b57\u5e55\u7a97\u53e3\u3002"
                    )
                    time.sleep(self.config.poll_seconds)
                    continue

                self.store.set_runtime(
                    live_captions_window=snapshot.window_title,
                    caption_source="Windows Live Captions",
                    current_caption=snapshot.visible_text,
                    last_error="",
                )
                if not seeded:
                    self.deduplicator.seed(snapshot.text)
                    seeded = True
                    time.sleep(self.config.poll_seconds)
                    continue

                delta = self.deduplicator.delta(snapshot.text)
                if delta:
                    self._push_caption(delta, snapshot.captured_at)
                time.sleep(self.config.poll_seconds)
        except Exception as exc:
            self.store.set_runtime(running=False, last_error=str(exc))
        finally:
            self.store.set_runtime(running=False)

    def _push_caption(self, text: str, captured_at: float) -> None:
        for draft in self.segmenter.push(
            text,
            language=None,
            started_at=captured_at,
            ended_at=captured_at,
        ):
            self.store.add_draft(draft)
