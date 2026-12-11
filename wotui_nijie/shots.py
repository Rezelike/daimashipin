# -*- coding: utf-8 -*-
"""镜头表：每个镜头的画面函数和台词。时长由 render_video.layout() 按配音长度自动排，凑满 60 秒。"""
import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from fx import (C, FOCUS, FPS, GOLD, GREEN, H, HAND_XJ_CATCH, NAMES, W, bg, clamp, comp, confetti, darken, ease, ease_back,
                ease_out, fade, flash, kb, kb_map, paste, ramp, ring, sparks, speed_lines, text_img, text_pad)
from ui import (banner, comic, course_card, course_small, dahong_tag, dossier, full_card, glow_box, grid_layer, hud_box,
                name_tag, notify_card, pill, rollcall_card, stamp_img, success_pop, trio_header, tt_badge)


def L(key, who, text, rate=15, show=None, gap=None, voices=None, sub=True, name=None):
    return dict(key=key, who=who, text=text, rate=rate, show=show or text, gap=gap, sub=sub,
                voices=voices or [(who, 0.0, 1.0, None)], name=NAMES.get(who, '') if name is None else name)


def shot(key, fn, mn, lines=(), flex=False, tt=False, box=False, lead=0.15, tail=0.3):
    return dict(key=key, fn=fn, min=mn, lines=list(lines), flex=flex, tt=tt, box=box, lead=lead, tail=tail)


# ---------------------------------------------------------------- 0～5 秒：撤离成功，三个陌生人，还有三分钟抢课
def sh_extract(lt, d, s):
    im = bg('extract', 'gold', lt / d, 1.02, 1.12)
    paste(im, text_img('烽火地带 · 行动结束', 'b', 22, (240, 226, 190), shadow=3), (190, 112), 1.0, ease_out(ramp(lt, 0.0, 0.3)))
    p = ramp(lt, 0.12, 0.45)
    if p > 0:
        paste(im, banner('撤离成功', 'EXTRACTION  SUCCESSFUL', (255, 228, 150), (255, 150, 40)), (W / 2, H / 2),
              0.72 + 0.28 * ease_back(p), ease_out(p))
    flash(im, lt, 0.12, 0.22, 0.45)
    return im


def sh_trio(lt, d, s):
    t = s['t0'] + lt
    im = Image.new('RGBA', (W, H), (6, 6, 9, 255))
    pw, gap = 424, 4
    frz = s['L']['L3'][0]
    for i, (k, name) in enumerate((('ak', 'ak_room'), ('xh', 'xh_room'), ('xj', 'xj_room'))):
        x0 = i * (pw + gap)
        fz = ease_out(ramp(t, frz, frz + 0.22)) if k != 'xh' else 0.0
        z = 1.06 + 0.05 * ease(lt / d) + 0.12 * fz
        pan = kb(name, 'night', 0.0, z, z, size=(pw, H))
        if fz > 0:
            pan = Image.blend(pan, pan.convert('L').convert('RGB'), 0.55 * fz)
        im.paste(pan, (x0, 0))
        comp(im, name_tag(k), x0 + 16, 90)
        if k in s['sp']:
            dr = ImageDraw.Draw(im)
            for j in range(4):
                hh = 6 + 14 * abs(math.sin(t * 13 + j * 1.7))
                bx = x0 + 156 + j * 8
                dr.rectangle((bx, 110 - hh / 2, bx + 4, 110 + hh / 2), fill=C[k] + (255,))
        if fz > 0:
            paste(im, comic('！', (255, 255, 255), 96, 5), (x0 + pw - 80, 220), 0.6 + 0.4 * ease_back(ramp(t, frz, frz + 0.2)), fz)
    comp(im, trio_header(), 0, 0)
    paste(im, text_img('23:57', 'm', 40, (255, 255, 255), shadow=3), (W - 100, 38))
    b = s['L']['L2'][0] + 0.55
    q = ramp(t, b, b + 0.25)
    if q > 0:
        paste(im, pill('距离选课开放 03:00', (220, 40, 40)), (W - 160, 160), 0.7 + 0.3 * ease_back(q), clamp(q * 2))
    return im


# ---------------------------------------------------------------- 5～17 秒：组队，干员档案，目标大红
def sh_lead(lt, d, s):
    t = s['t0'] + lt
    im = bg('xj_lead', 'night', lt / d, 1.04, 1.14)
    a, b = s['L']['L4']
    k = a + (b - a) * 0.62
    p = ease_out(ramp(t, k, k + 0.35))
    if p > 0:
        box = hud_box('组队模式', '烽火地带 · 三人小队', C['xj'])
        paste(im, box, (W - box.width / 2 - 40 + (1 - p) * 80, 210), 1.0, p)
    return im


def sh_dossier(lt, d, s):
    im = bg('warzone', 'red', lt / d, 1.12, 1.18, blur=10, dark=0.55)
    comp(im, grid_layer(), 0, 0)
    paste(im, text_img('OPERATOR FILES', 'm', 18, (170, 192, 170)), (W / 2, 52), 1.0, ease_out(ramp(lt, 0, 0.3)))
    for i in range(3):
        a = 0.05 + i * 0.42
        p = ease_out(ramp(lt, a, a + 0.42))
        if p > 0:
            paste(im, dossier(i), (W / 2 + (i - 1) * 396, H / 2 + 16 + (1 - p) * 140), 1.0, p)
    q = ramp(lt, 1.95, 2.13)
    if q > 0:
        paste(im, stamp_img('三人小队 · 组队完成', (255, 90, 80), 40), (W / 2, H / 2 + 60), 1.6 - 0.6 * ease_out(q), clamp(q * 1.4),
              rot=7)
    return im


def sh_vault(lt, d, s):
    t = s['t0'] + lt
    im = bg('vault', 'red', lt / d, 1.0, 1.08)
    sparks(im, lt, 5, 34, (0, 160, W, H), (255, 120, 60), 0.22)
    p = ramp(lt, 0.18, 0.5)
    if p > 0:
        cx, cy = W / 2, H / 2 + 6
        sc = 0.78 + 0.22 * ease_back(p)
        paste(im, glow_box((600, 330), 18, (255, 40, 30), 24), (cx, cy), sc, clamp(p) * (0.55 + 0.35 * math.sin(lt * 5)))
        paste(im, course_card(), (cx, cy), sc, ease_out(p))
        a, b = s['L']['L5']
        tg = a + (b - a) * 0.72
        q = ramp(t, tg, tg + 0.2)
        if q > 0:
            paste(im, dahong_tag(), (cx + 300 * sc - 40, cy - 165 * sc + 10), 1.5 - 0.5 * ease_out(q), clamp(q * 1.5), rot=-8)
    flash(im, lt, 0.18, 0.2, 0.35)
    return im


# ---------------------------------------------------------------- 17～25 秒：零点，教务系统战区
@lru_cache(maxsize=None)
def glitch_layers():
    base = text_img('服务器繁忙', 'k', 72, (255, 90, 80), glow=10, glow_color=(255, 30, 20))
    out = [base]
    for c in ((40, 220, 255), (255, 40, 40)):
        im = Image.new('RGBA', base.size, c + (0,))
        im.putalpha(base.getchannel('A'))
        out.append(im)
    return out


def glitch(im, lt):
    rng = np.random.default_rng(int(lt * FPS) + 7)
    if rng.random() < 0.12:
        return
    base, cyan, red = glitch_layers()
    cx, cy = W / 2 + int(rng.integers(-4, 5)), 214
    paste(im, cyan, (cx + int(rng.integers(-10, -2)), cy), 1.0, 0.55)
    paste(im, red, (cx + int(rng.integers(3, 11)), cy), 1.0, 0.55)
    paste(im, base, (cx, cy))


@lru_cache(maxsize=None)
def squad_row(k, role):
    im = Image.new('RGBA', (280, 40), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((4, 12, 20, 28), fill=C[k] + (255,))
    t = text_img(f'{NAMES[k]}  ·  {role}', 'b', 22, (255, 255, 255), shadow=3)
    comp(im, t, 32 - text_pad(shadow=3), 20 - t.height / 2)
    return im


def sh_warzone(lt, d, s):
    im = bg('warzone', 'red', lt / d, 1.0, 1.1)
    flip = 0.35
    darken(im, 0.88 * (1 - ease_out(ramp(lt, flip, flip + 0.6))))
    if lt < flip + 0.7:
        after = lt >= flip
        txt = text_img('00:00:00' if after else '23:59:59', 'm', 120, (255, 240, 235) if after else (210, 210, 216),
                       glow=12 if after else 0, glow_color=(255, 60, 50))
        a = 1.0 - ramp(lt, flip + 0.35, flip + 0.7)
        sc = 1.0 + (0.18 * (1 - ease_out(ramp(lt, flip, flip + 0.3))) if after else 0.0)
        paste(im, txt, (W / 2, H / 2 - 20), sc, a)
        if after:
            paste(im, text_img('选课系统 · 开放', 'b', 30, (255, 220, 210), shadow=3), (W / 2, H / 2 + 80), 1.0, a)
            k = ramp(lt, flip, flip + 0.5)
            ring(im, (W / 2, H / 2 - 20), 80 + 900 * ease_out(k), 6, (255, 120, 100), 1 - k)
    flash(im, lt, flip, 0.3, 0.8)
    q = ease_out(ramp(lt, 0.95, 1.35))
    if q > 0:
        paste(im, text_img('进入战区', 'b', 22, (255, 200, 190), shadow=3), (118 - (1 - q) * 60, 112), 1.0, q)
        paste(im, text_img('教务系统', 'k', 64, (255, 255, 255), shadow=5, glow=8, glow_color=(255, 60, 40)), (196 - (1 - q) * 60, 168),
              1.0, q)
    if lt > 1.3:
        glitch(im, lt)
    q2 = ease_out(ramp(lt, 1.1, 1.5))
    if q2 > 0:
        for i, (k, role) in enumerate((('ak', '突击'), ('xh', '工程'), ('xj', '侦察'))):
            paste(im, squad_row(k, role), (200, H - 210 + i * 42), 1.0, q2)
    return im


def sh_rage(lt, d, s):
    rng = np.random.default_rng(int(lt * FPS) + 11)
    im = bg('ak_rage', 'red', lt / d, 1.12, 1.2, shake=(rng.uniform(-5, 5), rng.uniform(-4, 4)))
    p = ease_back(ramp(lt, 0.05, 0.25))
    if p > 0:
        paste(im, pill('红温 99℃', (225, 40, 30), 26, h=50), (W - 150, 112), (0.7 + 0.3 * p) * (1 + 0.05 * math.sin(lt * 20)),
              clamp(p))
    return im


def sh_calm(lt, d, s):
    t = s['t0'] + lt
    a = s['L']['L7c'][0]
    punch = 0.08 * ease_out(ramp(t, a, a + 0.12))
    im = bg('xh_calm', 'cold', lt / d, 1.04 + punch, 1.12 + punch)
    p = ease_out(ramp(lt, 0.25, 0.55))
    if p > 0:
        paste(im, pill('状态：稳如老狗', (30, 120, 170), 22, h=44), (W - 170 + (1 - p) * 60, 112), 1.0, p)
    if t >= a:
        q = ramp(t, a, a + 0.15)
        paste(im, text_img('点！', 'k', 150, (255, 255, 255), glow=18, glow_color=(80, 200, 255), shadow=6), (W / 2, H / 2 - 30),
              1.4 - 0.4 * ease_out(q), clamp(q * 2))
    flash(im, t, a, 0.2, 0.6)
    return im


# ---------------------------------------------------------------- 25～31 秒：抢到了，学姐没抢到
def sh_click(lt, d, s):
    im = bg('click', 'night', lt / d, 1.12, 1.4)
    speed_lines(im, lt)
    p = ramp(lt, 0.22, 0.42)
    if p > 0:
        paste(im, success_pop('叮！选课成功', '《影视鉴赏》 · 剩余名额 0'), (W / 2, 150 - (1 - ease_out(p)) * 60),
              0.8 + 0.2 * ease_back(p), clamp(p * 2))
    flash(im, lt, 0.0, 0.14, 0.5)
    return im


def sh_cheer(lt, d, s):
    t = s['t0'] + lt
    im = bg('ak_cheer', 'warm', lt / d, 1.14, 1.02)
    a = s['L']['L8'][0]
    p = ramp(t, a, a + 0.22)
    if p > 0:
        confetti(im, t - a, seed=8)
        paste(im, text_img('出大红了！！！', 'k', 100, (255, 236, 200), glow=16, glow_color=(255, 50, 40), glow_k=2, shadow=5),
              (W / 2, H / 2 + 150), 0.6 + 0.4 * ease_back(p), clamp(p * 2))
    return im


def sh_sad(lt, d, s):
    im = bg('xj_sad', 'cold', lt / d, 1.02, 1.1)
    p = ease_out(ramp(lt, 0.1, 0.45))
    paste(im, full_card(), (W - 270, 230 - (1 - p) * 30), 1.0, p)
    return im


# ---------------------------------------------------------------- 31～36 秒：我退，你接
def sh_serious(lt, d, s):
    t = s['t0'] + lt
    im = bg('ak_serious', 'night', lt / d, 1.05, 1.16)
    b = s['L']['L10'][1]
    p = ease_out(ramp(t, b + 0.05, b + 0.5))
    if p > 0:
        darken(im, 0.45 * p)
        paste(im, text_img('我退，你接', 'k', 96, (255, 255, 255), glow=10, glow_color=(255, 120, 100), shadow=6), (W / 2, H / 2 - 10),
              1.08 - 0.08 * p, p)
    return im


def sh_shock(lt, d, s):
    im = bg('xh_shock', 'cold', ease_out(lt / d), 1.06, 1.2)
    p = ease_out(ramp(lt, 0.1, 0.6))
    paste(im, pill(f'实时在线 {int(1200 + 2642 * p):,} 人', (200, 36, 36), 22, h=44), (W - 170, 112), 1.0, clamp(p * 3))
    return im


def sh_give(lt, d, s):
    fx_, fy_ = FOCUS['ak_serious']
    return bg('ak_serious', 'red', lt / d, 1.32, 1.42, f0=(fx_, fy_ - 0.04))


# ---------------------------------------------------------------- 36～44 秒：打嗝，三二一，交接
def refresh_ring(im, c, left):
    ov = Image.new('RGBA', (140, 140), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.ellipse((10, 10, 130, 130), fill=(0, 0, 0, 120), outline=(255, 255, 255, 80), width=8)
    d.arc((10, 10, 130, 130), -90, -90 + 360 * left / 5, fill=C['xh'] + (255,), width=8)
    n = text_img(f'{math.ceil(left)}s', 'm', 40, (255, 255, 255))
    comp(ov, n, 70 - n.width / 2, 60 - n.height / 2)
    t2 = text_img('刷新', 'b', 16, (200, 230, 255))
    comp(ov, t2, 70 - t2.width / 2, 98 - t2.height / 2)
    comp(im, ov, c[0] - 70, c[1] - 70)


def sh_count(lt, d, s):
    t = s['t0'] + lt
    hic = s['L']['L13b'][0]
    k = ramp(t, hic, hic + 0.35)
    shake = (0.0, 0.0)
    if 0 < k < 1:
        amp = 16 * (1 - k)
        shake = (amp * math.sin(t * 95), amp * math.cos(t * 71))
    im = bg('xh_count', 'cold', lt / d, 1.06, 1.14, shake=shake)
    refresh_ring(im, (W - 110, 150), 5 - (lt % 5))
    if t >= hic:
        q = ramp(t, hic, hic + 0.16)
        paste(im, comic('嗝！', (255, 222, 60)), (W * 0.76, H * 0.5), 1.5 - 0.5 * ease_out(q), clamp(q * 2), rot=10)
    q0 = s['L']['L14'][0]
    if t >= q0:
        q = ramp(t, q0, q0 + 0.16)
        paste(im, comic('？？？', (255, 255, 255), 120, 6), (W / 2 - 200, 230), 1.4 - 0.4 * ease_out(q), clamp(q * 2))
    return im


def sh_split(lt, d, s):
    t = s['t0'] + lt
    im = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    im.paste(kb('ak_serious', 'red', lt / d, 1.12, 1.18, size=(638, H)), (0, 0))
    im.paste(kb('xj_room', 'warm', lt / d, 1.12, 1.18, size=(638, H)), (642, 0))
    ImageDraw.Draw(im).rectangle((638, 0, 641, H), fill=(255, 255, 255, 255))
    comp(im, name_tag('ak'), 24, 24)
    comp(im, name_tag('xj'), W - 24 - 128, 24)
    keys = ('L15b', 'L15c', 'L15d')
    for i, (n, k) in enumerate(zip('321', keys)):
        a = s['L'][k][0]
        nxt = s['L'][keys[i + 1]][0] if i < 2 else a + 0.6
        if a <= t < nxt:
            q = ramp(t, a, a + 0.15)
            paste(im, text_img(n, 'm', 220, (255, 255, 255), glow=18, glow_color=(255, 80, 60), shadow=6), (W / 2, H / 2 - 40),
                  1.5 - 0.5 * ease_out(q), clamp(q * 2))
    press = s['L']['L15d'][0] + 0.28
    pr = ease_out(ramp(t, press, press + 0.1))
    for cx, label, col in ((320, '退课', (220, 50, 45)), (W - 320, '选课', (40, 170, 90))):
        paste(im, pill(label, col, 34, h=72), (cx, H - 175), 1.0 - 0.06 * pr, 1.0)
        if pr > 0:
            k = ramp(t, press, press + 0.4)
            ring(im, (cx, H - 175), 60 + 90 * k, 5, (255, 255, 255), 1 - k)
    flash(im, t, press, 0.25, 0.7)
    return im


def bez(p, pts):
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = pts
    u = 1 - p
    return (u ** 3 * x0 + 3 * u * u * p * x1 + 3 * u * p * p * x2 + p ** 3 * x3,
            u ** 3 * y0 + 3 * u * u * p * y1 + 3 * u * p * p * y2 + p ** 3 * y3)


PATH = ((-150, 560), (380, 140), (860, 300), (W + 170, 90))


def sh_hands(lt, d, s):
    im = bg('hands', 'red', lt / d, 1.0, 1.07)
    p = ramp(lt, 0.05, d)
    card = course_small()
    for j in range(6, 0, -1):
        q = p - j * 0.03
        if q > 0:
            paste(im, card, bez(q, PATH), 0.9, 0.1 * (7 - j) / 6, rot=-18 + 36 * q)
    x, y = bez(p, PATH)
    paste(im, card, (x, y), 1.0, 1.0, rot=-18 + 36 * p)
    sparks(im, lt, 21, 18, (x - 160, y - 40, x + 40, y + 120), (255, 150, 80), 1.2)
    return im


def sh_catch(lt, d, s):
    z0, z1 = 1.0, 1.05
    im = bg('xj_catch', 'red', lt / d, z0, z1)
    hx, hy = kb_map('xj_catch', lt / d, z0, z1, HAND_XJ_CATCH)
    arrive = 0.55 * d
    card = course_small()
    if lt < arrive:
        q = ease_out(lt / arrive)
        for j in range(5, 0, -1):
            qq = max(0.0, q - j * 0.05)
            paste(im, card, (-160 + (hx + 160) * qq, 80 + (hy - 80) * qq), 0.9, 0.08 * (6 - j), rot=25 * (1 - qq))
        paste(im, card, (-160 + (hx + 160) * q, 80 + (hy - 80) * q), 1.0 - 0.25 * q, 1.0, rot=25 * (1 - q))
    else:
        paste(im, card, (hx, hy + 12), 0.75, 1.0, rot=-4)
        k = ramp(lt, arrive, arrive + 0.45)
        ring(im, (hx, hy), 40 + 300 * ease_out(k), 6, GOLD, 1 - k)
        q = ramp(lt, arrive + 0.15, arrive + 0.4)
        if q > 0:
            paste(im, success_pop('选课成功', '《影视鉴赏》 · 学姐'), (W / 2, H - 170), 0.8 + 0.2 * ease_back(q), clamp(q * 2))
    flash(im, lt, arrive, 0.22, 0.75)
    return im


# ---------------------------------------------------------------- 44～51 秒：撤离成功，已老实
def sh_joy(lt, d, s):
    im = bg('xj_joy', 'warm', lt / d, 1.04, 1.12)
    confetti(im, lt, seed=19, n=80)
    p = ramp(lt, 0.0, 0.3)
    out = 1 - ramp(lt, 1.0, 1.35)
    if out > 0:
        paste(im, banner('撤离成功', 'EXTRACTION  SUCCESSFUL', (255, 228, 150), (255, 150, 40)), (W / 2, H / 2 - 40),
              0.6 + 0.25 * ease_back(p), clamp(p * 2) * out)
    return im


def sh_blank(lt, d, s):
    t = s['t0'] + lt
    im = bg('ak_blank', 'cold', lt / d, 1.02, 1.08)
    p = ease_out(ramp(lt, 0.05, 0.4))
    out = 1 - ramp(lt, 1.6, 1.9)
    if p > 0 and out > 0:
        paste(im, notify_card(), (W / 2, 190 - (1 - p) * 110), 1.0, p * out)
    a = s['L']['L17'][0]
    q = ramp(t, a, a + 0.18)
    if q > 0:
        paste(im, stamp_img('已老实', (240, 240, 240), 56), (W - 250, H / 2 + 30), 1.6 - 0.6 * ease_out(q), clamp(q * 1.5), rot=8)
    return im


# ---------------------------------------------------------------- 51～60 秒：周一早八
def sh_field(lt, d, s):
    im = bg('fog_field', 'fog', lt / d, 1.0, 1.06)
    p = ease_out(ramp(lt, 0.1, 0.5))
    paste(im, text_img('周一 08:00', 'b', 60, (255, 255, 255), shadow=5), (230, 130), 1.0, p)
    paste(im, text_img('东区操场 · 早八太极拳', 'b', 24, (235, 240, 245), shadow=4), (214, 198), 1.0, p)
    return im


def sh_run(lt, d, s):
    return bg('fog_run', 'fog', lt / d, 1.04, 1.14)


def sh_turn(lt, d, s):
    return bg('fog_field', 'fog', lt / d, 1.38, 1.46, f0=(0.52, 0.36))


def sh_reply(lt, d, s):
    return bg('fog_run', 'fog', lt / d, 1.4, 1.48, f0=(0.70, 0.32))


def sh_teacher(lt, d, s):
    im = bg('teacher', 'fog', lt / d, 1.05, 1.12)
    p = ease_out(ramp(lt, 0.1, 0.45))
    paste(im, rollcall_card(), (250 - (1 - p) * 60, H / 2 - 30), 1.0, p, rot=3)
    return im


@lru_cache(maxsize=None)
def bottom_shade(h=320):
    a = np.zeros((h, W, 4), np.uint8)
    a[..., 3] = (np.linspace(0, 1, h) ** 1.4 * 215)[:, None].astype(np.uint8)
    return Image.fromarray(a, 'RGBA')


def sh_final(lt, d, s):
    t = s['t0'] + lt
    im = Image.new('RGBA', (W, H), (240, 240, 240, 255))
    pw, gap = 424, 4
    panels = (('xh', 'fog_run', (0.36, 0.42)), ('ak', 'fog_field', (0.52, 0.50)), ('xj', 'fog_run', (0.70, 0.45)))
    for i, (k, name, f) in enumerate(panels):
        z = 1.05 + 0.04 * ease(lt / d)
        im.paste(kb(name, 'warm', 0.0, z, z, f0=f, size=(pw, H)), (i * (pw + gap), 0))
        comp(im, fade(name_tag(k), ease_out(ramp(lt, 0.0, 0.3))), i * (pw + gap) + 16, 30)
    a, b = s['L']['L23']
    p = ramp(t, a, a + 0.25)
    out = 1 - ramp(t, b + 0.4, b + 0.8)
    if p > 0 and out > 0:
        paste(im, text_img('我们是搭子！', 'k', 96, (255, 255, 255), glow=14, glow_color=(255, 170, 80), shadow=6), (W / 2, H / 2 - 40),
              0.7 + 0.3 * ease_back(p), clamp(p * 2) * out)
    c = ease_out(ramp(t, b + 0.5, b + 1.0))
    if c > 0:
        comp(im, fade(bottom_shade(), c), 0, H - 320)
        paste(im, text_img('这一局，最大的大红是搭子。', 'k', 44, (255, 255, 255), shadow=5), (W / 2, H - 168), 1.0, c)
        paste(im, text_img('在TT语音，永远有人并肩相伴。', 'b', 32, GOLD, shadow=4), (W / 2, H - 108), 1.0,
              ease_out(ramp(t, b + 0.8, b + 1.3)))
        paste(im, tt_badge(48), (W - 110, 64), 1.0, ease_out(ramp(t, b + 1.0, b + 1.4)))
    return im


# ---------------------------------------------------------------- 镜头表
TWO = [('ak', 0.0, 0.9, None), ('xj', 0.04, 0.9, None)]
SHOTS = [
    shot('extract', sh_extract, 1.2, flex=True, box=True),
    shot('trio', sh_trio, 3.4, [
        L('L1', 'ak', '再来一把！', 15),
        L('L2', 'xh', '完了，还有三分钟抢课。', 25, show='……完了，还有三分钟抢课。', gap=0.15),
        L('L3', 'ak', '我也要抢！', 20, voices=TWO, name='阿凯&学姐', gap=0.18),
    ], lead=0.12, tail=0.25),
    shot('lead', sh_lead, 2.6, [L('L4', 'xj', '别各抢各的，按烽火地带的打法，三人小队！', 35)], tt=True),
    shot('dossier', sh_dossier, 2.6, flex=True),
    shot('vault', sh_vault, 3.6, [L('L5', 'xj', '目标，影视鉴赏。不点名，开卷考，两学分，只剩八个名额。', 40,
                                    show='目标：《影视鉴赏》，不点名，开卷考，两学分，只剩8个名额。')], tt=True, lead=0.25),
    shot('warzone', sh_warzone, 2.2, flex=True, box=True),
    shot('rage', sh_rage, 1.0, [L('L6', 'ak', '卡了卡了！', 22)], tt=True, lead=0.08, tail=0.2),
    shot('calm', sh_calm, 3.0, [
        L('L7a', 'xh', '别慌，零点必崩，三秒复活。', 30),
        L('L7b', 'xh', '等我口令。', 5, show='等我口令……', gap=0.15),
        L('L7c', 'xh', '点！', 0, gap=0.25),
    ], tt=True, tail=0.22),
    shot('click', sh_click, 0.8),
    shot('cheer', sh_cheer, 1.2, [L('L8', 'ak', '出大红了！', 15, show='出大红了！！！', sub=False)], tt=True, lead=0.05, tail=0.35),
    shot('sad', sh_sad, 2.2, [L('L9', 'xj', '没事，延毕也挺好。', 5, show='……没事，延毕也挺好。')], tt=True, lead=0.4),
    shot('serious', sh_serious, 2.4, [L('L10', 'ak', '学姐，我退，你接。', 0)], tt=True, lead=0.22, tail=0.75),
    shot('shock', sh_shock, 1.5, [L('L11', 'xh', '疯了？几千人盯着呢！', 30)], tt=True, lead=0.08, tail=0.2),
    shot('give', sh_give, 1.5, [L('L12', 'ak', '大红给你，你先撤。', 10)], tt=True, lead=0.1, tail=0.28),
    shot('count', sh_count, 2.6, [
        L('L13a', 'xh', '五秒一刷新，我数到一，', 30, show='五秒一刷新，我数到一——'),
        L('L13b', 'xh', '嗝！', 0, gap=0.05, sub=False),
        L('L14', 'ak', '啊？', 0, voices=TWO, name='阿凯&学姐', gap=0.22, sub=False),
    ], tt=True, tail=0.28),
    shot('split', sh_split, 2.4, [
        L('L15a', 'xh', '继续！', 10, show='……继续！'),
        L('L15b', 'xh', '三！', 0, gap=0.2),
        L('L15c', 'xh', '二！', 0, gap=0.2),
        L('L15d', 'xh', '一！', 0, gap=0.2),
    ], tail=0.4),
    shot('hands', sh_hands, 1.3, flex=True, box=True),
    shot('catch', sh_catch, 1.3, flex=True),
    shot('joy', sh_joy, 2.3, [
        L('L16', 'xj', '我能毕业了！', 8),
        L('L16b', 'ak', '好耶！', 10, show='（语音里炸成一锅粥）', name='', gap=0.12,
          voices=[('ak', 0.0, 0.8, '好耶！'), ('xh', 0.25, 0.8, '嗝！')]),
    ], tt=True, lead=0.45),
    shot('blank', sh_blank, 3.2, [
        L('L17', 'ak', '已老实。', -10, show='……已老实。'),
        L('L18', 'xj', '周一早八，我们陪你。', 25, gap=0.2),
    ], tt=True, lead=1.15),
    shot('field', sh_field, 1.3, flex=True),
    shot('run', sh_run, 1.2, [L('L19', 'xh', '嗝。', 0)], lead=0.65, tail=0.15),
    shot('turn', sh_turn, 1.1, [L('L20', 'ak', '打嗝的那个？', 8, show='……打嗝的那个？')], lead=0.12, tail=0.15),
    shot('reply', sh_reply, 1.3, [L('L21', 'xj', '还有那个差点延毕的。', 25)], lead=0.08, tail=0.2),
    shot('teacher', sh_teacher, 2.0, [L('L22', 'teacher', '后排三个，名单上就一个啊？', 30)]),
    shot('final', sh_final, 3.4, [
        L('L23', 'ak', '我们是搭子！', 10, sub=False,
          voices=[('ak', 0.0, 0.75, None), ('xh', 0.03, 0.7, None), ('xj', 0.05, 0.75, None)]),
    ], flex=True, tail=2.5),
]
