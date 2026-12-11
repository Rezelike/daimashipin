# -*- coding: utf-8 -*-
"""配音（edge-tts）、合成音效和配乐、混音。音效函数大多复用 shicheng_v50/sample_audio.py。"""
import hashlib
import os
import subprocess
import sys
import time
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'shicheng_v50'))
import render_hero_select as hero  # noqa: E402
import sample_audio as SA  # noqa: E402

SR = hero.SR
TTS_DIR = os.path.join(HERE, '.assets', 'tts')
RNG = np.random.default_rng(925)

VOICES = dict(ak=('zh-CN-YunjianNeural', '+0Hz'), xh=('zh-CN-YunxiNeural', '+4Hz'), xj=('zh-CN-XiaoxiaoNeural', '+0Hz'),
              teacher=('zh-CN-liaoning-XiaobeiNeural', '+0Hz'))


def tts_one(vk, text, rate):
    voice, pitch = VOICES[vk]
    os.makedirs(TTS_DIR, exist_ok=True)
    h = hashlib.md5(f'{voice}|{pitch}|{rate}|{text}'.encode()).hexdigest()[:10]
    mp3 = os.path.join(TTS_DIR, f'{vk}_{h}.mp3')
    if not os.path.exists(mp3) or os.path.getsize(mp3) == 0:
        sign = '+' if rate >= 0 else '-'
        err = ''
        for attempt in range(5):
            r = subprocess.run([sys.executable, '-m', 'edge_tts', '--voice', voice, f'--rate={sign}{abs(rate)}%', f'--pitch={pitch}',
                                '--text', text, '--write-media', mp3], capture_output=True)
            if r.returncode == 0 and os.path.exists(mp3) and os.path.getsize(mp3) > 0:
                break
            err = r.stderr.decode(errors='ignore')[-300:]
            time.sleep(1.5 * (attempt + 1))
        else:
            raise RuntimeError(f'配音失败：{voice} {text} {err}')
    return hero.norm(hero.trim(hero.decode(mp3)), 0.95)


def build_voices(lines):
    """lines: 台词字典列表。返回 {key: (波形, 秒数)}。"""
    out = {}
    for ln in lines:
        mix = np.zeros(1)
        for vk, off, gain, txt in ln['voices']:
            x = tts_one(vk, txt or ln['text'], ln['rate'])
            n0 = int(off * SR)
            if len(mix) < n0 + len(x):
                mix = np.pad(mix, (0, n0 + len(x) - len(mix)))
            mix[n0:n0 + len(x)] += gain * x
        mix = hero.norm(mix, 0.95)
        out[ln['key']] = (mix, len(mix) / SR)
    return out


# ---------------------------------------------------------------- 新加的几种音效
def T(d):
    return np.arange(int(SR * d)) / SR


def sfx_beep(f=1250.0, d=0.09):
    t = T(d)
    return np.sin(2 * np.pi * f * t) * SA.env_ar(t, 0.004, 0.04, d)


def sfx_trombone():
    """哇哇哇哇——"""
    parts = []
    for f, d in ((311.13, 0.3), (293.66, 0.3), (277.18, 0.3), (261.63, 0.95)):
        t = T(d)
        vib = 1 + (0.014 * np.sin(2 * np.pi * 6 * t) if d > 0.5 else 0)
        ph = 2 * np.pi * np.cumsum(f * vib) / SR
        parts.append(sum(np.sin(k * ph) / k ** 1.1 for k in range(1, 8)) * SA.env_ar(t, 0.03, 0.14, d))
    return hero.norm(SA.lowpass(np.concatenate(parts), 4))


def sfx_birds(d=2.4):
    y = np.zeros(int(SR * d))
    for k in range(7):
        t = T(0.09)
        f = 2900 + 1400 * t / 0.09
        c = np.sin(2 * np.pi * np.cumsum(f) / SR) * SA.env_ar(t, 0.01, 0.04, 0.09)
        st = RNG.uniform(0.0, d - 0.25)
        hero.place(y, c, st, 0.6)
        hero.place(y, c, st + 0.12, 0.45)
    return hero.norm(y)


def sfx_crowd(d=2.5):
    """人海的轰鸣：低频噪声慢慢涨起来。"""
    t = T(d)
    x = SA.lowpass(RNG.standard_normal(len(t)), 30) + 0.5 * SA.lowpass(RNG.standard_normal(len(t)), 90)
    return hero.norm(x * (0.4 + 0.6 * np.minimum(1, t / 0.8)) * SA.env_ar(t, 0.3, 0.6, d))


def sfx_glitch(d=0.5):
    t = T(d)
    x = np.sign(np.sin(2 * np.pi * 90 * t)) * (RNG.random(len(t)) < 0.5)
    x = np.round(x * 4) / 4 * SA.env_ar(t, 0.01, 0.1, d)
    return hero.norm(SA.lowpass(x + 0.3 * RNG.standard_normal(len(t)), 3))


def sfx_arp(freqs=(523.25, 659.25, 783.99, 1046.5), step=0.12):
    y = np.zeros(int(SR * (step * len(freqs) + 0.6)))
    for i, f in enumerate(freqs):
        hero.place(y, SA.marimba(f, 0.6), i * step, 0.8)
    return hero.norm(y)


# ---------------------------------------------------------------- 混音
def write_mix(path, dur, voices, lines_at, events, music):
    """lines_at: [(key, 开始秒)]；events: [(波形, 开始秒, 增益)]；music: [(波形, 开始秒, 增益)]。"""
    n = int(SR * dur)
    vox, sfx, mus = np.zeros(n), np.zeros(n), np.zeros(n)
    for key, t0 in lines_at:
        hero.place(vox, voices[key][0], t0, 0.95)
    for x, t0, g in events:
        hero.place(sfx, x, t0, g)
    for x, t0, g in music:
        hero.place(mus, SA.fade_cut(np.array(x, dtype=np.float64)), t0, g)
    duck = np.ones(n)
    for key, t0 in lines_at:
        a = int(t0 * SR)
        duck[a:a + len(voices[key][0])] = 0.42
    k = int(SR * 0.08)
    duck = np.convolve(duck, np.ones(k) / k, mode='same')
    mixed = vox + sfx + mus * duck
    fade = int(SR * 0.4)
    mixed[-fade:] *= np.linspace(1, 0, fade)
    peak = np.abs(mixed).max()
    if peak > 0.92:
        mixed *= 0.92 / peak
    pcm = (np.clip(mixed, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.repeat(pcm[:, None], 2, axis=1).tobytes())
    return path
