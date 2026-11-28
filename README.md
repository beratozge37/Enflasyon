# Senin Enflasyonun Kaç? 📊

**Kişisel enflasyon hesaplayıcı.** TÜİK her ay tek bir enflasyon rakamı açıklıyor, ama bu rakam ortalama bir hanenin harcama sepetine göre hesaplanıyor. Kirada oturan bir öğrencinin, arabası olan bir beyaz yakalının ya da ev sahibi bir emeklinin hissettiği enflasyon aynı değil.

Bu uygulama, resmi fiyat artışlarını **kullanıcının kendi harcama ağırlıklarıyla** yeniden hesaplıyor.

🔗 **Canlı uygulama:** [beratozge37.github.io/Enflasyon](https://beratozge37.github.io/Enflasyon/)

![Uygulama ekran görüntüsü](ekran.png)

## Ne yapıyor?

- **Kişisel enflasyon:** 16 harcama kalemine aylık tutarları girersin, senin sepetine göre yıllık enflasyonu hesaplar.
- **Hazır profiller:** Öğrenci, emekli, asgari ücretli ve beyaz yaka için örnek sepetler.
- **Kiracı / ev sahibi** ve **bölge** (Türkiye geneli / İstanbul) seçimi.
- **Enflasyonunu ne sürüklüyor?** Her kalemin toplam enflasyona kaç puan katkı yaptığını gösterir.
- **Maaş testi:** Maaş artışının senin enflasyonuna göre reel olarak yetip yetmediğini hesaplar.
- **12 ay sonra:** TCMB beklentisiyle sepetinin gelecek yılki maliyetini tahmin eder.
- **Paylaşım kartı:** Sonucu sosyal medyada paylaşılabilir bir görsel olarak indirir.

## Yöntem

Kişisel enflasyon, her kalemin harcama payı ile o kalemin yıllık enflasyonunun çarpımlarının toplamıdır:

```
π_kişisel = Σ (wᵢ × πᵢ)      wᵢ = harcamaᵢ / toplam harcama
```

Bu, TÜİK'in kullandığı ağırlıklı ortalama mantığının aynısıdır; tek fark ağırlıkların ülke ortalaması yerine kullanıcının kendi sepetinden gelmesidir.

## Veri kaynakları (Ekim 2026, yıllık değişim)

| Veri | Kaynak |
|---|---|
| TÜFE ana harcama grupları, genel endeks (%29,77) | TÜİK |
| Kira (%39,71) | TCMB Aylık Fiyat Gelişmeleri |
| Doğalgaz, elektrik, benzin, motorin, yolcu taşıma | TÜİK alt kalemler |
| İstanbul enflasyonu (%32,47) | İstanbul Ticaret Odası |
| 12 ay sonrası beklenti (%24,04) | TCMB Piyasa Katılımcıları Anketi, Kasım 2026 |

## Sınırlar

- İstanbul hesabı yaklaşıktır; İTO ve TÜİK farklı yöntem kullanır.
- Hazır profillerdeki tutarlar örnektir, gerçek hane verisi değildir.
- Uygulamadaki veriler şimdilik her ay elle güncelleniyor; Python betiği hesaplamayı otomatik yapıyor.

## Yol haritası

- [x] Verileri TCMB EVDS API'si ile Python kullanarak çekme ve doğrulama
- [ ] Python çıktısının uygulamaya otomatik aktarılması
- [ ] Tüm İBBS bölgeleri için bölgesel enflasyon
- [ ] Son 12 ayın kişisel enflasyon grafiği

## Teknoloji

Tek dosyalık HTML, CSS ve JavaScript. Hiçbir kütüphane kullanılmadı, GitHub Pages üzerinde yayınlanıyor. Claude (Anthropic) yardımıyla geliştirildi.

---

**Berat Özge** · Ekonomi, 4. sınıf
