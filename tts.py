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

# 内置读音替身：只收易经语境下读法固定、且语音引擎常读错的词。
# 左边匹配口播原文（简体），右边只送进配音引擎；字幕始终显示原字。
# 卦名里的多音字都带上下文（如「否卦」「观卦」），避免误伤「是否」「观察」这类常用词。
BUILTIN_PRONOUNCE: list[tuple[str, str]] = [
    # —— 卦名 ——
    (r"否卦", "痞卦"), (r"天地否", "天地痞"), (r"否之匪人", "痞之匪人"), (r"大人否", "大人痞"),
    (r"休否", "休痞"), (r"倾否", "倾痞"), (r"先否后喜", "先痞后喜"), (r"否臧", "痞臧"),
    (r"屯(?![兵垦驻粮子积])", "谆"),  # 卦名读 zhūn；只放过屯兵、屯垦、屯驻、屯粮、屯子、屯积
    (r"观卦", "灌卦"), (r"风地观", "风地灌"), (r"童观", "童灌"), (r"窥观", "窥灌"),
    (r"观我生", "灌我生"), (r"观其生", "灌其生"), (r"观国之光", "灌国之光"), (r"观颐", "灌颐"),
    (r"剥卦", "波卦"), (r"山地剥", "山地波"), (r"剥床", "波床"), (r"剥之", "波之"), (r"剥庐", "波庐"),
    (r"解卦", "谢卦"), (r"雷水解", "雷水谢"),
    (r"贲卦", "毕卦"), (r"贲其", "毕其"), (r"白贲", "白毕"),
    (r"巽卦", "训卦"), (r"巽为风", "训为风"),
    (r"姤", "构"), (r"夬", "怪"), (r"遯", "盾"), (r"遁卦", "盾卦"), (r"睽", "奎"), (r"蹇", "简"),
    (r"噬嗑", "是克"), (r"彖", "团"),
    # —— 经文里的字 ——
    (r"爻", "摇"),
    (r"柅", "你"), (r"羸", "雷"), (r"臲卼", "聂误"), (r"褫", "尺"), (r"鞶带", "盘带"),
    (r"虩虩", "细细"), (r"匕鬯", "匕唱"), (r"眚", "省"), (r"曳", "夜"), (r"劓", "意"), (r"刖", "越"),
    (r"茀", "弗"), (r"袽", "如"), (r"禴", "越"), (r"夤", "银"), (r"盱", "虚"), (r"撝", "挥"),
    (r"戔戔", "间间"), (r"刲", "亏"), (r"耋", "叠"), (r"嗃嗃", "赫赫"), (r"邅", "沾"), (r"筮", "是"),
    (r"咥", "叠"), (r"跛", "簸"), (r"眇", "秒"), (r"愬", "素"), (r"颙", "庸"), (r"盥", "贯"),
    (r"屦", "句"), (r"胏", "子"), (r"皤", "婆"), (r"鼫鼠", "石鼠"), (r"拯", "整"), (r"葛藟", "葛垒"),
    (r"雉膏", "志膏"), (r"餗", "速"), (r"渥", "握"), (r"铉", "炫"), (r"躋", "挤"), (r"矍矍", "决决"),
    (r"艮其腓", "艮其肥"), (r"咸其腓", "咸其肥"), (r"衎衎", "看看"), (r"桷", "决"), (r"愆期", "迁期"),
    (r"袂", "妹"), (r"蔀", "部"), (r"沬", "昧"), (r"闃", "去"), (r"妣", "比"), (r"戕", "枪"),
    (r"汔", "迄"), (r"繘", "橘"), (r"祇悔", "其悔"), (r"祗既平", "之既平"), (r"摧如", "催如"),
    (r"鼫", "石"), (r"蹢躅", "直竹"), (r"次且", "资居"), (r"圉", "语"), (r"臲", "聂"), (r"卼", "误"),
]


def duration_of(path: str) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", path]
    )
    return float(out.decode().strip())


def spoken_text(text: str, custom: dict | None = None) -> str:
    """口播原文 -> 只给配音引擎读的文本。先过内置表，再过本集自定义表。"""
    out = text
    for pat, rep in BUILTIN_PRONOUNCE:
        out = re.sub(pat, rep, out)
    for src, rep in (custom or {}).items():
        out = out.replace(src, rep)
    return out


async def synth(text: str, voice: str, rate: str, out: str) -> None:
    """合成到临时文件，成功后才改名落盘。失败不留半截文件，否则下次会被当成缓存复用。"""
    part = out + ".part"
    for attempt in range(1, 6):
        try:
            await edge_tts.Communicate(text, voice, rate=rate).save(part)
            if os.path.getsize(part) < 200:
                raise RuntimeError("audio too short")
            os.replace(part, out)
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
            tag = hashlib.sha1(f"{spoken}|{v}|{rate}|{engine}".encode("utf-8")).hexdigest()[:10]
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
            scene["voiceFile"] = f"audio/{ep_id}/{os.path.basename(mp3)}"
            scene["voiceDur"] = round(d, 3)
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
