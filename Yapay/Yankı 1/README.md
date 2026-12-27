# Yankı | Türkçe sesli bilgisayar kontrolü

Windows 10/11 x64 için hazırlanmıştır. Yanki.exe tek başına çalışır. İlk açılışta bir kullanıcı adı ve en az sekiz karakterli parola belirleyin. Kayıt sonrası aynı parolayla giriş yapın.

## Ödev demosu

1. Önce yazı alanından “Sesi yüzde 40'a ayarla” komutunu gönderin. “Sesi 10 kıs” mevcut düzeyden 10 puan düşürür.
2. Dinle'ye basın. “Dinliyorum” yazınca “Hesap makinesini aç” deyin. Windows mikrofon izni ve internet gerekir. Her basış bir komut içindir.
3. Video klasörü ile kendi klasörünüzü ekleyin. Örneğin Tatil.mp4 için “Tatil videosunu aç” deyin. Videolar, Masaüstü, İndirilenler ve Belgeler klasörleri de alt klasörleriyle taranır.
4. “YouTube'dan doğa belgeseli aç” ilk video bağlantısını bulmaya çalışır. YouTube sayfa yapısı veya ağ engeli nedeniyle sonuç alınamazsa arama sayfası açılır. Tarayıcı otomatik oynatmayı engelleyebilir.
5. “WhatsApp'ı aç” uygulamaya, yüklü değilse WhatsApp Web'e yönlendirir.
6. “Spotify'dan İzmir Marşı çal” için Spotify masaüstü uygulamasında oturum açın. Program Windows erişilebilirlik arayüzünde adı eşleşen bir oynatma düğmesi arar. Uygulama sürümü, hesap, dil veya yüklenme süresi nedeniyle elle seçim gerekebilir.

## Teknik yapı

main.py arayüzü, yerel hesapları ve mikrofon iş parçacığını yönetir. control.py Türkçe ifadeleri kurallarla çözümler, Windows Core Audio ve uygulama bağlantılarını kullanır. Desteklenen kalıplar dışındaki serbest ifadeler anlaşılmayabilir. Gemini anahtarı gerekmez.

Profiller ve ek klasör kullanıcıya ait uygulama verisi dizininde Yanki/profiles.sqlite içinde tutulur. Parola rastgele tuz ve PBKDF2-SHA256 ile saklanır. Giriş yalnızca uygulama profilini ayırır, Windows dosya izinlerini değiştirmez. Oturum geçmişi bellektedir. Dinle ile alınan ses Google ses tanıma hizmetine gider. Yazılı yerel komutlar çevrimdışı çalışır. Web aramaları ilgili platforma gönderilir.

## Kaynaktan çalıştırma

Windows x64 ortamında Python 3.15 ile paketlendi. Python 3.12 veya üstünü kullanın.

    python -m pip install -r requirements.txt
    python main.py

Tek dosya üretmek için

    python -m PyInstaller -F -w --name Yanki --collect-data speech_recognition main.py

Çıktı dist klasöründedir.
