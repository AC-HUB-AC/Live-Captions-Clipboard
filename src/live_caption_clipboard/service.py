from __future__ import annotations

from .capture import CaptureController
from .gui import GuiController
from .state import SegmentStore


class LiveCaptionClipboardService:
    def __init__(self) -> None:
        self.store = SegmentStore()
        self.controller = CaptureController(self.store)
        self.gui = GuiController(self)

    def start_capture(self, device_name: str | None = None) -> dict[str, object]:
        return self.controller.start(device_name)

    def stop_capture(self) -> dict[str, object]:
        return self.controller.stop()

    def status(self) -> dict[str, object]:
        return self.store.status().to_dict()

    def list_devices(self) -> dict[str, object]:
        return {"devices": self.controller.list_devices()}

    def live_captions_status(self) -> dict[str, object]:
        return {
            "source": "Windows Live Captions",
            "note": "项目通过 Windows UI Automation 读取实时字幕窗口，并把问句片段复制到剪贴板；不直接打开麦克风或系统音频输入设备。",
            "status": self.status(),
        }

    def set_mode(self, mode: str) -> dict[str, object]:
        return {"mode": self.store.set_mode(mode)}

    def list_segments(self, state: str | None = None, limit: int = 50) -> dict[str, object]:
        return {
            "segments": [
                segment.to_dict()
                for segment in self.store.list_segments(state=state, limit=limit)
            ]
        }

    def approve_segment(self, segment_id: str) -> dict[str, object]:
        return self.store.approve(segment_id).to_dict()

    def reject_segment(self, segment_id: str) -> dict[str, object]:
        return self.store.reject(segment_id).to_dict()

    def open_gui(self) -> dict[str, object]:
        return self.gui.open()


_SERVICE: LiveCaptionClipboardService | None = None


def get_service() -> LiveCaptionClipboardService:
    global _SERVICE
    if _SERVICE is None:
        _SERVICE = LiveCaptionClipboardService()
    return _SERVICE
