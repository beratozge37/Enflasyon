import os
import re
import json
import requests
import pandas as pd
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("EVDS_API_KEY")
TABAN = "https://evds3.tcmb.gov.tr/igmevdsms-dis/"

# Seri listesini oku (seriler.py ile kaydettiğimiz dosya)
seriler = pd.read_csv("tufe_seriler.csv")

def bul(desen):
    """Adı desene uyan serilerden en üst düzeydekini (en kısa kodu) döndürür."""
    eslesen = seriler[seriler["SERIE_NAME"].str.contains(desen, flags=re.IGNORECASE, regex=True, na=False)]
    if eslesen.empty:
        return None
    return min(eslesen["SERIE_CODE"], key=len)

K = "TP.TUKFIY2025."
KALEMLER = {
    "genel": K + "GENEL",
    "gida":  K + "01",
    "alk":   K + "02",
    "giy":   K + "03",
    "konut": K + "04",
    "kira":  K + "041",
    "dgaz":  bul(r"doğal ?gaz"),
    "elek":  bul(r"^\d+\. elektrik$"),
    "ev":    K + "05",
    "sag":   K + "06",
    "ulas":  K + "07",
    "benz":  bul(r"benzin"),
    "moto":  bul(r"dizel|motorin"),
    "topl":  K + "073",
    "ilt":   K + "08",
    "egl":   K + "09",
    "egt":   K + "10",
    "lok":   K + "11",
    "sig":   K + "12",
    "dig":   K + "13",
}

# Bulunamayan kalem olursa haber ver ve listeden çıkar
for ad, kod in list(KALEMLER.items()):
    if kod is None:
        print(f"UYARI: '{ad}' için seri bulunamadı, atlanıyor.")
        del KALEMLER[ad]

# Tüm serileri tek istekte çek (kodlar '-' ile birleştirilir)
url = (TABAN + "series=" + "-".join(KALEMLER.values())
       + "&startDate=01-01-2025&endDate=01-11-2026&type=json")
cevap = requests.get(url, headers={"key": API_KEY})
print("Durum kodu:", cevap.status_code)
if cevap.status_code != 200:
    print(cevap.text[:500])
    raise SystemExit

df = pd.DataFrame(cevap.json()["items"])

# Her kalem için yıllık değişimi hesapla: (son ay / 12 ay önce - 1) x 100
sonuclar = {}
for ad, kod in KALEMLER.items():
    sutun = kod.replace(".", "_")
    if sutun not in df.columns:
        print(f"UYARI: {kod} verisi gelmedi.")
        continue
    seri = pd.to_numeric(df[sutun], errors="coerce")
    son = seri.last_valid_index()
    yillik = (seri[son] / seri[son - 12] - 1) * 100
    isim = seriler.loc[seriler["SERIE_CODE"] == kod, "SERIE_NAME"].iloc[0]
    sonuclar[ad] = {"kod": kod, "isim": isim, "donem": df.loc[son, "Tarih"], "yillik": round(yillik, 2)}

tablo = pd.DataFrame(sonuclar).T
pd.set_option("display.width", 200)
pd.set_option("display.max_colwidth", 50)
print(tablo[["donem", "yillik", "kod", "isim"]])

# Uygulamanın kullanabileceği dosyaya kaydet
with open("enflasyon_verisi.json", "w", encoding="utf-8") as f:
    json.dump(sonuclar, f, ensure_ascii=False, indent=2)
print("\nenflasyon_verisi.json kaydedildi.")
