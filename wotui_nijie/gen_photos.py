#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""《我退，你接》样片的写真级画面：用开源模型 RealVisXL V5.0 Lightning（openrail++ 许可）在本机 CPU 上逐张生成。

    pip install torch --index-url https://download.pytorch.org/whl/cpu
    pip install diffusers transformers accelerate safetensors
    python wotui_nijie/gen_photos.py            # 生成 photos/ 里缺的图
    python wotui_nijie/gen_photos.py --only ak_rage,xj_sad --seed-shift 7   # 换个种子重画几张

画面只负责“照片”，镜头运动、TT界面、干员档案、弹窗、字幕和声音都在 render_video.py 里用代码做。
"""
import argparse
import os
import time

os.environ.setdefault('HF_HOME', '/root/.cache/hf')

import torch  # noqa: E402
from diffusers import DPMSolverMultistepScheduler, StableDiffusionXLPipeline  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'photos')
MODEL = 'SG161222/RealVisXL_V5.0_Lightning'
W, H = 1344, 768          # SDXL 的 16:9 档位，成片裁成 1280x720

AK = '20yo Chinese male college athlete, short buzz cut, tanned skin, red track jacket'
XH = '20yo Chinese male programmer student, messy curly black hair, round glasses, gray hoodie'
XJ = '22yo Chinese female college senior, long straight black hair with bangs, cream knit cardigan'
XJ_OP = '22yo Chinese woman, long black hair with bangs, black tactical vest and gloves'
TEACHER = 'middle-aged Chinese PE teacher, navy tracksuit, whistle on neck'
SUFFIX = 'cinematic film still, photorealistic, 35mm photo, shallow depth of field, film grain'
NEG = ('cartoon, anime, illustration, painting, 3d render, cgi, text, watermark, logo, deformed hands, extra fingers, '
       'bad anatomy, blurry, lowres, face asymmetry, eyes asymmetry, deformed eyes')

# 名字: (画面, 种子, 允许张嘴)
PHOTOS = {
    'extract': ('three special forces operators in tactical gear walking toward a military helicopter on a dusty airfield at sunset, '
                'seen from behind, golden backlight, dust in air', 11, False),
    'ak_room': (f'{AK}, wearing gaming headset, excited grin, sitting at gaming desk in cramped university dorm room at night, '
                'RGB monitor glow, bunk bed behind', 21, False),
    'xh_room': (f'{XH}, wearing headphones, worried face looking at his phone, desk with two monitors showing code, '
                'dark dorm room at night, cold blue light', 31, False),
    'xj_room': (f'{XJ}, wearing headset with microphone, surprised face, desk piled with textbooks, dorm room at night, warm desk lamp',
                41, False),
    'ak_card': (f'head and shoulders portrait of {AK}, serious, looking at camera, dark gray background, dramatic side light, '
                'military dossier photo', 22, False),
    'xh_card': (f'head and shoulders portrait of {XH}, serious, looking at camera, dark gray background, dramatic side light, '
                'military dossier photo', 32, False),
    'xj_card': (f'head and shoulders portrait of {XJ}, serious, looking at camera, dark gray background, dramatic side light, '
                'military dossier photo', 42, False),
    'xj_lead': (f'close-up of {XJ}, determined confident face, wearing headset with microphone, pointing forward, dark room lit by monitor',
                43, False),
    'vault': ('massive futuristic steel vault door in a dark underground bunker, red light glowing from the seams, haze and smoke, ominous',
              51, False),
    'warzone': ('three soldiers in tactical gear seen from behind on a rubble hill, facing a giant glowing fortress tower under a swirling '
                'red storm sky, huge crowd rushing toward the tower, epic war movie wide shot', 61, False),
    'ak_rage': (f'close-up of {AK}, furious frustrated face, gritting teeth, sweating, wearing gaming headset, harsh red light, '
                'dark background', 23, False),
    'xh_calm': (f'close-up of {XH}, calm confident smirk, glasses reflecting green code, dark room, blue monitor light', 33, False),
    'click': ('extreme close-up macro photo of a finger clicking a gaming mouse, RGB light, dark desk, motion blur', 71, False),
    'ak_cheer': (f'{AK}, wearing gaming headset, jumping up from gaming chair with both fists raised, shouting with joy, '
                 'dorm room at night, monitor glow', 24, True),
    'xj_sad': (f'{XJ}, sitting alone at desk at night, looking down at laptop with teary eyes and faint forced smile, '
               'cold laptop light, melancholy', 44, False),
    'ak_serious': (f'close-up of {AK}, serious determined stare at monitor, wearing gaming headset, soft red glow on face, dark room',
                   25, False),
    'xh_shock': (f'close-up of {XH}, shocked face, eyes wide open, glasses slipping down nose, dark dorm room, monitor light', 34, True),
    'xh_count': (f'close-up of {XH}, nervous and sweating, gritting teeth, staring intensely at screen, holding up three fingers, blue light',
                 35, False),
    'hands': ('sea of thousands of raised hands reaching upward in a dark arena filled with red haze and sparks, view above the crowd, epic',
              81, False),
    'xj_catch': (f'{XJ_OP}, leaping upward reaching out one hand to catch something in mid-air, hair flying, red haze, '
                 'dramatic slow motion action shot', 45, False),
    'xj_joy': (f'{XJ}, wearing headset, crying tears of joy and laughing, hands over mouth, at desk at night, warm lamp light', 46, True),
    'ak_blank': (f'close-up of {AK}, completely blank deadpan face, dead eyes, slumped in gaming chair, dark dorm room, monitor light, comedic',
                 26, False),
    'fog_field': ('foggy university sports field at early morning, students in rows practicing tai chi, one young man in red track jacket '
                  'alone at back row shivering and hugging himself, misty soft light, wide shot', 91, False),
    # 第一次出图跑出了三个人，改了描述、换了种子。三人同框的图两次都没画对人，结尾改成用 fog_run 和 fog_field 拼三分屏
    'fog_run': ('two young Chinese students running across foggy sports field at dawn, a curly-haired man with round glasses '
                'and a woman with long black hair and bangs, pajamas under puffy down jackets, slippers, laughing, misty backlight',
                192, True),
    'teacher': (f'{TEACHER}, holding clipboard, puzzled raised eyebrow, standing on foggy sports field in the morning', 94, False),
}


def load():
    torch.set_num_threads(os.cpu_count())
    pipe = StableDiffusionXLPipeline.from_pretrained(MODEL, torch_dtype=torch.bfloat16, variant='fp16', use_safetensors=True)
    pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, algorithm_type='sde-dpmsolver++',
                                                            use_karras_sigmas=True)
    pipe.vae.to(torch.float32)   # VAE 用 fp32 解码，暗部更干净
    pipe.set_progress_bar_config(disable=True)
    return pipe


@torch.inference_mode()
def generate(pipe, name, seed_shift=0, steps=5, cfg=1.0):
    # cfg=1.0 时不跑负面提示词那一遍，CPU 上快一倍；模型卡推荐 5 步、CFG 1～2
    prompt, seed, open_mouth = PHOTOS[name]
    neg = NEG if open_mouth else NEG + ', open mouth'
    g = torch.Generator('cpu').manual_seed(seed + seed_shift)
    lat = pipe(prompt=f'{prompt}, {SUFFIX}', negative_prompt=neg, width=W, height=H, num_inference_steps=steps,
               guidance_scale=cfg, generator=g, output_type='latent').images
    img = pipe.vae.decode(lat.to(torch.float32) / pipe.vae.config.scaling_factor).sample
    return pipe.image_processor.postprocess(img, output_type='pil')[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='')
    ap.add_argument('--seed-shift', type=int, default=0)
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    names = [n for n in a.only.split(',') if n] or list(PHOTOS)
    todo = [n for n in names if a.force or a.only or not os.path.exists(os.path.join(OUT, f'{n}.jpg'))]
    if not todo:
        print('都生成过了')
        return
    t0 = time.time()
    pipe = load()
    print(f'模型加载 {time.time() - t0:.0f}s', flush=True)
    for n in todo:
        t = time.time()
        generate(pipe, n, a.seed_shift).save(os.path.join(OUT, f'{n}.jpg'), quality=94)
        print(f'{n}: {time.time() - t:.1f}s', flush=True)


if __name__ == '__main__':
    main()
