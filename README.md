# warpastron-mac

Unofficial Mac launcher for the WarpAstron Product Firmware Updater.

**This is not made, endorsed or supported by WarpAstron.** It flashes firmware
to your mount and hand controller. Use it at your own risk, and follow
WarpAstron's own update instructions for your model.

WarpAstron publishes its Product Firmware Updater for Windows only. That app is
written in Python, and its code already has a slot for macOS. It just ships
without the small macOS piece. This launcher fills that slot and runs
WarpAstron's own updater on a Mac, unchanged.

**Nothing from WarpAstron is included here.** On first run the launcher:

1. downloads the official `WarpAstron-Product-Firmware-Updater-1.0.0-Windows-x64.zip`
   from warpastron.com (or uses a copy you already downloaded, with `--zip`),
2. checks its SHA-256 against the release this launcher was tested with, and refuses anything else,
3. reads WarpAstron's Python modules and images out of the `.exe` in that zip,
   into `~/Library/Application Support/wa-updater-mac-launcher/` on your Mac only,
4. adds the macOS adapter (`launcher/macos_adapter.py`) and starts the updater.

The updater keeps all of its own checks: device model and serial number, SHA-256
of the firmware, stopping motion, and reading the device back after flashing.

## What's in this folder

| File | What it does |
| --- | --- |
| `Start Updater.command` | Double-click to start. Uses [uv](https://docs.astral.sh/uv/) to get Python 3.12 with Tk, plus pyserial 3.5 and esptool 4.7.0 (the versions the official app uses). |
| `launcher/launch.py` | Prepares the app (first run) and starts it. |
| `launcher/extract.py` | Downloads, verifies and unpacks the official updater. Our own reader for its file format. |
| `launcher/macos_adapter.py` | The macOS part: fonts, window scaling, About menu, and re-reading the device after a flash. |

## Setup

1. Install uv: `brew install uv`, or `curl -LsSf https://astral.sh/uv/install.sh | sh`.
2. Double-click **Start Updater.command**. The first time, macOS may block it:
   right-click it, choose **Open**, then **Open** again.
   The first start downloads Python 3.12, the libraries and the updater (about a minute).

Options (run from Terminal in this folder):

- `./"Start Updater.command" --zip ~/Downloads/WarpAstron-Product-Firmware-Updater-1.0.0-Windows-x64.zip`
  uses a zip you already downloaded.
- `./"Start Updater.command" --refresh` unpacks the updater again.

## Connecting

- **Mount (WD-15E tested):** use the mount's front-panel PC port with a data USB cable, and power
  the mount from its USB-C PD input. It shows up as `/dev/cu.usbserial-…`. If no port appears,
  install the Silicon Labs CP210x VCP driver.
- **Advanced Hand Controller:** use the controller's **bottom** USB-C port with a full-featured
  USB-C to USB-C cable. The top socket is for the mount cable. The updater put the controller into
  download mode automatically over USB; no buttons were needed.
- macOS names serial ports after the Mac's USB socket, so the mount and the hand controller can show
  the same name (e.g. `/dev/cu.usbserial-210`) if you plug them into the same socket. Connect only
  the device you're updating.
- Close N.I.N.A., KStars, PHD2 and other apps that may hold the port.

## Tested

- Updater 1.0.0 (zip SHA-256 `ff93bb66…103c`).
- WD-15E mount: 15.01E → 15.02E, serial number and version verified by the updater.
- Advanced Hand Controller: updated to 1.1.2, version read back by the updater.

When WarpAstron releases a new updater, the launcher will refuse it until it has been checked and
its hash added to `KNOWN_RELEASES` in `launcher/extract.py`.

## License

The code in this repository is MIT licensed (see `LICENSE`). That covers only the
launcher, extractor and macOS adapter. WarpAstron's updater, which the launcher downloads
from warpastron.com, is WarpAstron's software and is not covered by this license or
included in this repository. WarpAstron is a trademark of its owner.
