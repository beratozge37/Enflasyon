import os
import requests
import pandas as pd
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("EVDS_API_KEY")

# TÜFE (2025=100) veri grubundaki tüm serilerin listesini iste
url = (
    "https://evds3.tcmb.gov.tr/igmevdsms-dis/"
    "serieList/type=json&code=bie_tukfiy2025"
)

cevap = requests.get(url, headers={"key": API_KEY})
print("Durum kodu:", cevap.status_code)

seriler = pd.DataFrame(cevap.json())
print("Toplam seri sayısı:", len(seriler))

# Tablonun tamamını görebilmek için ayar
pd.set_option("display.max_rows", 300)
pd.set_option("display.width", 200)
pd.set_option("display.max_colwidth", 80)

print(seriler[["SERIE_CODE", "SERIE_NAME"]])

# Listeyi Excel'de açılabilecek bir dosyaya da kaydet
seriler.to_csv("tufe_seriler.csv", index=False, encoding="utf-8-sig")
print("tufe_seriler.csv dosyasına kaydedildi.")
