import os
import requests
import pandas as pd
from dotenv import load_dotenv

# .env dosyasındaki API anahtarını oku (anahtar kodun içinde görünmez)
load_dotenv()
API_KEY = os.getenv("EVDS_API_KEY")

# Son bir ayın dolar kuru (TP.DK.USD.A = USD alış kuru)
url = (
    "https://evds3.tcmb.gov.tr/igmevdsms-dis/"
    "series=TP.DK.USD.A"
    "&startDate=01-11-2026&endDate=28-11-2026&type=json"
)

cevap = requests.get(url, headers={"key": API_KEY})
print("Durum kodu:", cevap.status_code)   # 200 ise başarılı

veri = cevap.json()
tablo = pd.DataFrame(veri["items"])
print(tablo.tail())
