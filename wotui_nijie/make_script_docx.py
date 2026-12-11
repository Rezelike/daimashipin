#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把《我退，你接》剧本整理成 Word 文档。

在仓库根目录运行：
    pip install python-docx
    python wotui_nijie/make_script_docx.py
输出 wotui_nijie/我退你接_剧本.docx。内容和 2026-11-25 发给用户的文字版一致（文字版原名《出大红》，
烽火地带三人小队版），只换了标题。用户要自己用 AI 生成视频，所以文档里不放镜头截图。
"""
import datetime
import os
import re

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '我退你接_剧本.docx')

TITLE = '《我退，你接》'
FONT_LATIN, FONT_CN = 'Microsoft YaHei', '微软雅黑'
RED = RGBColor(0xC0, 0x39, 0x2B)
DARK = RGBColor(0x26, 0x26, 0x26)
GRAY = RGBColor(0x80, 0x80, 0x80)
HEAD_FILL, ZEBRA_FILL, BORDER = 'F4D9D3', 'FAF6F5', 'BFBFBF'
CENTER, RIGHT = WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.RIGHT

# ================================================================ 内容
SUMMARY = ('零点抢课前三分钟，TT语音开黑房里三个刚打完一把三角洲行动的陌生人，发现大家都要抢课，干脆按烽火地带的打法组成三人小队。'
           '抢课变成一场搜打撤，目标是全校最抢手的水课《影视鉴赏》。阿凯抢到了最后一个名额，差两学分就要延毕的学姐却没抢到。'
           '阿凯决定退课让给她，三个人卡着刷新完成交接。阿凯自己被分去了周一早八的太极拳。三个人第一次线下见面，是另外两个陪他上早八。')

CAST = [
    ('**阿凯**', '体育生，突击位，抢票十年从未失手，网一卡就红温'),
    ('**小欢**', '计算机系，工程位，摸透了教务系统的脾气，一紧张就打嗝'),
    ('**学姐**', '大四，侦察位，全校水课倒背如流，差两学分毕不了业'),
]

SHOTS = [
    ('0～5秒', '23:57，TT房间“三角洲行动｜烽火地带｜随便来”，三个陌生人刚打完一把，屏幕弹出“撤离成功”。阿凯：“再来一把！”'
              '小欢看了眼时间：“……完了，还有三分钟抢课。”阿凯和学姐同时僵住：“我也要抢！”'),
    ('5～12秒', '学姐：“别各抢各的，按烽火地带的打法，三人小队！”三张干员档案依次弹出：'
               '阿凯｜突击｜技能“抢票十年，从未失手”｜弱点“网一卡就红温”；'
               '小欢｜工程｜技能“摸透教务系统”｜弱点“一紧张就打嗝”；'
               '学姐｜侦察｜技能“水课倒背如流”｜状态“差2学分毕不了业”。'),
    ('12～17秒', '学姐：“目标：《影视鉴赏》，不点名，开卷考，两学分，只剩8个名额。”课程卡片闪着红光，弹出标签“大红”。'),
    ('17～25秒', '零点整，三个人变成全副武装的干员，进入“教务系统”战区。几千个学生像潮水一样涌向保险箱，天上压下一团红色风暴“服务器繁忙”。'
                '阿凯红温：“卡了卡了！”小欢稳如老狗：“别慌，零点必崩，三秒复活。等我口令……点！”'),
    ('25～31秒', '阿凯手指快出残影，“叮！”抢到最后一个名额。阿凯：“出大红了！！！”语音里一片尖叫。只有学姐的页面写着“名额已满”。'
                '她安静了两秒：“……没事，延毕也挺好。”'),
    ('31～36秒', '语音里没人说话。阿凯盯着自己的大红，开口：“学姐，我退，你接。”小欢：“疯了？几千人盯着呢！”阿凯：“大红给你，你先撤。”'),
    ('36～44秒', '小欢咬咬牙，盯着页面报点：“五秒一刷新，我数到一，嗝！”另外两人：“？？？”小欢：“……继续！三、二、一！”'
                '阿凯按下退课，学姐按下选课。战区里，阿凯把发红光的课程卡片扔过几千只手，学姐跳起来接住，全程慢动作。'),
    ('44～48秒', '屏幕弹出“选课成功”，接着是“撤离成功”。安静一秒，学姐哭着笑出来：“我能毕业了！”语音里炸成一锅粥。'),
    ('48～51秒', '阿凯的页面弹出：“您已被分配至：周一早八《太极拳》”。阿凯：“……已老实。”学姐：“周一早八，我们陪你。”'),
    ('51～60秒', '周一早上八点，操场起了雾，阿凯一个人站在太极队伍最后排，冻得发抖。两个睡衣外面套着羽绒服的人跑过来，站到他旁边。'
                '小欢：“嗝。”阿凯：“……打嗝的那个？”学姐：“还有那个差点延毕的。”老师：“后排三个，名单上就一个啊？”'
                '三个人一边打太极一边喊：“我们是搭子！”\n字幕：这一局，最大的大红是搭子。在TT语音，永远有人并肩相伴。TT语音Logo。'),
]

GAME = '三角洲行动：烽火地带三人小队、搜打撤、干员分工（突击/工程/侦察）、出大红、保险箱、撤离成功。'
MEMES = '出大红、红温、稳如老狗、已老实、水课、早八、延毕、抢票手速。'
TT = [
    ('**组队**', '开黑房里的陌生人临时组成抢课小队'),
    ('**开麦**', '全员实时报点'),
    ('**实时沟通**', '倒数交接，一秒都不能差'),
    ('**找搭子**', '从游戏里的路人，变成线下陪你上早八的搭子'),
]


# ================================================================ Word 工具（和 shicheng_v50/make_script_docx.py 同一套样式）
def set_rfonts(rpr):
    rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = OxmlElement('w:rFonts')
        rpr.insert(0, rfonts)
    for a in ('w:asciiTheme', 'w:hAnsiTheme', 'w:eastAsiaTheme', 'w:cstheme'):
        if rfonts.get(qn(a)) is not None:
            del rfonts.attrib[qn(a)]
    for a in ('w:ascii', 'w:hAnsi', 'w:cs'):
        rfonts.set(qn(a), FONT_LATIN)
    rfonts.set(qn('w:eastAsia'), FONT_CN)


PPR_AFTER_PBDR = ('w:shd', 'w:tabs', 'w:suppressAutoHyphens', 'w:kinsoku', 'w:wordWrap', 'w:overflowPunct', 'w:topLinePunct',
                  'w:autoSpaceDE', 'w:autoSpaceDN', 'w:bidi', 'w:adjustRightInd', 'w:snapToGrid', 'w:spacing', 'w:ind',
                  'w:contextualSpacing', 'w:mirrorIndents', 'w:suppressOverlap', 'w:jc', 'w:textDirection', 'w:textAlignment',
                  'w:textboxTightWrap', 'w:outlineLvl', 'w:divId', 'w:cnfStyle', 'w:rPr', 'w:sectPr', 'w:pPrChange')


def setup_styles(doc):
    st = doc.styles['Normal']
    st.font.size = Pt(10.5)
    st.font.color.rgb = DARK
    rpr = st.element.get_or_add_rPr()
    set_rfonts(rpr)
    lang = rpr.find(qn('w:lang'))
    if lang is None:
        lang = OxmlElement('w:lang')
        rpr.append(lang)
    lang.set(qn('w:val'), 'en-US')
    lang.set(qn('w:eastAsia'), 'zh-CN')
    pf = st.paragraph_format
    pf.space_after = Pt(4)
    pf.line_spacing = 1.3
    s = doc.styles['Heading 1']
    s.font.size = Pt(15)
    s.font.bold = True
    s.font.italic = False
    s.font.color.rgb = DARK
    set_rfonts(s.element.get_or_add_rPr())
    s.paragraph_format.space_before = Pt(16)
    s.paragraph_format.space_after = Pt(8)
    s.paragraph_format.keep_with_next = True
    s.paragraph_format.line_spacing = 1.2
    ppr = s.element.get_or_add_pPr()
    pbdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    for k, v in (('w:val', 'single'), ('w:sz', '8'), ('w:space', '4'), ('w:color', 'C0392B')):
        bottom.set(qn(k), v)
    pbdr.append(bottom)
    ppr.insert_element_before(pbdr, *PPR_AFTER_PBDR)


def add_rich(par, text, size=None, color=None, bold=False):
    """**粗体**，换行用 \\n。"""
    for part in re.split(r'(\*\*.+?\*\*)', text):
        if not part:
            continue
        b = bold
        if part.startswith('**') and part.endswith('**'):
            part, b = part[2:-2], True
        for i, line in enumerate(part.split('\n')):
            if i:
                par.add_run().add_break()
            if line:
                r = par.add_run(line)
                r.bold = b
                if size:
                    r.font.size = Pt(size)
                if color is not None:
                    r.font.color.rgb = color


def para(doc, text, size=None, color=None, bold=False, align=None, before=0, after=4):
    p = doc.add_paragraph()
    add_rich(p, text, size, color, bold)
    pf = p.paragraph_format
    pf.space_before, pf.space_after = Pt(before), Pt(after)
    if align is not None:
        p.alignment = align
    return p


def add_field(par, instr, size=8, color=GRAY):
    r = par.add_run()
    r.font.size = Pt(size)
    r.font.color.rgb = color
    for kind in ('begin', None, 'separate', 'text', 'end'):
        if kind in ('begin', 'separate', 'end'):
            e = OxmlElement('w:fldChar')
            e.set(qn('w:fldCharType'), kind)
        elif kind is None:
            e = OxmlElement('w:instrText')
            e.set(qn('xml:space'), 'preserve')
            e.text = f' {instr} '
        else:
            e = OxmlElement('w:t')
            e.text = '1'
        r._r.append(e)


def shade(cell, fill):
    tcpr = cell._tc.get_or_add_tcPr()
    old = tcpr.find(qn('w:shd'))
    if old is not None:
        tcpr.remove(old)
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill)
    tcpr.insert_element_before(shd, 'w:noWrap', 'w:tcMar', 'w:textDirection', 'w:tcFitText', 'w:vAlign', 'w:hideMark',
                               'w:headers', 'w:cellIns', 'w:cellDel', 'w:cellMerge', 'w:tcPrChange')


def row_flags(row, header=False):
    trpr = row._tr.get_or_add_trPr()
    trpr.append(OxmlElement('w:cantSplit'))
    if header:
        trpr.append(OxmlElement('w:tblHeader'))


def table_look(t):
    tblpr = t._tbl.tblPr
    borders = OxmlElement('w:tblBorders')
    for side in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        e = OxmlElement(f'w:{side}')
        for k, v in (('w:val', 'single'), ('w:sz', '4'), ('w:space', '0'), ('w:color', BORDER)):
            e.set(qn(k), v)
        borders.append(e)
    tblpr.insert_element_before(borders, 'w:shd', 'w:tblLayout', 'w:tblCellMar', 'w:tblLook', 'w:tblCaption', 'w:tblDescription')
    mar = OxmlElement('w:tblCellMar')
    for side, v in (('top', 60), ('left', 100), ('bottom', 60), ('right', 100)):
        e = OxmlElement(f'w:{side}')
        e.set(qn('w:w'), str(v))
        e.set(qn('w:type'), 'dxa')
        mar.append(e)
    tblpr.insert_element_before(mar, 'w:tblLook', 'w:tblCaption', 'w:tblDescription')


def table(doc, headers, rows, widths, size=10, zebra=False, center_cols=()):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    table_look(t)
    for i, w in enumerate(widths):
        t.columns[i].width = Cm(w)
    hdr = t.rows[0]
    row_flags(hdr, header=True)
    for i, h in enumerate(headers):
        c = hdr.cells[i]
        c.width = Cm(widths[i])
        shade(c, HEAD_FILL)
        c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p = c.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.alignment = CENTER
        add_rich(p, h, size, bold=True)
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        row_flags(t.rows[-1])
        for i, val in enumerate(row):
            c = cells[i]
            c.width = Cm(widths[i])
            if zebra and ri % 2 == 1:
                shade(c, ZEBRA_FILL)
            p = c.paragraphs[0]
            pf = p.paragraph_format
            pf.space_after = Pt(0)
            pf.line_spacing = 1.3
            add_rich(p, val, size)
            if i in center_cols:
                p.alignment = CENTER
                c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    return t


def page_setup(sec):
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.0)
    sec.top_margin, sec.bottom_margin = Cm(2.0), Cm(1.8)
    sec.header_distance = sec.footer_distance = Cm(0.8)


# ================================================================ 拼文档
def build():
    doc = Document()
    setup_styles(doc)
    cp = doc.core_properties
    now = datetime.datetime.now()
    cp.title, cp.subject = f'{TITLE}剧本', 'TT语音「你与搭子的群像故事」参赛短片'
    cp.author = cp.last_modified_by = ''
    cp.keywords, cp.comments = 'TT语音, 三角洲行动, 剧本, 分镜', ''
    cp.created = cp.modified = now
    cp.revision = 1

    sec = doc.sections[0]
    page_setup(sec)
    hp = sec.header.paragraphs[0]
    hp.alignment = RIGHT
    add_rich(hp, f'{TITLE}剧本｜TT语音「你与搭子的群像故事」参赛短片', 8, GRAY)
    fp = sec.footer.paragraphs[0]
    fp.alignment = CENTER
    add_rich(fp, '第 ', 8, GRAY)
    add_field(fp, 'PAGE')
    add_rich(fp, ' 页 / 共 ', 8, GRAY)
    add_field(fp, 'NUMPAGES')
    add_rich(fp, ' 页', 8, GRAY)

    para(doc, TITLE, 26, RED, True, CENTER, before=4, after=2)
    para(doc, 'TT语音「你与搭子的群像故事」参赛短片剧本', 13, DARK, False, CENTER, after=2)
    para(doc, '60秒 · 16:9横屏', 9.5, GRAY, False, CENTER, after=10)

    doc.add_heading('一、故事梗概', 1)
    para(doc, SUMMARY, after=5)

    doc.add_heading('二、人物', 1)
    table(doc, ['人物', '设定'], CAST, [2.4, 14.6], center_cols=(0,))

    doc.add_heading('三、分镜', 1)
    table(doc, ['时间', '画面与台词'], [(f'**{t}**', c) for t, c in SHOTS], [2.2, 14.8], zebra=True, center_cols=(0,))

    doc.add_heading('四、游戏元素', 1)
    para(doc, GAME)

    doc.add_heading('五、热梗', 1)
    para(doc, MEMES)

    doc.add_heading('六、TT语音功能', 1)
    table(doc, ['功能', '片中怎么用'], TT, [2.6, 14.4], center_cols=(0,))

    doc.save(OUT)
    print('完成：', OUT)


if __name__ == '__main__':
    build()
