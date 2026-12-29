from datetime import date, datetime
import os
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
    page_title="FinFlow | Quản Lý Thu Nhập, Lợi Nhuận & Fintech",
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


def format_vnd(amount: float) -> str:
    return f"{amount:,.0f} ₫".replace(",", ".")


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
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = [
            {
                "role": "assistant",
                "content": "Chào bạn! Mình đã đọc sổ thu/chi hiện tại. Bạn muốn tối ưu dòng tiền làm thêm, chia tỷ lệ đầu tư hay kiểm tra điểm sức khỏe Fintech?",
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
    top_exp = (
        df[df["Loại"] == "Chi phí"]
        .groupby("Danh mục")["Số tiền"]
        .sum()
        .sort_values(ascending=False)
        .head(3)
        .to_dict()
    )

    system_instruction = (
        "Bạn là cố vấn tài chính cá nhân & Fintech bằng tiếng Việt, trả lời ngắn gọn, thực tế. "
        f"Số liệu hiện tại: Thu nhập={format_vnd(inc)}, Chi phí={format_vnd(exp)}, "
        f"Lợi nhuận ròng={format_vnd(net)}, Tỷ lệ tiết kiệm={sr:.1f}%, Top chi={top_exp}."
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
    st.markdown("## 💳 FINFLOW")
    st.caption("Personal Finance & Fintech Lab")
    st.divider()
    menu = st.radio(
        "Chọn chuyên mục:",
        [
            "📊 Tổng quan & Biểu đồ tròn",
            "➕ Nhập Thu/Chi Hàng ngày",
            "📅 Báo cáo Hàng tháng",
            "🚀 Phòng Lab Fintech",
            "🤖 Cố vấn AI (Gemini)",
        ],
    )
    st.divider()
    df_side = st.session_state.transactions
    inc_s, exp_s, net_s, _ = compute_summary(df_side)
    st.write(f"**Thu:** {format_vnd(inc_s)}")
    st.write(f"**Chi:** {format_vnd(exp_s)}")
    st.write(f"**Lợi nhuận:** {format_vnd(net_s)}")
    st.download_button(
        "⬇️ Tải CSV",
        data=df_side.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"finflow_{datetime.now().strftime('%Y%m%d')}.csv",
        mime="text/csv",
        use_container_width=True,
    )

df = st.session_state.transactions.copy()
total_inc, total_exp, net_profit, savings_rate = compute_summary(df)

if menu == "📊 Tổng quan & Biểu đồ tròn":
    st.markdown("<h1>📊 TỔNG QUAN <span class='accent'>FINFLOW</span></h1>", unsafe_allow_html=True)
    r1c1, r1c2 = st.columns(2)
    r1c1.metric("💰 Tổng doanh thu / thu nhập", format_vnd(total_inc))
    r1c2.metric("💸 Tổng chi phí", format_vnd(total_exp), f"{(total_exp / total_inc * 100 if total_inc else 0):.1f}% thu", delta_color="inverse")
    r2c1, r2c2 = st.columns(2)
    r2c1.metric("📈 Lợi nhuận ròng", format_vnd(net_profit), f"{savings_rate:.1f}% tích lũy")
    part_time_inc = df[(df["Loại"] == "Thu nhập") & (df["Kênh"] != "Fintech")]["Số tiền"].sum()
    r2c2.metric("⚡ Thu nhập chủ động", format_vnd(part_time_inc), "Làm thêm / Freelance")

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
        tx_channel = c3.selectbox("Kênh", ["Việc làm thêm", "Freelance", "Fintech", "Cố định", "Sinh hoạt", "Phát triển"])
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
    prompt = st.chat_input("Hỏi về thu nhập làm thêm, chi tiêu, lãi kép...")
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
