# Yankı 3 · Windows 10/11 x64

Yanki3.exe dosyasını açın. Önceki hesaplarınız geçerlidir. Aynı anda tek sürüm kullanın.

## Dinleme ve mini panel

Giriş yaptıktan sonra F8 ile dinlemeyi başlatın. Her komuttan sonra yeniden dinlemeye geçer. Durdurmak için tekrar F8'e basın. Açıkken algılanan konuşmalar Google'a HTTPS üzerinden gönderilir. Çevrede konuşan kişilerin sesi de algılanabilir. İşiniz bittiğinde durdurun. Gönderilmiş bir komut tuşla geri alınamaz.

Tuş düğmesiyle F1–F11 veya A–Z seçilebilir. Seçim yerel kullanıcı hesabına kaydedilir. Windows genel kısayolu başka bir uygulamada da çalışır. M gibi bir harf seçerseniz başka uygulamalarda o harfi yazmak yerine dinleme değişebilir. Yazı yazarken F8 tercih edin. Çakışmada farklı tuş seçin.

Mini panel düğmesi veya simge durumuna küçültme ile sağ alta geçin. Panelde mikrofon durumu, ses düzeyi, tuş ve son komut görünür. Büyüt ile geri dönün.

## Örnekler

- Ayarları aç. Bilgisayarın parlaklığını kıs. Sesi yüzde 25 yap.
- Fotoğrafları aç. Tatil fotoğrafını aç. Mezuniyet videosunu aç. Bilinmeyen komutlar video araması başlatmaz.
- Elrean'in ilk videosunu aç. Elrean'in son videosunu aç. Eldrin ve Elrean bu örnekte Elraenn kanalına eşlenir. Diğer kanallar için YouTube kullanıcı adını söyleyin. Videolar sekmesinin en eski veya en yeni sıralamasındaki ilk üç adayın yayımlanma tarihleri kontrol edilir. Gelecekteki tarihler elenir. Tarih alınamadığında YouTube sıralaması kullanılır ve sonuçta belirtilir. Silinmiş ve gizli videolar, ayrı Shorts ve canlı yayın sekmeleri kapsanmaz.
- Spotify'dan [şarkı adı] çal. Oturum açılmış Spotify masaüstü gerekir. Uygulama Windows erişilebilirlik arayüzündeki eşleşen Çal düğmesini çağırır. Başlık ve duraklat düğmesiyle oynatmayı doğrulamaya çalışır. Sürüm, dil, arayüz ve hesap sınırlamaları etkileyebilir.
- WhatsApp'tan Eren Yuko isimli kişiye selam naber yaz. İlk kullanımda telefon numarasını girin. İsterseniz yerel profilinizde saklayın. Rehber otomatik okunmaz. Mesaj ve numara WhatsApp bağlantısına aktarılır.
- ornek@example.com mail gönder toplantı yarın. Adresi, konuyu ve metni düzenleyin. Windows'un varsayılan e-posta uygulaması gerekir. İki mesajlaşma yolunda da gönderimi kendiniz tamamlarsınız.
- Başlat menüsündeki .lnk kısayolları için tam adını ve aç sözcüğünü kullanın. Sistem desteklenen komutları yürütür, genel sohbet veya rastgele kabuk komutu çalıştırmaz.

## Kaynaktan çalıştırma

Python 3.12+ x64, Windows. Dosyaları aynı klasöre çıkarın.

    python -m pip install -r requirements.txt
    python main.py

Paketleme

    python -m PyInstaller -F -w --name Yanki3 --collect-data speech_recognition main.py

main.py arayüzü ve dinlemeyi, control.py komutları, assist.py ekran ve yerel sınıflandırmayı, channels.py kanal tarihlerini, player.py Spotify otomasyonunu yönetir. Hesaplar, seçilen klasör, kısayol ve isteğe bağlı numaralar uygulamanın yerel SQLite dosyasındadır. Parolalar tuzlu PBKDF2 ile saklanır. Komut geçmişi oturum belleğindedir.
