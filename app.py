from base64 import b64encode
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
from math import cos, sin, tau

from PIL import Image, ImageDraw, ImageFont, ImageOps
import requests
import streamlit as st


PLACES = {
    '敦煌书局': '翻阅敦煌主题图书，认识石窟艺术和壁画。',
    '敦煌印局': '看敦煌纹样如何变成印章，了解拓印体验。',
    '敦煌食局': '从驴肉黄面和杏皮水认识敦煌的家乡味道。',
}

INTERESTS = {
    '看书与壁画': '敦煌书局',
    '体验纹样与印章': '敦煌印局',
    '品尝当地美食': '敦煌食局',
}

ACTIVITIES = {
    '敦煌书局': '一起翻翻敦煌主题图书，找找书里的壁画',
    '敦煌印局': '一起看看敦煌纹样是怎么变成印章的',
    '敦煌食局': '一起尝尝驴肉黄面，再喝杯杏皮水',
}

TONES = {
    '轻松': '像平时聊天一样轻松活泼',
    '温暖': '语气自然温暖，表达一起出游的期待',
}

FONT_OPTIONS = {
    '宋体': 'serif',
    '黑体': 'sans',
    '楷体': 'kai',
}

TEXT_COLORS = {
    '石青': '#234742',
    '朱红': '#a94b36',
    '墨黑': '#302b27',
    '金棕': '#8a5b35',
}

USE_RECOMMENDATION = '采用推荐站点'
SOURCE = 'https://www.gswbj.gov.cn/a/2026/05/28/28401.html'

PLACE_ARTWORK = {
    '敦煌书局': ('cover-shuju.png', '#37635c', '#f7e6c3'),
    '敦煌印局': ('cover-yinju.png', '#984737', '#f5e0bd'),
    '敦煌食局': ('cover-shiju.png', '#8c542c', '#f7e3b8'),
}


def postcard_cover(place):
    themed_cover = Path(__file__).with_name(PLACE_ARTWORK[place][0])
    return themed_cover if themed_cover.is_file() else themed_cover.with_name('cover.png')


def find_font(font_name, size):
    bundled_font = Path(__file__).with_name('NotoSerifSC.ttf')
    candidates = {
        'serif': [
            bundled_font,
            Path(__file__).with_name('NotoSerifSC-VF.ttf'),
            Path('C:/Windows/Fonts/NotoSerifSC-VF.ttf'),
            Path('/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc'),
        ],
        'sans': [
            bundled_font,
            Path(__file__).with_name('NotoSansCJK-Regular.ttc'),
            Path('C:/Windows/Fonts/msyh.ttc'),
            Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'),
        ],
        'kai': [
            bundled_font,
            Path(__file__).with_name('STKAITI.TTF'),
            Path('C:/Windows/Fonts/STKAITI.TTF'),
            Path('C:/Windows/Fonts/simkai.ttf'),
            Path('/usr/share/fonts/truetype/arphic/ukai.ttc'),
        ],
    }
    for candidate in candidates[font_name]:
        if candidate.is_file():
            try:
                return ImageFont.truetype(str(candidate), size)
            except OSError:
                continue
    return ImageFont.load_default()


def draw_centered_message_line(draw, image, text, font, y, text_color, font_name):
    line_box = draw.textbbox((0, 0), text, font=font)
    line_width = line_box[2] - line_box[0]
    stroke_width = 1 if font_name == 'sans' else 0
    if font_name == 'kai':
        line_height = max(font.size + 18, line_box[3] - line_box[1] + 12)
        layer = Image.new('RGBA', (line_width + 48, line_height), (0, 0, 0, 0))
        layer_draw = ImageDraw.Draw(layer)
        layer_draw.text((0, -line_box[1]), text, font=font, fill=text_color)
        skewed_width = line_width + 32
        skewed = layer.transform(
            (skewed_width, line_height),
            Image.Transform.AFFINE,
            (1, -0.16, 0.16 * line_height, 0, 1, 0),
            resample=Image.Resampling.BICUBIC,
        )
        image.paste(skewed, ((image.width - skewed_width) // 2, y), skewed)
        return
    draw.text(
        ((image.width - line_width) // 2, y),
        text,
        font=font,
        fill=text_color,
        stroke_width=stroke_width,
        stroke_fill=text_color,
    )


def wrap_text(draw, text, font, max_width):
    lines = []
    for paragraph in text.splitlines() or ['']:
        current = ''
        for character in paragraph:
            trial = current + character
            width = draw.textbbox((0, 0), trial, font=font)[2]
            if current and width > max_width:
                lines.append(current)
                current = character
            else:
                current = trial
        lines.append(current)
    return lines


def draw_rosette(draw, x, y, radius, color):
    for index in range(8):
        angle = tau * index / 8
        cx = x + cos(angle) * radius * 0.58
        cy = y + sin(angle) * radius * 0.58
        r = radius * 0.35
        draw.ellipse((cx-r, cy-r, cx+r, cy+r), outline=color, width=2)
    r = radius * 0.2
    draw.ellipse((x-r, y-r, x+r, y+r), outline=color, width=2)


def draw_back_decoration(image, draw, place, cover_bytes):
    _, accent, paper = PLACE_ARTWORK[place]
    ink, gold, faint = '#234742', '#b48951', '#d9b783'
    draw.rectangle((25, 25, 1174, 774), outline=ink, width=5)
    draw.rectangle((38, 38, 1161, 761), outline=gold, width=2)
    draw.rectangle((55, 55, 1144, 744), outline=faint, width=1)
    for y, direction in ((49, 1), (750, -1)):
        for x in range(92, 1120, 32):
            draw.polygon(((x-7,y),(x,y-4),(x+7,y),(x,y+4)), fill=faint)
        for x, flip in ((58, 1), (1141, -1)):
            draw.line(((x,y+direction*38),(x,y),(x+flip*37,y)), fill=accent, width=5)

    draw.line((82, 168, 1118, 168), fill=faint, width=2)
    draw.line((82, 572, 1118, 572), fill=faint, width=2)
    draw_rosette(draw, 600, 572, 20, accent)

    # Keep the illustrated details below the writing area.
    for x, y, radius in ((133, 654, 31), (200, 679, 23), (245, 643, 15)):
        draw_rosette(draw, x, y, radius, faint)
    for x, y in ((284, 649), (323, 671), (846, 672)):
        for offset, radius in ((0, 18), (24, 23), (54, 15)):
            draw.arc((x+offset,y-radius,x+offset+2*radius,y+radius), 180, 350, fill=faint, width=2)
        draw.line((x, y, x+82, y), fill=faint, width=2)

    stamp_x, stamp_y = 979, 596
    draw.rectangle((stamp_x, stamp_y, stamp_x+126, stamp_y+118), fill=paper, outline=accent, width=2)
    for x in range(stamp_x+5, stamp_x+126, 10):
        for y in (stamp_y, stamp_y+118):
            draw.ellipse((x-2,y-2,x+2,y+2), fill=accent)
    for y in range(stamp_y+5, stamp_y+118, 10):
        for x in (stamp_x, stamp_x+126):
            draw.ellipse((x-2,y-2,x+2,y+2), fill=accent)

    if cover_bytes:
        with Image.open(BytesIO(cover_bytes)) as cover:
            crop = cover.crop((620,182,1028,590)) if cover.size == (1200, 800) else cover
            thumbnail = ImageOps.fit(crop.convert('RGB'), (92, 92), Image.Resampling.LANCZOS)
        mask = Image.new('L', thumbnail.size)
        ImageDraw.Draw(mask).ellipse((0,0,91,91), fill=255)
        image.paste(thumbnail, (stamp_x+17,stamp_y+13), mask)
    else:
        draw_rosette(draw, stamp_x+63, stamp_y+59, 43, accent)


def build_back_image(recipient, place, message, label, font_name, text_color, font_size=36, cover_bytes=None):
    width, height = 1200, 800
    _, accent, paper = PLACE_ARTWORK[place]
    image = Image.new('RGB', (width, height), paper)
    draw = ImageDraw.Draw(image)
    ink = '#234742'
    draw_back_decoration(image, draw, place, cover_bytes)

    title_font = find_font(font_name, 58)
    meta_font = find_font(font_name, 25)
    body_font = find_font(font_name, font_size)
    small_font = find_font(font_name, 22)
    draw.text((82, 82), f'寄给{recipient}', font=title_font, fill=ink)
    draw.text((1118, 114), f'{label} · 主推{place}', font=meta_font, fill=accent, anchor='rm')

    lines = wrap_text(draw, message, body_font, 940)
    line_height = max(34, int(font_size * 1.55))
    message_area_top = 204
    message_area_height = 352
    while len(lines) * line_height > message_area_height and font_size > 18:
        font_size -= 2
        body_font = find_font(font_name, font_size)
        lines = wrap_text(draw, message, body_font, 940)
        line_height = max(30, int(font_size * 1.5))
    message_height = len(lines) * line_height
    y = message_area_top + max(0, (message_area_height - message_height) // 2)
    for line in lines:
        draw_centered_message_line(
            draw, image, line, body_font, y, text_color, font_name
        )
        y += line_height

    draw.text((600, height - 81), '三兔寄敦煌 · 敦煌文旅明信片', font=small_font, fill=ink, anchor='mm')
    return image


def build_printable_html(cover_bytes, back_bytes):
    cover_data = b64encode(cover_bytes).decode('ascii')
    back_data = b64encode(back_bytes).decode('ascii')
    return f'''<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>三兔寄敦煌 · 正反面明信片</title>
  <style>
    @page {{ size: A6 landscape; margin: 0; }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; background: #eee; color: #234742; font-family: "Microsoft YaHei", "Noto Sans CJK SC", sans-serif; }}
    .page {{ width: 148mm; height: 105mm; margin: 12mm auto; background: #f7dea6; overflow: hidden; page-break-after: always; }}
    .page:last-child {{ page-break-after: auto; }}
    .page img {{ display: block; width: 100%; height: 100%; object-fit: contain; }}
    @media print {{ body {{ background: white; }} .page {{ margin: 0; }} }}
  </style>
</head>
<body>
  <section class="page front"><img src="data:image/png;base64,{cover_data}" alt="三兔寄敦煌封面"></section>
  <section class="page back"><img src="data:image/png;base64,{back_data}" alt="三兔寄敦煌寄语反面"></section>
</body>
</html>'''.encode('utf-8')


def build_postcard_zip(cover_bytes, back_bytes, message, html_bytes):
    text_bytes = message.encode('utf-8')
    package = BytesIO()
    with ZipFile(package, 'w', ZIP_DEFLATED) as archive:
        archive.writestr('正面-cover.png', cover_bytes)
        archive.writestr('反面-postcard.png', back_bytes)
        archive.writestr('反面-寄语.txt', text_bytes)
        archive.writestr('正反面-可打印.html', html_bytes)
    return package.getvalue()


def sample_message(recipient, place, tone):
    activity = ACTIVITIES[place]
    if tone == '温暖':
        return (
            f'亲爱的{recipient}，想邀你来敦煌。我们去{place}，{activity}，'
            '把一起度过的时光写进明信片。'
        )
    opening = {
        '同学': '下次放假，约你去敦煌玩！',
        '家人': '咱们找个时间一起去敦煌吧！',
        '朋友': '有空一起去敦煌逛逛？',
    }
    return f'{opening[recipient]}走，去{place}，{activity}！'


def generate_message(recipient, place, tone, api_key):
    prompt = (
        f'写一段给{recipient}的敦煌明信片寄语，突出{place}。'
        f'参考资料：{PLACES[place]}'
        f'{TONES[tone]}。用自然的中文，60字以内。只输出寄语。'
        '不要编造历史、个人经历、营业时间或门票。'
    )
    response = requests.post(
        'https://api.deepseek.com/chat/completions',
        headers={'Authorization': f'Bearer {api_key}'},
        json={
            'model': 'deepseek-flash',
            'messages': [{'role': 'user', 'content': prompt}],
            'thinking': {'type': 'disabled'},
            'max_tokens': 160,
        },
        timeout=20,
    )
    response.raise_for_status()
    message = response.json()['choices'][0]['message']['content']
    return (message or '').strip()


st.set_page_config(page_title='三兔寄敦煌')
st.title('三兔寄敦煌')
st.caption('选一个你想寄信的人，写下一份敦煌邀请。')

with st.container(border=True):
    recipient = st.selectbox('寄给谁', ['同学', '家人', '朋友'], key='recipient')
    interest = st.selectbox('你想和对方一起做什么？', list(INTERESTS), key='interest')
    recommended = INTERESTS[interest]
    st.info(f'推荐 **{recommended}** · {PLACES[recommended]}')
    place_choice = st.selectbox(
        '想重点介绍哪一站', [USE_RECOMMENDATION, *PLACES], key='place_choice'
    )
    place = recommended if place_choice == USE_RECOMMENDATION else place_choice
    tone = st.radio('寄语语气', list(TONES), horizontal=True, key='tone')
    font_choice = st.selectbox('寄语字体', list(FONT_OPTIONS), key='font_choice')
    text_color = st.color_picker('寄语颜色', TEXT_COLORS['石青'], key='text_color')
    font_size = st.slider('寄语字号', 20, 48, 36, 2, key='font_size')
    generate = st.button('生成明信片', type='primary', key='generate')

if generate:
    message = sample_message(recipient, place, tone)
    label = '示例寄语'

    try:
        api_key = st.secrets['DEEPSEEK_API_KEY']
    except (FileNotFoundError, KeyError):
        api_key = ''

    if api_key:
        try:
            generated = generate_message(recipient, place, tone, api_key)
            if generated:
                message = generated
                label = 'AI 生成寄语'
            else:
                st.warning('模型未返回文案，已显示示例寄语。')
        except (requests.RequestException, ValueError, KeyError, IndexError, TypeError):
            st.warning('暂时无法生成 AI 文案，已显示示例寄语。')

    st.session_state['card'] = (recipient, place, message, label)
    st.session_state['card_tone'] = tone
    st.session_state['card_font'] = font_choice
    st.session_state['card_color'] = text_color
    st.session_state['card_font_size'] = font_size
    st.session_state['card_saved_message'] = message
    st.session_state['card_draft_message'] = message

if 'card' in st.session_state:
    card_recipient, card_place, message, label = st.session_state['card']
    card_tone = st.session_state.get('card_tone', '')
    card_font = st.session_state.get('card_font', '宋体')
    card_color = st.session_state.get('card_color', TEXT_COLORS['石青'])
    card_font_size = st.session_state.get('card_font_size', 36)
    st.session_state.setdefault('card_saved_message', message)
    st.session_state.setdefault('card_draft_message', st.session_state['card_saved_message'])
    cover = postcard_cover(card_place)
    cover_bytes = cover.read_bytes() if cover.is_file() else None
    front, back = st.columns(2)

    with front:
        st.subheader('明信片正面')
        if cover_bytes:
            st.image(cover_bytes)
        else:
            st.info('三兔共耳封面待上传')

    with back:
        st.subheader(f'寄给{card_recipient}')
        card_details = [label, f'主推{card_place}']
        if card_tone:
            card_details.append(card_tone)
        st.caption(' · '.join(card_details))
        with st.form('edit_postcard'):
            draft = st.text_area(
                '编辑寄语',
                key='card_draft_message',
                help='可以补充一句自己的话或签名，保存后再下载。',
            )
            save = st.form_submit_button('保存修改')
            if save:
                if draft.strip():
                    st.session_state['card_saved_message'] = draft
                    st.success('已保存修改，可以下载寄语。')
                else:
                    st.warning('寄语不能为空。请填写后再保存。')

        back_image = build_back_image(
            card_recipient,
            card_place,
            st.session_state['card_saved_message'],
            label,
            FONT_OPTIONS[card_font],
            card_color,
            card_font_size,
            cover_bytes,
        )
        back_image_bytes = BytesIO()
        back_image.save(back_image_bytes, format='PNG')
        back_bytes = back_image_bytes.getvalue()
        st.image(back_bytes, caption='明信片反面')

        for name, description in PLACES.items():
            st.write(f'**{name}**　{description}')
        st.link_button('查看敦煌文旅资料', SOURCE)

    st.download_button(
        '下载寄语',
        st.session_state['card_saved_message'],
        '敦煌明信片寄语.txt',
        mime='text/plain',
    )

    if cover_bytes:
        html_bytes = build_printable_html(cover_bytes, back_bytes)
        postcard_zip = build_postcard_zip(
            cover_bytes,
            back_bytes,
            st.session_state['card_saved_message'],
            html_bytes,
        )
        st.download_button(
            '下载正反面套件',
            postcard_zip,
            '敦煌明信片-正反面.zip',
            mime='application/zip',
            help='一次下载封面、反面寄语和可打印的正反面 HTML。',
        )
        st.download_button(
            '下载反面图片',
            back_bytes,
            '敦煌明信片-反面.png',
            mime='image/png',
        )
        st.download_button(
            '下载正反面打印文件',
            html_bytes,
            '敦煌明信片-正反面.html',
            mime='text/html',
        )
