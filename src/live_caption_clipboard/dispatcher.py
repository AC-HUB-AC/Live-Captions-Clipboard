from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class DispatchResult:
    ok: bool
    message: str


class ClipboardDispatcher:
    """Copies recognized question segments to the system clipboard."""

    def dispatch(self, text: str) -> DispatchResult:
        clean = text.strip()
        if not clean:
            return DispatchResult(False, "No text to copy.")

        error = self._copy_to_clipboard(clean)
        if error:
            return DispatchResult(False, f"Clipboard copy failed: {error}")
        return DispatchResult(True, "Copied to clipboard.")

    def _copy_to_clipboard(self, text: str) -> str | None:
        try:
            import pyperclip

            pyperclip.copy(text)
            return None
        except Exception as exc:  # pragma: no cover - environment-specific fallback.
            try:
                import tkinter as tk

                root = tk.Tk()
                root.withdraw()
                root.clipboard_clear()
                root.clipboard_append(text)
                root.update()
                root.destroy()
                return None
            except Exception:
                return str(exc)
