import json, os
from datetime import date, datetime
from pathlib import Path
import pandas as pd
import streamlit as st

try:
    import plotly.express as px
    import plotly.graph_objects as go
    HAS_PLOTLY = True
except ModuleNotFoundError:
    HAS_PLOTLY = False

try:
    from google import genai
    HAS_GENAI = True
except ModuleNotFoundError:
    HAS_GENAI = False

GEMINI_MODEL = "gemini-3.5-flash-lite"
BASE_DIR = Path(__file__).parent

IMAGE_URLS = {
    "overview": "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&fit=crop&w=1200&q=80",
    "datapay": "https://images.unsplash.com/photo-1563013544-824ae1b704d3?auto=format&fit=crop&w=1200&q=80",
    "fintech": "https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?auto=format&fit=crop&w=1200&q=80",
    "ai": "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&fit=crop&w=1200&q=80",
}


def get_secret(name, default=""):
    try:
        return st.secrets[name]
    except Exception:
        return os.getenv(name, default)


def get_api_key():
    return get_secret("GOOGLE_API_KEY", "")


def get_admin_password():
    return str(get_secret("ADMIN_PASSWORD", "admin123"))


def get_ai_client():
    key = get_api_key()
    return genai.Client(api_key=key) if (key and HAS_GENAI) else None


def vnd(x):
    return f"{x:,.0f} VND".replace(",", ".")


def show_img(local_name, key, caption):
    p = BASE_DIR / local_name
    st.image(str(p) if p.exists() else IMAGE_URLS[key], caption=caption, use_container_width=True)


def sample_tx():
    mp = date.today().strftime("%Y-%m")
    raw = (
        f'[{{"Ngày":"{mp}-02","Loại":"Thu nhập","Kênh":"Việc làm thêm","Danh mục":"Part-time","Số tiền":4200000,"Ghi chú":"Ca tối"}},'
        f'{{"Ngày":"{mp}-05","Loại":"Thu nhập","Kênh":"Freelance","Danh mục":"Báo cáo","Số tiền":2800000,"Ghi chú":"Job ngoài"}},'
        f'{{"Ngày":"{mp}-06","Loại":"Chi phí","Kênh":"Cố định","Danh mục":"Nhà ở","Số tiền":2400000,"Ghi chú":"Trọ & điện"}},'
        f'{{"Ngày":"{mp}-08","Loại":"Chi phí","Kênh":"Sinh hoạt","Danh mục":"Ăn uống","Số tiền":1350000,"Ghi chú":"Hàng ngày"}},'
        f'{{"Ngày":"{mp}-10","Loại":"Chi phí","Kênh":"Phát triển","Danh mục":"Học tập","Số tiền":500000,"Ghi chú":"AI/Tài liệu"}},'
        f'{{"Ngày":"{mp}-16","Loại":"Thu nhập","Kênh":"Fintech","Danh mục":"Lãi số","Số tiền":250000,"Ghi chú":"Tiết kiệm"}}]'
    )
    return pd.DataFrame(json.loads(raw))


def sample_dp():
    d = date.today().isoformat()
    raw = (
        f'[{{"Thời gian":"{d} 09:15","Loại":"Nạp ví","Đối tác":"Ngân hàng","Số tiền":3500000,"Hoàn tiền":0,"Trạng thái":"OK"}},'
        f'{{"Thời gian":"{d} 18:40","Loại":"QR","Đối tác":"Điện/Net","Số tiền":450000,"Hoàn tiền":9000,"Trạng thái":"OK"}}]'
    )
    return pd.DataFrame(json.loads(raw))


def init_state():
    st.session_state.setdefault("is_admin", False)
    st.session_state.setdefault("tx", sample_tx())
    st.session_state.setdefault("dp_hist", sample_dp())
    st.session_state.setdefault("wallet", {"balance": 3500000.0, "cashback": 85000.0, "rate": 0.02})
    st.session_state.setdefault("chat", [{"role": "assistant", "content": "Xin chào! Mình là FinFlow + DataPay AI."}])


def summary(df):
    inc = df.loc[df["Loại"] == "Thu nhập", "Số tiền"].sum()
    exp = df.loc[df["Loại"] == "Chi phí", "Số tiền"].sum()
    net = inc - exp
    sr = (net / inc * 100) if inc else 0.0
    return inc, exp, net, sr


def ask_gemini(prompt, history, df):
    if not HAS_GENAI:
        return "Thiếu google-genai trong requirements.txt."
    client = get_ai_client()
    if not client:
        return "Chưa cấu hình GOOGLE_API_KEY trong Secrets."
    inc, exp, net, sr = summary(df)
    w = st.session_state.wallet
    sys_msg = f"Cố vấn tài chính & DataPay tiếng Việt, ngắn gọn. Thu={vnd(inc)}, Chi={vnd(exp)}, Lãi={vnd(net)}, Tiết kiệm={sr:.1f}%, Ví={vnd(w['balance'])}."
    contents = [{"role": "user" if m["role"] == "user" else "model", "parts": [{"text": m["content"]}]} for m in history[-8:]]
    contents.append({"role": "user", "parts": [{"text": prompt}]})
    res = client.models.generate_content(model=GEMINI_MODEL, contents=contents, config={"system_instruction": sys_msg, "temperature
