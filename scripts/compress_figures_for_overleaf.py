#!/usr/bin/env python3
"""
Compress/resize ALL figures for Overleaf (avoids timeout).
Creates outputs/overleaf/ with smaller PNGs (phase4, phase5, phase6, phase7).
Usage: python scripts/compress_figures_for_overleaf.py
"""
from pathlib import Path
import sys

try:
    from PIL import Image
except ImportError:
    print("Install Pillow: pip install Pillow")
    sys.exit(1)

BASE = Path(__file__).resolve().parent.parent
SRC = BASE / "outputs"
OUT = BASE / "outputs" / "overleaf"

PHASES = ["phase4", "phase5", "phase6", "phase7"]
MAX_WIDTH = 1200  # px; reduce if Overleaf still times out


def main():
    # Collect all PNGs in phase4,5,6,7 (including subdirs)
    figures = []
    for phase in PHASES:
        phase_dir = SRC / phase
        if not phase_dir.exists():
            continue
        for p in phase_dir.rglob("*.png"):
            rel = p.relative_to(SRC)
            figures.append(rel)

    if not figures:
        print("No PNG files found in outputs/phase4,5,6,7")
        return

    OUT.mkdir(parents=True, exist_ok=True)
    total_before = 0
    total_after = 0

    for rel in sorted(figures):
        src_path = SRC / rel
        out_path = OUT / rel
        out_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            img = Image.open(src_path)
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")
            w, h = img.size
            total_before += src_path.stat().st_size

            if w > MAX_WIDTH:
                ratio = MAX_WIDTH / w
                new_h = int(h * ratio)
                img = img.resize((MAX_WIDTH, new_h), Image.Resampling.LANCZOS)
            img.save(out_path, "PNG", optimize=True)
            total_after += out_path.stat().st_size
            print(f"  {rel}: {src_path.stat().st_size/1024:.0f} KB -> {out_path.stat().st_size/1024:.0f} KB")
        except Exception as e:
            print(f"  SKIP {rel}: {e}")

    print(f"\nTotal: {total_before/1024/1024:.1f} MB -> {total_after/1024/1024:.1f} MB")
    print(f"Saved to: {OUT}")


if __name__ == "__main__":
    main()
