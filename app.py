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


def get_secret(name):
    try:
        return st.secrets[name]
    except Exception:
        return os.getenv(name, "")


def get_api_key():
    return get_secret("GOOGLE_API_KEY")


def get_ai_client():
    api_key = get_api_key()
    if not api_key:
        return None
    return genai.Client(api_key=api_key)


def get_admin_password():
    val = get_secret("ADMIN_PASSWORD")
    return str(val) if val else "admin123"


BASE_DIR = Path(__file__).parent
IMAGE_URLS = {
    "overview": "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&fit=crop&w=1200&q=80",
    "datapay": "https://images.unsplash.com/photo-1563013544-824ae1b704d3?auto=format&fit=crop&w=1200&q=80",
    "fintech": "https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?auto=format&fit=crop&w=1200&q=80",
    "ai": "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&fit=crop&w=1200&q=80",
}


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
    st.session_state.setdefault("wallet", dict(balance=3500000.0, cashback=85000.0, rate=0.02))
    st.session_state.setdefault("chat", [{"role": "assistant", "content": "Xin chào! Mình là FinFlow + DataPay AI."}])


def summary(df):
    inc = df.loc[df["Loại"] == "Thu nhập", "Số tiền"].sum()
    exp = df.loc[df["Loại"] == "Chi phí", "Số tiền"].sum()
    net = inc - exp
    sr = (net / inc * 100) if inc else 0.0
    return inc, exp, net, sr


def ask_gemini(prompt, history, df):
    if not HAS_GENAI:
        return "Thiếu thư viện google-genai. Kiểm tra requirements.txt và Reboot app."
    api_key = get_api_key().strip()
    if not api_key:
        return "Chưa cấu hình GOOGLE_API_KEY trong Streamlit Secrets."
    client = get_ai_client()
    if client is None:
        return "Không khởi tạo được Gemini Client."

    inc, exp, net, sr = summary(df)
    w = st.session_state.wallet
    sys_msg = (
        "Bạn là cố vấn tài chính cá nhân & DataPay bằng tiếng Việt, trả lời ngắn gọn, thực tế. "
        f"Thu={vnd(inc)}, Chi={vnd(exp)}, Lợi nhuận={vnd(net)}, "
        f"Tiết kiệm={sr:.1f}%, Ví DataPay={vnd(w['balance'])}, Cashback={vnd(w['cashback'])}."
    )
    contents = [
        {"role": "user" if m["role"] == "user" else "model", "parts": [{"text": m["content"]}]}
        for m in history[-8:]
        if m.get("content")
    ]
    contents.append({"role": "user", "parts": [{"text": prompt}]})

    try:
        res = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=contents,
            config={"system_instruction": sys_msg, "temperature": 0.6},
        )
        return res.text or "Không nhận được phản hồi từ Gemini."
    except Exception as e:
        msg = str(e)
        if "API_KEY_INVALID" in msg or "400" in msg:
            return "API key không hợp lệ (400 API_KEY_INVALID). Tạo key mới trên Google AI Studio rồi cập nhật GOOGLE_API_KEY trong Secrets."
        return f"Lỗi gọi Gemini API: {msg}"


st.set_page_config(page_title="FinFlow & DataPay", page_icon="💳", layout="wide")
init_state()

with st.sidebar:
    st.markdown("## 💳 FINFLOW & DATAPAY")
    if st.session_state.is_admin:
        st.success("ADMIN MODE")
    menu = st.radio("Chuyên mục:", ["Tổng quan", "Nhập Thu/Chi", "DataPay", "Hàng tháng", "Lab Fintech", "AI Gemini", "Admin"])
    inc_s, exp_s, net_s, _ = summary(st.session_state.tx)
    st.write("Thu:", vnd(inc_s), "| Chi:", vnd(exp_s))
    st.write("Lợi nhuận:", vnd(net_s))
    st.download_button("Tải CSV", st.session_state.tx.to_csv(index=False).encode("utf-8-sig"), "finflow.csv", "text/csv", use_container_width=True)

df = st.session_state.tx.copy()
inc, exp, net, sr = summary(df)

if menu == "Tổng quan":
    st.title("Tổng quan Tài chính & Fintech")
    show_img("banner.png", "overview", "FinFlow Dashboard")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Thu nhập", vnd(inc))
    c2.metric("Chi phí", vnd(exp))
    c3.metric("Lợi nhuận ròng", vnd(net), f"{sr:.1f}%")
    c4.metric("Ví DataPay", vnd(st.session_state.wallet["balance"]))
    p1, p2 = st.columns(2)
    if HAS_PLOTLY:
        e_df = df[df["Loại"] == "Chi phí"].groupby("Danh mục", as_index=False)["Số tiền"].sum()
        i_df = df[df["Loại"] == "Thu nhập"].groupby("Kênh", as_index=False)["Số tiền"].sum()
        if not e_df.empty:
            p1.plotly_chart(px.pie(e_df, values="Số tiền", names="Danh mục", hole=0.45, title="Chi phí"), use_container_width=True)
        if not i_df.empty:
            p2.plotly_chart(px.pie(i_df, values="Số tiền", names="Kênh", hole=0.45, title="Thu nhập"), use_container_width=True)
    st.dataframe(df.sort_values("Ngày", ascending=False), use_container_width=True, hide_index=True)

elif menu == "Nhập Thu/Chi":
    st.title("Nhập Thu/Chi Hàng ngày")
    with st.form("tx_form", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        d = c1.date_input("Ngày", value=date.today())
        t = c2.selectbox("Loại", ["Thu nhập", "Chi phí"])
        k = c3.selectbox("Kênh", ["Việc làm thêm", "Freelance", "Fintech", "DataPay", "Cố định", "Sinh hoạt", "Phát triển"])
        cat = st.text_input("Danh mục")
        amt = st.number_input("Số tiền", min_value=1000, step=50000, value=200000)
        note = st.text_input("Ghi chú")
        if st.form_submit_button("Lưu", use_container_width=True):
            row = pd.DataFrame([{"Ngày": d.isoformat(), "Loại": t, "Kênh": k, "Danh mục": cat.strip() or k, "Số tiền": float(amt), "Ghi chú": note.strip() or "-"}])
            st.session_state.tx = pd.concat([st.session_state.tx, row], ignore_index=True)
            st.success("Đã lưu!")
    if st.session_state.is_admin:
        ed = st.data_editor(st.session_state.tx, num_rows="dynamic", use_container_width=True, hide_index=True)
        if st.button("Cập nhật"):
            st.session_state.tx = ed
    else:
        st.dataframe(st.session_state.tx, use_container_width=True, hide_index=True)

elif menu == "DataPay":
    st.title("DataPay Smart Wallet")
    show_img("datapay.png", "datapay", "DataPay Wallet")
    w = st.session_state.wallet
    m1, m2, m3 = st.columns(3)
    m1.metric("Số dư", vnd(w["balance"]))
    m2.metric("Cashback", vnd(w["cashback"]))
    m3.metric("Tỷ lệ", f"{w['rate']*100:.1f}%")
    c1, c2 = st.columns(2)
    with c1.form("topup", clear_on_submit=True):
        amt = st.number_input("Nạp ví", min_value=50000, step=100000, value=1000000)
        if st.form_submit_button("Nạp ngay", use_container_width=True):
            w["balance"] += float(amt)
            st.session_state.dp_hist = pd.concat([pd.DataFrame([{"Thời gian": datetime.now().strftime("%Y-%m-%d %H:%M"), "Loại": "Nạp ví", "Đối tác": "Ngân hàng", "Số tiền": float(amt), "Hoàn tiền": 0.0, "Trạng thái": "OK"}]), st.session_state.dp_hist], ignore_index=True)
            st.rerun()
    with c2.form("pay", clear_on_submit=True):
        m = st.selectbox("Đối tác", ["Điện/Net", "Học tập", "Dịch vụ"])
        amt = st.number_input("Thanh toán", min_value=10000, step=50000, value=250000)
        if st.form_submit_button("Thanh toán", use_container_width=True):
            if amt > w["balance"]:
                st.error("Không đủ số dư.")
            else:
                cb = round(float(amt) * w["rate"], 0)
                w["balance"] = w["balance"] - float(amt) + cb
                w["cashback"] += cb
                now = datetime.now()
                st.session_state.dp_hist = pd.concat([pd.DataFrame([{"Thời gian": now.strftime("%Y-%m-%d %H:%M"), "Loại": "QR", "Đối tác": m, "Số tiền": float(amt), "Hoàn tiền": cb, "Trạng thái": "OK"}]), st.session_state.dp_hist], ignore_index=True)
                st.session_state.tx = pd.concat([st.session_state.tx, pd.DataFrame([{"Ngày": now.strftime("%Y-%m-%d"), "Loại": "Chi phí", "Kênh": "DataPay", "Danh mục": m, "Số tiền": float(amt), "Ghi chú": "DataPay"}])], ignore_index=True)
                st.rerun()
    st.dataframe(st.session_state.dp_hist, use_container_width=True, hide_index=True)

elif menu == "Hàng tháng":
    st.title("Báo cáo Hàng tháng")
    df["Tháng"] = pd.to_datetime(df["Ngày"]).dt.strftime("%Y-%m")
    m = df.pivot_table(index="Tháng", columns="Loại", values="Số tiền", aggfunc="sum", fill_value=0).reset_index()
    for col in ("Thu nhập", "Chi phí"):
        if col not in m.columns:
            m[col] = 0
    m["Lợi nhuận ròng"] = m["Thu nhập"] - m["Chi phí"]
    if HAS_PLOTLY:
        fig = go.Figure([go.Bar(name=c, x=m["Tháng"], y=m[c]) for c in ("Thu nhập", "Chi phí", "Lợi nhuận ròng")])
        fig.update_layout(barmode="group")
        st.plotly_chart(fig, use_container_width=True)
    st.dataframe(m, use_container_width=True, hide_index=True)

elif menu == "Lab Fintech":
    st.title("Phòng Lab Fintech")
    show_img("fintech.png", "fintech", "Mô phỏng lãi kép")
    c1, c2, c3 = st.columns(3)
    cap = c1.number_input("Vốn đầu", min_value=0, value=5000000, step=1000000)
    add = c2.number_input("Góp/tháng", min_value=0, value=max(int(net), 0), step=500000)
    r = c3.slider("Lãi (%/năm)", 1.0, 20.0, 8.0, 0.5)
    yrs = st.slider("Năm", 1, 25, 5)
    bal, prin, rows = float(cap), float(cap), []
    for y in range(1, yrs + 1):
        for _ in range(12):
            bal = bal * (1 + r / 100 / 12) + add
            prin += add
        rows.append({"Năm": y, "Tài sản": bal, "Vốn gốc": prin})
    st.metric("Dự kiến", vnd(bal), "+" + vnd(bal - prin))
    if HAS_PLOTLY:
        st.plotly_chart(px.area(pd.DataFrame(rows), x="Năm", y=["Tài sản", "Vốn gốc"]), use_container_width=True)

elif menu == "AI Gemini":
    st.title("Cố vấn AI (Gemini)")
    show_img("ai.png", "ai", GEMINI_MODEL)
    top_c1, top_c2 = st.columns([4, 1])
    top_c1.caption("Trạng thái key: " + ("Đã cấu hình" if get_api_key().strip() else "Chưa cấu hình"))
    if top_c2.button("Xóa chat", use_container_width=True):
        st.session_state.chat = [{"role": "assistant", "content": "Xin chào! Mình là FinFlow + DataPay AI."}]
        st.rerun()

    for m in st.session_state.chat:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
    q = st.chat_input("Nhập câu hỏi...")
    if q:
        st.session_state.chat.append({"role": "user", "content": q})
        with st.chat_message("user"):
            st.markdown(q)
        with st.chat_message("assistant"):
            ans = ask_gemini(q, st.session_state.chat[:-1], st.session_state.tx)
            st.markdown(ans)
        st.session_state.chat.append({"role": "assistant", "content": ans})

elif menu == "Admin":
    st.title("Quản trị Admin")
    if not st.session_state.is_admin:
        with st.form("login"):
            pwd = st.text_input("Mật khẩu", type="password")
            if st.form_submit_button("Đăng nhập", use_container_width=True):
                if pwd == get_admin_password():
                    st.session_state.is_admin = True
                    st.rerun()
                else:
                    st.error("Sai mật khẩu.")
    else:
        if st.button("Đăng xuất"):
            st.session_state.is_admin = False
            st.rerun()
        w = st.session_state.wallet
        rate = st.slider("Cashback (%)", 0.0, 10.0, float(w["rate"] * 100), 0.5)
        bal = st.number_input("Số dư ví", min_value=0.0, value=float(w["balance"]), step=100000.0)
        if st.button("Lưu cấu hình"):
            w["rate"], w["balance"] = rate / 100.0, float(bal)
            st.success("Đã lưu!")
        ed = st.data_editor(st.session_state.tx, num_rows="dynamic", use_container_width=True, hide_index=True)
        if st.button("Lưu bảng"):
            st.session_state.tx = ed
            st.success("Đã lưu!")
