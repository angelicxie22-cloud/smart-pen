#!/bin/zsh
set -e
TASK_DIR="${0:A:h}"
TOOLS_DIR="$HOME/Library/Application Support/SmartPenTools"
if [[ ! -x "$TOOLS_DIR/bin/python" ]]; then
  python3 -m venv "$TOOLS_DIR"
fi
if ! "$TOOLS_DIR/bin/python" -c 'import bleak' >/dev/null 2>&1; then
  "$TOOLS_DIR/bin/python" -m pip install bleak==3.0.2
fi
"$TOOLS_DIR/bin/python" "$TASK_DIR/FSR_BLE_Receiver.py"
