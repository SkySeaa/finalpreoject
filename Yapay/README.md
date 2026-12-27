# Yankı · Türkçe sesli bilgisayar kontrolü

Windows bilgisayarını sesli veya yazılı komutlarla kontrol etmek için **[Yankı 5.2’yi indir](https://github.com/SkySeaa/finalpreoject/releases/download/yanki-v5.2/Yanki52.exe)**. Yerel hesap oluştur, mikrofon tuşunu kontrol et ve “Sesi 10 kıs” de. Yeni profillerde F8 tek komut alır. Türkçe ses tanıma için ses Google’a gönderilir. Yazılı komutları mikrofon kullanmadan deneyebilirsin.

## Proje belgeleri

- [Kitap bölümü (PDF)](Yanki-Proje.pdf) · [Düzenlenebilir Word dosyası](Yanki-Proje.docx)
- [Sözlü savunma için 18 soru ve cevap (PDF)](Yanki-Savunma.pdf) · [Word dosyası](Yanki-Savunma.docx)
- [Altı kod deneyi ve gecikme ölçümü (Jupyter)](Deneyler.ipynb)
- [Son sürümün komutları, kurulum ve paketleme](Yank%C4%B1%205.2/README52.md)

## Sürümler

Her klasörde ilgili sürümün kaynak kodu ve PyInstaller derleme tarifi var. Uygulama bağlantıları aynı deponun [Yankı sürüm arşivine](https://github.com/SkySeaa/finalpreoject/releases/tag/yanki-v5.2) gider.

| Sürüm | İçerik | Windows x64 |
|---|---|---|
| [İlk proje](%C4%B0lk%20proje/) | Başlangıçtaki sesli kontrol uygulaması | [SesliKontrol.exe](https://github.com/SkySeaa/finalpreoject/releases/download/yanki-v5.2/SesliKontrol.exe) |
| [Yankı 1](Yank%C4%B1%201/) | Hesap ve Türkçe komut paneli | [Yanki.exe](https://github.com/SkySeaa/finalpreoject/releases/download/yanki-v5.2/Yanki.exe) |
| [Yankı 2](Yank%C4%B1%202/) | Parlaklık ve kanal araması | [Yanki2.exe](https://github.com/SkySeaa/finalpreoject/releases/download/yanki-v5.2/Yanki2.exe) |
| [Yankı 3](Yank%C4%B1%203/) | Mini panel ve kısayol | [Yanki3.exe](https://github.com/SkySeaa/finalpreoject/releases/download/yanki-v5.2/Yanki3.exe) |
| [Yankı 4](Yank%C4%B1%204/) | Tek basış ve basılı tutma | [Yanki4.exe](https://github.com/SkySeaa/finalpreoject/releases/download/yanki-v5.2/Yanki4.exe) |
| [Yankı 5](Yank%C4%B1%205/) | Kayıt, ekran görüntüsü ve mesajlar | [Yanki5.exe](https://github.com/SkySeaa/finalpreoject/releases/download/yanki-v5.2/Yanki5.exe) |
| [Yankı 5.1](Yank%C4%B1%205.1/) | Spotify satır denetimi | [Yanki51.exe](https://github.com/SkySeaa/finalpreoject/releases/download/yanki-v5.2/Yanki51.exe) |
| [Yankı 5.2](Yank%C4%B1%205.2/) | Sanatçı ve başlık benzerliği | [Yanki52.exe](https://github.com/SkySeaa/finalpreoject/releases/download/yanki-v5.2/Yanki52.exe) |

## Kodu inceleme

1. Windows’ta kaynak arşivini çıkar. Terminali bu dizinin içindeki `Yankı 5.2` klasöründe aç.
2. `python -m pip install -r requirements.txt` komutunu çalıştır.
3. `python main.py` ile başlat. Defteri aynı Python ortamında `Yapay` klasöründen aç.

`main.py` sesi alır, `control.py` komutları ayırır. `player.py` Spotify sonuçlarını, `channels.py` YouTube kanalını, `assist.py` benzerlik ve parlaklık hesaplarını, `actions.py` kaydı ve mesajlaşmayı, `windows_ops.py` sistem ayarlarını yönetir. Test sonuçları ve donanım sınırlamaları proje belgesinin son sayfasında yer alır.

[SHA-256 listesi](SHA256.txt) teslim dosyalarını içerir. EXE dosyalarını doğrulamak için ilgili sürüm klasörüne aynı adla indir.
