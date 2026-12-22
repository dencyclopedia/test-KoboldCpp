#!/usr/bin/env bash
# Runs the visible part of the test as one terminal session and records it, commands and output, in results/session.txt.
# Run ./run.sh first (it builds project/ and creates work/).
cd "$(dirname "$0")"
OUT=project/bin/Debug/net8.0
run() { echo "\$ $*"; eval "$*" 2>&1; echo; }
{
run "grep PRETTY_NAME /etc/os-release; uname -m; dotnet --version"
run "command -v tesseract || echo '(no tesseract on this machine)'"
run "dpkg -l | grep -E 'libtesseract|liblept' || echo '(no libtesseract / liblept packages)'"
run "grep -E 'PackageReference' project/linuxtest.csproj"
run "cd project && rm -rf bin obj && dotnet build -c Debug --nologo 2>&1 | grep -E '^ +[0-9]+ (Warning|Error)|Time Elapsed' ; cd .."
run "find $OUT -type l | wc -l   # symlinks in the build output"
run "ls $OUT/runtimes/linux-x64/native $OUT/tessdata"
run "dotnet $OUT/linuxtest.dll work/clean.png 2>&1 | grep -v '^tessdata'"
} > results/session.txt
