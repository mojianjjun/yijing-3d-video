"""
成片检查：渲染后一条命令验完，并出一张静帧联系表。

用法（在项目根目录）：
  python scripts/check.py out/ep001.mp4
  python scripts/check.py out/ep001.mp4 --episode src/data/episodes/ep001.json --max-still 2.0

检查项（任一不过则退出码 2）：
  1. 时长 = 各场景 frames 之和 ÷ 30，误差 ≤ 0.2 秒
  2. 分辨率 1080×1920（横屏版用 --size 1920x1080）
  3. 有音轨
  4. 最长静止画面 ≤ --max-still 秒（默认 2.0，与黄帝内经季的 G2 同口径）
  5. 安全区（抖音节奏）：每个场景正中一帧，顶部 / 底部 / 左右遮挡区里不得有内容像素。
     遮挡区数值读 src/data/platform.json，与渲染层同一份；页面装饰边框线不计。看图用 tools/safe_preview.py
  6. 响度：整体响度 -16 LUFS ± 1.5，真峰值 ≤ -1.0 dBTP（全季一致；没归一的跑 scripts/normalize.py）
  7. 无声：最长连续无声，抖音节奏 ≤ 3.0 秒、慢节奏 ≤ 5.0 秒（--max-silence）。大段无声是剧本里场景 min 撑得太长，改小即可
产物：
  out/<id>.sheet.jpg   每个场景取正中一帧，拼成一张联系表，渲完先看这张
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys

try:
    import numpy as np
    from PIL import Image
except ImportError:
    np = None

FPS = 30
# 静止检测的噪声容差。0.001 是 ffmpeg 的默认值：缓慢推近（每秒放大约 3–5%）不会被误判，
# 而真正定住的画面（每帧变化不到 0.1%）会被抓到。不要调高，否则轻微运动会被当成静止。
FREEZE_NOISE = 0.001


def freeze_segments(mp4: str, min_len: float) -> list[float]:
    """返回每段静止画面的时长（秒）。持续到片尾、没有结束时间的静止也算进去。"""
    log = run(["ffmpeg", "-hide_banner", "-nostats", "-i", mp4, "-an", "-vf",
               f"freezedetect=n={FREEZE_NOISE}:d={min_len}", "-f", "null", "-"])
    starts = [float(x) for x in re.findall(r"freeze_start:\s*([0-9.]+)", log)]
    durations = [float(x) for x in re.findall(r"freeze_duration:\s*([0-9.]+)", log)]
    if len(starts) > len(durations):  # 最后一段一直静止到视频结束
        durations.append(duration_of(mp4) - starts[-1])
    return durations


def duration_of(mp4: str) -> float:
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4]
    ).decode().strip())


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    return (p.stdout or "") + (p.stderr or "")


def safe_zone_report(png_dir: str, mids: list[int], mp4: str) -> dict:
    """每个场景正中一帧，各遮挡区里的内容像素占比（最大值）。内容 = 与该区域底色差很多的像素；页面边框细线不算。"""
    import tempfile
    plat = json.load(open(os.path.join("src", "data", "platform.json"), encoding="utf-8"))["douyin"]["safe"]
    T, B, L, R = plat["top"], plat["bottom"], plat["left"], plat["right"]
    W, H = 1080, 1920
    zones = {"顶部": (0, 0, W, T), "底部": (0, H - B, W, H), "左侧": (0, T, L, H - B), "右侧": (W - R, T, W, H - B)}
    try:
        import numpy as np
        from PIL import Image
    except ImportError:
        return {}
    worst = {k: 0.0 for k in zones}
    for n, f in enumerate(mids):
        out = os.path.join(png_dir, f"{n}.png")
        run(["ffmpeg", "-y", "-v", "error", "-i", mp4, "-vf", f"select='eq(n\\,{f})'", "-frames:v", "1", out])
        if not os.path.exists(out):
            continue
        a = np.asarray(Image.open(out).convert("RGB"), dtype=np.int16)
        for k, (x0, y0, x1, y1) in zones.items():
            z = a[y0:y1, x0:x1]
            bg = np.median(z.reshape(-1, 3), axis=0)
            ink = np.abs(z - bg).max(axis=2) > 60
            for c in (40, 52):                      # 页面双线边框，装饰性
                ink[max(0, c - y0 - 4):max(0, c - y0 + 5), :] = False
                ink[max(0, y1 - y0 - c - 5):max(0, y1 - y0 - c + 4), :] = False
                ink[:, max(0, c - x0 - 4):max(0, c - x0 + 5)] = False
                ink[:, max(0, x1 - x0 - c - 5):max(0, x1 - x0 - c + 4)] = False
            worst[k] = max(worst[k], float(ink.mean()))
    return worst


def loudness(mp4: str) -> tuple[float, float]:
    """整体响度（LUFS）和真峰值（dBTP），用 ffmpeg 的 ebur128 滤镜。"""
    log = run(["ffmpeg", "-hide_banner", "-nostats", "-i", mp4, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"])
    tail = log[log.rfind("Summary:"):] if "Summary:" in log else log
    m_i = re.findall(r"I:\s*(-?[0-9.]+)\s*LUFS", tail)
    m_p = re.findall(r"Peak:\s*(-?[0-9.]+)\s*dBFS", tail)
    return (float(m_i[-1]) if m_i else float("nan")), (float(m_p[-1]) if m_p else float("nan"))


def probe(path: str) -> dict:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration:stream=codec_type,codec_name,width,height", "-of", "json", path]
    ).decode()
    return json.loads(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mp4")
    ap.add_argument("--episode", default=None, help="src/data/episodes/<id>.json，默认按文件名找")
    ap.add_argument("--max-still", type=float, default=2.0)
    ap.add_argument("--size", default="1080x1920")
    ap.add_argument("--skip-freeze", action="store_true", help="跳过静止检测（较慢，约需成片时长的 1–2 倍）")
    ap.add_argument("--skip-safe", action="store_true", help="跳过安全区检查")
    ap.add_argument("--skip-loud", action="store_true", help="跳过响度检查")
    ap.add_argument("--max-silence", type=float, default=None, help="最长连续无声秒数上限；默认抖音 3.0、慢节奏 5.0")
    ap.add_argument("--skip-silence", action="store_true", help="跳过无声检查")
    args = ap.parse_args()

    mp4 = args.mp4
    if not os.path.exists(mp4):
        print(f"找不到成片: {mp4}")
        return 2
    vid = os.path.splitext(os.path.basename(mp4))[0]
    episode = args.episode or os.path.join("src", "data", "episodes", f"{vid}.json")
    fails: list[str] = []

    info = probe(mp4)
    streams = info.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), {})
    a = next((s for s in streams if s.get("codec_type") == "audio"), None)
    duration = float(info["format"]["duration"])

    # 1. 时长
    if os.path.exists(episode):
        ep = json.load(open(episode, encoding="utf-8"))
        frames = [s["frames"] for s in ep["scenes"]]
        expect = sum(frames) / FPS
        starts = [sum(frames[:i]) for i in range(len(frames))]
        mids = [s + f // 2 for s, f in zip(starts, frames)]
        if abs(duration - expect) > 0.2:
            fails.append(f"时长 {duration:.2f}s，按分镜应为 {expect:.2f}s（差 {duration - expect:+.2f}s）")
        else:
            print(f"时长   {duration:.2f}s  = {sum(frames)} 帧 ÷ {FPS}   OK")
    else:
        mids = []
        print(f"时长   {duration:.2f}s（没找到 {episode}，未与分镜核对）")

    # 2. 分辨率
    w, h = args.size.split("x")
    if v.get("width") != int(w) or v.get("height") != int(h):
        fails.append(f"分辨率 {v.get('width')}x{v.get('height')}，应为 {args.size}")
    else:
        print(f"分辨率 {v['width']}x{v['height']}   OK")

    # 3. 音轨
    if a is None:
        fails.append("没有音轨")
    else:
        print(f"音轨   {a.get('codec_name')}   OK")

    # 4. 最长静止
    if not args.skip_freeze:
        stills = freeze_segments(mp4, min(0.5, args.max_still))
        longest = max(stills) if stills else 0.0
        verdict = "OK" if longest <= args.max_still else "FAIL"
        print(f"静止   最长 {longest:.2f}s（上限 {args.max_still:.1f}s，共 {len(stills)} 段）   {verdict}")
        if longest > args.max_still:
            fails.append(f"最长静止 {longest:.2f}s，超过 {args.max_still:.1f}s")

    # 5. 安全区（只对抖音节奏；慢节奏长视频的播放器不叠界面）
    pace = ep.get("pace", "classic") if os.path.exists(episode) else None
    if args.skip_safe or not mids or pace != "douyin":
        if pace == "douyin":
            print("安全区 跳过")
    else:
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            worst = safe_zone_report(td, mids, mp4)
        if worst:
            w = max(worst.values())
            verdict = "OK" if w <= 0.003 else "FAIL"
            print("安全区 " + "  ".join(f"{k} {v:.2%}" for k, v in worst.items()) + f"   {verdict}")
            if w > 0.003:
                fails.append(f"有内容落在抖音界面遮挡区（最大 {w:.2%}），字幕 / 印章 / 文字会被挡住；用 tools/safe_preview.py 看图")

    # 6. 响度
    if args.skip_loud or a is None:
        if a is not None:
            print("响度   跳过")
    else:
        lufs, tp = loudness(mp4)
        ok = abs(lufs - (-16.0)) <= 1.5 and tp <= -1.0
        verdict = "OK" if ok else "FAIL"
        print(f"响度   {lufs:.1f} LUFS（目标 -16 ± 1.5），真峰值 {tp:.1f} dBTP（上限 -1.0）   {verdict}")
        if not ok:
            fails.append(f"响度 {lufs:.1f} LUFS / 峰值 {tp:.1f} dBTP 不在范围内，全季要一致：python scripts/normalize.py {mp4}")

    # 7. 最长连续无声（-45 dB 以下、持续 1 秒以上算无声段）
    if args.skip_silence or a is None:
        if a is not None:
            print("无声   跳过")
    else:
        log = run(["ffmpeg", "-hide_banner", "-nostats", "-i", mp4, "-vn", "-af", f"silencedetect=n=-45dB:d=1.0", "-f", "null", "-"])
        durs = [float(x) for x in re.findall(r"silence_duration:\s*([0-9.]+)", log)]
        limit = args.max_silence if args.max_silence is not None else (3.0 if pace == "douyin" else 5.0)
        longest = max(durs) if durs else 0.0
        verdict = "OK" if longest <= limit else "FAIL"
        print(f"无声   最长连续 {longest:.2f}s（上限 {limit:.1f}s，≥1s 的无声段 {len(durs)} 段）   {verdict}")
        if longest > limit:
            fails.append(f"最长连续无声 {longest:.2f}s，超过 {limit:.1f}s；把剧本里对应场景的 min 改小后重出")

    # 联系表
    if mids:
        os.makedirs(os.path.dirname(os.path.abspath(mp4)), exist_ok=True)
        sheet = os.path.join(os.path.dirname(os.path.abspath(mp4)), f"{vid}.sheet.jpg")
        cols = min(4, len(mids))
        rows = math.ceil(len(mids) / cols)
        select = "+".join(f"eq(n\\,{f})" for f in mids)
        log = run(["ffmpeg", "-y", "-v", "error", "-i", mp4, "-vf",
                   f"select='{select}',scale=324:576,tile={cols}x{rows}", "-frames:v", "1", "-q:v", "3", sheet])
        if os.path.exists(sheet):
            print(f"联系表 {sheet}   每格一个场景的正中一帧")
        else:
            print(f"联系表生成失败：{log.strip()[-300:]}")

    if fails:
        for f in fails:
            print(f"FAIL   {f}")
        return 2
    print("全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
