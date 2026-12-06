"""Unofficial macOS launcher for the WarpAstron Product Firmware Updater."""

import argparse
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> None:
    if sys.version_info[:2] != (3, 12):
        sys.exit("This needs Python 3.12 exactly. Start it with 'Start Updater.command'.")

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", type=Path, help="use an already-downloaded official zip")
    parser.add_argument("--refresh", action="store_true", help="unpack the updater again")
    args = parser.parse_args()

    sys.path.insert(0, str(HERE))
    from extract import ExtractError, prepare  # noqa: E402

    default_home = Path.home() / "Library" / "Application Support" / "wa-updater-mac-launcher"
    cache_root = Path(os.environ.get("WA_LAUNCHER_HOME", default_home))
    try:
        app_dir = prepare(cache_root, HERE / "macos_adapter.py",
                          zip_path=args.zip, refresh=args.refresh)
    except ExtractError as exc:
        sys.exit(f"Stopped: {exc}")
    except OSError as exc:
        sys.exit(f"Stopped: could not get the updater ({exc}). "
                 "Download the zip yourself and run with --zip PATH.")

    sys.path.remove(str(HERE))
    sys.path.insert(0, str(app_dir))
    from wd_updater.gui import main as run_updater  # noqa: E402

    run_updater()


if __name__ == "__main__":
    main()
