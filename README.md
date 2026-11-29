# Senin Enflasyonun Kaç? 📊

TÜİK her ay tek bir enflasyon rakamı açıklar, ama bu rakam ortalama bir hanenin sepetine göredir. Bu proje fiyat artışlarını **senin harcama ağırlıklarınla** yeniden hesaplar.

- 🧮 **Hesaplayıcı:** [beratozge37.github.io/Enflasyon](https://beratozge37.github.io/Enflasyon/)
- 📈 **Dashboard:** [beratozge37.github.io/Enflasyon/dashboard](https://beratozge37.github.io/Enflasyon/dashboard/)
- 📝 **Analiz yazısı:** [Kiracının enflasyon farkı neden kapandı?](https://beratozge37.github.io/Enflasyon/dashboard/analiz.html)
- 🌍 **English:** [dashboard in English](https://beratozge37.github.io/Enflasyon/dashboard/?lang=en)
- 📐 **Yöntem:** [yöntem ve sınırlar](https://beratozge37.github.io/Enflasyon/dashboard/yontem.html)

![Dashboard ekran görüntüsü](dashboard/ekran.png)

## Özellikler

**Hesaplayıcı:** 16 harcama kalemi, hazır profiller, kiracı / ev sahibi seçimi, kalem katkıları, maaş testi, 12 ay sonrası tahmini ve paylaşım kartı.

**Dashboard:**
- TÜİK 2025 ağırlıklı ortalama hane, dört örnek profil ve hesaplayıcıya girdiğin kendi sepetin, resmi enflasyonla karşılaştırmalı
- TCMB 12 ay sonrası beklentisi ve 2020'den beri uzun dönem görünümü
- Resmi rakamla farkın kalem kalem ayrıştırması ve "ne olurdu?" aracı
- Asgari ücretin ne kadarının kiraya gittiği
- CSV indirme ve İngilizce dil seçeneği
- 10.000 TL'lik sepetin bugünkü maliyeti ve aylık değişim
- Net asgari ücretin alım gücü
- Kalem katkıları, yıllık değişim ve ısı haritası
- Her güncellemede yeniden yazılan aylık özet

İki sayfa da telefonun ana ekranına eklenebilir ve aynı veri dosyasını kullanır.

## Otomasyon

```
GitHub Actions (her gün) → guncelle.py → TCMB EVDS API
        → dashboard/veri.js → GitHub Pages
```

- Her çalışmada önce testler koşar (`python -m unittest test_guncelle`).
- Yalnızca veri değiştiğinde commit atılır.
- Veri eksik ya da bozuksa eski dosya korunur.
- Çalışma başarısız olursa repoda bir issue açılır.
- API anahtarı `EVDS_API_KEY` adlı repository secret olarak saklanır.

Yerelde çalıştırmak için `.env` dosyasına `EVDS_API_KEY=...` yazıp `python guncelle.py` komutunu kullan. Ek kütüphane gerekmez.

### Elle güncellenenler (`guncelle.py`)

| Veri | Ne zaman |
|---|---|
| `ASGARI_UCRET` | Her Aralık, yeni tutar açıklanınca |
| `ITO_ISTANBUL` | Aylık. Eklenmezse İstanbul seçeneği gizlenir |

## Yöntem

```
π_profil = Σ (wᵢ × πᵢ)      wᵢ = harcamaᵢ / toplam harcama
```

## Sınırlar

- "Ortalama hane" TÜİK Hanehalkı Tüketim Harcaması 2025 ağırlıklarını kullanır; diğer profil sepetleri örnek tutarlardır.
- Profil oranlarında harcama payları sabit kabul edilir; sonuçlar yaklaşıktır.
- İstanbul hesabı yaklaşıktır; İTO ve TÜİK farklı yöntem kullanır.

## Yol haritası

- [x] Verileri TCMB EVDS API'si ile çekme
- [x] Verinin uygulamaya otomatik aktarılması
- [x] Aylık kişisel enflasyon grafiği
- [x] Hanehalkı Bütçe Araştırması ağırlıklı ortalama hane profili
- [ ] Gelir gruplarına göre ağırlıklı profiller
- [ ] Tüm İBBS bölgeleri için bölgesel enflasyon

## Teknoloji

HTML, CSS, JavaScript ve Python (standart kütüphane). GitHub Pages ve GitHub Actions. Claude (Anthropic) yardımıyla geliştirildi.

---

**Berat Özge** · Ekonomi, 4. sınıf
