#!/bin/bash
# Unofficial macOS launcher for the WarpAstron Product Firmware Updater.
# Double-click in Finder. Extra arguments (e.g. --zip PATH, --refresh) are passed on.
cd "$(dirname "$0")" || exit 1

UV="$(command -v uv || true)"
[ -z "$UV" ] && [ -x "$HOME/.local/bin/uv" ] && UV="$HOME/.local/bin/uv"
if [ -z "$UV" ]; then
  echo "This launcher needs uv to get Python 3.12. Install it with:"
  echo "  curl -LsSf https://astral.sh/uv/install.sh | sh"
  echo "or: brew install uv"
  echo "then double-click this file again."
  read -r -p "Press Return to close." _
  exit 1
fi

echo "Serial ports seen by macOS:"
ls /dev/cu.* 2>/dev/null | grep -v -i bluetooth || echo "  (none)"
echo

"$UV" run --no-project --managed-python --python 3.12 \
  --with "pyserial==3.5" --with "esptool==4.7.0" --with certifi \
  python -I launcher/launch.py "$@"
status=$?
if [ $status -ne 0 ]; then read -r -p "Press Return to close." _; fi
exit $status
