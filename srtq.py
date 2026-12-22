#!/usr/bin/env python3
"""srtq - inspect, shift, and convert SubRip (.srt) subtitle files.

Pure Python standard library. Commands:
  srtq stats FILE              cue count, runtime, reading-speed stats
  srtq shift FILE +1.5         shift every cue by seconds (may be negative)
  srtq text FILE               plain transcript, one cue per line
  srtq vtt FILE                convert to WebVTT on stdout
"""
import argparse
import re
import sys
from dataclasses import dataclass

TIME_RE = re.compile(
    r"(\d+):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d+):(\d{2}):(\d{2})[,.](\d{3})"
)
TAG_RE = re.compile(r"<[^>]+>|\{[^}]+\}")


@dataclass
class Cue:
    start: float  # seconds
    end: float
    text: str


def parse(text):
    """Parse SRT content into a list of Cue, skipping malformed blocks."""
    cues = []
    blocks = re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip())
    for block in blocks:
        lines = [ln for ln in block.split("\n") if ln.strip()]
        if not lines:
            continue
        timing = None
        body_start = 0
        for i, line in enumerate(lines[:2]):
            m = TIME_RE.search(line)
            if m:
                timing = m
                body_start = i + 1
                break
        if timing is None:
            continue
        g = [int(x) for x in timing.groups()]
        start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        body = "\n".join(lines[body_start:]).strip()
        if end > start and body:
            cues.append(Cue(start, end, body))
    return cues


def fmt(seconds, sep=","):
    seconds = max(0.0, seconds)
    ms = round((seconds - int(seconds)) * 1000)
    total = int(seconds)
    if ms == 1000:
        total += 1
        ms = 0
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def render_srt(cues):
    out = []
    for i, cue in enumerate(cues, 1):
        out.append(f"{i}\n{fmt(cue.start)} --> {fmt(cue.end)}\n{cue.text}\n")
    return "\n".join(out)


def render_vtt(cues):
    out = ["WEBVTT\n"]
    for cue in cues:
        out.append(f"{fmt(cue.start, '.')} --> {fmt(cue.end, '.')}\n{cue.text}\n")
    return "\n".join(out)


def plain_text(cues):
    lines = []
    for cue in cues:
        clean = TAG_RE.sub("", cue.text).replace("\n", " ").strip()
        clean = re.sub(r"\s+", " ", clean)
        if clean:
            lines.append(clean)
    return "\n".join(lines)


def shift(cues, delta):
    """Shift all cues; cues pushed entirely before zero are dropped."""
    shifted = []
    for cue in cues:
        start, end = cue.start + delta, cue.end + delta
        if end <= 0:
            continue
        shifted.append(Cue(max(0.0, start), end, cue.text))
    return shifted


def stats(cues):
    if not cues:
        return {"cues": 0}
    durations = [c.end - c.start for c in cues]
    chars = [len(TAG_RE.sub("", c.text).replace("\n", " ")) for c in cues]
    cps = [ch / d for ch, d in zip(chars, durations) if d > 0]
    gaps = [cues[i + 1].start - cues[i].end for i in range(len(cues) - 1)]
    overlaps = sum(1 for g in gaps if g < 0)
    fast = sum(1 for v in cps if v > 20)  # >20 chars/sec is hard to read
    return {
        "cues": len(cues),
        "runtime_s": round(cues[-1].end, 3),
        "total_dialogue_s": round(sum(durations), 3),
        "avg_cue_s": round(sum(durations) / len(durations), 3),
        "avg_chars_per_sec": round(sum(cps) / len(cps), 2) if cps else 0,
        "max_chars_per_sec": round(max(cps), 2) if cps else 0,
        "fast_cues_over_20cps": fast,
        "overlapping_cues": overlaps,
        "words": sum(len(TAG_RE.sub("", c.text).split()) for c in cues),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(prog="srtq", description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("stats", "text", "vtt"):
        sub.add_parser(name).add_argument("file")
    p_shift = sub.add_parser("shift")
    p_shift.add_argument("file")
    p_shift.add_argument("seconds", type=float, help="e.g. +1.5 or -0.75")
    args = parser.parse_args(argv)

    try:
        with open(args.file, encoding="utf-8-sig") as fh:
            cues = parse(fh.read())
    except OSError as exc:
        print(f"srtq: {exc}", file=sys.stderr)
        return 1
    if not cues:
        print("srtq: no valid cues found", file=sys.stderr)
        return 1

    if args.cmd == "stats":
        for key, value in stats(cues).items():
            print(f"{key}: {value}")
    elif args.cmd == "text":
        print(plain_text(cues))
    elif args.cmd == "vtt":
        print(render_vtt(cues))
    elif args.cmd == "shift":
        print(render_srt(shift(cues, args.seconds)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
