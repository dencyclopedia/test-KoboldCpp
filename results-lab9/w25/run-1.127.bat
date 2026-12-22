@echo off
title Kokoro in KoboldCpp 1.127
mode con cols=110 lines=34
cd /d "D:\a\test-KoboldCpp\test-KoboldCpp\work-1.127"
prompt $G
echo on
koboldcpp-nocuda.exe --quiet --nomodel --ttsmodel Kokoro_no_espeak_Q4.gguf --port 5101 --skiplauncher
@echo.
@echo exit code: %errorlevel%
@cmd /k
