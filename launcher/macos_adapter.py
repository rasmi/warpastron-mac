"""macOS adapter for the WarpAstron Product Firmware Updater.

The official app already selects ``MacOSAdapter`` on any platform other than
Windows, but the Windows build does not ship this module. This file supplies it.
It only covers fonts, window scaling, the About menu and the post-flash serial
re-probe; all firmware, server and flashing logic is WarpAstron's own code.
"""

import time

import serial

from .base import DesktopAdapter


class MacOSAdapter(DesktopAdapter):
    font_family = "Helvetica Neue"
    log_font_family = "Menlo"
    launcher_height = 700
    workflow_height = 800

    def prepare_process(self) -> None:
        return None

    def configure_root(self, root) -> None:
        # Tk on macOS measures in points (72 per inch), and Retina scaling is
        # handled by the OS. The layout was designed for Windows at 96 dpi, so
        # use the same 96/72 Tk scaling and shrink only if the screen is short.
        screen_height = root.winfo_screenheight()
        fit = (screen_height - 80) / self.workflow_height
        self.scale = max(0.75, min(1.0, round(fit * 4) / 4))
        root.tk.call("tk", "scaling", 1.3333333333333333 * self.scale)

    def register_about(self, root, callback) -> None:
        # Route the macOS app menu's "About" item to the updater's About dialog.
        try:
            root.createcommand("tkAboutDialog", callback)
        except Exception:
            pass

    def restart_probe(self, device, probe):
        # Same behaviour as the Windows adapter: give the ESP32 time to boot,
        # then read SN/version back over the same serial port, up to 3 tries.
        time.sleep(4)
        last_error = None
        for attempt in range(3):
            try:
                return probe(device.port, device.baud, startup_delay=10)
            except (serial.SerialException, OSError, RuntimeError) as exc:
                if isinstance(exc, RuntimeError) and not any(
                    phrase in str(exc) for phrase in ("设备没有回复", "设备返回非 ASCII 数据")
                ):
                    raise
                last_error = exc
                if attempt < 2:
                    time.sleep(2)
        raise RuntimeError(
            "固件已写入并完成底层校验，但重启后未能从串口回读设备信息。请确认设备已启动，"
            "重新选择串口并读取设备以核对版本；不要立即再次刷写。"
        ) from last_error
