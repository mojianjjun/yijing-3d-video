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
