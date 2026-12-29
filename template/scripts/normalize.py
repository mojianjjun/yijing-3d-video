"""
响度归一：把成片的整体响度调到 -16 LUFS、真峰值 -1.5 dBTP（全季一致，抖音 / B 站通用）。
视频流原样复制，只重编码音频，几秒钟完成。原地覆盖，先写临时文件再替换。

用法（在项目根目录）：
  python scripts/normalize.py out/ep101.mp4
  python scripts/normalize.py out/ep101.mp4 --dry-run     # 只报告当前响度，不改文件
之后 scripts/check.py 会核对响度是否在范围内。
"""
import argparse, json, os, re, subprocess, sys, tempfile
TARGET_I, TARGET_TP, TARGET_LRA = -16.0, -1.5, 11.0

def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    return (p.stdout or "") + (p.stderr or "")

def measure(mp4):
    log = run(["ffmpeg", "-hide_banner", "-nostats", "-i", mp4, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"])
    tail = log[log.rfind("Summary:"):]
    i = re.findall(r"I:\s*(-?[0-9.]+)\s*LUFS", tail); p = re.findall(r"Peak:\s*(-?[0-9.]+)\s*dBFS", tail)
    return (float(i[-1]) if i else float("nan")), (float(p[-1]) if p else float("nan"))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("mp4"); ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(); mp4 = args.mp4
    lufs, tp = measure(mp4)
    print(f"当前：{lufs:.1f} LUFS，真峰值 {tp:.1f} dBTP")
    if args.dry_run: return 0
    if abs(lufs - TARGET_I) <= 0.5 and tp <= -1.0:
        print("已在目标范围内，不处理"); return 0
    # 两遍法：第一遍量出三个测量值，第二遍线性归一，比单遍的动态处理更稳
    log = run(["ffmpeg", "-hide_banner", "-nostats", "-i", mp4, "-vn", "-af",
               f"aformat=channel_layouts=stereo,loudnorm=I={TARGET_I}:TP={TARGET_TP}:LRA={TARGET_LRA}:print_format=json", "-f", "null", "-"])
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", log, re.S)
    if not m:
        print("第一遍测量失败，原始输出末尾：", log[-300:]); return 2
    d = json.loads(m.group(0))
    tmp = mp4 + ".norm.mp4"
    af = (f"aformat=channel_layouts=stereo,loudnorm=I={TARGET_I}:TP={TARGET_TP}:LRA={TARGET_LRA}"
          f":measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}"
          f":measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true")
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", mp4, "-map", "0:v:0", "-map", "0:a:0", "-c:v", "copy", "-af", af,
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", tmp], capture_output=True, text=True)
    if r.returncode != 0:
        print("归一失败：", r.stderr[-400:]); 
        if os.path.exists(tmp): os.remove(tmp)
        return 2
    os.replace(tmp, mp4)
    lufs2, tp2 = measure(mp4)
    print(f"完成：{lufs2:.1f} LUFS，真峰值 {tp2:.1f} dBTP（目标 {TARGET_I:g} LUFS / {TARGET_TP:g} dBTP）")
    return 0

if __name__ == "__main__":
    sys.exit(main())
