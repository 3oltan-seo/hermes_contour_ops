#!/usr/bin/env python3
"""Пиксельный QA сгенерированного PNG без vision-инструмента.

Проверяет: открываемость (PIL verify), ink bbox в пределах листа, центр масс
чернил ≈ центр листа (или --expect-center), доля бумаги ≥ порога.

Дополнительные проверки:
  --color-check  — есть цветовое пятно: не-тёмные пиксели с насыщенностью
                   max-min > порога (--color-sat, дефолт 20; минимум
                   --color-min пикселей, дефолт 50)
  --gear-teeth   — зубья gear читаются на превью 200px: переходы свет/тень
                   по окружности 0.86R от центра (≥16 переходов = ≥8 зубьев)

Использование:
  qa_pixels.py <png> [--expect-center 512 512] [--paper-threshold 0.9]
                [--color-check] [--gear-teeth] [--step 4]

Exit 0 = все проверки прошли. Примеры:
  qa_pixels.py <images-dir>/xxx.png --color-check
  qa_pixels.py gear.png --gear-teeth --color-check --expect-center 512 512
"""
import argparse
import math
import sys
from pathlib import Path

from PIL import Image


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("png", type=Path)
    ap.add_argument("--expect-center", nargs=2, type=int, default=None,
                    help="ожидаемый центр чернил (x y), напр. 512 512")
    ap.add_argument("--paper-threshold", type=float, default=0.9,
                    help="мин. доля фона-бумаги (0..1)")
    ap.add_argument("--step", type=int, default=4, help="шаг сэмплирования")
    ap.add_argument("--color-check", action="store_true",
                    help="проверить наличие цветового пятна (критерий v2)")
    ap.add_argument("--color-sat", type=int, default=20,
                    help="порог насыщенности max-min для цветного пикселя")
    ap.add_argument("--color-min", type=int, default=50,
                    help="мин. число цветных пикселей = пятно есть")
    ap.add_argument("--gear-teeth", action="store_true",
                    help="проверить зубья gear на превью 200px (критерий v2)")
    args = ap.parse_args()

    fails = []

    def check(name, cond, detail=""):
        print(("PASS" if cond else "FAIL"), "-", name, ("| " + detail if detail else ""))
        if not cond:
            fails.append(name)

    im = Image.open(args.png)
    im.verify()
    im = Image.open(args.png).convert("RGB")
    W, H = im.size
    check("png opens", True, f"{W}x{H}")

    px = im.load()
    ink = []
    for y in range(0, H, args.step):
        for x in range(0, W, args.step):
            r, g, b = px[x, y]
            if r + g + b < 420:  # чернила: тёмные пиксели
                ink.append((x, y))

    if not ink:
        print("FAIL - no ink pixels (пустой лист)")
        return 1

    xs = [p[0] for p in ink]
    ys = [p[1] for p in ink]
    cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
    check("ink bbox внутри листа",
          min(xs) >= 0 and max(xs) < W and min(ys) >= 0 and max(ys) < H,
          f"bbox=({min(xs)},{min(ys)})-({max(xs)},{max(ys)})")
    if args.expect_center:
        ex, ey = args.expect_center
        tol = max(W, H) * 0.08
        check("центр чернил ≈ ожидаемый", abs(cx - ex) <= tol and abs(cy - ey) <= tol,
              f"center=({cx:.0f},{cy:.0f}) vs ({ex},{ey}), tol={tol:.0f}")
    else:
        check("центр чернил ≈ центр листа",
              abs(cx - W / 2) <= W * 0.08 and abs(cy - H / 2) <= H * 0.08,
              f"center=({cx:.0f},{cy:.0f}) vs ({W // 2},{H // 2})")
    check("центр чернил не у края",
          min(xs) > W * 0.03 and max(xs) < W * 0.97 and min(ys) > H * 0.03 and max(ys) < H * 0.97,
          f"bbox=({min(xs)},{min(ys)})-({max(xs)},{max(ys)})")

    # доля бумаги (фон) по сэмплу
    bg = 0
    total = 0
    for y in range(0, H, args.step * 2):
        for x in range(0, W, args.step * 2):
            r, g, b = px[x, y]
            total += 1
            if r + g + b > 600:
                bg += 1
    paper_ratio = bg / total if total else 0
    check("доля бумаги ≥ порога", paper_ratio >= args.paper_threshold,
          f"{paper_ratio:.3f} >= {args.paper_threshold}")

    # критерий v2: цветовое пятно (насыщенность, не-тёмные пиксели)
    if args.color_check:
        colored = 0
        for y in range(0, H, 3):
            for x in range(0, W, 3):
                r, g, b = px[x, y]
                if r + g + b < 450:
                    continue  # тёмные (чернила) — не считаем
                if max(r, g, b) - min(r, g, b) > args.color_sat:
                    colored += 1
        check("цветовое пятно есть", colored > args.color_min,
              f"цветных пикселей {colored} > {args.color_min}")

    # критерий v2: зубья gear читаются на превью 200px
    if args.gear_teeth:
        small = Image.open(args.png).convert("RGB").resize((200, 200))
        spx = small.load()
        # R мотива gear = 0.43 * min(W,H); окружность на 0.86R
        r = int(200 * 0.43 * 0.86)
        prev_dark = None
        transitions = 0
        for deg in range(0, 360):
            a = math.radians(deg)
            x, y = int(100 + r * math.cos(a)), int(100 + r * math.sin(a))
            if 0 <= x < 200 and 0 <= y < 200:
                rr, gg, bb = spx[x, y]
                dark = (rr + gg + bb) < 420
                if prev_dark is not None and dark != prev_dark:
                    transitions += 1
                prev_dark = dark
        check("зубья gear читаются (≥16 переходов)", transitions >= 16,
              f"{transitions} переходов свет/тень на окружности r={r}")

    print("\nRESULT:", "ALL PASS" if not fails else f"{len(fails)} FAIL: {fails}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
