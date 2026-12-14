#!/bin/zsh
set -e
TASK_DIR="${0:A:h}"
TOOLS_DIR="$HOME/Library/Application Support/SmartPenTools"
if [[ ! -x "$TOOLS_DIR/bin/python" ]]; then
  python3 -m venv "$TOOLS_DIR"
fi
if ! "$TOOLS_DIR/bin/python" -c 'import serial' >/dev/null 2>&1; then
  "$TOOLS_DIR/bin/python" -m pip install pyserial==3.5
fi
exec "$TOOLS_DIR/bin/python" "$TASK_DIR/FSR_Fixed_Plotter.py"
