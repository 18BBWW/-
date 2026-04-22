#!/usr/bin/env bash
# Usage: ./run.sh <youtube_url> [lang]
#   lang: optional source language hint like "en","ja","ko". Leave blank for auto-detect.
set -e

if [ -z "$1" ]; then
  echo "Usage: $0 <youtube_url> [lang]"
  exit 1
fi

URL="$1"
LANG_HINT="${2:-}"
cd "$(dirname "$0")"

echo "[1/3] downloading audio..."
# -x = extract audio, use mp3. -o uses video title as filename.
yt-dlp -x --audio-format mp3 -o "%(title).80s.%(ext)s" --restrict-filenames "$URL"

# pick the newest mp3 as our target
AUDIO=$(ls -t *.mp3 2>/dev/null | head -1)
if [ -z "$AUDIO" ]; then
  echo "ERROR: no mp3 downloaded"
  exit 1
fi
echo "    got: $AUDIO"

echo "[2/3] transcribing with Whisper large-v3 on GPU..."
python transcribe.py "$AUDIO" $LANG_HINT

SRC_SRT="${AUDIO%.mp3}.src.srt"

echo "[3/3] translating SRT to Simplified Chinese..."
python translate_srt.py "$SRC_SRT" ${LANG_HINT:-auto}

echo
echo "Done. Files produced:"
ls -lh "${AUDIO%.mp3}".*.srt
