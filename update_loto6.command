#!/bin/zsh
cd "$(dirname "$0")" && python3 update_loto6.py
echo; echo "Press any key to close"; read -k1
