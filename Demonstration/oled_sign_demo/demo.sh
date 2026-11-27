#!/bin/zsh
# VoVi OLED sign demo (default): board mics -> STT -> KSL / ASL avatar on the two OLEDs (+ L/R vibration).
# Board on its CP2102 (UART) USB port with vovi_oled_sign flashed. Extra options go to live.py, e.g.
#   Demonstration/oled_sign_demo/demo.sh --lang ko --haptics off
cd "$(dirname "$0")/../.." || exit 1
exec .venv/bin/python -u Demonstration/oled_sign_demo/live.py "$@"
