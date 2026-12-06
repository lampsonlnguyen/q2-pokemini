#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Builds the Pokemon mini's cartridge-insert scene (art/slot-pm.q2s) from the insert render.

    python3 tools/make-slot-scene.py pm render.gif art/slot-pm.q2s [--preview dir]

As Pocket Boy's and q2-n64's tool of the same name: the clip is the console seen from the front on
a light backdrop, with its cartridge lifted clear of it in one frame. From that frame:
  plate   the console cut out of the backdrop (makers' marks blanked), its shadow on the floor
          kept as a darkening, scaled to the Q2's 375x320 view; the player draws the backdrop
          in the Q2 Pod theme's colours;
  cart    the cartridge, with the rectangle where each game's label goes (the Pokemon mini's is
          drawn here, upright, at Cover Flow's size: the render's is tilted and small);
  places  where the cartridge sits when it's in, the line it disappears behind, the light.
Where it sits comes from the seated frame, measured once (SYSTEMS below), in the lifted frame's
pixels.

File layout (little-endian), as q2-n64's Q2S2:
  "Q2S2", u16 width, u16 height, u32 size, zlib(plate RGBA8888),
  u16 cart_w, u16 cart_h, u32 size, zlib(cart RGBA8888),
  u16 label x, y, w, h (in the cart), i16 seated x, y, u16 slot_y, u16 hover_y,
  u16 light x, y, w, h, u32 extras (flags), then by flag: 1, u16 screen x, y, w, h;
  2, u32 size, zlib(a second plate RGBA8888: the console open for the cartridge, a door up);
  4, u32 size, zlib(the cartridge's back, cart_w x cart_h RGBA8888: it turns round to go in);
  8, u16 bay x0, y0, x1, y1 (a front loader's opening: the cartridge goes in lying down);
  16, u16 scene w, h (the cartridge's size in the scene, its picture being larger, for Cover Flow).
"""
import argparse
import os
import struct
import zlib

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

VIEW_W, VIEW_H = 375, 320

# Per render, in its lifted frame's pixels. seat_top: the cartridge's top when it's in; slot_y:
# where it disappears into the console; light: the power light's box; blank: makers' marks to
# smooth away; scale and foot: how large the console is drawn and where its feet stand.
SYSTEMS = {
    # The Pokemon mini, from the insert render (a 360 x 640 portrait clip, the console standing on a
    # light grey backdrop with its cartridge over it). The cartridge comes in tilted with its label
    # towards us (frame 0, set upright here: deskew), turns round to show its back (frame 12), then
    # drops all the way into the slot in the console's top (frame 18), and the red light over the
    # screen comes on. Drawn at 0.68 of the render, so the cartridge clears the top of the view
    # while it hangs over the console.
    'pm': dict(
        lifted=0,
        cart='pm',                      # drawn upright and large (the render's is tilted and small)
        cart_size=(140, 118),           # its picture, for Cover Flow; in the scene it is drawn at
        scene_w=80,                     # the render's size (117 px wide in frame 12, at 0.68)
        seat_cx=177,                    # the slot's middle
        back=12,
        seat_top=227, slot_y=227,       # all the way in: its top under the console's (frame 18)
        light=(176, 243, 185, 252),     # the power light over the screen (frame 19)
        blank=[(145, 271, 214, 294),    # the maker's badge over the screen
               (125, 386, 236, 412)],   # the wordmark under it
        screen=(117, 299, 247, 387),    # the LCD: lit with the game once it's in
        backdrop=218,                   # the backdrop is 227; the shell's light blue is under it
        scale=0.68, foot=316,
        floor_band=0.02,
    ),
}

def fill_rows(img, mask):
    out = img.copy()
    for y in range(img.shape[0]):
        xs = np.where(mask[y])[0]
        good = np.where(~mask[y])[0]
        if len(xs) and len(good) >= 2:
            for c in range(3):
                out[y, xs, c] = np.interp(xs, good, img[y, good, c])
    return out


def draw_snes_us(w, h):
    """The US SNES Game Pak, drawn (no maker's marks) in the render's grey and outline: a squarish
    shell with a flat top, six grip ridges down each side, the label set into its upper middle, a
    wide recessed panel at the foot and a screw hole by each lower corner. Returns RGBA (w x h,
    float) and the label's box. Drawn 4x and scaled down for smooth edges."""
    k = 4
    W, H = w * k, h * k
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    grey, light, dark, ink = (150, 149, 156), (176, 175, 182), (118, 117, 124), (96, 95, 102)
    r = int(W * 0.03)
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=r, fill=ink)              # outline
    o = max(2, k * 1)
    d.rounded_rectangle([o, o, W - 1 - o, H - 1 - o], radius=r, fill=grey)
    d.rectangle([o + r, o, W - 1 - o - r, o + 2 * k], fill=light)              # light along the top
    side = int(W * 0.15)
    # the side strips' seams, and six ridges on each
    for x in (side, W - 1 - side):
        d.rectangle([x - k // 2, o, x + k // 2, H - 1 - o], fill=dark)
    ridges = 6
    top, bottom = int(H * 0.06), int(H * 0.80)
    step = (bottom - top) / ridges
    for i in range(ridges):
        y = int(top + i * step)
        for x0, x1 in ((o + k, side - k), (W - side + k, W - 1 - o - k)):
            d.rectangle([x0, y, x1, y + int(step * 0.55)], fill=(160, 159, 166))
            d.rectangle([x0, y, x1, y + k], fill=light)                       # each ridge's lit edge
            d.rectangle([x0, y + int(step * 0.55), x1, y + int(step * 0.55) + k], fill=dark)
    # the label's recess
    lx0, lx1, ly0, ly1 = int(W * 0.17), int(W * 0.83), int(H * 0.035), int(H * 0.43)
    d.rectangle([lx0 - 2 * k, ly0 - k, lx1 + 2 * k, ly1 + 2 * k], fill=dark)
    d.rectangle([lx0 - k, ly0, lx1 + k, ly1 + k], fill=(40, 40, 46))
    # the recessed panel at the foot: a bevel lit from above, then its floor
    px0, px1, py0 = int(W * 0.26), int(W * 0.74), int(H * 0.56)
    d.rectangle([px0 - k, py0 - k, px1 + k, H - 1 - o], fill=ink)
    d.rectangle([px0, py0, px1, H - 1 - o], fill=(138, 137, 144))
    d.rectangle([px0, py0, px1, py0 + 2 * k], fill=dark)
    d.rectangle([px0 + 6 * k, py0 + int(H * 0.12), px1 - 6 * k, H - 1 - o], fill=(144, 143, 150))
    # screw holes by the lower corners
    for cx in (int(W * 0.085), int(W * 0.915)):
        cy, rr = int(H * 0.88), int(W * 0.018)
        d.ellipse([cx - rr - k, cy - rr - k, cx + rr + k, cy + rr + k], fill=dark)
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(70, 62, 58))
    small = im.resize((w, h), Image.LANCZOS)
    arr = np.asarray(small).astype(np.float32)
    label = (int(round(lx0 / k)), int(round(ly0 / k)), int(round((lx1 - lx0) / k)), int(round((ly1 - ly0) / k)))
    return arr, label


def draw_pm_cart(w, h):
    """The Pokemon mini cartridge, drawn upright in the render's colours (its own is tilted and
    small): a squarish shell of translucent blue-grey with a dark outline and round corners, two
    grip grooves across its top, a light lip along its foot, and the label's recess, set low, for
    each game's cover. No maker's marks. Returns RGBA (w x h, float) and the label's box. Drawn
    4x and scaled down for smooth edges."""
    k = 4
    W, H = w * k, h * k
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink, shell, light, dark = (66, 74, 80), (152, 166, 168), (190, 202, 203), (122, 135, 139)
    r = int(W * 0.09)
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=r, fill=ink)
    o = 3 * k
    d.rounded_rectangle([o, o, W - 1 - o, H - 1 - o], radius=r - o, fill=shell)
    d.rounded_rectangle([o, o, W - 1 - o, o + 3 * k], radius=k, fill=light)          # lit top edge
    d.rectangle([o + r, H - 1 - o - 6 * k, W - 1 - o - r, H - 1 - o], fill=light)    # the lip at its foot
    d.rectangle([o + r, H - 1 - o - 7 * k, W - 1 - o - r, H - 1 - o - 6 * k], fill=dark)
    for top in (0.10, 0.22):                                                           # grip grooves
        y0 = int(H * top)
        d.rounded_rectangle([int(W * 0.16), y0, int(W * 0.84), y0 + int(H * 0.07)], radius=2 * k, fill=dark)
        d.rectangle([int(W * 0.16) + k, y0 + int(H * 0.07) - k, int(W * 0.84) - k, y0 + int(H * 0.07)], fill=light)
    lx0, lx1, ly0, ly1 = int(W * 0.11), int(W * 0.89), int(H * 0.37), int(H * 0.86)
    d.rounded_rectangle([lx0 - 2 * k, ly0 - 2 * k, lx1 + 2 * k, ly1 + 2 * k], radius=3 * k, fill=dark)
    d.rounded_rectangle([lx0, ly0, lx1, ly1], radius=2 * k, fill=(158, 190, 70))
    small = im.resize((w, h), Image.LANCZOS)
    arr = np.asarray(small).astype(np.float32)
    label = (int(round(lx0 / k)), int(round(ly0 / k)), int(round((lx1 - lx0) / k)), int(round((ly1 - ly0) / k)))
    return arr, label


def cut(path, frame, cfg, blanks):
    """One frame of the clip, its marks blanked, cut apart: its pixels, the console's and the
    cartridge's masks, and the console as a plate (RGBA over a clear backdrop, its shadow a
    darkening)."""
    im = Image.open(path)
    im.seek(frame)
    src = np.asarray(im.convert('RGB')).astype(np.float32)
    H, W, _ = src.shape

    for x0, y0, x1, y1 in blanks:
        box = src[y0:y1, x0:x1]
        m = np.zeros(box.shape[:2], bool)
        m[1:-1, 2:-2] = True
        src[y0:y1, x0:x1] = fill_rows(box, m)

    # The backdrop: what's backdrop-bright and reachable from the frame's edges. The render's dark
    # outlines stop it, so a surface inside them as light as the backdrop (the console's grey under
    # the glow behind it) stays solid. Its brightness there, smoothed, is what a shadow darkens.
    lum = src.mean(2)
    bright = lum >= cfg.get('backdrop', 195)
    if 'neutral' in cfg:                # a console as light as the backdrop, but tinted (cream)
        bright &= (src.max(2) - src.min(2)) < cfg['neutral']
    lab_b, _ = ndimage.label(bright)
    edge = np.unique(np.concatenate([lab_b[0], lab_b[-1], lab_b[:, 0], lab_b[:, -1]]))
    backdrop = np.isin(lab_b, edge[edge > 0])
    solid = ndimage.binary_fill_holes(~backdrop)
    w = ndimage.gaussian_filter(backdrop.astype(np.float32), 12)
    bg = ndimage.gaussian_filter(np.where(backdrop, lum, 0), 12) / np.maximum(w, 1e-3)
    lab, n = ndimage.label(solid)
    sizes = ndimage.sum(solid, lab, range(1, n + 1))
    order = np.argsort(sizes)[::-1] + 1
    # The console is the largest piece; the cartridge the largest above it, over its middle (a
    # dim corner of the backdrop can be cut off as a piece of its own).
    console_m = lab == order[0]
    cys, cxs = np.where(console_m)
    def over(k):
        ys, xs = np.where(lab == k)
        return ys.mean() < cys.min() + 20 and cxs.min() < xs.mean() < cxs.max() and \
            xs.min() > 0 and xs.max() < W - 1 and ys.min() > 0
    cart_m = lab == next(k for k in order[1:] if over(k))

    # The floor the render stands the console on: a grey band under its foot, nearly the backdrop's
    # brightness and colourless, open to the backdrop. It isn't the console: it becomes shadow (a
    # light slab on a dark theme reads as a sticker). Only near the foot, where it is, so a light
    # grey part of a console up top (the GBA's shoulders) stays.
    ys_c = np.where(console_m)[0]
    if cfg.get('floor_band', 0.12) <= 0: ys_c = ys_c[:0]
    foot_band = ys_c.max() - (ys_c.max() - ys_c.min()) * cfg.get('floor_band', 0.12) if len(ys_c) else H
    ratio = lum / np.maximum(bg, 1)
    chroma = src.max(2) - src.min(2)
    candidate = console_m & (ratio >= cfg.get('floor_ratio', 0.7)) & (chroma < 16)
    candidate[:int(foot_band) if len(ys_c) else H] = False
    lab_f, _ = ndimage.label(candidate)
    outside = ndimage.binary_dilation(~console_m) & candidate
    touching = np.unique(lab_f[outside])
    floor = np.isin(lab_f, touching[touching > 0])
    console_m = console_m & ~floor

    # The console over a clear backdrop, its shadow a darkening.
    console_e = ndimage.binary_erosion(console_m, iterations=cfg.get('erode', 1))
    shadow = np.clip((bg - lum) / np.maximum(bg, 1), 0, 1) * 1.4
    shadow = ndimage.gaussian_filter(np.where(console_m | cart_m, 0, shadow), 2)
    shadow[shadow < 0.04] = 0
    shadow = np.minimum(shadow, 0.7)
    plate = np.zeros((H, W, 4), np.float32)
    plate[console_e, :3] = src[console_e]
    plate[console_e, 3] = 255
    # Its outline's outer pixel was drawn over the white backdrop: give it the colour just inside
    # and half its cover, so the edge melts into any theme instead of glowing.
    inner = ndimage.binary_erosion(console_e, iterations=1)
    ring = console_e & ~inner
    weight = ndimage.gaussian_filter(inner.astype(np.float32), 1.2)
    for c in range(3):
        near = ndimage.gaussian_filter(np.where(inner, src[..., c], 0), 1.2) / np.maximum(weight, 1e-3)
        plate[..., c] = np.where(ring & (weight > 0.05), near, plate[..., c])
    plate[ring, 3] = 190
    rest = ~console_e
    plate[rest, 3] = shadow[rest] * 255

    return src, console_m, cart_m, plate


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('system', choices=sorted(SYSTEMS))
    ap.add_argument('input')
    ap.add_argument('output')
    ap.add_argument('--preview')
    a = ap.parse_args()
    cfg = SYSTEMS[a.system]
    im = Image.open(a.input)
    src, console_m, cart_m, plate = cut(a.input, cfg['lifted'], cfg, cfg['blank'])
    H, W, _ = src.shape

    # The cartridge: its box, alpha from its mask (soft edge).
    ys, xs = np.where(cart_m)
    cx0, cx1, cy0, cy1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    cart = np.zeros((cy1 - cy0, cx1 - cx0, 4), np.float32)
    cart[..., :3] = src[cy0:cy1, cx0:cx1]
    soft = ndimage.gaussian_filter(cart_m[cy0:cy1, cx0:cx1].astype(np.float32), 0.6)
    cart[..., 3] = np.clip(soft * 2 - 0.5, 0, 1) * 255
    # The label: the dark-bordered, coloured panel in the cartridge's upper part.
    sub = src[cy0:cy1, cx0:cx1]
    dark = (sub.mean(2) < 70) | ((sub.max(2) - sub.min(2)) > 60)
    dark[int(dark.shape[0] * 0.75):] = False
    cols = np.where(dark.mean(0) > 0.35)[0]
    rows = np.where(dark.mean(1) > 0.35)[0]
    label = (int(cols.min()), int(rows.min()), int(cols.max() - cols.min() + 1), int(rows.max() - rows.min() + 1)) \
        if len(cols) and len(rows) else (0, 0, 1, 1)
    if 'label' in cfg:                  # a cartridge in a saturated colour: its label given
        x0, y0, x1, y1 = cfg['label']
        label = (x0 - int(cx0), y0 - int(cy0), x1 - x0, y1 - y0)

    s = cfg['scale']
    ox = VIEW_W / 2 - (W / 2) * s
    oy = cfg['foot'] - console_m.nonzero()[0].max() * s
    def vx(x): return x * s + ox
    def vy(y): return y * s + oy

    def scaled(rgba, size):
        cover = rgba[..., 3] / 255
        pre = [np.asarray(Image.fromarray((rgba[..., i] * cover).astype(np.float32), 'F').resize(size, Image.LANCZOS)) for i in range(3)]
        al = np.clip(np.asarray(Image.fromarray(rgba[..., 3].astype(np.float32), 'F').resize(size, Image.LANCZOS)), 0, 255)
        rgb = np.stack(pre, -1) / np.maximum(al[..., None] / 255, 1e-3)
        return np.dstack([np.clip(rgb, 0, 255), al])

    def place(plate):                   # a frame's plate, scaled into the Q2's view
        big = scaled(plate, (round(W * s), round(H * s)))
        out = np.zeros((VIEW_H, VIEW_W, 4), np.float32)
        px, py = round(ox), round(oy)
        for y in range(VIEW_H):
            sy = y - py
            if 0 <= sy < big.shape[0]:
                x_lo, x_hi = max(0, px), min(VIEW_W, px + big.shape[1])
                out[y, x_lo:x_hi] = big[sy, x_lo - px:x_hi - px]
        return out

    plate_out = place(plate)

    door_out = None
    if 'door' in cfg:
        _, _, _, door = cut(a.input, cfg['door'], cfg, cfg.get('door_blank', []))
        door_out = place(door)
    cw, ch = round(cart.shape[1] * s), round(cart.shape[0] * s)
    cart_out = scaled(cart, (cw, ch))
    lab_v = tuple(round(v * s) for v in label)
    scene_size = None
    if cfg.get('cart') == 'pm':
        cw, ch = cfg['cart_size']
        cart_out, lab_v = draw_pm_cart(cw, ch)
        sw = cfg['scene_w']
        scene_size = (sw, round(sw * ch / cw))
    if cfg.get('cart') == 'snes-us':
        # As wide as the render's, as tall as the real one is for its width (about 1.24:1).
        ch = round(cw / 1.24)
        cart_out, lab_v = draw_snes_us(cw, ch)
    # The cartridge's back: from the frame showing it, or (plain) its front with the label taken
    # off and turned round.
    back_out = None
    if cfg.get('back') == 'plain':
        back_out = cart_out.copy()
        lx, ly, lw, lh = lab_v
        body = np.median(back_out[back_out[..., 3] > 200][:, :3], 0)
        rows = slice(max(0, ly - 2), ly + lh + 2)
        cols = slice(max(0, lx - 2), lx + lw + 2)
        keep = back_out[rows, cols, 3:].copy()
        back_out[rows, cols, :3] = body
        back_out[rows, cols, 3:] = keep
        back_out = back_out[:, ::-1].copy()
    elif 'back' in cfg:
        bsrc, bcon, bcart, _ = cut(a.input, cfg['back'], cfg, [])
        ys, xs = np.where(bcart)
        bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        rear = np.zeros((by1 - by0, bx1 - bx0, 4), np.float32)
        rear[..., :3] = bsrc[by0:by1, bx0:bx1]
        soft = ndimage.gaussian_filter(bcart[by0:by1, bx0:bx1].astype(np.float32), 0.6)
        rear[..., 3] = np.clip(soft * 2 - 0.5, 0, 1) * 255
        back_out = scaled(rear, (cw, ch))
    seat = (round(vx(cfg.get('seat_x', cx0))), round(vy(cfg['seat_top'])))
    dh = scene_size[1] if scene_size else ch
    if 'seat_cx' in cfg:
        seat = (round(vx(cfg['seat_cx']) - (scene_size or (cw, ch))[0] / 2), seat[1])
    slot = round(vy(cfg['slot_y']))
    hover = max(0, slot - dh - 6) if 'hover_top' not in cfg else round(vy(cfg['hover_top']))
    lx0, ly0, lx1, ly1 = cfg['light']
    light = (round(vx(lx0)), round(vy(ly0)), round((lx1 - lx0) * s), round((ly1 - ly0) * s))

    with open(a.output, 'wb') as f:
        f.write(b'Q2S2' + struct.pack('<HH', VIEW_W, VIEW_H))
        z = zlib.compress(np.rint(plate_out).astype(np.uint8).tobytes(), 9)
        f.write(struct.pack('<I', len(z)) + z)
        f.write(struct.pack('<HH', cw, ch))
        z = zlib.compress(np.rint(cart_out).astype(np.uint8).tobytes(), 9)
        f.write(struct.pack('<I', len(z)) + z)
        f.write(struct.pack('<HHHH', *lab_v))
        f.write(struct.pack('<hhHH', seat[0], seat[1], slot, hover))
        f.write(struct.pack('<HHHH', *light))
        extras = (1 if 'screen' in cfg else 0) | (2 if 'door' in cfg else 0) | \
            (4 if back_out is not None else 0) | (8 if 'bay' in cfg else 0) | (16 if scene_size else 0)
        f.write(struct.pack('<I', extras))
        if 'screen' in cfg:
            x0, y0, x1, y1 = cfg['screen']
            f.write(struct.pack('<HHHH', round(vx(x0)), round(vy(y0)), round((x1 - x0) * s), round((y1 - y0) * s)))
        if 'door' in cfg:
            z = zlib.compress(np.rint(door_out).astype(np.uint8).tobytes(), 9)
            f.write(struct.pack('<I', len(z)) + z)
        if back_out is not None:
            z = zlib.compress(np.rint(back_out).astype(np.uint8).tobytes(), 9)
            f.write(struct.pack('<I', len(z)) + z)
        if 'bay' in cfg:
            x0, y0, x1, y1 = cfg['bay']
            f.write(struct.pack('<HHHH', round(vx(x0)), round(vy(y0)), round(vx(x1)), round(vy(y1))))
        if scene_size:
            f.write(struct.pack('<HH', *scene_size))
    print(f'{a.output}: {os.path.getsize(a.output)} bytes; cart {cw}x{ch}, label {lab_v}, seated {seat}, '
          f'slot {slot}, hover {hover}, light {light}')
    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        Image.fromarray(np.rint(plate_out).astype(np.uint8), 'RGBA').save(os.path.join(a.preview, 'plate.png'))
        Image.fromarray(np.rint(cart_out).astype(np.uint8), 'RGBA').save(os.path.join(a.preview, 'cart.png'))
        if back_out is not None:
            Image.fromarray(np.rint(back_out).astype(np.uint8), 'RGBA').save(os.path.join(a.preview, 'back.png'))
        if door_out is not None:
            Image.fromarray(np.rint(door_out).astype(np.uint8), 'RGBA').save(os.path.join(a.preview, 'door.png'))


if __name__ == '__main__':
    main()
