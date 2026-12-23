"""
按场景生成配音（edge-tts），量出时长，写出 Remotion 用的集数据。

用法（在项目根目录）：
  python scripts/tts.py content/ep001.json [--voice zh-CN-YunjianNeural] [--rate -8%] [--force]

输入  content/epNNN.json            人写的源文件（scenes[].voice 为口播文案）
输出  public/audio/<id>/01.mp3 …    每个场景一段配音（已存在则复用，--force 重生成）
      src/data/episodes/<id>.json   补上 frames / voiceFile / lead，渲染时用 --props 传入
"""
import argparse
import asyncio
import json
import os
import subprocess
import sys

import edge_tts

FPS = 30
DEFAULT_VOICE = "zh-CN-YunjianNeural"
DEFAULT_RATE = "-8%"
DEFAULT_LEAD = 24   # 场景开始到出声的帧数
DEFAULT_TAIL = 1.3  # 读完之后的留白秒数
DEFAULT_MIN = 3.0   # 无配音场景的默认秒数


def duration_of(path: str) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", path]
    )
    return float(out.decode().strip())


async def synth(text: str, voice: str, rate: str, out: str) -> None:
    for attempt in range(1, 6):
        try:
            await edge_tts.Communicate(text, voice, rate=rate).save(out)
            return
        except Exception as e:  # edge-tts 偶发 NoAudioReceived，重试即可
            print(f"    attempt {attempt} failed ({e.__class__.__name__}), retrying...")
            await asyncio.sleep(1.5 * attempt)
    raise RuntimeError(f"TTS failed: {out}")


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("content", help="content/epNNN.json")
    ap.add_argument("--voice", default=None)
    ap.add_argument("--rate", default=None)
    ap.add_argument("--force", action="store_true", help="重新生成已存在的配音")
    args = ap.parse_args()

    with open(args.content, encoding="utf-8") as f:
        ep = json.load(f)
    ep_id = ep["id"]
    voice = args.voice or ep.get("voice") or DEFAULT_VOICE
    rate = args.rate or ep.get("rate") or DEFAULT_RATE
    lead = int(ep.get("lead", DEFAULT_LEAD))
    tail = float(ep.get("tail", DEFAULT_TAIL))

    audio_dir = os.path.join("public", "audio", ep_id)
    os.makedirs(audio_dir, exist_ok=True)

    total = 0
    for i, scene in enumerate(ep["scenes"], start=1):
        text = scene.get("voice")
        minlen = float(scene.get("min", DEFAULT_MIN))
        if not text:
            frames = int(round(minlen * FPS))
            print(f"{i:02d}: (no voice) -> {frames} frames")
        else:
            mp3 = os.path.join(audio_dir, f"{i:02d}.mp3")
            if args.force or not os.path.exists(mp3):
                await synth(text, voice, rate, mp3)
            d = duration_of(mp3)
            frames = int(round(max(minlen, d + lead / FPS + tail) * FPS))
            scene["voiceFile"] = f"audio/{ep_id}/{i:02d}.mp3"
            print(f"{i:02d}: {d:.2f}s -> {frames} frames  {text[:18]}…")
        scene["frames"] = frames
        total += frames

    out_dir = os.path.join("src", "data", "episodes")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{ep_id}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({**ep, "lead": lead, "voice": voice, "rate": rate}, f, ensure_ascii=False, indent=2)

    print(f"total: {total} frames = {total / FPS:.1f}s  ->  {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
