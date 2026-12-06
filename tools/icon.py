#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Draws art/icon.png (52 px) and art/icon-40.png (40 px), which Q2 Pod shows for the app where it
shows card apps' icons: an original design in the flat style of q2-n64's and PSX Emu's icons, a
tiny ice-blue handheld on the charcoal tile, its dark oval round a grey-green LCD, a blue D-pad and
two blue buttons, after the console in the insert. No maker's marks.

    python3 tools/icon.py
"""
from PIL import Image, ImageDraw

SHELL, OUTLINE, BEZEL, LCD, BLUE = (186, 210, 222), (92, 112, 124), (24, 25, 30), (176, 189, 158), (36, 104, 196)


def icon(size):
    s = 4 * size  # drawn large, then scaled down for smooth edges
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=s // 5, fill=(36, 37, 42, 255))
    # the body: taller than wide, rounder at the foot
    l, r, t, b = int(s * 0.20), int(s * 0.80), int(s * 0.10), int(s * 0.90)
    d.rounded_rectangle([l, t, r, b], radius=int(s * 0.12), fill=OUTLINE)
    k = max(2, s // 60)
    d.rounded_rectangle([l + k, t + k, r - k, b - k], radius=int(s * 0.11), fill=SHELL)
    # the cartridge's edge showing in the slot on top
    d.rectangle([int(s * 0.36), t - int(s * 0.03), int(s * 0.64), t + k], fill=(120, 128, 134))
    # the oval round the screen, and the screen
    d.ellipse([int(s * 0.25), int(s * 0.17), int(s * 0.75), int(s * 0.55)], fill=BEZEL)
    d.rounded_rectangle([int(s * 0.33), int(s * 0.25), int(s * 0.67), int(s * 0.47)], radius=k, fill=LCD)
    # the D-pad and the two buttons
    cx, cy, a, w = int(s * 0.36), int(s * 0.70), int(s * 0.085), int(s * 0.03)
    d.rectangle([cx - a, cy - w, cx + a, cy + w], fill=BLUE)
    d.rectangle([cx - w, cy - a, cx + w, cy + a], fill=BLUE)
    for bx, by in ((0.60, 0.74), (0.69, 0.65)):
        rr = int(s * 0.045)
        d.ellipse([int(s * bx) - rr, int(s * by) - rr, int(s * bx) + rr, int(s * by) + rr], fill=BLUE)
    return im.resize((size, size), Image.LANCZOS)


if __name__ == '__main__':
    icon(52).save('art/icon.png')
    icon(40).save('art/icon-40.png')
