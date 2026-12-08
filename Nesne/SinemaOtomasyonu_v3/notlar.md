# 🗓️ Haftalık Geliştirme Planı ve Sürüm Notları

Bu dosya projenin hafta hafta ilerleyişini ve GitHub sürüm (`v3.0` → `v6.0`) geçmişini takip etmek için oluşturulmuştur.

---

## ✅ v3.0 — 3. Hafta (Mevcut Sürüm)
**Odak:** OOP Mimari, Temel Ekranlar, Görsel Koltuk Matrisi ve Navigasyon
* `Film`, `Salon`, `Seans`, `Koltuk` varlık sınıfları ve kurucu doğrulamaları yazıldı.
* `Bilet` taban sınıfından türeyen `TamBilet`, `OgrenciBileti` (%25 indirim) ve `VIPBilet` (+%50 fark) sınıfları ile çok şekilli (`virtual` / `override`) `FiyatHesapla()` yapısı kuruldu.
* Dolu koltuk seçildiğinde fırlatılan özel `KoltukDoluException` sınıfı eklendi.
* Film, Salon ve Seans için listeleme, arama, ekleme, güncelleme ve silme ekranları tamamlandı.
* Tüm sayfalara ortak **← Geri**, **İleri →** ve **⌂ Ana Sayfa** navigasyon çubuğu ile mor/slate arayüz teması eklendi.

---

## 🔜 v4.0 — 4. Hafta
**Odak:** Tam Veritabanı Entegrasyonu, Bilet İptal/İade ve Çakışma Kontrolleri
* [ ] Koltuk seçim ekranındaki satışların `Biletler` tablosuna **SQL Transaction** ile kalıcı kaydedilmesi.
* [ ] Aynı seansta aynı koltuğun iki kez satılmasını engelleyen veritabanı kısıtı (`UNIQUE(SeansId, KoltukId)`).
* [ ] **Bilet Sorgulama & İptal Ekranı:** Kesilen biletlerin görüntülenmesi, iptal edildiğinde `IptalEdildi = 1` yapılıp koltuğun tekrar boşa düşmesi.
* [ ] **Seans Çakışma Kontrolü:** Aynı salonda film süresi + temizlik payı (+20 dk) çakışan saatlere yeni seans eklenmesinin engellenmesi.

---

## 🔜 v5.0 — 5. Hafta
**Odak:** Büfe Satışı (Sepet), Yetkilendirme ve Kurallar
* [ ] **Giriş (Login) Ekranı & Rol Yetkileri:** `Kullanicilar` tablosu üzerinden **Admin** ve **Gişe Personeli** erişim ayrımı.
* [ ] **Büfe Satış Modülü:** Bilet satışına mısır/içecek ekleme, `BufeUrunleri` stok adedini otomatik düşme ve birleşik toplam tutar hesabı.
* [ ] **Yaş Sınırı Uyarısı:** Seçilen filmin `YasSiniri` (+13, +16, +18) bilgisine göre satış anında gişe uyarısı.
* [ ] **Gece / Aydınlık Tema Anahtarı:** Tek tıkla tema modu değiştirme butonu.

---

## 🔜 v6.0 — 6. Hafta (Final)
**Odak:** Raporlama, Bilet Fişi Çıktısı ve Son Kontroller
* [ ] **Yönetici Rapor Ekranı:** Film bazlı hasılat, salon doluluk oranları (%) ve bilet türü dağılımı.
* [ ] **Bilet Fişi Özeti:** Satış sonrası salon, koltuk, seans saati ve tutar bilgilerini gösteren yazdırılabilir bilet özeti.
* [ ] **Log Filtreleme & Test:** `IslemLoglari` ekranında tarih ve işlem türüne göre arama, hata senaryoları testi ve final teslimi.