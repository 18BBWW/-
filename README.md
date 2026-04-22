# YouTube 视频自动加中文字幕

一键流程:从 YouTube 下载视频 → 用本地 Whisper (faster-whisper) 转录 → 免费 Google 翻译成中文 → 产出中英双语 SRT。

## 依赖

```bash
pip install -U yt-dlp faster-whisper deep-translator nvidia-cublas-cu12 nvidia-cudnn-cu12
```

另外需要 [ffmpeg](https://ffmpeg.org/)(Windows 可 `winget install Gyan.FFmpeg`)。

## 用法

```bash
./run.sh "https://www.youtube.com/watch?v=XXXX" [lang]
```

`lang` 可选(源语言提示,例如 `en`/`ja`/`ko`),留空则自动识别。

产出三个 SRT:

- `xxx.src.srt` — 原文字幕
- `xxx.zh.srt` — 纯中文
- `xxx.bi.srt` — 中英双语(推荐)

## 把字幕烧录进视频

```bash
ffmpeg -i video.mp4 \
  -vf "subtitles=video.bi.srt:force_style='FontName=Microsoft YaHei,FontSize=20,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=0,MarginV=30'" \
  -c:v h264_nvenc -preset p5 -cq 28 -c:a copy \
  video.subbed.mp4
```

## 文件说明

- `transcribe.py` — 调 faster-whisper 把音频转成 SRT,Windows 自动注册 nvidia 包的 CUDA DLL 目录
- `translate_srt.py` — 批量把 SRT 翻译成简体中文,自带降级为单句翻译的 fallback
- `run.sh` — 串起 yt-dlp → transcribe → translate 的一键脚本
