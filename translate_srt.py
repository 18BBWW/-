"""Translate an SRT file line-by-line into Simplified Chinese via Google Translate (free, no key).
Outputs <name>.zh.srt (Chinese only) and <name>.bi.srt (bilingual: Chinese over original).
"""
import sys
import re
import time
from pathlib import Path
from deep_translator import GoogleTranslator

if len(sys.argv) < 2:
    print("Usage: python translate_srt.py <input.srt> [source_lang]")
    sys.exit(1)

src_path = Path(sys.argv[1])
source_lang = sys.argv[2] if len(sys.argv) > 2 else "auto"

text = src_path.read_text(encoding="utf-8")
blocks = re.split(r"\n\s*\n", text.strip())

translator = GoogleTranslator(source=source_lang, target="zh-CN")

# batch to reduce requests — Google free endpoint caps ~5000 chars per call
BATCH_CHARS = 3500
SEP = "\n@@@\n"

def parse(block: str):
    lines = block.split("\n")
    idx = lines[0].strip()
    ts = lines[1].strip()
    body = "\n".join(lines[2:]).strip()
    return idx, ts, body

parsed = [parse(b) for b in blocks if b.strip()]
bodies = [p[2] for p in parsed]

translated = [None] * len(bodies)

batch, batch_ix, batch_len = [], [], 0
def flush():
    global batch, batch_ix, batch_len
    if not batch:
        return
    joined = SEP.join(batch)
    for attempt in range(3):
        try:
            out = translator.translate(joined)
            parts = out.split(SEP.strip()) if SEP.strip() in out else out.split("@@@")
            if len(parts) != len(batch):
                # fallback: translate individually
                raise ValueError(f"batch split mismatch: {len(parts)} vs {len(batch)}")
            for ix, p in zip(batch_ix, parts):
                translated[ix] = p.strip()
            break
        except Exception as e:
            print(f"  batch retry {attempt+1}: {e}")
            time.sleep(2)
    else:
        # final fallback: one-by-one
        for ix, b in zip(batch_ix, batch):
            try:
                translated[ix] = translator.translate(b).strip()
            except Exception:
                translated[ix] = b
            time.sleep(0.3)
    batch, batch_ix, batch_len = [], [], 0

for i, body in enumerate(bodies):
    if batch_len + len(body) > BATCH_CHARS and batch:
        flush()
    batch.append(body)
    batch_ix.append(i)
    batch_len += len(body) + len(SEP)
flush()

# write Chinese-only SRT
zh_path = src_path.with_suffix("").with_suffix(".zh.srt")
with zh_path.open("w", encoding="utf-8") as f:
    for (idx, ts, _), zh in zip(parsed, translated):
        f.write(f"{idx}\n{ts}\n{zh}\n\n")
print(f"[translate] wrote {zh_path}")

# write bilingual (Chinese on top, original below)
bi_path = src_path.with_suffix("").with_suffix(".bi.srt")
with bi_path.open("w", encoding="utf-8") as f:
    for (idx, ts, orig), zh in zip(parsed, translated):
        f.write(f"{idx}\n{ts}\n{zh}\n{orig}\n\n")
print(f"[translate] wrote {bi_path}")

print(f"[translate] {sum(1 for t in translated if t)}/{len(translated)} segments translated")
