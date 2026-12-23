# Cek saham BEI dengan daftar baku. Data: Yahoo Finance via yfinance (gratis, tidak resmi).
import statistics as st, yfinance as yf

# Isi sendiri: hanya kode yang SUDAH kamu cek ada di Daftar Efek Syariah OJK terbaru.
SUDAH_CEK_DES = set()          # contoh: {"ICBP", "MYOR"}
WATCHLIST = ["ICBP", "MYOR", "ANTM", "TLKM", "KLBF"]

def baris(df, *nama):
    for n in nama:
        if df is not None and n in df.index:
            s = df.loc[n].dropna()
            if len(s): return s
    return None

def ambil(kode):
    t = yf.Ticker(kode + ".JK")
    i, lr, nr, ak = t.info, t.income_stmt, t.balance_sheet, t.cashflow
    laba = baris(lr, "Net Income")
    utang = baris(nr, "Total Debt"); aset = baris(nr, "Total Assets")
    modal = baris(nr, "Stockholders Equity"); kas = baris(ak, "Operating Cash Flow", "Cash Flow From Continuing Operating Activities", "Cash Flowsfromusedin Operating Activities Direct")
    d = dict(kode=kode, harga=i.get("currentPrice"))
    d["utang_aset"] = utang.iloc[0]/aset.iloc[0] if utang is not None and aset is not None else None
    d["laba_naik"] = bool(laba.iloc[0] > laba.iloc[1]) if laba is not None and len(laba) > 1 else None
    d["kas"] = float(kas.iloc[0]) if kas is not None else None
    ada_modal = modal is not None and modal.iloc[0] > 0
    d["der"] = utang.iloc[0]/modal.iloc[0] if ada_modal and utang is not None else None
    d["roe"] = laba.iloc[0]/modal.iloc[0] if ada_modal and laba is not None else None
    # PER/PBV tidak dipakai kalau mata uang laporan beda dengan harga (misal USD)
    sama = i.get("financialCurrency") == i.get("currency")
    d["per"] = i.get("trailingPE") if sama else None
    d["pbv"] = i.get("priceToBook") if sama else None
    return d

def tanda(x): return "?" if x is None else ("LOLOS" if x else "GAGAL")
def uji(v, f): return None if v is None else bool(f(v))

def nilai(d, med_per, med_pbv):
    harga_ok = None
    if d["per"] and d["pbv"] and med_per and med_pbv:
        harga_ok = d["per"] <= med_per and d["pbv"] <= med_pbv
    c = {
        "1a Ada di DES (cek manualmu)": True if d["kode"] in SUDAH_CEK_DES else None,
        "1b Utang/aset <= 45%": uji(d["utang_aset"], lambda v: v <= .45),
        "2  Laba naik (tahunan)": d["laba_naik"],
        "3  Kas operasi positif": uji(d["kas"], lambda v: v > 0),
        "4  DER <= 1x": uji(d["der"], lambda v: v <= 1),
        "5  ROE >= 10%": uji(d["roe"], lambda v: v >= .10),
        "6  PER & PBV <= median daftar": harga_ok,
    }
    if c["1a Ada di DES (cek manualmu)"] is False or c["1b Utang/aset <= 45%"] is False:
        hasil = "CORET (syariah)"
    elif all(v is True for v in c.values()): hasil = "LOLOS SARINGAN"
    elif any(v is False for v in c.values()): hasil = "PANTAU"
    else: hasil = "DATA KURANG"
    return c, hasil

def cetak(d, med_per, med_pbv):
    c, hasil = nilai(d, med_per, med_pbv)
    print(f"\n=== {d['kode']}  harga {d['harga']}  ->  {hasil}")
    for k, v in c.items(): print(f"  {k:32} {tanda(v)}")
    if d["harga"]:
        print(f"  7  Rencana: target {d['harga']*1.15:,.0f} | batas rugi {d['harga']*0.92:,.0f}")
    print("  Cek manual: pendapatan non-halal <= 5%, untung sekali waktu, utang berbunga.")

def jalankan(kode_list):
    data = []
    for k in kode_list:
        try: data.append(ambil(k))
        except Exception as e: print(k, "gagal diambil:", e)
    med = lambda key: st.median(v) if (v := [d[key] for d in data if d[key] and d[key] > 0]) else None
    for d in data: cetak(d, med("per"), med("pbv"))

if __name__ == "__main__":
    teks = input("Kode saham (pisahkan spasi), atau Enter untuk daftar pantauan: ").upper().split()
    if teks: jalankan(teks + [k for k in WATCHLIST if k not in teks])
    else: jalankan(WATCHLIST)
