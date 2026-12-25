#!/usr/bin/env bash
# Watch the testing in a real window:  bash live.sh            (all 7 sizes)
#                                      bash live.sh iphone-se  (one size)
if [ -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
  echo "No display found, so no window can open."
  echo "In Windows PowerShell run:  wsl --update   then   wsl --shutdown   and reopen Ubuntu."
  exit 1
fi
exec bash "$(dirname "$0")/run.sh" --headed --slowmo 600 -k "test_full_journey${1:+ and $1}"
