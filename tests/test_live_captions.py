import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from live_caption_clipboard.live_captions import (
    CaptionDeduplicator,
    LiveCaptionsClient,
    _extract_caption_text,
    _visible_caption_tail,
)


class FakeControl:
    def __init__(self, text: str) -> None:
        self.text = text

    def window_text(self) -> str:
        return self.text


class FakeWindow:
    def __init__(
        self,
        texts: list[str],
        *,
        title: str = "",
        class_name: str = "",
        process_id: int | None = None,
    ) -> None:
        self.texts = texts
        self.title = title
        self.element_info = SimpleNamespace(class_name=class_name, process_id=process_id)

    def window_text(self) -> str:
        return self.title

    def descendants(self, control_type: str | None = None, auto_id: str | None = None):
        if auto_id == "CaptionsTextBlock":
            return [FakeControl(text) for text in self.texts]
        if auto_id:
            return []
        if control_type != "Text":
            return []
        return [FakeControl(text) for text in self.texts]


class LiveCaptionsTests(unittest.TestCase):
    def test_deduplicator_returns_only_new_suffix(self) -> None:
        dedupe = CaptionDeduplicator()

        self.assertEqual(dedupe.delta("hello"), "hello")
        self.assertEqual(dedupe.delta("hello world"), "world")
        self.assertEqual(dedupe.delta("hello world"), "")

    def test_deduplicator_can_seed_existing_caption_history(self) -> None:
        dedupe = CaptionDeduplicator()

        dedupe.seed("old caption history")

        self.assertEqual(dedupe.delta("old caption history"), "")
        self.assertEqual(dedupe.delta("old caption history new words"), "new words")

    def test_deduplicator_uses_overlap_when_caption_history_scrolls(self) -> None:
        dedupe = CaptionDeduplicator()
        dedupe.seed("one two three four five")

        self.assertEqual(dedupe.delta("three four five six seven"), "six seven")

    def test_extract_caption_text_prefers_caption_text_block(self) -> None:
        window = FakeWindow(["Live captions", "Settings", "What should we do next?"])

        text = _extract_caption_text(window)

        self.assertEqual(text, "Live captions Settings What should we do next?")

    def test_finder_ignores_other_window_even_when_chat_mentions_live_captions(self) -> None:
        fake_desktop = SimpleNamespace(
            windows=lambda visible_only=True: [
                FakeWindow(
                    ["\u6211\u60f3\u8c03\u7528 Windows \u5b9e\u65f6\u5b57\u5e55"],
                    title="Chat",
                    class_name="Chrome_WidgetWin_1",
                )
            ]
        )

        with patch.dict("sys.modules", {"pywinauto": SimpleNamespace(Desktop=lambda backend: fake_desktop)}):
            self.assertIsNone(LiveCaptionsClient()._find_live_captions_window())

    def test_finder_uses_live_captions_window_class(self) -> None:
        live_window = FakeWindow(
            ["hello"],
            title="\u5b9e\u65f6\u8f85\u52a9\u5b57\u5e55",
            class_name="LiveCaptionsDesktopWindow",
        )
        fake_desktop = SimpleNamespace(windows=lambda visible_only=True: [live_window])

        with patch.dict("sys.modules", {"pywinauto": SimpleNamespace(Desktop=lambda backend: fake_desktop)}):
            self.assertIs(LiveCaptionsClient()._find_live_captions_window(), live_window)

    def test_finder_skips_own_topmost_gui_window(self) -> None:
        own_gui_window = FakeWindow(
            ["\u5f53\u524d\u5b9e\u65f6\u5b57\u5e55"],
            title="Live Captions Clipboard 0.2.19",
            class_name="TkTopLevel",
            process_id=os.getpid(),
        )
        live_window = FakeWindow(
            ["real caption"],
            title="\u5b9e\u65f6\u8f85\u52a9\u5b57\u5e55",
            class_name="LiveCaptionsDesktopWindow",
        )
        fake_desktop = SimpleNamespace(windows=lambda visible_only=True: [own_gui_window, live_window])

        with patch.dict("sys.modules", {"pywinauto": SimpleNamespace(Desktop=lambda backend: fake_desktop)}):
            self.assertIs(LiveCaptionsClient()._find_live_captions_window(), live_window)

    def test_finder_ignores_clipboard_app_title(self) -> None:
        fake_desktop = SimpleNamespace(
            windows=lambda visible_only=True: [
                FakeWindow(
                    ["status text"],
                    title="Live Captions Clipboard 0.2.19",
                    class_name="TkTopLevel",
                )
            ]
        )

        with patch.dict("sys.modules", {"pywinauto": SimpleNamespace(Desktop=lambda backend: fake_desktop)}):
            self.assertIsNone(LiveCaptionsClient()._find_live_captions_window())

    def test_start_live_captions_does_not_toggle_when_window_already_exists(self) -> None:
        live_window = FakeWindow(
            ["hello"],
            title="\u5b9e\u65f6\u8f85\u52a9\u5b57\u5e55",
            class_name="LiveCaptionsDesktopWindow",
        )
        fake_desktop = SimpleNamespace(windows=lambda visible_only=True: [live_window])

        with patch.dict("sys.modules", {"pywinauto": SimpleNamespace(Desktop=lambda backend: fake_desktop)}):
            with patch("live_caption_clipboard.live_captions._press_win_ctrl_l") as press:
                LiveCaptionsClient(startup_wait_seconds=0).start_live_captions()

        press.assert_not_called()

    def test_start_live_captions_uses_shortcut_when_window_is_missing(self) -> None:
        fake_desktop = SimpleNamespace(windows=lambda visible_only=True: [])

        with patch.dict("sys.modules", {"pywinauto": SimpleNamespace(Desktop=lambda backend: fake_desktop)}):
            with patch("live_caption_clipboard.live_captions._press_win_ctrl_l") as press:
                with patch("live_caption_clipboard.live_captions.time.sleep"):
                    LiveCaptionsClient(startup_wait_seconds=0).start_live_captions()

        press.assert_called_once_with()

    def test_visible_caption_tail_uses_last_caption_lines(self) -> None:
        text = "old history\nanother old line\nhi, are you OK\nhi, are you OK"

        self.assertEqual(_visible_caption_tail(text, line_count=2), "hi, are you OK hi, are you OK")
