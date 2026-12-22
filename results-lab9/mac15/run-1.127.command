#!/bin/bash
cd "/Users/runner/work/test-KoboldCpp/test-KoboldCpp/results-lab9/mac15/work-1.127"
clear
PS4="$ "; set -x
./koboldcpp-mac-arm64 --quiet --nomodel --ttsmodel Kokoro_no_espeak_Q4.gguf --port 5101 --skiplauncher
{ r=$?; set +x; } 2>/dev/null; echo "exit code: $r"
