#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""flow —— 数字人口播流水线的本地入口。

把"建期、查进度、跑 lint、核验成片"四个重复动作收成一个命令。
不联网、不抓数据、不碰平台账号，只操作本地文件。

首次使用：
    python3 flow.py init --vault "/你的/素材库" --episodes-dir "/你的/工程目录/episodes"

日常：
    python3 flow.py new 3 "六步流水线"
    python3 flow.py status 3
    python3 flow.py lint 稿子.md
    python3 flow.py check 成片.mp4 --at 0.5,12.4,26
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONF = HERE / ".flow" / "config.json"

ASSETS = [
    ("script", "口播稿", "script", (".md", ".txt")),
    ("deck", "分镜 HTML", "deck", (".html",)),
    ("frames", "背景静帧", "frames", (".png",)),
    ("voice", "口播原片", "voice", (".mp4", ".mov", ".wav", ".mp3", ".m4a")),
    ("video", "成片", "final", (".mp4", ".mov")),
    ("cover", "封面", "final", ("cover",)),
    ("check", "核验抽帧", "frames_check", (".png",)),
]


def find_ffmpeg():
    """优先级：环境变量 FFMPEG_PATH > 配置文件 > PATH 里的 ffmpeg。"""
    env = os.environ.get("FFMPEG_PATH", "").strip()
    if env and Path(env).exists():
        return env
    if CONF.exists():
        try:
            saved = json.loads(CONF.read_text(encoding="utf-8")).get("ffmpeg", "")
            if saved and Path(saved).exists():
                return saved
        except Exception:
            pass
    return shutil.which("ffmpeg") or ""


def load_conf():
    if not CONF.exists():
        sys.exit("[error] 还没初始化。先跑：python3 flow.py init --vault \"素材库路径\"")
    return json.loads(CONF.read_text(encoding="utf-8"))


def episodes_root(conf):
    return Path(conf.get("episodes_dir") or (Path(conf["vault"]) / "episodes"))


def find_episode(no):
    root = episodes_root(load_conf())
    hits = sorted(list(root.glob("*第%02d期*" % int(no))) +
                  list(root.glob("*第%d期*" % int(no))))
    if not hits:
        sys.exit("[error] 找不到第 %s 期，先跑 flow.py new" % no)
    return hits[0]


def cmd_init(args):
    vault = Path(args.vault).expanduser().resolve()
    if not vault.is_dir():
        sys.exit("[error] 目录不存在：%s" % vault)
    ep_dir = Path(args.episodes_dir).expanduser().resolve() if args.episodes_dir else vault / "episodes"
    ep_dir.mkdir(parents=True, exist_ok=True)
    CONF.parent.mkdir(parents=True, exist_ok=True)
    CONF.write_text(json.dumps({
        "vault": str(vault),
        "episodes_dir": str(ep_dir),
        "ffmpeg": find_ffmpeg(),
        "canvas": "1920x1080",
        "max_duration": 45,
        "created": date.today().isoformat(),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[ok] 已初始化")
    print("     素材库：%s" % vault)
    print("     期目录：%s" % ep_dir)
    print("     ffmpeg：%s" % (find_ffmpeg() or "未找到（抽帧会跳过）"))


def slugify(topic, limit=16):
    s = re.sub(r"[^\w\u4e00-\u9fff]+", "", topic)
    return s[:limit] or "未命名"


def cmd_new(args):
    conf = load_conf()
    root = episodes_root(conf)
    d = root / ("%s_第%02d期_%s" % (date.today().strftime("%Y%m%d"),
                                    int(args.no), args.slug or slugify(args.topic)))
    if d.exists():
        sys.exit("[error] 已存在：%s" % d)
    for sub in ("script", "deck", "frames", "voice", "final", "frames_check"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    (d / "manifest.json").write_text(json.dumps({
        "no": int(args.no),
        "topic": args.topic,
        "date": date.today().isoformat(),
        "stage": "选题",
        "score": {"rule": None, "gut": None},
        "changed_shots": [],
        "shots": 6,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    (d / "script" / "口播稿.md").write_text(
        "# 第%d期 %s\n\n## 钩子\n\n## 痛点\n\n## 路径\n\n## 差异\n\n## 收尾\n" %
        (int(args.no), args.topic), encoding="utf-8")
    print("[ok] 已建期：%s" % d)
    print("     口播稿骨架已生成，直接填内容；目标 120–180 字，30–40 秒")


def scan(ep):
    found = {}
    for key, label, sub, exts in ASSETS:
        p = ep / sub
        if not p.is_dir():
            found[key] = None
            continue
        files = [f for f in p.iterdir()
                 if ("cover" in f.name.lower() if key == "cover" else f.suffix.lower() in exts)]
        found[key] = files[0] if files else None
    return found


def cmd_status(args):
    ep = find_episode(args.no)
    m = json.loads((ep / "manifest.json").read_text(encoding="utf-8"))
    found = scan(ep)
    conf = load_conf()

    print("=" * 58)
    print("第%02d期  %s" % (m["no"], m["topic"]))
    print("阶段：%s    期号日期：%s" % (m["stage"], m["date"]))
    print("=" * 58)
    for key, label, _, _ in ASSETS:
        print("[%s] %-8s %s" % ("V" if found[key] else " ", label,
                                found[key].name if found[key] else "—"))
    print("-" * 58)
    ok = sum(1 for k, _, _, _ in ASSETS if found[k])
    print("物料完成度：%d / %d" % (ok, len(ASSETS)))
    missing = [label for k, label, _, _ in ASSETS if not found[k]]
    if missing:
        print("缺：%s" % "、".join(missing))
        if "口播原片" in missing:
            print("提示：口播原片按定稿稿子用 TTS 生成，再来合成")
    else:
        print("物料齐了，交付前跑：flow.py check <成片> --at 0.5,<切换点>")

    if m.get("changed_shots"):
        print("本期改动拍：%s" % "、".join(str(x) for x in m["changed_shots"]))
    print("素材库：%s" % conf["vault"])
    print("工程目录：%s" % ep)


def cmd_lint(args):
    r = subprocess.run([sys.executable, str(HERE / "scripts" / "lint_script.py"),
                        str(Path(args.path).expanduser())])
    sys.exit(r.returncode)


def media_info(path, ffmpeg):
    """优先 ffprobe，没有就用 ffmpeg -i 的 stderr 解析。"""
    fp = shutil.which("ffprobe")
    if fp:
        out = subprocess.run([fp, "-v", "quiet", "-print_format", "json",
                              "-show_format", "-show_streams", str(path)],
                             capture_output=True, text=True)
        if out.returncode == 0:
            info = json.loads(out.stdout)
            v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), {})
            return {"duration": float(info.get("format", {}).get("duration", 0)),
                    "width": v.get("width"), "height": v.get("height"),
                    "fps": v.get("r_frame_rate", "?"), "source": "ffprobe"}

    if not ffmpeg:
        return None
    out = subprocess.run([ffmpeg, "-i", str(path)], capture_output=True, text=True)
    err = out.stderr
    d = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.?\d*)", err)
    v = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", err)
    f = re.search(r"([\d.]+)\s*fps", err)
    if not d:
        return None
    dur = int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3))
    return {"duration": dur,
            "width": int(v.group(1)) if v else None,
            "height": int(v.group(2)) if v else None,
            "fps": (f.group(1) + "fps") if f else "?", "source": "ffmpeg -i"}


def cmd_check(args):
    video = Path(args.video).expanduser()
    if not video.exists():
        sys.exit("[error] 文件不存在：%s" % video)
    conf = load_conf()
    ffmpeg = conf.get("ffmpeg") or find_ffmpeg()
    info = media_info(video, ffmpeg)
    if not info:
        print("[warn] 读不到媒体信息（ffmpeg 未找到或文件损坏），跳过校验")
        return

    print("=" * 58)
    print("文件：%s" % video.name)
    print("时长：%.2f 秒   %s×%s   %s   [%s]"
          % (info["duration"], info["width"], info["height"], info["fps"], info["source"]))
    print("=" * 58)

    dur = info["duration"]
    if dur > 90:
        print(f"[warn] {dur:.1f}s 偏长，考虑拆期")
    elif dur > 45:
        print(f"[warn] {dur:.1f}s，第 1 期 73s 仍拿到人均 29s；时长不是判据，看人均观看占比")
    else:
        print(f"[PASS] 时长 {dur:.1f}s")
    print("[note] 真正的判据：人均观看时长 / 总时长 ≥ 35%（第 1 期 40%，第 2 期 17%）")

    if (info["width"], info["height"]) == (1920, 1080):
        print("[PASS] 分辨率 1920×1080")
    else:
        print("[FAIL] 分辨率 %s×%s，应为 1920×1080" % (info["width"], info["height"]))

    if not (args.at or "").strip():
        print("-" * 58)
        print("抽帧：flow.py check <成片> --at 0.5,<各拍切换点>,<结尾>")
        return
    if not ffmpeg:
        print("[warn] 没找到 ffmpeg，跳过抽帧")
        return
    outdir = video.parent / "frames_check"
    outdir.mkdir(exist_ok=True)
    for t in [x.strip() for x in args.at.split(",") if x.strip()]:
        png = outdir / ("t%s.png" % t.replace(".", "_"))
        subprocess.run([ffmpeg, "-y", "-v", "quiet", "-ss", t, "-i", str(video),
                        "-frames:v", "1", str(png)], check=False)
        print("[%s] 抽帧 %ss → %s" % ("ok" if png.exists() else "fail", t, png.name))
    print("抽帧目录：%s" % outdir)


def main():
    ap = argparse.ArgumentParser(prog="flow")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="绑定素材库与工程目录")
    p.add_argument("--vault", required=True)
    p.add_argument("--episodes-dir", default=None)
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("new", help="新建一期")
    p.add_argument("no", type=int)
    p.add_argument("topic")
    p.add_argument("--slug", default=None)
    p.set_defaults(func=cmd_new)

    p = sub.add_parser("status", help="看本期物料进度")
    p.add_argument("no", type=int)
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("lint", help="跑口播稿检查")
    p.add_argument("path")
    p.set_defaults(func=cmd_lint)

    p = sub.add_parser("check", help="成片时长、分辨率与抽帧核验")
    p.add_argument("video")
    p.add_argument("--at", default="")
    p.set_defaults(func=cmd_check)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
