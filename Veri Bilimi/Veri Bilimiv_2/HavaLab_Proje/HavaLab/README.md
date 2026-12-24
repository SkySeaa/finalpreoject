# HavaLab — Hava Durumu Sınıflandırması
Veri Bilimi ve Makine Öğrenmesi ders projesi. Flask arayüzü, SQLite kullanıcı hesapları ve tahmin geçmişi, scikit-learn ile üç sınıflandırıcı.

## Windows'ta çalıştırma
Python 3.10 veya daha yeni sürüm yüklü olmalıdır. ZIP arşivini tamamen çıkart. Klasörde BASLAT.bat dosyasını çalıştır veya VS Code terminalinde:
```bash
python -m pip install -r requirements.txt
python havadrumu.py
```
Ardından tarayıcıda http://127.0.0.1:5000 adresini aç. İlk kullanımda **Hesap oluştur** seçeneğiyle bir kullanıcı adı ve en az 8 karakterli şifre belirle. Yerel ders sunumu için hazır demo hesabı: kullanıcı adı **admin**, şifre **1234**. Hesap sadece yoksa otomatik oluşturulur; mevcut admin hesabının şifresi değiştirilmez. Bu hesap ayrı yetkilere sahip değildir. İnternete açık kullanım için bu zayıf demo şifresini kullanma; DEMO_ADMIN=0 ayarı yeni demo hesabı oluşturulmasını engeller, mevcut demo hesabı ayrıca kaldırılmalıdır. Windows başlatma dosyası tarayıcıyı açtıktan sonra sunucu hazır olana kadar birkaç saniye bekle ve gerekirse yenile.

## Proje
- Orijinal weather_classification_data.csv: 13.200 kayıt, 10 özellik, 4 sınıf.
- Orijinal weather_data.db ve weather_cities.db korunmuştur. İlk dosya eski temizlenmiş veriyi içerir; mevcut modeller doğrudan CSV'den yeniden eğitilir. İkinci dosya şehir ekranında kullanılır.
- Geçersiz değerler, eksikler ve tekrarlar eğitim/test kümesinden çıkarılır. CSV değiştirilmez. Sınırlar yerel sınıflandırma demosu için tanımlanmıştır.
- Karar Ağacı, KNN, Gaussian Naive Bayes; %80 eğitim / %20 test. Kategorik veri One-Hot Encoding ile dönüştürülür.
- Model olasılığı, gerçek hava tahmininin güvenilirliği değildir. CSV'nin kaynak lisansı, veri kökeni ve rüzgâr birimi kullanıcı tarafından doğrulanmalıdır.
- Hesaplar ve geçmiş havalab_users.db'de saklanır; şifreler hash olarak tutulur. .session_key otomatik oluşturulur. Bu dosyaları GitHub'a yükleme. Yerel ders demosudur; internette yayınlamadan önce HTTPS, rate limiting, kullanıcı/veri güvenliği ve üretim sunucusu yapılandırması gerekir.
- Şehir ekranındaki kayıtlar arşiv/örnek veridir. Canlı yenileme Open-Meteo erişimine bağlıdır; erişim yoksa örnek kartları açıkça işaretler. Şehir aktarımı yalnızca sıcaklık ve nemi doldurur, diğer ölçümler kullanıcı tarafından kontrol edilmelidir.

## GitHub
README.md, requirements.txt, havadrumu.py, templates/, static/, CSV ve mevcut DB dosyalarını yükleyebilirsin; önce veri setinin yeniden paylaşım iznini doğrula. .gitignore gizli oturum anahtarını ve hesap veritabanını dışlar. Flask uygulaması GitHub Pages'de doğrudan çalışmaz; Python sunucusu gerekir.
