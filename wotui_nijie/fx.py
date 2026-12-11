# -*- coding: utf-8 -*-
"""画面小工具：字体、缓动、照片调色、推拉摇移、合成、发光字、粒子。"""
import math
import os
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
PHOTOS = os.path.join(HERE, 'photos')
W, H, FPS = 1280, 720, 30
RS, TF = Image.Resampling, Image.Transform

FONT_DIRS = (os.path.join(REPO, 'fonts'), '/root/.cache/ttvideo/fonts')
FONT_FILES = dict(r='NotoSansSC-Regular.otf', b='NotoSansSC-Bold.otf', k='NotoSansSC-Black.otf', m='JetBrainsMono-Bold.ttf')

C = dict(ak=(255, 96, 88), xh=(96, 206, 255), xj=(255, 206, 96), teacher=(215, 215, 215))
NAMES = dict(ak='阿凯', xh='小欢', xj='学姐', teacher='老师')
GREEN, GOLD, RED = (88, 230, 140), (255, 214, 120), (255, 72, 60)

# 每张照片里脸（或主体）的位置，0～1。推镜头、裁分屏、做头像都对准这里。看过照片后再调。
FOCUS = {}


# ---------------------------------------------------------------- 基础
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_back(x):
    x = clamp(x)
    s = 1.70158
    return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2


def ramp(t, a, b):
    return clamp((t - a) / max(1e-6, b - a))


@lru_cache(maxsize=None)
def F(w, size):
    for d in FONT_DIRS:
        p = os.path.join(d, FONT_FILES[w])
        if os.path.exists(p):
            return ImageFont.truetype(p, max(6, int(size)))
    raise FileNotFoundError(FONT_FILES[w])


# ---------------------------------------------------------------- 照片
# lift, gain, gamma, 饱和度, 对比度
GRADES = dict(
    night=((0.00, 0.01, 0.03), (1.04, 1.00, 0.97), 1.00, 1.04, 1.08),
    red=((0.03, 0.00, 0.00), (1.10, 0.90, 0.86), 1.04, 1.08, 1.14),
    cold=((0.00, 0.02, 0.05), (0.93, 0.99, 1.06), 1.04, 0.72, 1.05),
    warm=((0.02, 0.01, 0.00), (1.07, 1.00, 0.91), 0.98, 1.06, 1.06),
    fog=((0.05, 0.06, 0.07), (0.98, 1.00, 1.02), 0.96, 0.86, 0.96),
    gold=((0.03, 0.015, 0.00), (1.09, 1.01, 0.86), 1.00, 1.08, 1.10),
)


@lru_cache(maxsize=None)
def photo(name, grade='night', blur=0, dark=0.0):
    im = Image.open(os.path.join(PHOTOS, f'{name}.jpg')).convert('RGB')
    lift, gain, gamma, sat, con = GRADES[grade]
    a = np.asarray(im, dtype=np.float32) / 255
    a = (a - 0.5) * con + 0.5
    lum = (a @ np.array([0.299, 0.587, 0.114], np.float32))[..., None]
    a = np.clip(lum + (a - lum) * sat, 0, 1) ** gamma
    lift, gain = np.array(lift, np.float32), np.array(gain, np.float32)
    a = (lift + a * (gain - lift)) * (1 - dark)
    out = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    if blur:
        out = out.filter(ImageFilter.GaussianBlur(blur))
    return out


def kb(name, grade, p, z0=1.0, z1=1.08, f0=None, f1=None, shake=(0.0, 0.0), size=(W, H), blur=0, dark=0.0):
    """推拉摇移：p 是镜头进度 0～1，z 是相对“铺满画面”的放大倍数（≥1），f 是对准的点。"""
    im = photo(name, grade, blur, dark)
    sw, sh = im.size
    ow, oh = size
    q = ease(p)
    z = max(1.0, z0 + (z1 - z0) * q)
    a0 = f0 or FOCUS.get(name, (0.5, 0.45))
    a1 = f1 or a0
    fx, fy = a0[0] + (a1[0] - a0[0]) * q, a0[1] + (a1[1] - a0[1]) * q
    s = max(ow / sw, oh / sh) * z
    vw, vh = ow / s, oh / s
    cx = clamp(fx * sw + shake[0] / s, vw / 2, sw - vw / 2)
    cy = clamp(fy * sh + shake[1] / s, vh / 2, sh - vh / 2)
    return im.transform((ow, oh), TF.AFFINE, (1 / s, 0, cx - vw / 2, 0, 1 / s, cy - vh / 2), resample=RS.BICUBIC)


def bg(name, grade, p, z0=1.0, z1=1.08, f0=None, f1=None, shake=(0.0, 0.0), blur=0, dark=0.0):
    return kb(name, grade, p, z0, z1, f0, f1, shake, blur=blur, dark=dark).convert('RGBA')


# ---------------------------------------------------------------- 合成
def comp(base, im, x, y):
    """贴图，超出画面的部分自动裁掉。"""
    x, y = int(round(x)), int(round(y))
    l, t = max(0, x), max(0, y)
    r, b = min(base.width, x + im.width), min(base.height, y + im.height)
    if r > l and b > t:
        base.alpha_composite(im.crop((l - x, t - y, r - x, b - y)), (l, t))


def fade(im, alpha):
    if alpha >= 0.999:
        return im
    im = im.copy()
    im.putalpha(im.getchannel('A').point(lambda v: int(v * alpha)))
    return im


def paste(base, im, center, scale=1.0, alpha=1.0, rot=0.0):
    if alpha <= 0.01 or scale <= 0.02:
        return
    if abs(scale - 1) > 1e-3:
        im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), RS.BICUBIC)
    if rot:
        im = im.rotate(rot, resample=RS.BICUBIC, expand=True)
    comp(base, fade(im, alpha), center[0] - im.width / 2, center[1] - im.height / 2)


def flash(im, lt, at, dur, k=0.7, color=(255, 255, 255)):
    if at <= lt < at + dur:
        a = k * (1 - (lt - at) / dur)
        im.alpha_composite(Image.new('RGBA', im.size, color + (int(255 * a),)))


def darken(im, k):
    if k > 0.005:
        im.alpha_composite(Image.new('RGBA', im.size, (0, 0, 0, int(255 * clamp(k)))))


def ring(im, center, r, width, color, alpha):
    if alpha <= 0.01 or r <= 1:
        return
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov).ellipse((center[0] - r, center[1] - r, center[0] + r, center[1] + r),
                               outline=color + (int(255 * clamp(alpha)),), width=max(1, int(width)))
    im.alpha_composite(ov)


def rrect(size, radius, fill, outline=None, width=1):
    im = Image.new('RGBA', size, (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius, fill=fill, outline=outline, width=width)
    return im


@lru_cache(maxsize=None)
def glow_box(size, radius, color, blur):
    pad = blur * 3
    im = Image.new('RGBA', (size[0] + 2 * pad, size[1] + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((pad, pad, pad + size[0], pad + size[1]), radius, fill=color + (255,))
    return im.filter(ImageFilter.GaussianBlur(blur))


TEXT_PAD = 6


def text_pad(glow=0, shadow=0):
    return max(glow * 3, shadow * 3) + TEXT_PAD


@lru_cache(maxsize=2048)
def text_img(s, w='b', size=40, fill=(255, 255, 255), stroke=0, stroke_fill=(0, 0, 0), glow=0, glow_color=None, glow_k=1,
             shadow=0):
    """把一行字画成贴图（四周留 text_pad() 的边），可加描边、阴影、发光。"""
    f = F(w, size)
    l, t, r, b = f.getbbox(s, stroke_width=stroke)
    pad = text_pad(glow, shadow)
    im = Image.new('RGBA', (r - l + 2 * pad, b - t + 2 * pad), (0, 0, 0, 0))
    org = (pad - l, pad - t)
    if shadow:
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((org[0], org[1] + max(1, shadow // 2)), s, font=f, fill=(0, 0, 0, 210),
                                stroke_width=stroke + 2, stroke_fill=(0, 0, 0, 210))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(shadow)))
    if glow:
        gc = glow_color or fill
        g = Image.new('RGBA', im.size, (0, 0, 0, 0))
        ImageDraw.Draw(g).text(org, s, font=f, fill=gc + (255,), stroke_width=stroke + max(1, glow // 3), stroke_fill=gc + (255,))
        g = g.filter(ImageFilter.GaussianBlur(glow))
        for _ in range(glow_k):
            im = Image.alpha_composite(im, g)
    ImageDraw.Draw(im).text(org, s, font=f, fill=fill + (255,), stroke_width=stroke,
                            stroke_fill=(stroke_fill + (255,)) if stroke else None)
    return im


# ---------------------------------------------------------------- 粒子
@lru_cache(maxsize=None)
def sprite(r, color, level):
    s = r * 8
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    c = s / 2
    ImageDraw.Draw(im).ellipse((c - 2 * r, c - 2 * r, c + 2 * r, c + 2 * r), fill=color + (130,))
    im = im.filter(ImageFilter.GaussianBlur(r))
    ImageDraw.Draw(im).ellipse((c - r * 0.7, c - r * 0.7, c + r * 0.7, c + r * 0.7), fill=(255, 250, 235, 255))
    return fade(im, (level + 1) / 8)


def sparks(im, lt, seed, n, box, color, speed=0.3, rmin=2, rmax=4):
    """往上飘的火星。"""
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = box
    xs, ph = rng.uniform(x0, x1, n), rng.uniform(0, 1, n)
    sp, rs, fl = rng.uniform(0.6, 1.4, n) * speed, rng.integers(rmin, rmax + 1, n), rng.uniform(0, 6.283, n)
    for i in range(n):
        q = (ph[i] + lt * sp[i]) % 1.0
        a = (1 - q) * (0.55 + 0.45 * math.sin(fl[i] + lt * 9))
        lv = int(clamp(a) * 7.99)
        if lv <= 0:
            continue
        spr = sprite(int(rs[i]), color, lv)
        comp(im, spr, xs[i] + 16 * math.sin(fl[i] + lt * 2) - spr.width / 2, y1 - q * (y1 - y0) - spr.height / 2)


def confetti(im, lt, seed=1, n=70, colors=((255, 90, 80), (255, 214, 110), (96, 206, 255), (255, 255, 255))):
    rng = np.random.default_rng(seed)
    xs, vy, vx = rng.uniform(0, W, n), rng.uniform(260, 520, n), rng.uniform(-90, 90, n)
    ph, sz, y0, ci = rng.uniform(0, 6.283, n), rng.uniform(7, 14, n), rng.uniform(-260, -10, n), rng.integers(0, len(colors), n)
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for i in range(n):
        x = xs[i] + vx[i] * lt + 22 * math.sin(ph[i] + lt * 5)
        y = y0[i] + vy[i] * lt
        if y > H + 20:
            continue
        w = sz[i] * abs(math.cos(ph[i] + lt * 7)) + 2
        h = sz[i] * 0.55
        d.rectangle((x - w / 2, y - h / 2, x + w / 2, y + h / 2), fill=colors[ci[i]] + (235,))
    im.alpha_composite(ov)


def speed_lines(im, lt, n=46, seed=3):
    rng = np.random.default_rng(seed + int(lt * FPS))
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi)
        r0 = rng.uniform(280, 430)
        r1 = r0 + rng.uniform(220, 650)
        d.line((W / 2 + r0 * math.cos(a), H / 2 + r0 * math.sin(a), W / 2 + r1 * math.cos(a), H / 2 + r1 * math.sin(a)),
               fill=(255, 255, 255, int(rng.uniform(40, 150))), width=int(rng.uniform(1, 4)))
    im.alpha_composite(ov)


# ---------------------------------------------------------------- 胶片质感
@lru_cache(maxsize=None)
def vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 1.414
    return (1 - 0.42 * r ** 2.2)[..., None].astype(np.float32)


@lru_cache(maxsize=None)
def grain(i):
    rng = np.random.default_rng(100 + i)
    g = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
    g = np.repeat(np.repeat(g, 2, 0), 2, 1)
    return (g * 5.0)[..., None]


def film(im, frame_idx):
    a = np.asarray(im.convert('RGB'), dtype=np.float32)
    a = a * vignette() + grain(frame_idx % 6)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')


def kb_map(name, p, z0, z1, pt, f0=None, f1=None, size=(W, H)):
    """照片里的点 pt（0～1）在 kb() 输出画面里的像素位置，用来让代码画的东西跟住照片里的手、脸。"""
    im = photo(name, 'night')
    sw, sh = im.size
    ow, oh = size
    q = ease(p)
    z = max(1.0, z0 + (z1 - z0) * q)
    a0 = f0 or FOCUS.get(name, (0.5, 0.45))
    a1 = f1 or a0
    fx, fy = a0[0] + (a1[0] - a0[0]) * q, a0[1] + (a1[1] - a0[1]) * q
    s = max(ow / sw, oh / sh) * z
    vw, vh = ow / s, oh / s
    cx = clamp(fx * sw, vw / 2, sw - vw / 2)
    cy = clamp(fy * sh, vh / 2, sh - vh / 2)
    return ((pt[0] * sw - (cx - vw / 2)) * s, (pt[1] * sh - (cy - vh / 2)) * s)


FOCUS.update({
    'ak_card': (0.47, 0.40), 'ak_cheer': (0.57, 0.36), 'ak_rage': (0.50, 0.42), 'ak_room': (0.74, 0.32), 'click': (0.55, 0.58),
    'vault': (0.50, 0.50), 'warzone': (0.50, 0.55), 'xh_calm': (0.57, 0.40), 'xh_card': (0.47, 0.40), 'xh_room': (0.50, 0.33),
    'xj_card': (0.50, 0.37), 'xj_lead': (0.40, 0.33), 'xj_room': (0.40, 0.35), 'xj_sad': (0.42, 0.36), 'ak_serious': (0.52, 0.42),
    'xh_shock': (0.50, 0.42), 'xh_count': (0.50, 0.42), 'hands': (0.50, 0.50), 'xj_catch': (0.45, 0.40), 'xj_joy': (0.34, 0.38),
    'ak_blank': (0.57, 0.38), 'fog_field': (0.52, 0.45), 'fog_run': (0.52, 0.45), 'teacher': (0.59, 0.30), 'extract': (0.50, 0.50),
})
HAND_XJ_CATCH = (0.63, 0.13)   # xj_catch 里学姐举起来的那只手
