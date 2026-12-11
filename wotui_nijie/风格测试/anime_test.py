#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Q版平涂画风测试：Animagine XL 4.0（openrail++），CPU。

2026-11-25 用户发来一个Q版平涂、人物会动的B站AI短片，问能不能做出差不多的。这里是画风测试：
    python anime_test.py base akai,akai2,xuejie   # 原模型 20 步，CFG 5，1024x576，约 90 秒一张
本文件夹里的三张图就是这样出的。light 模式（加 SDXL-Lightning 8 步 LoRA）只要 48 秒，但画面糊成色块，不能用。
模型先下载到 /root/.cache/ttvideo/models/（见 load() 里的路径）。CLIP 只读前 77 个 token，画风词要控制长度。
"""
import os
import sys
import time

os.environ.setdefault('HF_HOME', '/root/.cache/hf')
import torch  # noqa: E402
from diffusers import DPMSolverMultistepScheduler, EulerAncestralDiscreteScheduler, EulerDiscreteScheduler, StableDiffusionXLPipeline  # noqa: E402
from huggingface_hub import hf_hub_download  # noqa: E402

OUT = '/root/.cache/ttvideo/anime_test'
STYLE = 'flat color, thick outlines, pastel colors, masterpiece, high score, great score, absurdres'
NEG = ('lowres, bad anatomy, bad hands, text, error, missing finger, extra digits, fewer digits, cropped, worst quality, low quality, '
       'low score, bad score, average score, signature, watermark, username, blurry, realistic, 3d, photo, gradient, '
       'heavy shading, sketch')
PROMPTS = {
    'akai': ('1boy, solo, chibi, black hair, buzz cut, red track jacket, black headset, grin, fist pump, sitting, gaming chair, '
             'computer, dorm room, night', 7),
    'trio': ('2boys, 1girl, three people, standing side by side, '
             'left boy: black buzz cut hair, red track jacket; middle boy: curly black hair, round glasses, gray hoodie; '
             'right girl: long straight black hair, hime cut bangs, cream cardigan; all wearing headsets, waving, smile, '
             'university dormitory hallway, daytime', 8),
}

PROMPTS['akai2'] = ('1boy, solo, chibi, big head, large eyes, blush stickers, black hair, buzz cut, red track jacket, black headset, :d, '
                    'fist pump, sitting, gaming chair, desk, computer, dorm room, beige wall', 7)
PROMPTS['xuejie'] = ('1girl, solo, chibi, big head, large eyes, blush stickers, long black hair, blunt bangs, cream cardigan, headset, '
                     'open mouth, pointing forward, sitting, desk, books, dorm room, beige wall', 11)


def load(mode):
    torch.set_num_threads(os.cpu_count())
    pipe = StableDiffusionXLPipeline.from_pretrained('/root/.cache/ttvideo/models/animagine-xl-4.0', torch_dtype=torch.bfloat16, use_safetensors=True)
    if mode == 'light':
        pipe.load_lora_weights('/root/.cache/ttvideo/models/sdxl_lightning_8step_lora.safetensors')
        pipe.fuse_lora()
        pipe.scheduler = EulerDiscreteScheduler.from_config(pipe.scheduler.config, timestep_spacing='trailing')
    else:
        pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True)
    pipe.vae.to(torch.float32)
    pipe.set_progress_bar_config(disable=True)
    return pipe


@torch.inference_mode()
def gen(pipe, mode, name):
    prompt, seed = PROMPTS[name]
    g = torch.Generator('cpu').manual_seed(seed)
    if mode == 'light':
        kw = dict(width=1344, height=768, num_inference_steps=8, guidance_scale=1.0)
    else:
        kw = dict(width=1024, height=576, num_inference_steps=20, guidance_scale=5.0, negative_prompt=NEG)
    lat = pipe(prompt=f'{prompt}, {STYLE}', generator=g, output_type='latent', **kw).images
    img = pipe.vae.decode(lat.to(torch.float32) / pipe.vae.config.scaling_factor).sample
    return pipe.image_processor.postprocess(img, output_type='pil')[0]


if __name__ == '__main__':
    mode, names = sys.argv[1], sys.argv[2].split(',')
    os.makedirs(OUT, exist_ok=True)
    t = time.time()
    pipe = load(mode)
    print(f'load {time.time() - t:.0f}s', flush=True)
    for n in names:
        t = time.time()
        gen(pipe, mode, n).save(f'{OUT}/{n}_{mode}.jpg', quality=94)
        print(f'{n} {mode}: {time.time() - t:.0f}s', flush=True)
