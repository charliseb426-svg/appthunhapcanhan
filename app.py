import os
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
    api_key = get_api_key()
    if not api_key or not HAS_GENAI:
        return None
    return genai.Client(api_key=api_key)


st.set_page_config(
    page_title="FinFlow & DataPay",
    page_icon="💳",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = Path(__file__).parent

IMAGE_URLS = {
    "overview": "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&fit=crop&w=1200&q=80",
    "datapay": "https://images.unsplash.com/photo-1563013544-824ae1b704d3?auto=format&fit=crop&w=1200&q=80",
    "fintech": "https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?auto=format&fit=crop&w=1200&q=80",
    "ai": "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&fit=crop&w=1200&q=80",
}


def format_vnd(amount):
    return f"{amount:,.0f} VND".replace(",", ".")


def show_banner(local_name, url_key, caption):
    p = BASE_DIR / local_name
    if p.exists():
        st.image(str(p), caption=caption, use_container_width=True)
    else:
        st.image(IMAGE_URLS[url_key], caption=caption, use_container_width=True)


def default_transactions_df():
    mp = date.today().strftime("%Y-%m")
    rows = [
        (mp + "-02", "Thu nhập", "Việc làm thêm", "Ca làm part-time", 4200000.0, "Lương ca tối"),
        (mp + "-05", "Thu nhập", "Freelance", "Dữ liệu / Báo cáo", 2800000.0, "Nhận job ngoài"),
        (mp + "-06", "Chi phí", "Cố định", "Nhà ở & Tiện ích", 2400000.0, "Phòng trọ, điện nước"),
        (mp + "-08", "Chi phí", "Sinh hoạt", "Ăn uống", 1350000.0, "Chi tiêu hàng ngày"),
        (mp + "-10", "Chi phí", "Phát triển", "Học tập & Công cụ", 500000.0, "Tài khoản học/AI"),
        (mp + "-12", "Chi phí", "Sinh hoạt", "Di chuyển", 320000.0, "Xăng / xe công nghệ"),
        (mp + "-16", "Thu nhập", "Fintech", "Lãi tiết kiệm số", 250000.0, "Sinh lời linh hoạt"),
    ]
    return pd.DataFrame(rows, columns=["Ngày", "Loại", "Kênh", "Danh mục", "Số tiền", "Ghi chú"])


def default_datapay_history_df():
    d = date.today().isoformat()
    rows = [
        (d + " 09:15", "Nạp ví", "Ngân hàng liên kết", 3500
