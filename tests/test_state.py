import unittest

from live_caption_clipboard.dispatcher import DispatchResult
from live_caption_clipboard.models import SegmentDraft
from live_caption_clipboard.state import SegmentStore


class FakeDispatcher:
    def __init__(self, ok: bool = True) -> None:
        self.ok = ok
        self.copied: list[str] = []

    def dispatch(self, text: str) -> DispatchResult:
        self.copied.append(text)
        if self.ok:
            return DispatchResult(True, "copied")
        return DispatchResult(False, "failed")


def draft(text: str = "What is next?") -> SegmentDraft:
    return SegmentDraft(text=text, language="en", started_at=1.0, ended_at=2.0, question_text=text)


class SegmentStoreTests(unittest.TestCase):
    def test_confirm_mode_adds_pending_segment(self) -> None:
        dispatcher = FakeDispatcher()
        store = SegmentStore(dispatcher=dispatcher)  # type: ignore[arg-type]

        segment = store.add_draft(draft())

        self.assertEqual(segment.state, "pending")
        self.assertEqual(dispatcher.copied, [])
        self.assertEqual(store.status().pending_count, 1)

    def test_approve_copies_segment(self) -> None:
        dispatcher = FakeDispatcher()
        store = SegmentStore(dispatcher=dispatcher)  # type: ignore[arg-type]
        segment = store.add_draft(draft())

        approved = store.approve(segment.id)

        self.assertEqual(approved.state, "copied")
        self.assertEqual(dispatcher.copied, ["What is next?"])
        self.assertEqual(store.status().current_clipboard_segment_id, segment.id)

    def test_latest_approved_segment_is_current_clipboard_segment(self) -> None:
        dispatcher = FakeDispatcher()
        store = SegmentStore(dispatcher=dispatcher)  # type: ignore[arg-type]
        first = store.add_draft(draft("First question?"))
        second = store.add_draft(draft("Second question?"))

        store.approve(first.id)
        store.approve(second.id)

        self.assertEqual(store.status().current_clipboard_segment_id, second.id)
        self.assertEqual(dispatcher.copied, ["First question?", "Second question?"])

    def test_reject_marks_segment(self) -> None:
        store = SegmentStore(dispatcher=FakeDispatcher())  # type: ignore[arg-type]
        segment = store.add_draft(draft())

        rejected = store.reject(segment.id)

        self.assertEqual(rejected.state, "rejected")

    def test_auto_mode_dispatches_immediately(self) -> None:
        dispatcher = FakeDispatcher()
        store = SegmentStore(dispatcher=dispatcher)  # type: ignore[arg-type]
        store.set_mode("auto")

        segment = store.add_draft(draft())

        self.assertEqual(segment.state, "copied")
        self.assertEqual(dispatcher.copied, ["What is next?"])
        self.assertEqual(store.status().current_clipboard_segment_id, segment.id)

    def test_copied_segments_remain_in_default_segment_list(self) -> None:
        dispatcher = FakeDispatcher()
        store = SegmentStore(dispatcher=dispatcher)  # type: ignore[arg-type]
        segment = store.add_draft(draft())

        store.approve(segment.id)

        self.assertEqual([item.id for item in store.list_segments()], [segment.id])
        self.assertEqual(store.list_segments()[0].state, "copied")

    def test_dispatch_failure_marks_error(self) -> None:
        dispatcher = FakeDispatcher(ok=False)
        store = SegmentStore(dispatcher=dispatcher)  # type: ignore[arg-type]
        segment = store.add_draft(draft())

        failed = store.approve(segment.id)

        self.assertEqual(failed.state, "error")
        self.assertEqual(failed.dispatch_error, "failed")
        self.assertEqual(store.status().last_error, "failed")

    def test_status_tracks_live_captions_runtime_fields(self) -> None:
        store = SegmentStore(dispatcher=FakeDispatcher())  # type: ignore[arg-type]

        store.set_runtime(running=True, live_captions_window="Live captions", gui_open=True)
        status = store.status()

        self.assertTrue(status.running)
        self.assertEqual(status.caption_source, "Windows Live Captions")
        self.assertEqual(status.live_captions_window, "Live captions")
        self.assertTrue(status.gui_open)

    def test_clear_segments_removes_stale_pending_items(self) -> None:
        store = SegmentStore(dispatcher=FakeDispatcher())  # type: ignore[arg-type]
        store.add_draft(draft())

        store.clear_segments()

        self.assertEqual(store.list_segments(), [])
        self.assertEqual(store.status().pending_count, 0)
        self.assertIsNone(store.status().current_clipboard_segment_id)
