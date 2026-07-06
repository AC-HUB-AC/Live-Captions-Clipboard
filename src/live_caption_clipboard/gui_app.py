from __future__ import annotations

from .service import LiveCaptionClipboardService


def main() -> None:
    service = LiveCaptionClipboardService()
    service.store.set_runtime(gui_open=True)
    try:
        from .gui import DesktopGui

        DesktopGui(service).run()
    finally:
        service.stop_capture()
        service.store.set_runtime(gui_open=False)


if __name__ == "__main__":
    main()
