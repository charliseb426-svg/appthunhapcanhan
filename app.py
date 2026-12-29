import base64
from datetime import date, datetime
import os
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
    page_title="FinFlow & DataPay | Quản Lý Tài Chính & Admin",
    page_icon="💳",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
    .main { background-color: #0b0f19; }
    .stMetric {
        background: linear-gradient(145deg, #131b2e, #1a243d);
        padding: 16px;
        border-radius: 12px;
        border-left: 5px solid #00d4aa;
    }
    .admin-badge {
        background-color: rgba(0, 212, 170, 0.16);
        color: #00d4aa;
        border: 1px solid #00d4aa;
        padding: 4px 10px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 700;
        display: inline-block;
        margin-bottom: 8px;
    }
    .accent { color: #00d4aa; font-weight: 700; }
    h1, h2, h3 { color: #f8fafc; }
</style>
""",
    unsafe_allow_html=True,
)

BASE_DIR = Path(__file__).parent

IMAGE_URLS = {
    "overview": "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&fit=crop&w=1200&q=80",
    "datapay": "https://images.unsplash.com/photo-1563013544-824ae1b704d3?auto=format&fit=crop&w=1200&q=80",
    "fintech": "https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?auto=format&fit=crop&w=1200&q=80",
    "ai": "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&fit=crop&w=1200&q=80",
}


def format_vnd(amount: float) -> str:
    return f"{amount:,.0f} ₫".replace(",", ".")


def find_local_image(candidates):
    for name in candidates:
        p = BASE_DIR / name
        if p.exists() and p.is_file():
            return p
    return None


def make_svg_data_uri(title, subtitle, accent="#00d4aa"):
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="280" viewBox="0 0 900 280">'
        '<rect width="900" height="280" rx="20" fill="#0f172a"/>'
        f'<circle cx="770" cy="60" r="120" fill="{accent}" opacity="0.14"/>'
        f'<rect x="34" y="34" width="10" height="212" rx="5" fill="{accent}"/>'
        f'<text x="70" y="118" fill="#f8fafc" font-family="Arial, sans-serif" font-size="38" font-weight="700">{title}</text>'
        f'<text x="70" y="166" fill="#94a3b8" font-family="Arial, sans-serif" font-size="20">{subtitle}</text>'
        "</svg>"
    )
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("utf-8")


def render_visual(candidates, url_key, title, subtitle, accent="#00d4aa", height=200):
    local_img = find_local_image(candidates)
    if local_img is not None:
        st.image(str(local_img), use_container_width=True)
        return
    fallback_uri = make_svg_data_uri(title, subtitle, accent=accent)
    img_url = IMAGE_URLS.get(url_key, fallback_uri)
    st.markdown(
        f'<div style="position:relative;border-radius:14px;overflow:hidden;border:1px solid #24304f;margin-bottom:14px;">'
        f'<img src="{img_url}" onerror="this.onerror=null;this.src=\'{fallback_uri}\';" '
        f'style="width:100%;height:{height}px;object-fit:cover;display:block;filter:brightness(0.55);"/>'
        f'<div style="position:absolute;inset:0;display:flex;flex-direction:column;justify-content:flex-end;padding:20px;'
        f'background:linear-gradient(180deg,rgba(11,15,25,0.05) 0%,rgba(11,15,25,0.88) 100%);">'
        f'<div style="font-size:26px;font-weight:800;color:#f8fafc;">{title}</div>'
        f'<div style="font-size:14px;color:#cbd5e1;margin-top:4
