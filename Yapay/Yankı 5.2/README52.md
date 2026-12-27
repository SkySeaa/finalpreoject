# Yankı 5.2 · Türkçe Windows komutları

Windows x64 için Yanki52.exe dosyasını çalıştırın. Önceki Yankı pencerelerini kapatın. Eski hesaplar ve tuş tercihleri aynı Windows profilinde korunur. Yeni hesapta F8 bir kez dinler. Tuş düğmesi üzerinden tek basış veya basılı tutma seçilebilir. Tek harfli kısayollar öteki uygulamalarda yazmayı etkileyebilir. Sesli komutlar Türkçe tanıma için Google’a gönderilir. Yazılı kullanım mikrofon açmaz.

## Spotify 5.2

Sanatçı adı eşleştiğinde Yankı yazım ve ses benzerliğine göre en yakın parçayı seçer. Tam eşleşme önceliklidir. Çok yakın iki sonuçta şarkı adını tekrar söyleyin. Oturum geçmişi tanınan komutu ve doğrulanan oynatma başlığını gösterir.

Spotify’dan Barış Manço Gülpembe çal. Spotify’dan Gülpembe çal. Spotify’dan Sezen Aksu’nun Gülümse şarkısını aç. Birden çok sanatçı aynı adlı parçayı söylüyorsa sanatçıyı da belirt. Arama için yaklaşık 15 saniye beklenir. Sanatçı veya şarkı adındaki farklılıklar eşleşmeyi engelleyebilir.

## Yeni özellikler

- “Bluetooth’u kapat”, “Bluetooth aç”, “Wi-Fi kapat” veya “Wi-Fi aç”. Windows radyo iznini ve son durumu denetler. Donanım veya izin yoksa işlem yapılamaz. Wi-Fi kapanınca internet kullanan ses tanıma çalışmayabilir. Wi-Fi aç komutunu yazarak gönderin. Bluetooth bağlantılı mikrofon, klavye ve fare kapanabilir. “Bluetooth ayarlarını aç” yalnızca ayar sayfasına gider.
- “Spotify’dan Tame Impala’nın My Old Ways şarkısını aç” veya “Spotify’dan maNga’nın Alışırım Gözlerimi Kapamaya şarkısını aç”. Oturum açılmış masaüstü Spotify gerekir. Arama satırının adı ve belirtilen sanatçı kontrol edilir. O satırın Çal düğmesi kullanılır. Başlık ve Duraklat düğmesiyle sonuç doğrulanır. Bazı sürümlerde düğme görünmeyebilir. Eşleşme yoksa başka şarkı denenmez.
- “Ekran görüntüsü al”, “Sol altın ekran görüntüsünü al”, “Sağ üst köşenin ekran görüntüsünü al”. Yankı penceresi kısa süre gizlenir. Uygulamanın bulunduğu ekran veya istenen yarısı/çeyreği Resimler içindeki Yankı klasörüne PNG olarak kaydedilir. Son görüntüyü aç düğmesi oturumda belirir.
- “OBS’den video kaydını başlat”, “OBS’den video kaydını durdur”. Standart konumdaki OBS Studio kullanılır. İlk kurulum sihirbazını bitirin ve kaynağı OBS sahnesine önceden ekleyin. Kayıt mevcut OBS profili, sesi, sahnesi ve dosya konumuyla yapılır.
- “Ekran Alıntısı Aracı’nın video kaydını başlat” ve “Ekran Alıntısı Aracı’nın video kaydını durdur”. Windows 11’de Win+Shift+R ile birincil ekranda alan seçimi ve Başlat düğmesi denenir. Fareyi birkaç saniye hareket ettirmeyin. Pencere yapısı veya izinler değişirse elle alan seçmek gerekebilir. Kaydın başladığını ve bittiğini sayaçtan doğrulayın. “Video kaydını başlat” standart OBS kurulumunu tercih eder. Bulamazsa Ekran Alıntısı Aracı’nı dener. “Kaydı durdur” son kullanılan aracı hedefler. Yankı’yı kapatmak diğer uygulamalardaki kaydı sonlandırmaz.

## Kişi ve grup mesajları

- “WhatsApp’tan Eren Yuko’ya selam gönder”
- “WhatsApp’tan Aile grubuna yarın görüşürüz yaz”
- “Discord’dan MrFroz isimli kişiye selam yaz”

Alıcıyı ve tek satırlık metni kontrol edip “Sohbeti bul ve gönder” düğmesine basın. Bu gerçek gönderimi başlatır. İptal için Vazgeç’i seçin. Aynı adı kullanan kişi veya gruplarda kullanmayın. Arama sırasında klavyeye ve fareye dokunmayın. Görünen adlar benzersiz hesap kimliği değildir.

Yankı, uygulamadaki arama alanını kullanır. Telefon rehberini topluca içe aktarmaz. WhatsApp masaüstü aramayı sunmazsa WhatsApp Web açılır. Bu durumda varsayılan tarayıcıda web.whatsapp.com oturumu ve erişilebilir denetimler gerekir. Discord masaüstünde doğrudan mesaj araması kullanılır. Benzersiz ad, açık konuşma ve boş giriş kutusu doğrulanmazsa işlem durur. Metin yazıldıktan sonra kontrol geçmezse taslak kalabilir. Gönderme komutundan sonra kutunun boşalması alıcının mesajı teslim aldığı anlamına gelmez. Durum belirsizse yeniden denemeden önce sohbeti kontrol edin. “Mesaj yaz” numarayla taslak ekranını açar. E-posta gönderimini varsayılan posta uygulamasında tamamlarsınız.

## Diğer örnekler

“El Reyn’in son videosunu aç”, “Barış Özcan kanalının ilk videosunu aç”, “Sesini yüzde 30 yap”, “Parlaklığı kıs”, “Koyu modu aç”, “Pencere animasyonlarını kapat”, “Tatil fotoğrafını aç”, “Not al yarın sunum var”. YouTube oynatma tarayıcıya bağlıdır. Monitör parlaklığı için DDC/CI veya WMI gerekir.

## Kaynak kodu

Tüm dosyaları aynı klasöre çıkarın. Windows x64 ve Python 3.12 veya üstü gerekir.

    python -m pip install -r requirements.txt
    python main.py
    python -m PyInstaller -F -w --name Yanki52 --collect-data speech_recognition main.py

main.py arayüz ve mikrofonu, control.py yönlendirmeyi, actions.py radyo, ekran, kayıt ve mesaj otomasyonunu, player.py Spotify denetimlerini, channels.py YouTube tarihlerini, windows_ops.py Windows ayarlarını ve assist.py parlaklık ve yerel metin eşleştirmesini içerir. Windows PowerShell ve Windows erişilebilirlik arayüzleri kullanılır. Ayrı API anahtarı gerekmez.


