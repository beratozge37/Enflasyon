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
BASLANGIC = (2025, 1)  # ana grafiklerin ilk ayı ve endeks tabanı
GECMIS = (2020, 1)     # "uzun dönem" görünümünün ilk ayı

# Mayıs 2023'te doğalgaz ücretsiz sağlandığı için endeks sıfıra yakın. Bu aralıkta
# doğalgazın yıllık oranı (ve onu içeren profil oranları) anlamsızdır, boş bırakılır.
ANLAMSIZ = {"Doğalgaz": ((2023, 5), (2024, 10))}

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


# TÜİK Hanehalkı Tüketim Harcaması 2025: hanehalkı başına aylık ortalama (TL),
# toplam 64.104. Diğer profillerden farklı olarak gerçek anket verisidir.
PROFILLER["Ortalama hane"] = {
    "Gıda": 11110, "Alkol-tütün": 1626, "Giyim": 2783, "Konut": 18763,
    "Ev eşyası": 3370, "Sağlık": 1378, "Ulaştırma": 13132, "İletişim": 2292,
    "Eğlence": 1466, "Eğitim": 1164, "Lokanta": 4398, "Sigorta-finans": 492,
    "Diğer": 2129,
}

# Net asgari ücret (TL/ay). Her Aralık'ta açıklanan yeni tutarı buraya ekleyin.
ASGARI_UCRET = {"2024": 17002.12, "2025": 22104.67, "2026": 28075.50}
# İTO İstanbul yıllık enflasyonu (EVDS dışı, elle eklenir). Ay yoksa hesaplayıcı
# İstanbul seçeneğini gizler.
ITO_ISTANBUL = {"2026-10": 32.47}
BEKLENTI = {"piyasa": "TP.ENFBEK.PKA12ENF", "hanehalki": "TP.ENFBEK.HBA12ENF"}
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
         "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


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


def cek(kodlar):
    bugun = dt.date.today()
    url = (TABAN + "series=" + "-".join(kodlar)
           + f"&startDate=01-01-{GECMIS[0] - 1}&endDate={bugun:%d-%m-%Y}&type=json")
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


def hesapla(satirlar, baslangic=BASLANGIC):
    endeks = {}
    for s in satirlar:
        yil, ay = (int(p) for p in str(s["Tarih"]).split("-")[:2])
        endeks[(yil, ay)] = {
            ad: sayi(s.get((ONEK + kod).replace(".", "_"))) for ad, kod in KALEMLER.items()
        }

    aylar, seriler = [], {ad: [] for ad in KALEMLER}
    duzey = {ad: [] for ad in KALEMLER}  # ilk aya göre endeks (1 = Ocak 2025)
    aylik = {ad: [] for ad in KALEMLER}  # bir önceki aya göre % değişim
    yil, ay = baslangic
    while (yil, ay) in endeks:
        simdi, once = endeks[(yil, ay)], endeks.get((yil - 1, ay))
        if not once or any(simdi[a] is None or once[a] is None for a in KALEMLER):
            break
        gecen = endeks.get((yil - 1, 12) if ay == 1 else (yil, ay - 1))
        if not gecen or any(gecen[a] is None for a in KALEMLER):
            break
        aylar.append(f"{yil}-{ay}")
        for ad in KALEMLER:
            ilk, son = ANLAMSIZ.get(ad, ((9999, 1), (0, 1)))
            seriler[ad].append(None if ilk <= (yil, ay) <= son
                               else round((simdi[ad] / once[ad] - 1) * 100, 2))
            duzey[ad].append(round(simdi[ad] / endeks[baslangic][ad], 5))
            aylik[ad].append(round((simdi[ad] / gecen[ad] - 1) * 100, 2))
        yil, ay = (yil + 1, 1) if ay == 12 else (yil, ay + 1)

    if len(aylar) < 13:
        sys.exit(f"HATA: Yalnızca {len(aylar)} aylık eksiksiz veri var, en az 13 gerekli.")

    profiller = {"Resmi": seriler["Genel"]}
    for ad, sepet in PROFILLER.items():
        toplam = sum(sepet.values())
        profiller[ad] = [
            None if any(seriler[k][i] is None for k in sepet)
            else round(sum(tl * seriler[k][i] for k, tl in sepet.items()) / toplam, 2)
            for i in range(len(aylar))
        ]
    return {"months": aylar, "items": seriler, "level": duzey, "monthly": aylik,
            "profiles": profiller, "baskets": PROFILLER,
            "minWage": ASGARI_UCRET, "istanbul": ITO_ISTANBUL}


def beklentiler(satirlar):
    """Her beklenti serisinin son yayımlanan değeri."""
    sonuc = {}
    for ad, kod in BEKLENTI.items():
        for s in satirlar:
            v = sayi(s.get(kod.replace(".", "_")))
            if v is not None:
                sonuc[ad] = {"month": str(s["Tarih"]), "value": round(v, 2)}
        if ad not in sonuc:
            sys.exit(f"HATA: {kod} beklenti serisi boş geldi.")
    return sonuc


def dogrula(veri):
    """Yayınlamadan önce tutarlılık denetimi. Sorun varsa hata verip çıkar."""
    def kontrol(kosul, mesaj):
        if not kosul:
            sys.exit(f"HATA (doğrulama): {mesaj}")

    for bolum, ad in ((veri, "ana"), (veri["history"], "geçmiş")):
        aylar = bolum["months"]
        sirali = [tuple(int(p) for p in a.split("-")) for a in aylar]
        for (y1, a1), (y2, a2) in zip(sirali, sirali[1:]):
            kontrol((y2 * 12 + a2) - (y1 * 12 + a1) == 1, f"{ad}: aylar ardışık değil")
        for grup in ("items", "profiles"):
            for isim, seri in bolum[grup].items():
                kontrol(len(seri) == len(aylar), f"{ad}: {isim} uzunluğu yanlış")
                kontrol(all(-50 < v < 500 for v in seri if v is not None), f"{ad}: {isim} aralık dışı")
                kontrol(ad == "geçmiş" or None not in seri, f"{ad}: {isim} boş değer içeriyor")
        kontrol(bolum["profiles"]["Resmi"] == bolum["items"]["Genel"], f"{ad}: resmi seri farklı")
    kontrol(veri["history"]["months"][-1] == veri["months"][-1], "geçmiş ve ana veri farklı ayda bitiyor")
    kontrol(all(s[0] == 1 for s in veri["level"].values()), "endeks tabanı 1 değil")
    for isim, seri in veri["monthly"].items():
        kontrol(all(-30 < v < 60 for v in seri), f"aylık {isim} aralık dışı")


def csv_metni(veri):
    """Uzun dönem yıllık değişimler; Excel için ; ayırıcı ve ondalık virgül."""
    h = veri["history"]
    sutunlar = [(f"Profil: {a}", s) for a, s in h["profiles"].items() if a != "Resmi"]
    sutunlar = list(h["items"].items()) + sutunlar
    satirlar = [";".join(["Ay"] + [a for a, _ in sutunlar])]
    for i, ay in enumerate(h["months"]):
        yil, a = ay.split("-")
        satirlar.append(";".join([f"{yil}-{int(a):02d}"]
                        + ["" if s[i] is None else f"{s[i]:.2f}".replace(".", ",") for _, s in sutunlar]))
    return "\n".join(satirlar) + "\n"


def yuzde(x):
    return "%" + f"{x:.1f}".replace(".", ",")


def ozet(veri):
    """Paylaşıma hazır kısa aylık metin."""
    yil, ay = (int(p) for p in veri["months"][-1].split("-"))
    profil = veri["profiles"]
    satirlar = [f"{AYLAR[ay - 1]} {yil} kişisel enflasyon özeti",
                f"Resmi yıllık enflasyon: {yuzde(profil['Resmi'][-1])} "
                f"(aylık {yuzde(veri['monthly']['Genel'][-1])})"]
    satirlar += [f"{ad}: {yuzde(seri[-1])}" for ad, seri in profil.items() if ad != "Resmi"]
    satirlar.append(f"12 ay sonrası piyasa beklentisi: {yuzde(veri['expect']['piyasa']['value'])}")
    satirlar.append("https://beratozge37.github.io/Enflasyon/dashboard/")
    return "\n".join(satirlar)


def eski_veri():
    if not CIKTI.exists():
        return None
    metin = CIKTI.read_text(encoding="utf-8")
    return json.loads(metin[metin.index("{"):metin.rindex("}") + 1])


def main():
    satirlar = cek([ONEK + k for k in KALEMLER.values()])
    yeni = hesapla(satirlar)
    uzun = hesapla(satirlar, GECMIS)
    yeni["history"] = {k: uzun[k] for k in ("months", "items", "profiles")}
    yeni["expect"] = beklentiler(cek(list(BEKLENTI.values())))
    yeni["summary"] = ozet(yeni)
    dogrula(yeni)
    eski = eski_veri()
    if eski:
        if len(yeni["months"]) < len(eski["months"]):
            sys.exit("HATA: Gelen veri eldekinden kısa; dosya değiştirilmedi.")
        eski_tarih = eski.pop("updated", None)
        if eski == yeni and (CIKTI.parent / "veri.csv").exists():
            print(f"Yeni veri yok. Son dönem: {yeni['months'][-1]} (güncelleme: {eski_tarih})")
            return
    yeni["updated"] = dt.date.today().isoformat()
    CIKTI.parent.mkdir(parents=True, exist_ok=True)
    gecici = CIKTI.with_suffix(".tmp")
    gecici.write_text("window.VERI=" + json.dumps(yeni, ensure_ascii=False,
                      separators=(",", ":")) + ";\n", encoding="utf-8")
    gecici.replace(CIKTI)
    (CIKTI.parent / "ozet.txt").write_text(yeni["summary"] + "\n", encoding="utf-8")
    (CIKTI.parent / "veri.csv").write_text(csv_metni(yeni), encoding="utf-8-sig")
    print(f"Güncellendi. Son dönem: {yeni['months'][-1]}")
    for ad, seri in yeni["profiles"].items():
        print(f"  {ad}: %{seri[-1]}")


if __name__ == "__main__":
    main()
