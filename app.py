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
    """Lấy giá trị từ Streamlit Secrets hoặc biến môi trường."""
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
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
    }
    .fintech-card {
        background-color: #131b2e;
        padding: 18px;
        border-radius: 12px;
        border: 1px solid #24304f;
        margin-bottom: 14px;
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

# Ảnh minh họa phù hợp từng chuyên mục (tự fallback về SVG nếu mạng chặn)
IMAGE_URLS = {
    "overview": "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&fit=crop&w=1200&q=80",
    "datapay": "https://images.unsplash.com/photo-1563013544-824ae1b704d3?auto=format&fit=crop&w=1200&q=80",
    "fintech": "https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?auto=format&fit=crop&w=1200&q=80",
    "ai": "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&fit=crop&w=1200&q=80",
}


def format_vnd(amount: float) -> str:
    return f"{amount:,.0f} ₫".replace(",", ".")


def find_local_image(candidates: list[str]) -> Path | None:
    for name in candidates:
        p = BASE_DIR / name
        if p.exists() and p.is_file():
            return p
    return None


def make_svg_data_uri(title: str, subtitle: str, accent: str = "#00d4aa") -> str:
    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg" width="900" height="280" viewBox="0 0 900 280">
      <defs>
        <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stop-color="#0f172a"/>
          <stop offset="55%" stop-color="#132238"/>
          <stop offset="100%" stop-color="#0b1320"/>
        </linearGradient>
      </defs>
      <rect width="900" height="280" rx="20" fill="url(#bg)"/>
      <circle cx="770" cy="60" r="120" fill="{accent}" opacity="0.14"/>
      <rect x="34" y="34" width="10" height="212" rx="5" fill="{accent}"/>
      <text x="70" y="118" fill="#f8fafc" font-family="Arial, sans-serif" font-size="38" font-weight="700">{title}</text>
      <text x="70" y="166" fill="#94a3b8" font-family="Arial, sans-serif" font-size="20">{subtitle}</text>
      <rect x="70" y="198" width="210" height="40" rx="10" fill="{accent}" opacity="0.18"/>
      <text x="92" y="224" fill="{accent}" font-family="Arial, sans-serif" font-size="16" font-weight="700">FINTECH • REAL-TIME</text>
    </svg>
    """.strip()
    b64 = base64.b64encode(svg.encode("utf-8")).decode("utf-8")
    return f"data:image/svg+xml;base64,{b64}"


def render_visual(candidates: list[str], url_key: str, title: str, subtitle: str, accent: str = "#00d4aa", height: int = 210):
    local_img = find_local_image(candidates)
    if local_img is not None:
        st.image(str(local_img), use_container_width=True)
        return
    fallback_uri = make_svg_data_uri(title, subtitle, accent=accent)
    img_url = IMAGE_URLS.get(url_key, fallback_uri)
    st.markdown(
        f"""
        <div style="position:relative;border-radius:14px;overflow:hidden;border:1px solid #24304f;margin-bottom:14px;">
            <img src="{img_url}" onerror="this.onerror=null;this.src='{fallback_uri}';"
                 style="width:100%;height:{height}px;object-fit:cover;display:block;filter:brightness(0.55);" />
            <div style="position:absolute;inset:0;display:flex;flex-direction:column;justify-content:flex-end;padding:20px;
                        background:linear-gradient(180deg, rgba(11,15,25,0.05) 0%, rgba(11,15,25,0.88) 100%);">
                <div style="font-size:26px;font-weight:800;color:#f8fafc;">{title}</div>
                <div style="font-size:14px;color:#cbd5e1;margin-top:4px;">{subtitle}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def default_transactions_df() -> pd.DataFrame:
    month_prefix = date.today().strftime("%Y-%m")
    return pd.DataFrame(
        [
            {"Ngày": f"{month_prefix}-02", "Loại": "Thu nhập", "Kênh": "Việc làm thêm", "Danh mục": "Ca làm part-time", "Số tiền": 4200000.0, "Ghi chú": "Lương ca tối"},
            {"Ngày": f"{month_prefix}-05", "Loại": "Thu nhập", "Kênh": "Freelance", "Danh mục": "Dữ liệu / Báo cáo", "Số tiền": 2800000.0, "Ghi chú": "Nhận job ngoài"},
            {"Ngày": f"{month_prefix}-06", "Loại": "Chi phí", "Kênh": "Cố định", "Danh mục": "Nhà ở & Tiện ích", "Số tiền": 2400000.0, "Ghi chú": "Phòng trọ, điện nước"},
            {"Ngày": f"{month_prefix}-08", "Loại": "Chi phí", "Kênh": "Sinh hoạt", "Danh mục": "Ăn uống", "Số tiền": 1350000.0, "Ghi chú": "Chi tiêu hàng ngày"},
            {"Ngày": f"{month_prefix}-10", "Loại": "Chi phí", "Kênh": "Phát triển", "Danh mục": "Học tập & Công cụ", "Số tiền": 500000.0, "Ghi chú": "Tài khoản học/AI"},
            {"Ngày": f"{month_prefix}-12", "Loại": "Chi phí", "Kênh": "Sinh hoạt", "Danh mục": "Di chuyển", "Số tiền": 320000.0, "Ghi chú": "Xăng / xe công nghệ"},
            {"Ngày": f"{month_prefix}-16", "Loại": "Thu nhập", "Kênh": "Fintech", "Danh mục": "Lãi
