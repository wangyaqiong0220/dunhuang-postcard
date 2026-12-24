from pathlib import Path

import requests
import streamlit as st


PLACES = {
    "敦煌书局": "翻阅敦煌主题图书，认识石窟艺术和壁画。",
    "敦煌印局": "看敦煌纹样如何变成印章，了解拓印体验。",
    "敦煌食局": "从驴肉黄面和杏皮水认识敦煌的家乡味道。",
}

SOURCE = "https://www.gswbj.gov.cn/a/2026/05/28/28401.html"


def generate_message(recipient, place, api_key):
    prompt = (
        f"写一段给{recipient}的敦煌明信片寄语，突出{place}。"
        f"参考资料：{PLACES[place]} "
        "用自然的中文，60字以内。只输出寄语。"
        "不要编造历史、个人经历、营业时间或门票。"
    )
    response = requests.post(
        "https://api.deepseek.com/chat/completions",
        headers={"Authorization": f"Bearer {api_key}"},
        json={
            "model": "deepseek-flash",
            "messages": [{"role": "user", "content": prompt}],
            "thinking": {"type": "disabled"},
            "max_tokens": 160,
        },
        timeout=20,
    )
    response.raise_for_status()
    message = response.json()["choices"][0]["message"]["content"]
    return (message or "").strip()


st.set_page_config(page_title="三兔寄敦煌")
st.title("三兔寄敦煌")
st.caption("选一个你想寄信的人，写下一份敦煌邀请。")

with st.form("postcard"):
    recipient = st.selectbox("寄给谁", ["同学", "家人", "朋友"])
    place = st.selectbox("想重点介绍哪一站", list(PLACES))
    generate = st.form_submit_button("生成明信片")

if generate:
    message = f"亲爱的{recipient}，来敦煌吧！我想带你去{place}。{PLACES[place]}"
    label = "示例寄语"

    try:
        api_key = st.secrets["DEEPSEEK_API_KEY"]
    except (FileNotFoundError, KeyError):
        api_key = ""

    if api_key:
        try:
            generated = generate_message(recipient, place, api_key)
            if generated:
                message = generated
                label = "AI 生成寄语"
            else:
                st.warning("模型未返回文案，已显示示例寄语。")
        except (requests.RequestException, ValueError, KeyError, IndexError, TypeError):
            st.warning("暂时无法生成 AI 文案，已显示示例寄语。")

    st.session_state["card"] = (recipient, place, message, label)

if "card" in st.session_state:
    recipient, place, message, label = st.session_state["card"]
    front, back = st.columns(2)

    with front:
        st.subheader("明信片正面")
        cover = Path(__file__).with_name("cover.png")
        if cover.is_file():
            st.image(str(cover))
        else:
            st.info("三兔共耳封面待上传")

    with back:
        st.subheader(f"寄给{recipient}")
        st.caption(f"{label} · 主推{place}")
        st.write(message)
        for name, description in PLACES.items():
            st.write(f"**{name}**　{description}")
        st.link_button("查看敦煌文旅资料", SOURCE)

    st.download_button("下载寄语", message, "敦煌明信片寄语.txt")
