import time
import unittest

from live_caption_clipboard.capture import CaptureConfig, CaptureController
from live_caption_clipboard.live_captions import CaptionSnapshot
from live_caption_clipboard.state import SegmentStore


class FakeLiveCaptions:
    def __init__(self, snapshots: list[CaptionSnapshot]) -> None:
        self.snapshots = snapshots
        self.started = False

    def start_live_captions(self) -> None:
        self.started = True

    def read_snapshot(self) -> CaptionSnapshot | None:
        if not self.snapshots:
            return None
        return self.snapshots.pop(0)


class CaptureControllerTests(unittest.TestCase):
    def test_start_does_not_auto_start_live_captions_by_default(self) -> None:
        now = time.time()
        live = FakeLiveCaptions(
            [
                CaptionSnapshot(
                    text="ready",
                    visible_text="ready",
                    window_title="\u5b9e\u65f6\u8f85\u52a9\u5b57\u5e55",
                    captured_at=now,
                )
            ]
        )
        store = SegmentStore()
        controller = CaptureController(
            store,
            live_captions=live,  # type: ignore[arg-type]
            config=CaptureConfig(poll_seconds=0.01),
        )

        controller.start()
        time.sleep(0.03)
        controller.stop()

        self.assertFalse(live.started)

    def test_start_seeds_existing_caption_history_without_queueing_it(self) -> None:
        now = time.time()
        live = FakeLiveCaptions(
            [
                CaptionSnapshot(
                    text="old caption history. What happened before?",
                    visible_text="What happened before?",
                    window_title="\u5b9e\u65f6\u8f85\u52a9\u5b57\u5e55",
                    captured_at=now,
                ),
                CaptionSnapshot(
                    text="old caption history. What happened before? What happens next?",
                    visible_text="What happens next?",
                    window_title="\u5b9e\u65f6\u8f85\u52a9\u5b57\u5e55",
                    captured_at=now + 1,
                ),
            ]
        )
        store = SegmentStore()
        controller = CaptureController(
            store,
            live_captions=live,  # type: ignore[arg-type]
            config=CaptureConfig(poll_seconds=0.01, start_live_captions=False),
        )

        controller.start()
        time.sleep(0.05)
        controller.stop()

        segments = store.list_segments()
        self.assertEqual(len(segments), 1)
        self.assertEqual(segments[0].text, "What happens next?")
        self.assertEqual(store.status().current_caption, "What happens next?")
