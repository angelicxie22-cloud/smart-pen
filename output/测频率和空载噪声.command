#!/bin/zsh
cd "${0:A:h}"
"$HOME/Library/Application Support/SmartPenTools/bin/python" FSR_Check.py
read -r "?按回车关闭。"
