"""TCMB EVDS'ten TÜFE endekslerini çeker ve dashboard/veri.js dosyasını üretir.

Yalnızca standart kütüphane kullanır. API anahtarı EVDS_API_KEY ortam
değişkeninden okunur (yerelde .env dosyasından da olur). Veri eksik ya da
bozuksa hata verip çıkar; mevcut veri dosyasına dokunmaz.
"""
import datetime as dt
import json
import os
import pathlib
import sys
import time
import urllib.request

KOK = pathlib.Path(__file__).resolve().parent
CIKTI = KOK / "dashboard" / "veri.js"
TABAN = "https://evds3.tcmb.gov.tr/igmevdsms-dis/"
ONEK = "TP.TUKFIY2025."
BASLANGIC = (2025, 1)  # gösterilen ilk ay

KALEMLER = {
    "Genel": "GENEL", "Gıda": "01", "Alkol-tütün": "02", "Giyim": "03",
    "Konut": "04", "Kira": "041", "Elektrik": "0451", "Doğalgaz": "04521",
    "Ev eşyası": "05", "Sağlık": "06", "Ulaştırma": "07", "Benzin": "07222",
    "Motorin": "07221", "Toplu taşıma": "073", "İletişim": "08",
    "Eğlence": "09", "Eğitim": "10", "Lokanta": "11", "Sigorta-finans": "12",
    "Diğer": "13",
}

# Aylık örnek harcama (TL). Hesaplayıcıdaki (index.html) profillerle aynı.
# Emekli ev sahibi olduğu için kira harcaması yok.
PROFILLER = {
    "Öğrenci": {"Kira": 8000, "Doğalgaz": 600, "Elektrik": 600, "Toplu taşıma": 1500,
                "Gıda": 5000, "Lokanta": 3000, "Giyim": 1000, "Sağlık": 200,
                "İletişim": 600, "Diğer": 500, "Eğitim": 1500, "Eğlence": 1200,
                "Ev eşyası": 200, "Alkol-tütün": 800},
    "Emekli": {"Doğalgaz": 1500, "Elektrik": 1500, "Benzin": 1000, "Toplu taşıma": 300,
               "Gıda": 9000, "Lokanta": 400, "Giyim": 600, "Sağlık": 1500,
               "İletişim": 600, "Diğer": 500, "Eğlence": 300, "Ev eşyası": 1200,
               "Alkol-tütün": 300},
    "Asgari ücretli": {"Kira": 9000, "Doğalgaz": 1000, "Elektrik": 1000,
                       "Toplu taşıma": 2000, "Gıda": 9000, "Lokanta": 800, "Giyim": 900,
                       "Sağlık": 300, "İletişim": 600, "Diğer": 500, "Eğitim": 300,
                       "Eğlence": 300, "Ev eşyası": 600, "Alkol-tütün": 1200},
    "Beyaz yaka": {"Kira": 20000, "Doğalgaz": 1500, "Elektrik": 1500, "Benzin": 4000,
                   "Toplu taşıma": 1000, "Gıda": 10000, "Lokanta": 6000, "Giyim": 3000,
                   "Sağlık": 1500, "İletişim": 1200, "Diğer": 2000, "Eğitim": 1500,
                   "Eğlence": 3000, "Ev eşyası": 2000, "Alkol-tütün": 1500},
}


def anahtar():
    deger = os.environ.get("EVDS_API_KEY")
    if not deger:
        for env in (KOK / ".env", KOK.parent / ".env"):
            if env.exists():
                for satir in env.read_text(encoding="utf-8-sig").splitlines():
                    ad, _, v = satir.partition("=")
                    if ad.strip() == "EVDS_API_KEY":
                        deger = v.strip().strip("\"'")
            if deger:
                break
    if not deger:
        sys.exit("HATA: EVDS_API_KEY bulunamadı.")
    return deger.strip()


def cek():
    bugun = dt.date.today()
    url = (TABAN + "series=" + "-".join(ONEK + k for k in KALEMLER.values())
           + f"&startDate=01-01-{BASLANGIC[0] - 1}&endDate={bugun:%d-%m-%Y}&type=json")
    istek = urllib.request.Request(url, headers={"key": anahtar()})
    for deneme in range(1, 4):
        try:
            with urllib.request.urlopen(istek, timeout=60) as cevap:
                return json.load(cevap)["items"]
        except Exception as hata:
            print(f"Deneme {deneme}/3 başarısız: {hata}")
            if deneme == 3:
                sys.exit("HATA: EVDS'ten veri alınamadı.")
            time.sleep(15 * deneme)


def sayi(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v > 0 else None


def hesapla(satirlar):
    endeks = {}
    for s in satirlar:
        yil, ay = (int(p) for p in str(s["Tarih"]).split("-")[:2])
        endeks[(yil, ay)] = {
            ad: sayi(s.get((ONEK + kod).replace(".", "_"))) for ad, kod in KALEMLER.items()
        }

    aylar, seriler = [], {ad: [] for ad in KALEMLER}
    yil, ay = BASLANGIC
    while (yil, ay) in endeks:
        simdi, once = endeks[(yil, ay)], endeks.get((yil - 1, ay))
        if not once or any(simdi[a] is None or once[a] is None for a in KALEMLER):
            break
        aylar.append(f"{yil}-{ay}")
        for ad in KALEMLER:
            seriler[ad].append(round((simdi[ad] / once[ad] - 1) * 100, 2))
        yil, ay = (yil + 1, 1) if ay == 12 else (yil, ay + 1)

    if len(aylar) < 13:
        sys.exit(f"HATA: Yalnızca {len(aylar)} aylık eksiksiz veri var, en az 13 gerekli.")

    profiller = {"Resmi": seriler["Genel"]}
    for ad, sepet in PROFILLER.items():
        toplam = sum(sepet.values())
        profiller[ad] = [
            round(sum(tl * seriler[k][i] for k, tl in sepet.items()) / toplam, 2)
            for i in range(len(aylar))
        ]
    return {"months": aylar, "items": seriler, "profiles": profiller, "baskets": PROFILLER}


def eski_veri():
    if not CIKTI.exists():
        return None
    metin = CIKTI.read_text(encoding="utf-8")
    return json.loads(metin[metin.index("{"):metin.rindex("}") + 1])


def main():
    yeni = hesapla(cek())
    eski = eski_veri()
    if eski:
        if len(yeni["months"]) < len(eski["months"]):
            sys.exit("HATA: Gelen veri eldekinden kısa; dosya değiştirilmedi.")
        eski_tarih = eski.pop("updated", None)
        if eski == yeni:
            print(f"Yeni veri yok. Son dönem: {yeni['months'][-1]} (güncelleme: {eski_tarih})")
            return
    yeni["updated"] = dt.date.today().isoformat()
    CIKTI.parent.mkdir(parents=True, exist_ok=True)
    gecici = CIKTI.with_suffix(".tmp")
    gecici.write_text("window.VERI=" + json.dumps(yeni, ensure_ascii=False,
                      separators=(",", ":")) + ";\n", encoding="utf-8")
    gecici.replace(CIKTI)
    print(f"Güncellendi. Son dönem: {yeni['months'][-1]}")
    for ad, seri in yeni["profiles"].items():
        print(f"  {ad}: %{seri[-1]}")


if __name__ == "__main__":
    main()
