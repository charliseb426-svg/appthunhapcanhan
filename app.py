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


def get_secret(name):
    """Lấy giá trị từ Streamlit Secrets hoặc biến môi trường."""
    try:
        return st.secrets[name]
    except Exception:
        return os.getenv(name, "")


def get_api_key():
    return get_secret("GOOGLE_API_KEY")


def get_ai_client():
    api_key = get_api_key()
    if not api_key or not HAS_GENAI:
        return None
    return genai.Client(api_key=api_key)


st.set_page_config(
    page_title="FinFlow & DataPay | Quản Lý Tài Chính Cá Nhân",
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
    .accent { color: #00d4aa; font-weight: 700; }
    h1, h2, h3 { color: #f8fafc; }
</style>
""",
    unsafe_allow_html=True,
)

BASE_DIR = Path(__file__).parent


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
    <svg xmlns="http://www.w3.org/2000/svg" width="900" height="320" viewBox="0 0 900 320">
      <defs>
        <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stop-color="#0f172a"/>
          <stop offset="55%" stop-color="#132238"/>
          <stop offset="100%" stop-color="#0b1320"/>
        </linearGradient>
      </defs>
      <rect width="900" height="320" rx="22" fill="url(#bg)"/>
      <circle cx="760" cy="60" r="130" fill="{accent}" opacity="0.12"/>
      <circle cx="830" cy="260" r="95" fill="#38bdf8" opacity="0.10"/>
      <rect x="36" y="36" width="12" height="248" rx="6" fill="{accent}"/>
      <text x="76" y="128" fill="#f8fafc" font-family="Arial, sans-serif" font-size="40" font-weight="700">{title}</text>
      <text x="76" y="178" fill="#94a3b8" font-family="Arial, sans-serif" font-size="22">{subtitle}</text>
      <rect x="76" y="218" width="220" height="44" rx="12" fill="{accent}" opacity="0.18"/>
      <text x="98" y="247" fill="{accent}" font-family="Arial, sans-serif" font-size="18" font-weight="700">FINTECH • REAL-TIME</text>
    </svg>
    """.strip()
    b64 = base64.b64encode(svg.encode("utf-8")).decode("utf-8")
    return f"data:image/svg+xml;base64,{b64}"


def render_banner(candidates: list[str], title: str, subtitle: str, accent: str = "#00d4aa"):
    img_path = find_local_image(candidates)
    if img_path is not None:
        st.image(str(img_path), use_container_width=True)
    else:
        uri = make_svg_data_uri(title, subtitle, accent=accent)
        st.markdown(
            f'<img src="{uri}" style="width:100%;border-radius:14px;margin-bottom:12px;border:1px solid #24304f;" alt="{title}"/>',
            unsafe_allow_html=True,
        )


def init_state():
    if "transactions" not in st.session_state:
        month_prefix = date.today().strftime("%Y-%m")
        st.session_state.transactions = pd.DataFrame(
            [
                {"Ngày": f"{month_prefix}-02", "Loại": "Thu nhập", "Kênh": "Việc làm thêm", "Danh mục": "Ca làm part-time", "Số tiền": 4200000, "Ghi chú": "Lương ca tối"},
                {"Ngày": f"{month_prefix}-05", "Loại": "Thu nhập", "Kênh": "Freelance", "Danh mục": "Dữ liệu / Báo cáo", "Số tiền": 2800000, "Ghi chú": "Nhận job ngoài"},
                {"Ngày": f"{month_prefix}-06", "Loại": "Chi phí", "Kênh": "Cố định", "Danh mục": "Nhà ở & Tiện ích", "Số tiền": 2400000, "Ghi chú": "Phòng trọ, điện nước"},
                {"Ngày": f"{month_prefix}-08", "Loại": "Chi phí", "Kênh": "Sinh hoạt", "Danh mục": "Ăn uống", "Số tiền": 1350000, "Ghi chú": "Chi tiêu hàng ngày"},
                {"Ngày": f"{month_prefix}-10", "Loại": "Chi phí", "Kênh": "Phát triển", "Danh mục": "Học tập & Công cụ", "Số tiền": 500000, "Ghi chú": "Tài khoản học/AI"},
                {"Ngày": f"{month_prefix}-12", "Loại": "Chi phí", "Kênh": "Sinh hoạt", "Danh mục": "Di chuyển", "Số tiền": 320000, "Ghi chú": "Xăng / xe công nghệ"},
                {"Ngày": f"{month_prefix}-16", "Loại": "Thu nhập", "Kênh": "Fintech", "Danh mục": "Lãi tiết kiệm số", "Số tiền": 250000, "Ghi chú": "Sinh lời linh hoạt"},
            ]
        )
    if "datapay_wallet" not in st.session_state:
        st.session_state.datapay_wallet = {
            "balance": 3500000.0,
            "cashback_total": 85000.0,
            "auto_cashback_rate": 0.02,
        }
    if "datapay_history" not in st.session_state:
        today_str = date.today().strftime("%Y-%m-%d")
        st.session_state.datapay_history = pd.DataFrame(
            [
                {"Thời gian": f"{today_str} 09:15", "Loại": "Nạp ví", "Đối tác": "Ngân hàng liên kết", "Số tiền": 3500000, "Hoàn tiền": 0, "Trạng thái": "Thành công"},
                {"Thời gian": f"{today_str} 18:40", "Loại": "Thanh toán QR", "Đối tác": "Điện lực / Internet", "Số tiền": 450000, "Hoàn tiền": 9000, "Trạng thái": "Thành công"},
            ]
        )
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = [
            {
                "role": "assistant",
                "content": "Chào bạn! Mình là **FinFlow + DataPay AI**. Mình có thể đọc cả sổ thu/chi lẫn số dư ví DataPay để tư vấn dòng tiền, hoàn tiền và đầu tư.",
            }
        ]


def compute_summary(df: pd.DataFrame):
    total_income = df.loc[df["Loại"] == "Thu nhập", "Số tiền"].sum()
    total_expense = df.loc[df["Loại"] == "Chi phí", "Số tiền"].sum()
    net_profit = total_income - total_expense
    savings_rate = (net_profit / total_income * 100) if total_income > 0 else 0.0
    return total_income, total_expense, net_profit, savings_rate


def ask_gemini(prompt: str, history: list[dict], df: pd.DataFrame) -> str:
    if not HAS_GENAI:
        return "Thiếu thư viện `google-genai`. Kiểm tra `requirements.txt` và Reboot app."

    client = get_ai_client()
    if client is None:
        return "Chưa có `GOOGLE_API_KEY` trong Streamlit Secrets hoặc biến môi trường."

    inc, exp, net, sr = compute_summary(df)
    wallet = st.session_state.datapay_wallet
    top_exp = (
        df[df["Loại"] == "Chi phí"]
        .groupby("Danh mục")["Số tiền"]
        .sum()
        .sort_values(ascending=False)
        .head(3)
        .to_dict()
    )

    system_instruction = (
        "Bạn là cố vấn tài chính cá nhân, DataPay & Fintech bằng tiếng Việt, trả lời ngắn gọn, thực tế. "
        f"Thu nhập={format_vnd(inc)}, Chi phí={format_vnd(exp)}, Lợi nhuận ròng={format_vnd(net)}, "
        f"Tỷ lệ tiết kiệm={sr:.1f}%, Số dư DataPay={format_vnd(wallet['balance'])}, "
        f"Tổng hoàn tiền DataPay={format_vnd(wallet['cashback_total'])}, Top chi={top_exp}."
    )
    contents = [
        {"role": "user" if m["role"] == "user" else "model", "parts": [{"text": m["content"]}]}
        for m in history[-8:]
    ]
    contents.append({"role": "user", "parts": [{"text": prompt}]})

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=contents,
        config={"system_instruction": system_instruction, "temperature": 0.6},
    )
    return response.text or "Không nhận được phản hồi từ Gemini."


init_state()

with st.sidebar:
    logo_file = find_local_image(["logo.png", "datapay_logo.png", "t1_logo.png", "image.png"])
    if logo_file is not None:
        st.image(str(logo_file), width=120)
    st.markdown("## 💳 FINFLOW & DATAPAY")
    st.caption("Personal Finance • Fintech • AI")
    st.divider()
    menu = st.radio(
        "Chọn chuyên mục:",
        [
            "📊 Tổng quan & Biểu đồ tròn",
            "➕ Nhập Thu/Chi Hàng ngày",
            "💸 DataPay (Ví & Thanh toán)",
            "📅 Báo cáo Hàng tháng",
            "🚀 Phòng Lab Fintech",
            "🤖 Cố vấn AI (Gemini)",
        ],
    )
    st.divider()
    df_side = st.session_state.transactions
    inc_s, exp_s, net_s, _ = compute_summary(df_side)
    wallet_s = st.session_state.datapay_wallet
    st.write(f"**Thu:** {format_vnd(inc_s)}")
    st.write(f"**Chi:** {format_vnd(exp_s)}")
    st.write(f"**Lợi nhuận:** {format_vnd(net_s)}")
    st.write(f"**Ví DataPay:** {format_vnd(wallet_s['balance'])}")
    st.download_button(
        "⬇️ Tải CSV giao dịch",
        data=df_side.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"finflow_{datetime.now().strftime('%Y%m%d')}.csv",
        mime="text/csv",
        use_container_width=True,
    )

df = st.session_state.transactions.copy()
total_inc, total_exp, net_profit, savings_rate = compute_summary(df)

if menu == "📊 Tổng quan & Biểu đồ tròn":
    render_banner(
        ["banner.png", "finance_banner.png", "image.png"],
        "FINFLOW PERSONAL FINANCE",
        "Theo dõi doanh thu, lợi nhuận ròng, cơ cấu chi tiêu & ví DataPay theo thời gian thực",
        accent="#00d4aa",
    )
    r1c1, r1c2 = st.columns(2)
    r1c1.metric("💰 Tổng doanh thu / thu nhập", format_vnd(total_inc))
    r1c2.metric("💸 Tổng chi phí", format_vnd(total_exp), f"{(total_exp / total_inc * 100 if total_inc else 0):.1f}% thu", delta_color="inverse")
    r2c1, r2c2 = st.columns(2)
    r2c1.metric("📈 Lợi nhuận ròng", format_vnd(net_profit), f"{savings_rate:.1f}% tích lũy")
    r2c2.metric("💸 Số dư DataPay", format_vnd(st.session_state.datapay_wallet["balance"]), f"Cashback: +{format_vnd(st.session_state.datapay_wallet['cashback_total'])}")

    st.divider()
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("🥧 Biểu đồ tròn: Cơ cấu Chi phí")
        df_exp = df[df["Loại"] == "Chi phí"].groupby("Danh mục", as_index=False)["Số tiền"].sum()
        if not df_exp.empty and HAS_PLOTLY:
            fig = px.pie(df_exp, values="Số tiền", names="Danh mục", hole=0.45)
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", font=dict(color="white"))
            st.plotly_chart(fig, use_container_width=True)
    with c2:
        st.subheader("🥧 Biểu đồ tròn: Cơ cấu Thu nhập")
        df_inc = df[df["Loại"] == "Thu nhập"].groupby("Kênh", as_index=False)["Số tiền"].sum()
        if not df_inc.empty and HAS_PLOTLY:
            fig = px.pie(df_inc, values="Số tiền", names="Kênh", hole=0.45)
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", font=dict(color="white"))
            st.plotly_chart(fig, use_container_width=True)

    st.dataframe(df.sort_values("Ngày", ascending=False), use_container_width=True, hide_index=True)

elif menu == "➕ Nhập Thu/Chi Hàng ngày":
    st.title("➕ Nhập Doanh Thu & Chi Phí Hàng Ngày")
    with st.form("tx_form", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        tx_date = c1.date_input("Ngày", value=date.today())
        tx_type = c2.selectbox("Loại", ["Thu nhập", "Chi phí"])
        tx_channel = c3.selectbox("Kênh", ["Việc làm thêm", "Freelance", "Fintech", "DataPay", "Cố định", "Sinh hoạt", "Phát triển"])
        tx_cat = st.text_input("Danh mục", placeholder="Ví dụ: Ca sáng, Ăn trưa, Cổ tức...")
        tx_amount = st.number_input("Số tiền (VNĐ)", min_value=1000, step=50000, value=200000)
        tx_note = st.text_input("Ghi chú", placeholder="Tùy chọn")
        if st.form_submit_button("💾 Lưu", use_container_width=True):
            row = pd.DataFrame([{
                "Ngày": tx_date.strftime("%Y-%m-%d"),
                "Loại": tx_type,
                "Kênh": tx_channel,
                "Danh mục": tx_cat.strip() or tx_channel,
                "Số tiền": float(tx_amount),
                "Ghi chú": tx_note.strip() or "—",
            }])
            st.session_state.transactions = pd.concat([st.session_state.transactions, row], ignore_index=True)
            st.success("Đã lưu giao dịch!")

    edited = st.data_editor(st.session_state.transactions, num_rows="dynamic", use_container_width=True, hide_index=True)
    if st.button("Cập nhật bảng"):
        st.session_state.transactions = edited
        st.success("Đã cập nhật!")

elif menu == "💸 DataPay (Ví & Thanh toán)":
    render_banner(
        ["datapay.png", "datapay_banner.png", "image.png"],
        "DATAPAY SMART WALLET",
        "Thanh toán hóa đơn, hoàn tiền tự động 2% & đồng bộ thẳng vào sổ tài chính cá nhân",
        accent="#38bdf8",
    )
    wallet = st.session_state.datapay_wallet
    w1, w2, w3 = st.columns(3)
    w1.metric("💳 Số dư khả dụng", format_vnd(wallet["balance"]))
    w2.metric("🎁 Tổng Cashback", format_vnd(wallet["cashback_total"]))
    w3.metric("⚡ Tỷ lệ hoàn tiền", f"{wallet['auto_cashback_rate'] * 100:.1f}%")

    st.divider()
    col_topup, col_pay = st.columns(2)
    with col_topup:
        st.subheader("📥 Nạp tiền vào DataPay")
        with st.form("datapay_topup_form", clear_on_submit=True):
            topup_amt = st.number_input("Số tiền nạp (VNĐ)", min_value=50000, step=100000, value=1000000)
            source_bank = st.selectbox("Nguồn nạp", ["Vietcombank", "MB Bank", "Techcombank", "Lợi nhuận ròng cá nhân"])
            if st.form_submit_button("Nạp ngay", use_container_width=True):
                wallet["balance"] += float(topup_amt)
                now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                new_dp = pd.DataFrame([{
                    "Thời gian": now_str,
                    "Loại": "Nạp ví",
                    "Đối tác": source_bank,
                    "Số tiền": float(topup_amt),
                    "Hoàn tiền": 0.0,
                    "Trạng thái": "Thành công",
                }])
                st.session_state.datapay_history = pd.concat([new_dp, st.session_state.datapay_history], ignore_index=True)
                st.success(f"Đã nạp {format_vnd(topup_amt)} vào DataPay!")
                st.rerun()

    with col_pay:
        st.subheader("📤 Thanh toán / Chuyển tiền DataPay")
        with st.form("datapay_pay_form", clear_on_submit=True):
            merchant = st.selectbox("Dịch vụ / Đối tác", ["Điện lực & Nước", "Internet & Viễn thông", "Học tập & SaaS", "Chuyển tiền bạn bè"])
            pay_amt = st.number_input("Số tiền thanh toán (VNĐ)", min_value=10000, step=50000, value=250000)
            sync_ledger = st.checkbox("Ghi nhận vào sổ Chi phí chính", value=True)
            if st.form_submit_button("Thanh toán DataPay", use_container_width=True):
                if pay_amt > wallet["balance"]:
                    st.error("Số dư DataPay không đủ.")
                else:
                    cashback = round(float(pay_amt) * wallet["auto_cashback_rate"], 0)
                    wallet["balance"] = wallet["balance"] - float(pay_amt) + cashback
                    wallet["cashback_total"] += cashback

                    now_dt = datetime.now()
                    new_dp = pd.DataFrame([{
                        "Thời gian": now_dt.strftime("%Y-%m-%d %H:%M"),
                        "Loại": "Thanh toán",
                        "Đối tác": merchant,
                        "Số tiền": float(pay_amt),
                        "Hoàn tiền": cashback,
                        "Trạng thái": "Thành công",
                    }])
                    st.session_state.datapay_history = pd.concat([new_dp, st.session_state.datapay_history], ignore_index=True)

                    if sync_ledger:
                        tx_rows = [{
                            "Ngày": now_dt.strftime("%Y-%m-%d"),
                            "Loại": "Chi phí",
                            "Kênh": "DataPay",
                            "Danh mục": merchant,
                            "Số tiền": float(pay_amt),
                            "Ghi chú": "Thanh toán qua DataPay",
                        }]
                        if cashback > 0:
                            tx_rows.append({
                                "Ngày": now_dt.strftime("%Y-%m-%d"),
                                "Loại": "Thu nhập",
                                "Kênh": "DataPay",
                                "Danh mục": "Cashback DataPay",
                                "Số tiền": cashback,
                                "Ghi chú": "Hoàn tiền tự động",
                            })
                        st.session_state.transactions = pd.concat(
                            [st.session_state.transactions, pd.DataFrame(tx_rows)],
                            ignore_index=True,
                        )
                    st.success(f"Thanh toán thành công! Hoàn tiền +{format_vnd(cashback)}.")
                    st.rerun()

    st.subheader("🧾 Lịch sử giao dịch DataPay")
    st.dataframe(st.session_state.datapay_history, use_container_width=True, hide_index=True)

elif menu == "📅 Báo cáo Hàng tháng":
    st.title("📅 Tổng Hợp Theo Tháng")
    df["Tháng"] = pd.to_datetime(df["Ngày"]).dt.strftime("%Y-%m")
    monthly = df.pivot_table(index="Tháng", columns="Loại", values="Số tiền", aggfunc="sum", fill_value=0).reset_index()
    for col in ("Thu nhập", "Chi phí"):
        if col not in monthly.columns:
            monthly[col] = 0
    monthly["Lợi nhuận ròng"] = monthly["Thu nhập"] - monthly["Chi phí"]
    if HAS_PLOTLY:
        fig = go.Figure([
            go.Bar(name="Thu nhập", x=monthly["Tháng"], y=monthly["Thu nhập"], marker_color="#00d4aa"),
            go.Bar(name="Chi phí", x=monthly["Tháng"], y=monthly["Chi phí"], marker_color="#ff4d6d"),
            go.Bar(name="Lợi nhuận ròng", x=monthly["Tháng"], y=monthly["Lợi nhuận ròng"], marker_color="#ffd166"),
        ])
        fig.update_layout(barmode="group", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color="white"))
        st.plotly_chart(fig, use_container_width=True)
    st.dataframe(monthly, use_container_width=True, hide_index=True)

elif menu == "🚀 Phòng Lab Fintech":
    st.title("🚀 Phòng Lab Fintech")
    tab1, tab2 = st.tabs(["📈 Lãi kép tự động", "🧮 Chia ví theo dòng tiền"])
    with tab1:
        c1, c2, c3 = st.columns(3)
        init_cap = c1.number_input("Vốn đầu (VNĐ)", min_value=0, value=5000000, step=1000000)
        add_m = c2.number_input("Góp/tháng (VNĐ)", min_value=0, value=max(int(net_profit), 0), step=500000)
        rate = c3.slider("Lãi suất (%/năm)", 1.0, 20.0, 8.0, 0.5)
        years = st.slider("Số năm", 1, 25, 5)
        bal = float(init_cap)
        prin = float(init_cap)
        series = []
        for y in range(1, years + 1):
            for _ in range(12):
                bal = bal * (1 + rate / 100 / 12) + add_m
                prin += add_m
            series.append({"Năm": y, "Tài sản": bal, "Vốn gốc": prin})
        st.metric("Giá trị dự kiến", format_vnd(bal), f"Lãi: +{format_vnd(bal - prin)}")
        if HAS_PLOTLY:
            fig = px.area(pd.DataFrame(series), x="Năm", y=["Tài sản", "Vốn gốc"])
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color="white"))
            st.plotly_chart(fig, use_container_width=True)
    with tab2:
        base_pool = max(net_profit, 0)
        st.write(f"Phân bổ **lợi nhuận ròng hiện tại ({format_vnd(base_pool)})** vào 3 ví số:")
        w1, w2, w3 = st.columns(3)
        w1.metric("Ví dự phòng (40%)", format_vnd(base_pool * 0.4))
        w2.metric("Ví đầu tư Fintech (40%)", format_vnd(base_pool * 0.4))
        w3.metric("Ví mục tiêu cá nhân (20%)", format_vnd(base_pool * 0.2))

elif menu == "🤖 Cố vấn AI (Gemini)":
    st.title("🤖 Cố Vấn Tài Chính AI (Gemini)")
    st.caption(f"Model: `{GEMINI_MODEL}` • Secret: `GOOGLE_API_KEY`")
    for msg in st.session_state.chat_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
    prompt = st.chat_input("Hỏi về thu nhập làm thêm, DataPay cashback, lãi kép...")
    if prompt:
        st.session_state.chat_messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            try:
                reply = ask_gemini(prompt, st.session_state.chat_messages[:-1], st.session_state.transactions)
            except Exception as exc:
                reply = f"Lỗi gọi Gemini API: {exc}"
            st.markdown(reply)
        st.session_state.chat_messages.append({"role": "assistant", "content": reply})
