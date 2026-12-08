# 🎬 Sinema Bilet ve Salon Yönetim Otomasyonu

C# Windows Forms (.NET) ve Microsoft SQL Server (`SinemaDB`) kullanılarak geliştirilen masaüstü sinema bilet, salon, seans ve büfe yönetim sistemi.

## 📁 Proje Klasör ve Dosya Yapısı

```text
SinemaOtomasyonu/
├── Models/                  # Nesne Yönelimli Programlama (OOP) varlık sınıfları
│   ├── Film.cs              # Film modeli ve doğrulamalı aşırı yüklenmiş kurucular
│   ├── Salon.cs             # Salon kapasite ve satır/sütun kuralları
│   ├── Seans.cs             # Film, salon, tarih ve tarife ilişkisi
│   ├── Koltuk.cs            # Koltuk koordinatı (A1, B5) ve tip çarpanı (Standart/VIP)
│   ├── Bilet.cs             # Taban Bilet sınıfı + TamBilet, OgrenciBileti, VIPBilet (Polimorfizm)
│   └── KoltukDoluException.cs # Özel istisna (Exception) sınıfı
├── Data/                    # Veritabanı erişim katmanı
│   └── VeriTabani.cs        # ADO.NET (Microsoft.Data.SqlClient) CRUD, Transaction ve Log işlemleri
├── Forms/                   # Kullanıcı arayüzü ekranları
│   ├── AnaForm.cs           # Ana menü ve modül yönlendirmeleri
│   ├── FilmForm.cs          # Film listeleme, arama ve silme
│   ├── FilmEkleForm.cs      # Film ekleme / güncelleme diyalogu
│   ├── SalonForm.cs         # Salon listeleme ve kapasite görüntüleme
│   ├── SalonEkleForm.cs     # Salon tanımlama (otomatik koltuk matrisi üretimi)
│   ├── SeansForm.cs         # Seans listeleme ve filtreleme
│   ├── SeansEkleForm.cs     # Seans oluşturma / güncelleme
│   ├── KoltukSecimForm.cs   # Görsel koltuk matrisi, çok şekilli fiyat hesabı ve bilet satışı
│   └── TabloListeForm.cs    # Büfe ürünleri ve sistem işlem logları görünümü
├── UI/                      # Ortak arayüz ve gezinme yardımcıları
│   ├── Tema.cs              # Modern koyu-mor tema, ekran ortalama ve düzen yönetimi
│   └── SayfaGezgini.cs      # Sayfalar arası Geri / İleri / Ana Sayfa geçmiş yöneticisi
├── Database/
│   └── SinemaDB.sql         # Veritabanı ve 11 tabloluk kurulum betiği
├── Haftalar.md              # Haftalık geliştirme planı ve sürüm (v3.0 - v6.0) notları
└── README.md                # Proje tanıtım ve kurulum rehberi
```

## 🚀 Kurulum ve Çalıştırma

1. **Veritabanı Kurulumu:** SQL Server Management Studio (SSMS) üzerinden `SinemaDB.sql` dosyasını çalıştırarak `SinemaDB` veritabanını ve başlangıç verilerini oluşturun.
2. **Bağlantı Ayarı:** `VeriTabani.cs` dosyasındaki `BaglantiDizesi` alanının kendi SQL Server örnek adınızla (`DESKTOP-506LOSE\SQLEXPRESS` veya `(localdb)\MSSQLLocalDB`) eşleştiğinden emin olun.
3. **Derleme:** `SinemaOtomasyonu.slnx` dosyasını Visual Studio ile açıp `F5` tuşuyla projeyi başlatın.

## 📌 Sürüm Geçmişi
* **`v3.0` (Hafta 3):** Temel CRUD formları, OOP bilet kalıtımı/çok şekilliliği, görsel koltuk matrisi ve sayfa gezinme altyapısı.
* **`v4.0` (Hafta 4):** *Planlandı* — Transaction tabanlı bilet satışı, bilet iptal/iade ve seans çakışma kontrolü.
* **`v5.0` (Hafta 5):** *Planlandı* — Büfe satış sepeti/stok düşümü, kullanıcı rolleri ve yaş sınırı uyarıları.
* **`v6.0` (Hafta 6):** *Planlandı* — Hasılat/doluluk raporları, bilet fişi çıktısı ve final teslimi.