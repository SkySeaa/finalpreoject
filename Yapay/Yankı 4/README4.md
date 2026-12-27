# Yankı 4 | Windows için Türkçe sesli komutlar

Yanki4.exe dosyasını çalıştırın. Önceki sürümleri kapatın. Hesap ve kişileri aynı Windows kullanıcısında kullanabilirsiniz. Mikrofon tuşunu başka bir uygulama kullanıyorsa farklı bir tuş seçin.

## Dinleme

İlk girişte tek komut modu seçilidir. Yeni profillerde tuş F8'dir. Önceki profiller son kaydedilen tuşu kullanır.

Tuş düğmesine basın. Kutudayken bir harfe, rakama veya F1–F11 tuşuna basın. Modu seçip Kaydet'e basın. Windows genel kısayolu diğer uygulamalarda da geçerlidir. Tek bir harfin kısayola atanması o harfi normal yazmayı engelleyebilir. Yazı yazıyorsanız F8 tercih edin.

- Bir kez bas seçeneğinde Dinliyorum yazınca konuşun. Kısa bir sessizlikten sonra mikrofon kapanır. Her yeni komut için yeniden basın. Konuşma sırasında ikinci basış iptal eder.
- Basılı tut seçeneğinde konuşurken tuşu veya mikrofon düğmesini basılı tutun. Bırakınca komut işlenir. Süre sınırı 20 saniyedir.
- Mini panel düğmesi sağ altta ses seviyesini, tuşu ve son komutu gösterir. Büyüt ile ana ekrana dönün.

Ses, Türkçe metne çevrilmek için Google'a HTTPS üzerinden gönderilir. Sesli kullanım internet gerektirir. Yazılı yerel komutlar çevrimdışı da kullanılabilir. Kullanıcı adı ve parola doğrulaması profil içindir. Profil tercihleri ve hatırlanması istenen telefonlar yerel SQLite dosyasına kaydedilir.

## Komut örnekleri

- Ayarlardan Bluetooth ayarlarını aç. Mikrofon izin ayarlarını aç. Bildirim ayarlarını aç. Ses karıştırıcı ayarlarını aç. Depolama ayarlarını aç. İlgili sayfada son seçimi elle yapın.
- Koyu modu aç. Açık temaya geç. Dosya uzantılarını göster. Dosya uzantılarını gizle. Pencere animasyonlarını kapat. Pencere animasyonlarını aç. Bu işlemler Windows tercihlerini doğrudan değiştirir.
- Ekran parlaklığını yüzde 50 yap. Sesi yüzde 15 kıs. Sesi kapat. Sesi geri aç.
- Görev yöneticisini aç. İndirilenleri aç. Belgelerimi aç. Ekran görüntüsü al. Bu son komut Windows ekran alıntısı aracını açar.
- Not al yarın proje sunumu var. Metin Belgeler içindeki Yankı klasöründe Notlar.txt dosyasına eklenir.
- Google'da hava durumu ara. Tatil fotoğrafını aç. Mezuniyet videosunu aç. Medya klasörü ile ek dizin seçilebilir.
- Spotify'dan Domdom Kurşunu çal. Spotify masaüstünde oturum açık olmalıdır. Eşleşen Çal düğmesi denenir ve uygulamanın oynatma durumu kontrol edilir. Aynı şarkının farklı kayıtları için sanatçı adını ekleyin.
- El Reyn'in attığı son videoyu aç. Barış Özcan kanalının ilk videosunu aç. Kanal araması ve yayın tarihleri kullanılır. El Rein, El Reyn ve video komutundaki Eylül, Elraenn olarak yorumlanır. Benzer isimler ve YouTube arayüz değişiklikleri eşleşmeyi etkileyebilir. Shorts ve ayrı canlı yayın sekmeleri dahil değildir. Tarayıcı otomatik oynatmayı engelleyebilir.
- WhatsApp'tan Eren Yuko isimli kişiye selam naber yaz. Mesaj yaz. İlk kullanımda numarayı ülke koduyla girin. Hatırlanan kişiler taslakta seçilebilir. Mesaj ve numara WhatsApp'a bağlantıyla aktarılır. Rehber otomatik okunmaz.
- Mail gönder. Alıcı, başlık ve metni düzenleyin. Varsayılan e-posta uygulaması gerekir. WhatsApp ve e-postada son gönderimi siz yaparsınız.

## Kaynak kodu

Windows x64, Python 3.12 veya üzeri. Bütün dosyaları aynı klasöre çıkarın.

    python -m pip install -r requirements.txt
    python main.py

Paketleme

    python -m PyInstaller -F -w --name Yanki4 --collect-data speech_recognition main.py

main.py arayüz, ses ve kısayolları yönetir. control.py komutları yönlendirir. assist.py ekran, yerel ifade eşleştirmesi ve mesaj çözümlemesini içerir. windows_ops.py Windows işlemlerini, channels.py kanal ve tarih seçimini, player.py Spotify masaüstü kontrolünü yürütür.
