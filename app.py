from base64 import b64encode
from html import escape
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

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

USE_RECOMMENDATION = '采用推荐站点'
SOURCE = 'https://www.gswbj.gov.cn/a/2026/05/28/28401.html'


def build_printable_html(cover_bytes, recipient, place, message, label):
    cover_data = b64encode(cover_bytes).decode('ascii')
    recipient = escape(recipient)
    place = escape(place)
    message = escape(message)
    label = escape(label)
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
    .front img {{ width: 100%; height: 100%; object-fit: cover; }}
    .back {{ padding: 13mm; border: 3px solid #234742; position: relative; }}
    .back::after {{ content: "敦煌"; position: absolute; right: 12mm; bottom: 10mm; padding: 4mm 3mm; color: #f7dea6; background: #a94b36; border: 1px solid #f7dea6; font-family: serif; }}
    h1 {{ margin: 0 0 5mm; font-family: serif; font-size: 25pt; }}
    .meta {{ color: #a94b36; font-size: 11pt; margin-bottom: 8mm; }}
    .message {{ width: 72%; min-height: 40mm; font-family: serif; font-size: 16pt; line-height: 1.7; white-space: pre-wrap; }}
    .rule {{ border-top: 1px solid #a8784a; margin: 5mm 0; width: 72%; }}
    .source {{ color: #557162; font-size: 9pt; }}
    @media print {{ body {{ background: white; }} .page {{ margin: 0; }} }}
  </style>
</head>
<body>
  <section class="page front"><img src="data:image/png;base64,{cover_data}" alt="三兔寄敦煌封面"></section>
  <section class="page back">
    <h1>寄给{recipient}</h1>
    <div class="meta">{label} · 主推{place}</div>
    <div class="message">{message}</div>
    <div class="rule"></div>
    <div class="source">三兔寄敦煌 · 敦煌文旅明信片</div>
  </section>
</body>
</html>'''.encode('utf-8')


def build_postcard_zip(cover_path, recipient, place, message, label):
    cover_bytes = cover_path.read_bytes()
    html_bytes = build_printable_html(cover_bytes, recipient, place, message, label)
    text_bytes = message.encode('utf-8')
    package = BytesIO()
    with ZipFile(package, 'w', ZIP_DEFLATED) as archive:
        archive.writestr('正面-cover.png', cover_bytes)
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
    st.session_state['card_saved_message'] = message
    st.session_state['card_draft_message'] = message

if 'card' in st.session_state:
    card_recipient, card_place, message, label = st.session_state['card']
    card_tone = st.session_state.get('card_tone', '')
    st.session_state.setdefault('card_saved_message', message)
    st.session_state.setdefault('card_draft_message', st.session_state['card_saved_message'])
    front, back = st.columns(2)

    with front:
        st.subheader('明信片正面')
        cover = Path(__file__).with_name('cover.png')
        if cover.is_file():
            st.image(str(cover))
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

        for name, description in PLACES.items():
            st.write(f'**{name}**　{description}')
        st.link_button('查看敦煌文旅资料', SOURCE)

    st.download_button(
        '下载寄语',
        st.session_state['card_saved_message'],
        '敦煌明信片寄语.txt',
        mime='text/plain',
    )

    if cover.is_file():
        postcard_zip = build_postcard_zip(
            cover,
            card_recipient,
            card_place,
            st.session_state['card_saved_message'],
            label,
        )
        st.download_button(
            '下载正反面套件',
            postcard_zip,
            '敦煌明信片-正反面.zip',
            mime='application/zip',
            help='一次下载封面、反面寄语和可打印的正反面 HTML。',
        )
