# -*- coding: utf-8 -*-
"""代码画的界面：TT语音房间、头像、字幕、干员档案、大红课程卡、各种弹窗和贴纸。全部缓存，逐帧只做贴图。"""
import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from fx import (C, FOCUS, GOLD, GREEN, H, NAMES, RS, W, F, clamp, comp, glow_box, paste, photo, rrect, text_img,
                text_pad)


def gradient(w, h, c0, c1, vertical=False, alpha=255):
    a = np.zeros((h, w, 4), np.uint8)
    k = np.linspace(0, 1, h)[:, None, None] if vertical else np.linspace(0, 1, w)[None, :, None]
    a[..., :3] = (np.array(c0, np.float32) + (np.array(c1, np.float32) - np.array(c0, np.float32)) * k).astype(np.uint8)
    a[..., 3] = alpha
    return Image.fromarray(a, 'RGBA')


def masked(im, radius, alpha=255):
    mask = Image.new('L', im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius, fill=alpha)
    im.putalpha(mask)
    return im


def center_text(im, t, cx, cy):
    """把 text_img 贴图按可见文字居中贴到 (cx, cy)。"""
    comp(im, t, cx - t.width / 2, cy - t.height / 2)


# ---------------------------------------------------------------- TT语音
@lru_cache(maxsize=None)
def tt_badge(h=34):
    w = int(h * 2.6)
    im = masked(gradient(w, h, (64, 132, 255), (150, 90, 255)), h // 2)
    ImageDraw.Draw(im).text((w / 2, h / 2), 'TT语音', font=F('k', int(h * 0.5)), fill=(255, 255, 255, 255), anchor='mm')
    return im


@lru_cache(maxsize=None)
def avatar(k, size):
    name = {'ak': 'ak_card', 'xh': 'xh_card', 'xj': 'xj_card'}[k]
    im = photo(name, 'night')
    fx, fy = FOCUS.get(name, (0.5, 0.4))
    side = int(im.height * 0.5)
    cx = clamp(fx * im.width, side / 2, im.width - side / 2)
    cy = clamp(fy * im.height, side / 2, im.height - side / 2)
    a = im.crop((int(cx - side / 2), int(cy - side / 2), int(cx + side / 2), int(cy + side / 2)))
    a = a.resize((size, size), RS.LANCZOS).convert('RGBA')
    mask = Image.new('L', (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    a.putalpha(mask)
    ImageDraw.Draw(a).ellipse((0, 0, size - 1, size - 1), outline=(255, 255, 255, 220), width=2)
    return a


@lru_cache(maxsize=None)
def glow_ring(k, size=72):
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    c = size / 2
    ImageDraw.Draw(im).ellipse((c - 22, c - 22, c + 22, c + 22), outline=C[k] + (255,), width=4)
    return Image.alpha_composite(im.filter(ImageFilter.GaussianBlur(5)), im)


@lru_cache(maxsize=None)
def tt_panel():
    w, h = 486, 66
    im = rrect((w, h), 18, (10, 12, 20, 172), outline=(255, 255, 255, 50), width=1)
    b = tt_badge(30)
    im.alpha_composite(b, (14, (h - b.height) // 2))
    d = ImageDraw.Draw(im)
    d.text((110, 11), '三角洲行动｜烽火地带', font=F('b', 18), fill=(255, 255, 255, 255))
    d.text((110, 37), '随便来 · 3人在麦', font=F('r', 13), fill=(190, 196, 212, 255))
    return im


def tt_strip(im, t, speaking):
    """左上角的 TT语音房间条：三个麦位，谁在说话谁亮。"""
    x, y = 24, 20
    comp(im, tt_panel(), x, y)
    for i, k in enumerate(('ak', 'xh', 'xj')):
        cx, cy = x + 362 + i * 44, y + 33
        if k in speaking:
            pr = 0.5 + 0.5 * math.sin(t * 18 + i)
            paste(im, glow_ring(k), (cx, cy), 1.0 + 0.12 * pr, 0.7 + 0.3 * pr)
        comp(im, avatar(k, 36), cx - 18, cy - 18)


# ---------------------------------------------------------------- 字幕
@lru_cache(maxsize=None)
def sub_img(name, text, key):
    parts = []
    if name:
        parts.append(text_img(f'{name}：', 'b', 28, C.get(key, (235, 235, 235)), stroke=3, shadow=4))
    parts.append(text_img(text, 'b', 36, (255, 255, 255), stroke=3, shadow=4))
    overlap = 2 * text_pad(shadow=4) - 6
    w = sum(p.width for p in parts) - overlap * (len(parts) - 1)
    h = max(p.height for p in parts)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    x = 0
    for i, p in enumerate(parts):
        im.alpha_composite(p, (x, (h - p.height) // 2 + (3 if (name and i == 0) else 0)))
        x += p.width - overlap
    return im


# ---------------------------------------------------------------- 开场三分屏
@lru_cache(maxsize=None)
def trio_header():
    a = np.zeros((78, W, 4), np.uint8)
    a[..., 3] = np.linspace(215, 0, 78)[:, None].astype(np.uint8)
    im = Image.fromarray(a, 'RGBA')
    im.alpha_composite(tt_badge(32), (24, 14))
    d = ImageDraw.Draw(im)
    d.text((126, 10), '三角洲行动｜烽火地带｜随便来', font=F('b', 22), fill=(255, 255, 255, 255))
    d.text((126, 40), '房间ID 2309571 · 3人在麦', font=F('r', 14), fill=(205, 210, 220, 255))
    return im


@lru_cache(maxsize=None)
def name_tag(k):
    w, h = 128, 40
    im = rrect((w, h), 20, (0, 0, 0, 160), outline=C[k] + (235,), width=2)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((14, 9, 24, 24), 5, fill=C[k] + (255,))
    d.arc((10, 13, 28, 29), 0, 180, fill=C[k] + (255,), width=2)
    d.line((19, 29, 19, 32), fill=C[k] + (255,), width=2)
    d.text((38, h / 2), NAMES[k], font=F('b', 20), fill=(255, 255, 255, 255), anchor='lm')
    return im


@lru_cache(maxsize=None)
def pill(text, fill, size=20, color=(255, 255, 255), h=40):
    t = text_img(text, 'b', size, color)
    w = t.width - 2 * text_pad() + 32
    im = rrect((w, h), h // 2, fill + (238,))
    center_text(im, t, w / 2, h / 2)
    return im


# ---------------------------------------------------------------- HUD、档案
@lru_cache(maxsize=None)
def hud_box(title, body, color):
    tb = text_img(body, 'b', 30, (255, 255, 255))
    w, h = max(tb.width - 2 * text_pad() + 52, 300), 100
    im = rrect((w, h), 10, (8, 12, 16, 196), outline=color + (225,), width=2)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 6, h - 1), fill=color + (255,))
    d.text((26, 14), title, font=F('r', 16), fill=color + (255,))
    comp(im, tb, 26 - text_pad(), 42 - text_pad())
    return im


@lru_cache(maxsize=None)
def portrait(name, w, h):
    im = photo(name, 'night')
    fx, fy = FOCUS.get(name, (0.5, 0.4))
    ch = int(im.height * 0.66)
    cw = min(im.width, int(ch * w / h))
    cx = clamp(fx * im.width, cw / 2, im.width - cw / 2)
    cy = clamp(fy * im.height, ch / 2, im.height - ch / 2)
    crop = im.crop((int(cx - cw / 2), int(cy - ch / 2), int(cx + cw / 2), int(cy + ch / 2))).resize((w, h), RS.LANCZOS)
    crop = Image.blend(crop, crop.convert('L').convert('RGB'), 0.3)
    a = np.asarray(crop, np.float32) * np.array([0.95, 1.02, 0.96], np.float32)
    a[::3] *= 0.88
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')


CARDS = [
    ('ak', 'ak_card', '突击', '抢票十年，从未失手', '弱点', '网一卡就红温', 'AK-0927'),
    ('xh', 'xh_card', '工程', '摸透教务系统', '弱点', '一紧张就打嗝', 'XH-1024'),
    ('xj', 'xj_card', '侦察', '水课倒背如流', '状态', '差2学分毕不了业', 'XJ-0611'),
]


@lru_cache(maxsize=None)
def dossier(i):
    k, ph, role, skill, lab, weak, code = CARDS[i]
    col = C[k]
    w, h = 360, 540
    im = rrect((w, h), 14, (12, 18, 16, 240), outline=(150, 172, 150, 255), width=2)
    d = ImageDraw.Draw(im)
    d.rectangle((2, 2, w - 3, 42), fill=(24, 32, 28, 255))
    d.text((16, 22), '干员档案', font=F('b', 18), fill=(225, 235, 225, 255), anchor='lm')
    d.text((w - 16, 22), 'OPERATOR FILE', font=F('m', 13), fill=(150, 172, 150, 255), anchor='rm')
    d.rectangle((2, 42, w - 3, 45), fill=col + (255,))
    im.alpha_composite(portrait(ph, 324, 236), (18, 58))
    for x, y, sx, sy in ((18, 58, 1, 1), (341, 58, -1, 1), (18, 293, 1, -1), (341, 293, -1, -1)):
        d.line((x, y, x + 24 * sx, y), fill=col + (255,), width=3)
        d.line((x, y, x, y + 24 * sy), fill=col + (255,), width=3)
    d.text((18, 304), NAMES[k], font=F('k', 46), fill=(255, 255, 255, 255))
    badge = pill(role, col, 24, (14, 16, 14), 42)
    im.alpha_composite(badge, (w - 18 - badge.width, 318))
    d.text((18, 384), '技能', font=F('r', 16), fill=(150, 172, 150, 255))
    d.text((18, 405), skill, font=F('b', 24), fill=(242, 244, 242, 255))
    d.text((18, 448), lab, font=F('r', 16), fill=(150, 172, 150, 255))
    d.text((18, 469), weak, font=F('b', 24), fill=col + (255,))
    rng = np.random.default_rng(i + 3)
    x = 18
    while x < 228:
        bw = int(rng.integers(1, 4))
        d.rectangle((x, 512, x + bw - 1, 528), fill=(130, 150, 130, 255))
        x += bw + int(rng.integers(2, 5))
    d.text((w - 18, 520), code, font=F('m', 14), fill=(150, 172, 150, 255), anchor='rm')
    return im


@lru_cache(maxsize=None)
def stamp_img(text, color, size=40):
    t = text_img(text, 'k', size, color)
    w, h = t.width - 2 * text_pad() + 48, t.height - 2 * text_pad() + 30
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((2, 2, w - 3, h - 3), 8, fill=(0, 0, 0, 90), outline=color + (255,), width=4)
    center_text(im, t, w / 2, h / 2)
    return im


@lru_cache(maxsize=None)
def grid_layer():
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for x in range(0, W, 40):
        d.line((x, 0, x, H), fill=(160, 200, 160, 16))
    for y in range(0, H, 40):
        d.line((0, y, W, y), fill=(160, 200, 160, 16))
    return im


# ---------------------------------------------------------------- 大红课程卡
@lru_cache(maxsize=None)
def course_card():
    w, h = 600, 330
    im = gradient(w, h, (96, 14, 16), (34, 4, 8), vertical=True)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((1, 1, w - 2, h - 2), 18, outline=(255, 86, 70, 255), width=3)
    d.text((30, 26), '红色品质 · 稀有课程', font=F('b', 18), fill=(255, 176, 160, 255))
    d.text((30, 56), '《影视鉴赏》', font=F('k', 62), fill=(255, 255, 255, 255))
    x = 30
    for chip in ('不点名', '开卷考', '2学分'):
        tw = F('b', 22).getlength(chip)
        d.rounded_rectangle((x, 160, x + tw + 32, 202), 21, fill=(122, 34, 34, 255), outline=(255, 150, 135, 255), width=2)
        d.text((x + 16, 181), chip, font=F('b', 22), fill=(255, 236, 230, 255), anchor='lm')
        x += tw + 48
    d.line((30, 228, w - 30, 228), fill=(150, 50, 45, 255), width=1)
    d.text((30, 268), '剩余名额', font=F('b', 22), fill=(255, 196, 186, 255), anchor='lm')
    d.text((152, 266), '8', font=F('m', 60), fill=GOLD + (255,), anchor='lm')
    cx, cy, r = w - 96, 262, 40
    d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=(200, 30, 30, 255), outline=GOLD + (255,))
    d.polygon([(cx, cy - r + 14), (cx + r - 14, cy), (cx, cy + r - 14), (cx - r + 14, cy)], fill=(255, 90, 70, 255))
    return masked(im, 18, 248)


@lru_cache(maxsize=None)
def course_small():
    """飞行用的小卡，自带红光。"""
    c = course_card().resize((240, 132), RS.LANCZOS)
    g = glow_box((240, 132), 10, (255, 50, 30), 14)
    im = g.copy()
    off = (g.width - c.width) // 2
    im.alpha_composite(c, (off, off))
    return im


@lru_cache(maxsize=None)
def dahong_tag():
    t = text_img('大红', 'k', 34, (255, 230, 160))
    w, h = 132, 60
    im = rrect((w, h), 10, (205, 26, 26, 255), outline=GOLD + (255,), width=3)
    center_text(im, t, w / 2, h / 2)
    return im


# ---------------------------------------------------------------- 弹窗
@lru_cache(maxsize=None)
def banner(text, sub, color, glow_color):
    """游戏结算那种大横幅：大字 + 两边细线 + 小字。"""
    t = text_img(text, 'k', 112, color, glow=16, glow_color=glow_color)
    s = text_img(sub, 'm', 24, (255, 240, 210))
    w, h = max(t.width, 900), t.height + 70
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    center_text(im, t, w / 2, t.height / 2)
    center_text(im, s, w / 2, t.height + 22)
    d = ImageDraw.Draw(im)
    sw = s.width / 2 - text_pad()
    d.line((w / 2 - sw - 260, t.height + 22, w / 2 - sw - 24, t.height + 22), fill=color + (220,), width=2)
    d.line((w / 2 + sw + 24, t.height + 22, w / 2 + sw + 260, t.height + 22), fill=color + (220,), width=2)
    return im


@lru_cache(maxsize=None)
def success_pop(title, sub):
    w, h = 460, 104
    im = rrect((w, h), 20, (14, 30, 22, 236), outline=GREEN + (255,), width=3)
    d = ImageDraw.Draw(im)
    d.ellipse((24, 24, 80, 80), fill=GREEN + (255,))
    d.line((38, 52, 49, 64), fill=(14, 30, 22, 255), width=7)
    d.line((48, 64, 68, 40), fill=(14, 30, 22, 255), width=7)
    d.text((100, 18), title, font=F('k', 36), fill=(255, 255, 255, 255))
    d.text((102, 66), sub, font=F('b', 18), fill=(170, 235, 195, 255))
    return im


@lru_cache(maxsize=None)
def full_card():
    w, h = 430, 196
    im = rrect((w, h), 16, (24, 26, 32, 238), outline=(120, 124, 136, 255), width=2)
    d = ImageDraw.Draw(im)
    d.text((24, 18), '选课结果', font=F('r', 18), fill=(170, 176, 190, 255))
    d.text((24, 48), '《影视鉴赏》', font=F('b', 30), fill=(235, 238, 245, 255))
    d.ellipse((24, 112, 84, 172), fill=(210, 60, 60, 255))
    d.line((40, 128, 68, 156), fill=(255, 255, 255, 255), width=6)
    d.line((68, 128, 40, 156), fill=(255, 255, 255, 255), width=6)
    d.text((104, 118), '名额已满', font=F('k', 42), fill=(160, 164, 176, 255))
    return im


@lru_cache(maxsize=None)
def notify_card():
    w, h = 680, 150
    im = rrect((w, h), 22, (246, 246, 248, 245))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((26, 26, 98, 98), 18, fill=(60, 110, 230, 255))
    d.text((62, 62), '教务', font=F('k', 22), fill=(255, 255, 255, 255), anchor='mm')
    d.text((122, 26), '教务系统通知 · 刚刚', font=F('r', 18), fill=(120, 124, 134, 255))
    d.text((122, 58), '您已被分配至：', font=F('b', 26), fill=(30, 32, 38, 255))
    d.text((122, 96), '周一早八《太极拳》', font=F('k', 32), fill=(214, 48, 48, 255))
    return im


@lru_cache(maxsize=None)
def rollcall_card():
    w, h = 320, 200
    im = rrect((w, h), 14, (248, 244, 232, 248), outline=(190, 180, 160, 255), width=2)
    d = ImageDraw.Draw(im)
    d.text((22, 18), '点名册 · 太极拳（周一早八）', font=F('b', 18), fill=(60, 56, 50, 255))
    d.line((22, 52, w - 22, 52), fill=(200, 190, 170, 255), width=2)
    d.text((22, 66), '1. 阿凯', font=F('b', 26), fill=(30, 30, 30, 255))
    d.text((22, 108), '2. ——', font=F('b', 26), fill=(170, 165, 155, 255))
    d.text((22, 150), '应到 1 人', font=F('b', 22), fill=(200, 60, 50, 255))
    return im


@lru_cache(maxsize=None)
def comic(text, fill, size=110, stroke=7):
    return text_img(text, 'k', size, fill, stroke=stroke, stroke_fill=(20, 16, 12), shadow=6)
