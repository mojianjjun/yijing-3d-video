"""
按场景生成配音（edge-tts），量出时长，写出 Remotion 用的集数据。

用法（在项目根目录）：
  python scripts/tts.py content/ep001.json [--voice zh-CN-YunjianNeural] [--rate -8%] [--force]

输入  content/epNNN.json            人写的源文件（scenes[].voice 为口播文案）
输出  public/audio/<id>/NN-<指纹>.mp3   每个场景一段配音。文件名带「文案 + 音色 + 语速」的指纹，
                                      文案改了指纹就变，自动重新合成；旧文件顺手清掉
      src/data/episodes/<id>.json   补上 frames / voiceFile / voiceDur / lead，渲染时用 --props 传入

配音前先跑 scripts/validate.py 校验源文件，有 ERROR 直接退出，不出废片。
"""
import argparse
import asyncio
import glob
import hashlib
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate  # noqa: E402

FPS = 30
DEFAULT_VOICE = "zh-CN-YunjianNeural"
# 引擎：edge-tts（默认，需联网）或 kokoro（本地离线，Apache-2.0，中文音色为编号 zm_xxx / zf_xxx）。
# 2026-12-28 拍板默认用 edge-tts；触发点：音色再被下线、账号准备开通变现（edge-tts 非官方接口，条款不允许商用）。
ENGINES = ("edge", "kokoro")
KOKORO_REPO = "hexgrad/Kokoro-82M-v1.1-zh"
# 主音色被微软下线或连续不可用时的备用音色。回退一定告警并写进分镜（scene.voiceFallback），不许悄悄换；
# 指纹里带的是实际使用的音色，所以主音色恢复后会自动换回去。
FALLBACK_VOICE = {"zh-CN-YunjianNeural": "zh-CN-YunxiNeural", "zh-CN-YunyangNeural": "zh-CN-YunxiaNeural"}
# 表里没登记的音色失效时，按这个顺序找第一个还能用的男声
FALLBACK_ORDER = ["zh-CN-YunxiNeural", "zh-CN-YunxiaNeural", "zh-CN-YunyangNeural"]
DEFAULT_RATE = "-8%"
DEFAULT_LEAD = 24   # 场景开始到出声的帧数
DEFAULT_TAIL = 1.3  # 读完之后的留白秒数
DEFAULT_MIN = 3.0   # 无配音场景的默认秒数
# 节奏预设：douyin 抖音逐爻（语速 +10%、出声快、留白短）；classic 慢节奏古籍风（默认）
PACE = {
    "classic": {"rate": DEFAULT_RATE, "lead": DEFAULT_LEAD, "tail": DEFAULT_TAIL},
    "douyin": {"rate": "+10%", "lead": 10, "tail": 0.6},
}

from pronounce_data import BUILTIN_PRONOUNCE, spoken_text   # 读音表与校验脚本共用一份


def duration_of(path: str) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", path]
    )
    return float(out.decode().strip())


async def synth(text: str, voice: str, rate: str, out: str) -> None:
    """合成到临时文件，剪掉头尾静音，成功后才改名落盘。失败不留半截文件，否则下次会被当成缓存复用。
    edge-tts 的输出自带约 0.2 秒头静音和 0.5 秒尾静音，短句（四字爻辞）里占比很大：每场留白都比设计的长，
    字幕和出声错位。这里只保留 50 毫秒头、120 毫秒尾，读后的留白由 tail 参数统一控制。"""
    part = out + ".part"
    for attempt in range(1, 6):
        try:
            await edge_tts.Communicate(text, voice, rate=rate).save(part)
            if os.path.getsize(part) < 200:
                raise RuntimeError("audio too short")
            trimmed = part + ".trim.mp3"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", part, "-af",
                            "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,"
                            "areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.12,areverse",
                            "-c:a", "libmp3lame", "-b:a", "96k", trimmed], check=True)
            os.remove(part)
            os.replace(trimmed, out)
            return
        except Exception as e:  # edge-tts 偶发 NoAudioReceived，重试即可；某音色被下线时会连续失败
            if os.path.exists(part):
                os.remove(part)
            print(f"    attempt {attempt} failed ({e.__class__.__name__}: {str(e)[:60]}), retrying...")
            await asyncio.sleep(1.5 * attempt)
    raise RuntimeError(f"TTS failed: voice={voice} text={text[:12]}… —— 若连续多次只在这一音色上失败，说明该音色已不可用，换一个 voice / voiceName")


def synth_kokoro(text: str, voice: str, rate: str, out: str) -> None:
    """本地 Kokoro 合成（24kHz）。rate 形如 +10% / -8%，换算成语速倍率。首次运行会下载权重，需能访问 HF 镜像。"""
    import re as _re, numpy as np, soundfile as sf
    os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
    from kokoro import KPipeline
    global _kokoro_pipe
    try:
        pipe = _kokoro_pipe
    except NameError:
        pipe = _kokoro_pipe = KPipeline(lang_code="z", repo_id=KOKORO_REPO)
    m = _re.match(r"([+-])(\d+)%", rate or "+0%")
    speed = 1.0 + (1 if m.group(1) == "+" else -1) * int(m.group(2)) / 100 if m else 1.0
    audio = None
    for res in pipe(text, voice=voice, speed=speed):
        audio = res.audio; break
    if audio is None:
        raise RuntimeError(f"Kokoro 合成失败：voice={voice} text={text[:12]}…")
    part = out + ".part.wav"
    sf.write(part, audio.numpy() if hasattr(audio, "numpy") else np.asarray(audio), 24000)
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", part, "-b:a", "96k", out], check=True)
    os.remove(part)
    if os.path.getsize(out) < 200:
        raise RuntimeError("audio too short")


async def check_voices(voices: list[str]) -> int:
    """音色健康检查：各合成一句短的，报告可用与否，不写任何音频。返回不可用的个数。"""
    import tempfile
    bad = 0
    for v in voices:
        tmp = os.path.join(tempfile.gettempdir(), f"tts-check-{v}.mp3")
        try:
            await synth("潜龙勿用。", v, "+0%", tmp)
            print(f"OK    {v}")
        except RuntimeError:
            print(f"FAIL  {v}  —— 连续多次失败说明该音色已不可用，换 voice / voiceName")
            bad += 1
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
    return bad


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("content", nargs="?", default=None, help="content/epNNN.json")
    ap.add_argument("--engine", default=None, choices=ENGINES, help="配音引擎，默认 edge；kokoro 为本地离线备用")
    ap.add_argument("--check", action="store_true", help="只做音色健康检查，不生成配音：检查本集用到的所有音色，或 --voice 指定的音色")
    ap.add_argument("--voice", default=None)
    ap.add_argument("--rate", default=None)
    ap.add_argument("--force", action="store_true", help="无视缓存，全部重新合成")
    ap.add_argument("--no-validate", action="store_true", help="跳过校验（不建议）")
    args = ap.parse_args()

    global edge_tts
    import edge_tts  # 延迟导入：校验不过时不必依赖它

    if args.check:
        voices = set(([args.voice] if args.voice else []))
        if (args.engine or "edge") == "kokoro":
            bad = 0
            for v in sorted(voices or {"zm_009"}):
                try:
                    synth_kokoro("潜龙勿用。", v, "+0%", os.path.join(audio_dir, "_check.mp3")); print(f"OK    {v}（kokoro）")
                except Exception as e:
                    print(f"FAIL  {v}（kokoro）{e.__class__.__name__}"); bad += 1
            return 1 if bad else 0
        if args.content:
            ep0 = json.load(open(args.content, encoding="utf-8"))
            voices |= {ep0.get("voice") or DEFAULT_VOICE} | {sc.get("voiceName") for sc in ep0["scenes"] if sc.get("voiceName")}
        voices = voices or {DEFAULT_VOICE}
        return 1 if await check_voices(sorted(voices)) else 0
    if not args.content:
        ap.error("要么给 content/epNNN.json，要么用 --check")

    with open(args.content, encoding="utf-8") as f:
        ep = json.load(f)

    if not args.no_validate:
        errors, warnings = validate.check_episode(ep, os.path.basename(args.content))
        for w in warnings:
            print(f"WARN  {w}")
        for e in errors:
            print(f"ERROR {e}")
        if errors:
            print(f"校验未通过：{len(errors)} 个 ERROR，未生成配音。改好后重跑。")
            return 2

    ep_id = ep["id"]
    voice = args.voice or ep.get("voice") or DEFAULT_VOICE
    engine = args.engine or ep.get("engine") or "edge"
    if engine not in ENGINES:
        print(f"ERROR 未知 engine「{engine}」，可选 edge / kokoro"); return 2
    do_synth = synth_kokoro if engine == "kokoro" else synth
    pace = ep.get("pace", "classic")
    rate = args.rate or ep.get("rate") or PACE[pace]["rate"]
    if pace not in PACE:
        print(f"ERROR 未知 pace「{pace}」，可选 classic / douyin")
        return 2
    lead = int(ep.get("lead", PACE[pace]["lead"]))
    tail = float(ep.get("tail", PACE[pace]["tail"]))
    ep_pron = ep.get("pronounce") or {}

    audio_dir = os.path.join("public", "audio", ep_id)
    os.makedirs(audio_dir, exist_ok=True)

    total = 0
    fallbacks = 0
    for i, scene in enumerate(ep["scenes"], start=1):
        text = scene.get("voice")
        minlen = float(scene.get("min", DEFAULT_MIN))
        if not text:
            frames = int(round(minlen * FPS))
            print(f"{i:02d}: (no voice) -> {frames} frames")
        else:
            spoken = spoken_text(text, {**ep_pron, **(scene.get("pronounce") or {})})
            # 引文声部：场景里写 voiceName 就换人读这一句（指纹里带上音色，换了人会自动重配）
            v = scene.get("voiceName") or voice
            tag = hashlib.sha1(f"{spoken}|{v}|{rate}|{engine}|trim1".encode("utf-8")).hexdigest()[:10]   # trim1：头尾静音已剪，旧缓存作废
            mp3 = os.path.join(audio_dir, f"{i:02d}-{tag}.mp3")
            # 同一场景的旧指纹文件：文案已改，留着只会误导，清掉
            for stale in glob.glob(os.path.join(audio_dir, f"{i:02d}-*.mp3")) + glob.glob(os.path.join(audio_dir, f"{i:02d}.mp3")):
                if os.path.abspath(stale) != os.path.abspath(mp3):
                    os.remove(stale)
            if args.force or not os.path.exists(mp3):
                try:
                    if engine == "kokoro":
                        synth_kokoro(spoken, v, rate, mp3)
                    else:
                        await synth(spoken, v, rate, mp3)
                except RuntimeError:
                    if engine == "kokoro":
                        raise
                    fb = FALLBACK_VOICE.get(v) or next((x for x in FALLBACK_ORDER if x != v), None)
                    if not fb:
                        raise
                    print(f"WARN  {i:02d}: 音色 {v} 不可用，这一句改用备用音色 {fb}（已写入分镜 voiceFallback）")
                    tag = hashlib.sha1(f"{spoken}|{fb}|{rate}".encode("utf-8")).hexdigest()[:10]
                    mp3 = os.path.join(audio_dir, f"{i:02d}-{tag}.mp3")
                    await synth(spoken, fb, rate, mp3)
                    scene["voiceFallback"] = {"from": v, "to": fb}
                    fallbacks += 1
            d = duration_of(mp3)
            frames = int(round(max(minlen, d + lead / FPS + tail) * FPS))
            # 兜底：剧本里的 min 是作者估的，估长了就出现大段无声。实测后超过 MAX_DEAD 秒的场景自动收到「口播 + MAX_DEAD」，
            # 并告警让作者知道（校验器在配音前也会按字数提醒）。成片检查的上限是连续无声 3 秒，这里留出声前的等待。
            MAX_DEAD = 2.5 if pace == 'douyin' else 4.5      # 慢节奏长视频给画面留时间
            if frames / FPS - d > MAX_DEAD + 0.01:
                new_frames = int(round((d + lead / FPS + MAX_DEAD - lead / FPS) * FPS))
                print(f"WARN  第 {i + 1} 场（{scene.get('type')}）剧本 min {minlen:.1f} 秒，口播只有 {d:.1f} 秒；已自动收到 {new_frames / FPS:.1f} 秒（口播 + {MAX_DEAD} 秒），免得大段无声")
                frames = new_frames
            scene["voiceFile"] = f"audio/{ep_id}/{os.path.basename(mp3)}"
            scene["voiceDur"] = round(d, 3)
            # 无声 = 场景时长 − 发声时长（含出声前的 lead 和读后的留白）。超过 3 秒观众会划走，告警并记进分镜；
            # 修法是把剧本里该场的 min 改小（抖音节奏原文场 4–5 秒够用），校验器在配音前也会按字数提醒
            dead = round(frames / FPS - d, 2)
            scene["deadAir"] = dead
            if dead > 3.0:
                print(f"WARN  第 {i + 1} 场（{scene.get('type')}）无声 {dead:.1f} 秒：口播只有 {d:.1f} 秒，场景却撑了 {frames / FPS:.1f} 秒；把剧本里该场的 min 改小")
            print(f"{i:02d}: {d:.2f}s -> {frames} frames  {text[:18]}…")
        scene["frames"] = frames
        total += frames

    out_dir = os.path.join("src", "data", "episodes")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{ep_id}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({**ep, "lead": lead, "voice": voice, "rate": rate, "pace": pace, "engine": engine}, f, ensure_ascii=False, indent=2)

    print(f"total: {total} frames = {total / FPS:.1f}s  ->  {out_path}")
    if fallbacks:
        print(f"WARN  本集有 {fallbacks} 句用了备用音色（见分景的 voiceFallback）。主音色恢复后重跑本命令会自动换回；成片检查时请听一遍这几句。")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
