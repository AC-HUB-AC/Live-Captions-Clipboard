import unittest
from unittest.mock import patch

from live_caption_clipboard.dispatcher import ClipboardDispatcher


class DispatcherTests(unittest.TestCase):
    def test_dispatch_copies_clean_text(self) -> None:
        dispatcher = ClipboardDispatcher()

        with patch.object(dispatcher, "_copy_to_clipboard", return_value=None) as copy:
            result = dispatcher.dispatch("  What is next?  ")

        self.assertTrue(result.ok)
        self.assertEqual(result.message, "Copied to clipboard.")
        copy.assert_called_once_with("What is next?")

    def test_dispatch_rejects_empty_text(self) -> None:
        dispatcher = ClipboardDispatcher()

        result = dispatcher.dispatch("   ")

        self.assertFalse(result.ok)
        self.assertEqual(result.message, "No text to copy.")

    def test_dispatch_reports_clipboard_errors(self) -> None:
        dispatcher = ClipboardDispatcher()

        with patch.object(dispatcher, "_copy_to_clipboard", return_value="denied"):
            result = dispatcher.dispatch("hello")

        self.assertFalse(result.ok)
        self.assertEqual(result.message, "Clipboard copy failed: denied")
