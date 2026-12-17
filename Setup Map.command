#!/bin/bash
# Double-click this file on a Mac to open the NaloxBox Map Setup Wizard.
# The first time, it also installs the free helper tools the map needs
# (listed in tools/requirements.txt). After that it opens straight away.
cd "$(dirname "$0")" || exit 1

pick_python() {
  local candidates=(
    "/Library/Frameworks/Python.framework/Versions/Current/bin/python3"
    "/Library/Frameworks/Python.framework/Versions/3.13/bin/python3"
    "/Library/Frameworks/Python.framework/Versions/3.12/bin/python3"
    "/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"
    "/opt/homebrew/bin/python3.13"
    "/opt/homebrew/bin/python3.12"
    "/usr/local/bin/python3.13"
    "/usr/local/bin/python3.12"
    "$(command -v python3 || true)"
    "/usr/bin/python3"
  )

  local py
  for py in "${candidates[@]}"; do
    [ -z "$py" ] && continue
    [ -x "$py" ] || continue
    if "$py" -c "import tkinter, _tkinter" >/dev/null 2>&1; then
      echo "$py"
      return 0
    fi
  done
  return 1
}

PYTHON_BIN="$(pick_python || true)"

if [ -z "$PYTHON_BIN" ]; then
  if osascript -e 'display dialog "Python with Tk is required for the setup window.\n\nInstall Python from python.org (recommended), then try again.\n\nOr with Homebrew:\nbrew install python-tk@3.12" buttons {"Cancel", "Open Download Page"} default button 2 with title "NaloxBox Map Setup"' >/dev/null 2>&1; then
    open "https://www.python.org/downloads/"
  fi
  exit 1
fi

echo "NaloxBox Map Setup"
echo "Using Python: $PYTHON_BIN"
echo

# Step 1: install the helper tools if any are missing (progress shows in this window)
if ! "$PYTHON_BIN" tools/install_tools.py --if-needed; then
  osascript -e 'display dialog "The helper tools the map needs could not be installed.\n\nCheck your internet connection, then double-click Setup Map again.\n\nThe Terminal window shows the details." buttons {"OK"} default button 1 with icon caution with title "NaloxBox Map Setup"' >/dev/null 2>&1
  exit 1
fi

# Step 2: open the setup window
echo
echo "Opening the setup window... (you can leave this Terminal window open)"
"$PYTHON_BIN" tools/setup_wizard.py
exit_code=$?
if [ $exit_code -ne 0 ]; then
  osascript -e 'display dialog "Setup could not start.\n\nTried Python:\n'"$PYTHON_BIN"'\n\nIf this keeps failing, install Python from python.org and run Setup Map again." buttons {"OK"} default button 1 with title "NaloxBox Map Setup"'
fi
