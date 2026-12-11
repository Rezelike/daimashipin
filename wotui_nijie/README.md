# 《我退，你接》

TT语音「你与搭子的群像故事」参赛剧本和 60 秒样片。剧本原名《出大红》，烽火地带三人小队版。

| 文件 | 内容 |
| --- | --- |
| `我退你接_剧本.docx` | 剧本 Word 版，由 `make_script_docx.py` 生成 |
| `我退你接_样片.mp4` | 60 秒样片，1280x720，30fps，有配音、音效和配乐 |
| `photos/` | 样片用的 25 张写真级照片，由 `gen_photos.py` 生成 |
| `render_video.py` | 出样片：按配音长度排镜头、逐帧渲染、混音、编码 |
| `shots.py` | 镜头表和每个镜头的画面、台词 |
| `ui.py` / `fx.py` | 代码画的界面（TT语音房间、干员档案、大红课程卡、弹窗、字幕）和画面工具（推拉摇移、调色、颗粒、粒子） |
| `audio.py` | edge-tts 配音、合成音效、混音；部分音效和配乐复用 `shicheng_v50/sample_audio.py` |

## 样片是怎么做的

用户要求画面“像照片写真一样精细”。代码直接画画不到这个程度，所以照片交给开源模型
[RealVisXL V5.0 Lightning](https://huggingface.co/SG161222/RealVisXL_V5.0_Lightning)（openrail++ 许可），
在本机 CPU 上生成，5 步、CFG 1.0，约 45 秒一张。其余都是代码：镜头推拉摇移、调色、暗角和胶片颗粒、全部界面和字幕、配音和声音。

限制：
- 人物是静态照片加镜头运动，不会真的做动作，也不对口型。
- 同一个人在不同镜头里长相会有出入。
- 三人同框的照片两次都没生成对（多出一个人、性别不对），结尾改成三分屏，和开场的三分屏呼应。

## 重新生成

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install diffusers transformers accelerate safetensors edge-tts imageio-ffmpeg numpy pillow python-docx
python wotui_nijie/gen_photos.py               # 只补缺的照片；--only 名字 --seed-shift N 换种子重画
python wotui_nijie/render_video.py --stills mid   # 每个镜头取一帧，拼成 .assets/stills.jpg 检查
python wotui_nijie/render_video.py             # 出成片（配音要联网）
```

字体用仓库 `fonts/`，找不到时用 `/root/.cache/ttvideo/fonts`。成片用 CRF 23 编码，控制在 GitHub 单文件 100MB 以内。
