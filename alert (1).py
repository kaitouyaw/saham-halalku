import datetime as dt, json, os, pathlib, urllib.request
from zoneinfo import ZoneInfo
import yfinance as yf

def kirim(pesan):
    topik = os.environ["NTFY_TOPIC"].strip()
    req = urllib.request.Request(f"https://ntfy.sh/{topik}", data=pesan.encode(),
                                 headers={"Title": "Saham Halalku"})
    urllib.request.urlopen(req, timeout=30)

def main():
    if os.environ.get("TES") == "true":
        kirim("Tes notifikasi berhasil."); return
    posisi = json.loads(pathlib.Path(__file__).with_name("targets.json").read_text())
    hari_ini = dt.datetime.now(ZoneInfo("Asia/Jakarta")).date()
    gagal = 0
    for kode, p in posisi.items():
        h = yf.Ticker(kode + ".JK").history(period="5d").dropna(subset=["Close"])
        if h.empty:
            print(kode, "data kosong"); gagal += 1; continue
        if h.index[-1].date() != hari_ini:
            print(kode, "belum ada harga hari ini (libur?)"); continue
        harga = h.Close.iloc[-1]
        print(kode, harga)
        if harga >= p["target"]: kirim(f"{kode} {harga:,.0f}: target {p['target']:,} tercapai")
        elif harga <= p["batas"]: kirim(f"{kode} {harga:,.0f}: batas rugi {p['batas']:,} kena")
    if gagal == len(posisi): raise SystemExit("Semua data gagal diambil")

if __name__ == "__main__": main()
