#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""《我退，你接》60 秒样片。

照片在 photos/，由 gen_photos.py 用开源模型生成；镜头运动、调色、颗粒、TT语音房间、干员档案、大红课程卡、
弹窗和字幕都在这里用代码做（shots.py / ui.py / fx.py），配音和音效在 audio.py。

    python wotui_nijie/render_video.py                  # 出成片 我退你接_样片.mp4
    python wotui_nijie/render_video.py --stills mid     # 每个镜头中间取一帧，拼成 .assets/stills.jpg
    python wotui_nijie/render_video.py --stills 3.2,9   # 指定秒数取帧
"""
import argparse
import bisect
import math
import os
import subprocess
import sys
import time

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import audio as A  # noqa: E402
import fx  # noqa: E402
import shots as S  # noqa: E402
import ui  # noqa: E402

CACHE = os.path.join(HERE, '.assets')
OUT = os.path.join(HERE, '我退你接_样片.mp4')
DUR = 60.0
BOX = 70        # 电影遮幅的黑边高度
SUBS = []
STARTS = []


def all_lines():
    return [ln for s in S.SHOTS for ln in s['lines']]


def layout(voices):
    """按配音长度排每个镜头的时长，再用 flex 镜头把总长凑成 60 秒。"""
    for s in S.SHOTS:
        cur, s['Lr'] = 0.0, {}
        for i, ln in enumerate(s['lines']):
            cur += ln['gap'] if ln['gap'] is not None else (s['lead'] if i == 0 else 0.12)
            d = voices[ln['key']][1]
            s['Lr'][ln['key']] = (cur, cur + d)
            cur += d
        s['need'] = cur + s['tail'] if s['lines'] else 0.0
        s['d'] = max(s['min'], s['need'])
    raw = sum(s['d'] for s in S.SHOTS)
    for _ in range(4):
        diff = DUR - sum(s['d'] for s in S.SHOTS)
        flex = [s for s in S.SHOTS if s['flex']]
        room = sum(s['d'] for s in flex)
        if abs(diff) < 1e-6 or room <= 0:
            break
        for s in flex:
            s['d'] = fx.clamp(s['d'] + diff * s['d'] / room, max(s['need'], s['min']), 1.8 * s['min'])
    diff = DUR - sum(s['d'] for s in S.SHOTS)
    S.SHOTS[-1]['d'] += diff
    if S.SHOTS[-1]['d'] < S.SHOTS[-1]['need']:
        print(f'！！最后一个镜头不够长：{S.SHOTS[-1]["d"]:.2f} < {S.SHOTS[-1]["need"]:.2f}')
    t = 0.0
    STARTS.clear()
    for s in S.SHOTS:
        s['t0'], s['t1'] = t, t + s['d']
        s['L'] = {k: (t + a, t + b) for k, (a, b) in s['Lr'].items()}
        STARTS.append(t)
        t += s['d']
    print(f'按配音排出来 {raw:.2f}s，调整到 {t:.2f}s')
    for s in S.SHOTS:
        print(f"  {s['key']:<8} {s['t0']:6.2f} – {s['t1']:6.2f}  ({s['d']:.2f}s)")
    SUBS.clear()
    for s in S.SHOTS:
        for ln in s['lines']:
            if ln['sub']:
                a, b = s['L'][ln['key']]
                SUBS.append([a, b + 0.35, ln])
    SUBS.sort(key=lambda x: x[0])
    for i in range(len(SUBS) - 1):
        SUBS[i][1] = min(SUBS[i][1], SUBS[i + 1][0])


def shot_at(t):
    return S.SHOTS[max(0, bisect.bisect_right(STARTS, t) - 1)]


def speakers(t):
    out = set()
    for s in S.SHOTS:
        if s['t0'] - 2 <= t <= s['t1'] + 2:
            for ln in s['lines']:
                a, b = s['L'][ln['key']]
                if a <= t <= b:
                    out |= {v[0] for v in ln['voices']}
    return out


def subtitles(im, t):
    for a, b, ln in SUBS:
        if a <= t < b:
            img = ui.sub_img(ln['name'], ln['show'], ln['who'])
            fx.paste(im, img, (fx.W / 2, fx.H - 50), 1.0, min(1.0, (t - a) / 0.08, (b - t) / 0.1))
            return


def frame(t, idx):
    s = shot_at(t)
    s['sp'] = speakers(t)
    im = s['fn'](t - s['t0'], s['d'], s)
    im = fx.film(im, idx)
    if s['box']:
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, fx.W, BOX), fill=(0, 0, 0, 255))
        d.rectangle((0, fx.H - BOX, fx.W, fx.H), fill=(0, 0, 0, 255))
    if s['tt']:
        ui.tt_strip(im, t, s['sp'])
    subtitles(im, t)
    return im.convert('RGB')


def sound(voices, path):
    SA, hero = A.SA, A.hero
    T0 = {s['key']: s['t0'] for s in S.SHOTS}
    T1 = {s['key']: s['t1'] for s in S.SHOTS}
    Ls = {k: v for s in S.SHOTS for k, v in s['L'].items()}
    ev, mu = [], []

    def e(x, t, g):
        ev.append((x, t, g))

    def m(x, t, g):
        mu.append((x, t, g))

    e(hero.sfx_whoosh(0.4), T0['extract'], 0.3)
    e(SA.sfx_fanfare(), T0['extract'] + 0.12, 0.5)
    e(hero.sfx_lock(), T0['trio'], 0.35)
    for k in ('L1', 'L2'):
        e(SA.sfx_pop(), max(0.0, Ls[k][0] - 0.05), 0.12)
    e(SA.sfx_dong(), Ls['L3'][0], 0.45)
    m(SA.pad([110.0, 164.81, 220.0, 261.63], T0['dossier'] - T0['trio'] + 0.3, 1.5, 0.6, 0.5), T0['trio'], 0.22)
    for i in range(3):
        e(hero.sfx_lock(), T0['dossier'] + 0.05 + i * 0.42, 0.4)
    e(SA.sfx_thud(), T0['dossier'] + 1.95, 0.6)
    m(SA.music_heist(T0['warzone'] - T0['dossier'], bpm=112), T0['dossier'], 0.26)
    e(SA.sfx_swell(0.5), T0['vault'], 0.3)
    e(hero.sfx_ding(), T0['vault'] + 0.2, 0.3)
    a, b = Ls['L5']
    e(SA.sfx_coin(), a + (b - a) * 0.72, 0.45)
    for k in range(3):
        e(SA.sfx_tap(), T0['warzone'] + k * 0.11, 0.4)
    e(SA.sfx_dong(), T0['warzone'] + 0.35, 0.85)
    e(hero.sfx_whoosh(0.5), T0['warzone'] + 0.35, 0.4)
    e(A.sfx_crowd(T0['calm'] - T0['warzone']), T0['warzone'] + 0.5, 0.28)
    e(A.sfx_glitch(0.5), T0['warzone'] + 1.3, 0.3)
    m(SA.music_heist(T1['click'] - T0['warzone'] - 0.35, bpm=128), T0['warzone'] + 0.35, 0.42)
    e(SA.sfx_buzz(), Ls['L6'][0], 0.35)
    e(SA.sfx_click(), Ls['L7c'][0], 0.6)
    e(SA.sfx_dong(), Ls['L7c'][0], 0.55)
    e(SA.sfx_zoom(), T0['click'], 0.25)
    e(SA.sfx_click(), T0['click'] + 0.05, 0.6)
    e(hero.sfx_ding(), T0['click'] + 0.25, 0.5)
    e(SA.sfx_fanfare(), Ls['L8'][0], 0.5)
    e(SA.sfx_buzz(), T0['sad'] + 0.1, 0.15)
    m(SA.pad([130.81, 155.56, 196.0, 261.63], T1['give'] - T0['sad'], 1.6, 1.0, 0.8), T0['sad'] + 0.2, 0.26)
    e(SA.sfx_thud(), Ls['L10'][1] + 0.05, 0.5)
    e(hero.sfx_whoosh(0.3), T0['shock'], 0.3)
    e(SA.sfx_heart(T1['split'] - T0['give'], 0.75), T0['give'], 0.45)
    e(SA.sfx_pop(), Ls['L13b'][0], 0.35)
    e(SA.sfx_zoom(), Ls['L14'][0], 0.25)
    m(SA.music_heist(T1['split'] - T0['count'], bpm=140), T0['count'], 0.3)
    for k in ('L15b', 'L15c', 'L15d'):
        e(A.sfx_beep(), Ls[k][0], 0.45)
    press = Ls['L15d'][0] + 0.28
    e(SA.sfx_click(), press, 0.7)
    e(SA.sfx_dong(), press, 0.8)
    e(SA.sfx_choir(T1['catch'] - T0['hands'] + 0.4), T0['hands'], 0.5)
    e(hero.sfx_whoosh(0.7), T0['hands'] + 0.15, 0.45)
    e(SA.sfx_swell(1.0), T0['catch'], 0.3)
    arrive = T0['catch'] + 0.55 * (T1['catch'] - T0['catch'])
    e(SA.sfx_thud(), arrive, 0.7)
    e(hero.sfx_ding(), arrive, 0.45)
    e(SA.sfx_coin(), arrive + 0.15, 0.4)
    e(SA.sfx_fanfare(), T0['joy'], 0.55)
    m(SA.music_playful(T1['joy'] - T0['joy'] - 0.5, bpm=140), T0['joy'] + 0.5, 0.26)
    e(hero.sfx_ding(), T0['blank'] + 0.05, 0.35)
    e(A.sfx_trombone(), T0['blank'] + 0.4, 0.42)
    e(SA.sfx_thud(), Ls['L17'][0], 0.5)
    e(SA.sfx_wind(T1['teacher'] - T0['field']), T0['field'], 0.16)
    e(A.sfx_birds(2.4), T0['field'] + 0.1, 0.2)
    e(SA.sfx_steps(T1['run'] - T0['run'], 6.5), T0['run'], 0.35)
    m(SA.music_playful(T1['teacher'] - T0['field'], bpm=118), T0['field'], 0.22)
    m(SA.pad([261.63, 329.63, 392.0, 523.25], DUR - T0['final'], 1.4, 0.3, 1.0), T0['final'], 0.38)
    e(A.sfx_arp(), Ls['L23'][1] + 0.5, 0.35)
    lines_at = [(k, v[0]) for k, v in Ls.items()]
    return A.write_mix(path, DUR, voices, lines_at, ev, mu)


def stills(times, path):
    tiles = []
    for t in times:
        im = frame(t, int(t * fx.FPS)).resize((640, 360), fx.RS.LANCZOS)
        ImageDraw.Draw(im).text((8, 6), f'{t:.2f}s {shot_at(t)["key"]}', font=fx.F('m', 18), fill=(255, 255, 0))
        tiles.append(im)
    cols = 3
    rows = math.ceil(len(tiles) / cols)
    sheet = Image.new('RGB', (640 * cols, 360 * rows), (0, 0, 0))
    for i, im in enumerate(tiles):
        sheet.paste(im, ((i % cols) * 640, (i // cols) * 360))
    sheet.save(path, quality=86)
    print('静帧：', path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stills', default='')
    ap.add_argument('--out', default=OUT)
    a = ap.parse_args()
    os.makedirs(CACHE, exist_ok=True)
    voices = A.build_voices(all_lines())
    layout(voices)
    if a.stills:
        if a.stills == 'mid':
            times = [(s['t0'] + s['t1']) / 2 for s in S.SHOTS]
        else:
            times = [float(x) for x in a.stills.split(',')]
        stills(times, os.path.join(CACHE, 'stills.jpg'))
        return
    wav = sound(voices, os.path.join(CACHE, 'mix.wav'))
    silent = os.path.join(CACHE, 'video_silent.mp4')
    n = int(round(DUR * fx.FPS))
    w = imageio_ffmpeg.write_frames(silent, (fx.W, fx.H), fps=fx.FPS, codec='libx264', quality=None, macro_block_size=1,
                                    output_params=['-crf', '23', '-preset', 'slow'])   # CRF 17 有 110MB，超过 GitHub 上限
    w.send(None)
    t0 = time.time()
    for i in range(n):
        w.send(np.ascontiguousarray(np.asarray(frame(i / fx.FPS, i))))
        if i % 150 == 0:
            print(f'  第 {i}/{n} 帧  {time.time() - t0:.0f}s', flush=True)
    w.close()
    subprocess.run([A.hero.FFMPEG, '-y', '-loglevel', 'error', '-i', silent, '-i', wav, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                    '-shortest', '-movflags', '+faststart', a.out], check=True)
    print('完成：', a.out, f'{time.time() - t0:.0f}s')


if __name__ == '__main__':
    main()
