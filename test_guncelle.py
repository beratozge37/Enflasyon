"""guncelle.py hesaplarının testleri. Ağ ve API anahtarı gerektirmez."""
import json
import pathlib
import re
import unittest

import guncelle as g

ARTIS = 1.02  # sentetik veride her ay %2 artış


def satirlar(bitis=(2026, 10)):
    sonuc, n = [], 0
    for yil in range(g.GECMIS[0] - 1, bitis[0] + 1):
        for ay in range(1, 13):
            if (yil, ay) > bitis:
                break
            s = {"Tarih": f"{yil}-{ay}"}
            for kod in g.KALEMLER.values():
                s[(g.ONEK + kod).replace(".", "_")] = str(100 * ARTIS ** n)
            sonuc.append(s)
            n += 1
    return sonuc


def tam_veri():
    s = satirlar()
    veri = g.hesapla(s)
    uzun = g.hesapla(s, g.GECMIS)
    veri["history"] = {k: uzun[k] for k in ("months", "items", "profiles")}
    veri["expect"] = {"piyasa": {"month": "2026-11", "value": 24.0},
                      "hanehalki": {"month": "2026-11", "value": 43.0}}
    return veri


class Hesaplar(unittest.TestCase):
    def test_yillik_ve_aylik_degisim(self):
        v = g.hesapla(satirlar())
        beklenen = round((ARTIS ** 12 - 1) * 100, 2)
        self.assertTrue(all(x == beklenen for x in v["items"]["Kira"]))
        self.assertTrue(all(x == 2.0 for x in v["monthly"]["Genel"]))

    def test_aylar_ve_taban(self):
        v = tam_veri()
        self.assertEqual((v["months"][0], v["months"][-1], len(v["months"])), ("2025-1", "2026-10", 22))
        self.assertEqual(v["history"]["months"][0], "2020-1")
        self.assertEqual(v["level"]["Gıda"][0], 1)

    def test_tum_kalemler_esitse_profil_de_esit(self):
        v = g.hesapla(satirlar())
        for seri in v["profiles"].values():
            self.assertAlmostEqual(seri[-1], v["items"]["Genel"][-1], places=2)

    def test_profil_agirlikli_ortalama(self):
        s = satirlar()
        anahtar = (g.ONEK + g.KALEMLER["Kira"]).replace(".", "_")
        s[-1][anahtar] = str(float(s[-13][anahtar]) * 2)  # son ayda kira %100
        v = g.hesapla(s)
        sepet = g.PROFILLER["Öğrenci"]
        pay = sepet["Kira"] / sum(sepet.values())
        genel = v["items"]["Genel"][-1]
        self.assertAlmostEqual(v["profiles"]["Öğrenci"][-1], pay * 100 + (1 - pay) * genel, places=1)

    def test_eksik_ayda_durur(self):
        s = satirlar()
        s[-1][(g.ONEK + "041").replace(".", "_")] = None
        self.assertEqual(g.hesapla(s)["months"][-1], "2026-9")

    def test_az_veri_hata_verir(self):
        with self.assertRaises(SystemExit):
            g.hesapla(satirlar((2025, 5)))


class AnlamsizDonem(unittest.TestCase):
    def test_dogalgaz_donemi_bos(self):
        h = g.hesapla(satirlar(), g.GECMIS)
        i, j = h["months"].index("2023-5"), h["months"].index("2024-11")
        self.assertIsNone(h["items"]["Doğalgaz"][i])
        self.assertIsNone(h["profiles"]["Öğrenci"][i])
        self.assertIsNotNone(h["items"]["Genel"][i])
        self.assertIsNotNone(h["profiles"]["Öğrenci"][j])


class Denetim(unittest.TestCase):
    def test_saglam_veri_gecer(self):
        g.dogrula(tam_veri())

    def test_aralik_disi_deger_yakalanir(self):
        v = tam_veri()
        v["items"]["Kira"][3] = 9999
        with self.assertRaises(SystemExit):
            g.dogrula(v)

    def test_eksik_uzunluk_yakalanir(self):
        v = tam_veri()
        v["history"]["items"]["Gıda"].pop()
        with self.assertRaises(SystemExit):
            g.dogrula(v)


class Ciktilar(unittest.TestCase):
    def test_ortalama_hane_tuik_toplami(self):
        # Tablodaki toplam 64.104; kalemlerin yuvarlanması 1-2 TL fark yaratır.
        self.assertAlmostEqual(sum(g.PROFILLER["Ortalama hane"].values()), 64104, delta=2)

    def test_csv(self):
        v = tam_veri()
        satir = g.csv_metni(v).strip().split("\n")
        self.assertEqual(len(satir), len(v["history"]["months"]) + 1)
        self.assertEqual(len({s.count(";") for s in satir}), 1)
        self.assertTrue(satir[1].startswith("2020-01;"))

    def test_ozet(self):
        metin = g.ozet(tam_veri())
        self.assertIn("Ekim 2026", metin)
        for ad in g.PROFILLER:
            self.assertIn(ad, metin)

    def test_sepetler_hesaplayiciyla_ayni(self):
        html = (pathlib.Path(g.__file__).parent / "index.html").read_text(encoding="utf-8")
        kisa = {"kira": "Kira", "dgaz": "Doğalgaz", "elek": "Elektrik", "benz": "Benzin",
                "moto": "Motorin", "topl": "Toplu taşıma", "gida": "Gıda", "lok": "Lokanta",
                "giy": "Giyim", "sag": "Sağlık", "ilt": "İletişim", "dig": "Diğer",
                "egt": "Eğitim", "egl": "Eğlence", "ev": "Ev eşyası", "alk": "Alkol-tütün"}
        for kod, ad in (("ogr", "Öğrenci"), ("emk", "Emekli"), ("asg", "Asgari ücretli"), ("bey", "Beyaz yaka")):
            eslesme = re.search(kod + r":\{t:\d,a:\{([^}]*)\}", html)
            self.assertIsNotNone(eslesme, kod)
            sepet = {kisa[k]: int(x) for k, x in (p.split(":") for p in eslesme[1].split(",")) if int(x)}
            self.assertEqual(sepet, g.PROFILLER[ad], ad)


if __name__ == "__main__":
    unittest.main()
