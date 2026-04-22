"""Transcribe an audio/video file to SRT using faster-whisper (local, GPU)."""
import os
import sys
import site
from pathlib import Path
from datetime import timedelta

# Register nvidia-* pip wheel DLL directories. ctranslate2 uses raw LoadLibrary
# which ignores os.add_dll_directory, so we also prepend to PATH.
if sys.platform == "win32":
    for sp in site.getsitepackages() + [site.getusersitepackages()]:
        for sub in ("nvidia/cublas/bin", "nvidia/cudnn/bin", "nvidia/cuda_runtime/bin", "nvidia/cuda_nvrtc/bin"):
            p = Path(sp) / sub
            if p.is_dir():
                os.environ["PATH"] = str(p) + os.pathsep + os.environ.get("PATH", "")
                if hasattr(os, "add_dll_directory"):
                    os.add_dll_directory(str(p))

from faster_whisper import WhisperModel

if len(sys.argv) < 2:
    print("Usage: python transcribe.py <input_file> [language]")
    sys.exit(1)

input_file = Path(sys.argv[1])
lang = sys.argv[2] if len(sys.argv) > 2 else None  # None = auto-detect
out = input_file.with_suffix(".src.srt")

print(f"[transcribe] loading large-v3 on GPU (float16)...")
model = WhisperModel("large-v3", device="cuda", compute_type="float16")

print(f"[transcribe] input={input_file.name} language={lang or 'auto'}")
segments, info = model.transcribe(
    str(input_file),
    language=lang,
    beam_size=5,
    vad_filter=True,
    vad_parameters=dict(min_silence_duration_ms=500),
)
print(f"[transcribe] detected language: {info.language} (p={info.language_probability:.2f})")

def fmt(s: float) -> str:
    ms = int(round(s * 1000))
    h, ms = divmod(ms, 3600_000)
    m, ms = divmod(ms, 60_000)
    sec, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"

with out.open("w", encoding="utf-8") as f:
    for i, seg in enumerate(segments, 1):
        f.write(f"{i}\n{fmt(seg.start)} --> {fmt(seg.end)}\n{seg.text.strip()}\n\n")
        if i % 20 == 0:
            print(f"  ... {i} segments, t={seg.end:.1f}s")

print(f"[transcribe] wrote {out}")
