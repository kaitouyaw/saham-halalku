import json, pathlib, statistics as st_
import streamlit as st, yfinance as yf, plotly.graph_objects as go
import cek_saham as cs

st.set_page_config(page_title="Saham Halalku", page_icon="📈")
MODAL = 1_000_000
POSISI = json.loads(pathlib.Path(__file__).with_name("targets.json").read_text())

@st.cache_data(ttl=900, show_spinner=False)
def fundamental(kode): return cs.ambil(kode)

@st.cache_data(ttl=900, show_spinner=False)
def harga(kode, periode): return yf.Ticker(kode + ".JK").history(period=periode).dropna(subset=["Close"])

@st.cache_data(ttl=3600, show_spinner=False)
def laporan(kode):
    t = yf.Ticker(kode + ".JK")
    return {"Laba rugi": t.income_stmt, "Neraca": t.balance_sheet, "Arus kas": t.cashflow}

def sinyal(p, pos):
    if p >= pos["target"]: return st.success, "JUAL: target tercapai"
    if p <= pos["batas"]: return st.error, "JUAL: batas rugi kena"
    return st.info, "TAHAN"

st.title("📈 Saham Halalku")
st.caption("Simulasi. Data Yahoo Finance, bisa terlambat. Bukan saran keuangan.")
teks = st.text_input("Daftar pantauan (pisahkan spasi)", " ".join(cs.WATCHLIST))
daftar = list(dict.fromkeys(list(POSISI) + teks.upper().split()))

porto, detail, lap = st.tabs(["💼 Sinyal", "🔍 Analisa", "📄 Laporan"])

with porto:
    total = MODAL
    lengkap = True
    for k, pos in POSISI.items():
        lembar = pos["lot"] * 100
        h = harga(k, "5d")
        if h.empty:
            st.warning(f"{k}: data tidak ada"); lengkap = False; continue
        p = h.Close.iloc[-1]
        total += (p - pos["beli"]) * lembar
        st.metric(f"{k} ({pos['lot']} lot, beli {pos['beli']:,})", f"Rp{p:,.0f}",
                  f"{(p / pos['beli'] - 1) * 100:+.2f}% dari harga beli")
        kotak, pesan = sinyal(p, pos)
        kotak(f"{pesan} (target {pos['target']:,}, batas {pos['batas']:,})")
    if lengkap:
        st.metric("Nilai portofolio virtual", f"Rp{total:,.0f}", f"{total - MODAL:+,.0f}")

kode = st.sidebar.selectbox("Saham untuk Analisa & Laporan", daftar)

with detail:
    periode = st.radio("Periode", ["1mo", "3mo", "6mo", "1y", "5y"], index=3, horizontal=True)
    h = harga(kode, periode)
    if h.empty: st.error("Data harga tidak ada.")
    else:
        fig = go.Figure(go.Candlestick(x=h.index, open=h.Open, high=h.High, low=h.Low, close=h.Close))
        if kode in POSISI:
            fig.add_hline(y=POSISI[kode]["target"], line_color="green", line_dash="dash")
            fig.add_hline(y=POSISI[kode]["batas"], line_color="red", line_dash="dash")
        fig.update_layout(height=360, margin=dict(l=0, r=0, t=10, b=0), xaxis_rangeslider_visible=False)
        st.plotly_chart(fig)
    semua = {}
    for k in daftar:
        try: semua[k] = fundamental(k)
        except Exception: st.warning(f"{k}: data fundamental gagal diambil")
    if kode in semua:
        d = semua[kode]
        if st.checkbox("Sudah kucek: masuk DES dan pendapatan non-halal ≤5%", key="des" + kode):
            cs.SUDAH_CEK_DES.add(kode)
        else: cs.SUDAH_CEK_DES.discard(kode)
        med = lambda key: st_.median(v) if (v := [x[key] for x in semua.values() if x[key] and x[key] > 0]) else None
        cek, hasil = cs.nilai(d, med("per"), med("pbv"))
        (st.success if hasil.startswith("LOLOS") else st.error if hasil.startswith("CORET") else st.warning)(hasil)
        for nama, v in cek.items(): st.write({True: "✅", False: "❌", None: "❔"}[v], nama)
        st.caption("Cek manual: laba inti (di sini laba bersih) dan PER/PBV vs perusahaan sejenis (di sini median daftar pantauan).")

with lap:
    try:
        for judul, df in laporan(kode).items():
            st.subheader(judul)
            if df is None or df.empty: st.write("Data tidak ada."); continue
            t = df.copy()
            t.columns = [str(c)[:10] for c in t.columns]
            # angka besar dalam miliar; rasio dan per saham dibiarkan
            t = t.apply(lambda r: r / 1e9 if r.abs().max() >= 1e8 else r, axis=1)
            st.dataframe(t.style.format("{:,.2f}", na_rep="-"))
        st.caption("Angka besar dalam miliar, mata uang sesuai laporan emiten.")
    except Exception as e:
        st.error(f"Laporan gagal diambil: {e}")
