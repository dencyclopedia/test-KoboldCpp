#!/usr/bin/env bash
# Re-runs the Linux x64 test of the TesseractOCR NuGet package and captures every raw output into results/.
# Needs: Ubuntu 24.04 x86_64, dotnet-sdk-8.0, python3 + Pillow + fonts-liberation, curl, unzip, network access to nuget.org.
# Usage: ./run.sh [TesseractOCR version, default 5.5.10]
set -u
cd "$(dirname "$0")"
V=${1:-5.5.10}
R=results; rm -rf "$R" work; mkdir -p "$R/raw" work
{
  echo "date_utc=$(date -u +%FT%TZ)"
  echo "tesseractocr_version=$V"
  echo "kernel=$(uname -srm)"
  grep -E '^(PRETTY_NAME|VERSION_ID)=' /etc/os-release
  echo "cpu_model=$(lscpu | sed -n 's/^Model name: *//p')"
  echo "cpu_logical=$(nproc)"
  echo "mem=$(free -h | awk '/Mem:/{print $2}')"
  echo "glibc=$(ldd --version | head -1)"
  echo "dotnet_sdk=$(dotnet --version)"
  echo "system_tesseract=$(command -v tesseract || echo none)"
  echo "system_leptonica=$(dpkg -l | awk '/^ii +(liblept|libtesseract)/{print $2" "$3}' | tr '\n' ';' | sed 's/^$/none/')"
} > "$R/machine.txt"
dotnet --info > "$R/raw/dotnet-info.txt" 2>&1
python3 make_clean_image.py work/clean.png
cp ../../../assets/csharp/receipt-word-boxes-csharp.jpg work/receipt.jpg
sha256sum work/clean.png work/receipt.jpg > "$R/input-sha256.txt"
python3 -c "from PIL import Image; [print(f, Image.open(f).size, Image.open(f).mode) for f in ('work/clean.png','work/receipt.jpg')]" > "$R/input-info.txt"
# NuGet package contents: listing + hashes of the native files for several versions
for v in 5.5.2 5.5.4 5.5.6 5.5.6 5.5.9 5.5.11 "$V"; do
  curl -sSL "https://api.nuget.org/v3-flatcontainer/tesseractocr/$v/tesseractocr.$v.nupkg" -o work/t$v.nupkg
  { echo "# TesseractOCR $v  nupkg sha256 $(sha256sum work/t$v.nupkg | cut -d' ' -f1)  bytes $(stat -c %s work/t$v.nupkg)"
    unzip -l work/t$v.nupkg | awk 'NR>3 && $4!="" && ($4 ~ /\.(so|dylib|dll|exe)/ || $4 ~ /\.(so|dylib)\./) {print $1"\t"$4}'; } > "$R/raw/package-native-files-$v.txt"
done
unzip -p "work/t$V.nupkg" TesseractOCR.nuspec > "$R/raw/TesseractOCR-$V.nuspec"
# Build and run (fresh restore, no symlinks, no system Tesseract)
( cd project && rm -rf bin obj && dotnet build -c Debug 2>&1 ) > "$R/raw/dotnet-build.log"
OUT=project/bin/Debug/net8.0
ls -R "$OUT" | grep -v '^$' > "$R/raw/output-tree.txt"
find "$OUT" -type l > "$R/raw/symlinks-in-output.txt"   # expected empty
sha256sum "$OUT"/runtimes/linux-x64/native/* "$OUT"/tessdata/* > "$R/raw/native-and-model-sha256.txt"
ldd "$OUT/runtimes/linux-x64/native/libtesseract.so.5" > "$R/raw/ldd-libtesseract.txt" 2>&1
ldd "$OUT/runtimes/linux-x64/native/libleptonica.so.6" > "$R/raw/ldd-libleptonica.txt" 2>&1
dotnet "$OUT/linuxtest.dll" work/clean.png work/receipt.jpg > "$R/run-output.txt" 2> "$R/raw/run-stderr.txt"
echo "exit_code=$?" >> "$R/machine.txt"
# Resolve each loaded library to its Debian package
for l in $(ldd "$OUT/runtimes/linux-x64/native/libtesseract.so.5" | awk '/=> \//{print $3}'); do p=$(readlink -f "$l"); echo "$(dpkg -S "$p" 2>/dev/null | head -1 | cut -d: -f1) $(basename "$p")"; done | sort -u > "$R/raw/ldd-packages.txt"
# Versions of the Debian packages that provide the loaded libraries
for p in $(awk '{print $1}' "$R/raw/ldd-packages.txt" | sort -u); do echo "$p $(dpkg-query -W -f='${Version}' "$p" 2>/dev/null)"; done > "$R/raw/ldd-package-versions.txt"
# What apt installed on this machine in this session (the .NET SDK); none of the libraries above are in it
grep -hE "^(Start-Date|Commandline|Install:)" /var/log/apt/history.log* 2>/dev/null > "$R/raw/apt-history-commands.txt"
