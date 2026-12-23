import statistics as st_, streamlit as st, yfinance as yf, plotly.graph_objects as go
import cek_saham as cs

st.set_page_config(page_title="Saham Halalku", page_icon="📈")

@st.cache_data(ttl=900, show_spinner=False)
def fundamental(kode): return cs.ambil(kode)

@st.cache_data(ttl=900, show_spinner=False)
def harga(kode, periode): return yf.Ticker(kode + ".JK").history(period=periode)

def ubah(h):
    if len(h) < 2: return None
    return (h.Close.iloc[-1] / h.Close.iloc[-2] - 1) * 100

st.title("📈 Saham Halalku")
teks = st.text_input("Daftar pantauan (pisahkan spasi)", " ".join(cs.WATCHLIST))
daftar = list(dict.fromkeys(teks.upper().split()))
if not daftar: st.stop()

watch, detail = st.tabs(["⭐ Watchlist", "🔍 Detail"])

with watch:
    for k in daftar:
        h = harga(k, "5d")
        if h.empty: st.warning(f"{k}: data tidak ada"); continue
        u = ubah(h)
        st.metric(k, f"Rp{h.Close.iloc[-1]:,.0f}", None if u is None else f"{u:+.2f}%", border=True)

with detail:
    kode = st.selectbox("Pilih saham", daftar)
    periode = st.radio("Periode", ["1mo", "3mo", "6mo", "1y", "5y"], index=3, horizontal=True)
    h = harga(kode, periode)
    if h.empty: st.error("Data harga tidak ada."); st.stop()
    st.metric(kode, f"Rp{h.Close.iloc[-1]:,.0f}")
    fig = go.Figure(go.Candlestick(x=h.index, open=h.Open, high=h.High, low=h.Low, close=h.Close))
    fig.update_layout(height=360, margin=dict(l=0, r=0, t=10, b=0), xaxis_rangeslider_visible=False)
    st.plotly_chart(fig)
    try:
        semua = {k: fundamental(k) for k in daftar}
    except Exception as e:
        st.error(f"Data fundamental gagal diambil: {e}"); st.stop()
    d = semua[kode]
    f = lambda v, p=False: "-" if v is None else (f"{v:.1%}" if p else f"{v:.2f}x")
    a, b, c = st.columns(3)
    a.metric("PER", f(d["per"])); b.metric("PBV", f(d["pbv"])); c.metric("ROE", f(d["roe"], True))
    a.metric("DER", f(d["der"])); b.metric("Utang/aset", f(d["utang_aset"], True))
    st.subheader("Analisa daftar baku")
    if st.checkbox("Sudah kucek: ada di Daftar Efek Syariah", key="des" + kode): cs.SUDAH_CEK_DES.add(kode)
    else: cs.SUDAH_CEK_DES.discard(kode)
    med = lambda key: st_.median(v) if (v := [x[key] for x in semua.values() if x[key] and x[key] > 0]) else None
    cek, hasil = cs.nilai(d, med("per"), med("pbv"))
    (st.success if hasil.startswith("LOLOS") else st.error if hasil.startswith("CORET") else st.warning)(hasil)
    for nama, v in cek.items(): st.write({True: "✅", False: "❌", None: "❔"}[v], nama)
    p = h.Close.iloc[-1]
    st.info(f"🎯 Target {p*1.15:,.0f}  |  🛑 Batas rugi {p*0.92:,.0f}")
st.caption("Data Yahoo Finance, bisa terlambat atau kosong. Bukan saran keuangan.")
