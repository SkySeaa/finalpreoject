import re,os,ctypes as c,winreg
from pathlib import Path
from urllib.parse import quote
from PyQt5.QtCore import QStandardPaths as S

PAGES=[
('ses duzeyi karistirici|ses karistirici','apps-volume'),
('mikrofon izin','privacy-microphone'),('kamera izin','privacy-webcam'),
('mikrofon|hoparlor|ses','sound'),('bluetooth|bulutut|blutut','bluetooth'),
('wi fi|wifi|kablosuz ag','network-wifi'),('ag ve internet|internet|ag','network-status'),
('gece isigi','nightlight'),('ekran koruyucu|kilit ekrani','lockscreen'),
('ekran|goruntu|cozunurluk','display'),('bildirim','notifications'),
('baslangic uygulama','startupapps'),('yuklu uygulama|uygulama','appsfeatures'),
('depolama|disk','storagesense'),('guc|pil|uyku','powersleep'),
('guncelle|windows update','windowsupdate'),('arka plan|duvar kagidi','personalization-background'),
('renk|tema','colors'),('fare|mouse','mousetouchpad'),('klavye','easeofaccess-keyboard'),
('tarih|saat','dateandtime'),('dil','regionlanguage'),('gorev cubugu','taskbar'),
('yazici','printers'),('pano','clipboard'),('hakkinda|sistem bilgi','about')]
FOLDERS={'indirilenler':S.DownloadLocation,'belgeler':S.DocumentsLocation,'masaustu':S.DesktopLocation,'muzik':S.MusicLocation,'videolar':S.MoviesLocation,'resimler':S.PicturesLocation}
def detect(t,text):
    if re.search(r'\b(spotify|spotifay|youtube|you tube|whatsapp|mesaj|video)\b',t):return
    if re.match(r'^(?:bir )?not (?:al|yaz|kaydet)\b',t):
        return 'note',re.sub(r'(?i)^(?:bir )?not (?:al|yaz|kaydet)\b[ :,.]*','',text).strip()
    if re.match(r'^google ?(?:da|dan)? ',t) and t.endswith(' ara'):
        return 'web',re.sub(r"(?i)^google(?:['’ ]?da[n]?)?\s+|\s+ara$",'',text)
    if re.search(r'\b(pencere animasyon|animasyon efekt)',t) and re.search(r'\b(ac|kapat)\b',t):
        return 'animate',int('kapat' not in t)
    if re.search(r'\b(karanlik|koyu|acik) (mod|tema)',t) and re.search(r'\b(ac|kapat|gec|yap|etkinlestir)\b',t):
        return 'theme',int(('acik ' in t) != ('kapat' in t))
    if 'dosya uzanti' in t and re.search(r'\b(goster|gizle|ac|kapat)\b',t):
        return 'extension',int('gizle' in t or 'kapat' in t)
    if re.search(r'\b(ekran buyutec|buyutec)',t) and 'ac' in t:return 'tool','magnify.exe'
    for key,exe in [('gorev yoneticisi','Taskmgr.exe'),('denetim masasi','control.exe'),('boya','mspaint.exe'),('paint','mspaint.exe'),('ekran klavyesi','osk.exe')]:
        if key in t and 'ac' in t.split():return 'tool',exe
    if re.fullmatch(r'(ekran goruntusu al|ekran alintisi aracini ac|ekran alintisi al)',t):return 'snip',0
    for folder in FOLDERS:
        if re.fullmatch(folder+r'(?:i|u|imi|mu)?(?: klasorunu)? (ac|goster)',t):return 'folder',folder
    if ('ayarlar' in t or 'sayfasini' in t or 'bolumunu' in t) and not ('parlakli' in t or re.search(r'\b(kis|azalt|artir|yukselt)\b',t)):
        for pattern,page in PAGES:
            if re.search(r'\b(?:'+pattern+r')',t) and re.search(r'\b(ac|goster|git|kapat|degistir)\b',t):return 'page',page

def run(action,q):
    if action=='animate':
        info=(c.c_uint*2)(8,q)
        if not c.windll.user32.SystemParametersInfoW(0x0049,8,c.byref(info),3):raise ValueError('Pencere animasyonları değiştirilemedi.')
        return 'Küçültme ve büyütme animasyonları '+('açıldı.' if q else 'kapatıldı.')
    if action=='note':
        if not q:raise ValueError('Örnek: Not al yarın proje sunumu var.')
        folder=Path(S.writableLocation(S.DocumentsLocation))/'Yankı'
        folder.mkdir(exist_ok=True,parents=True)
        with (folder/'Notlar.txt').open('a',encoding='utf8') as f:f.write(q+'\n')
        return 'Belgeler → Yankı → Notlar.txt dosyasına eklendi.'
    if action in ('theme','extension'):
        theme=action=='theme'
        key=r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize' if theme else r'Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced'
        names=['AppsUseLightTheme','SystemUsesLightTheme'] if theme else ['HideFileExt']
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER,key) as k:
            for name in names:
                winreg.SetValueEx(k,name,0,winreg.REG_DWORD,q)
                if winreg.QueryValueEx(k,name)[0]!=q:raise ValueError('Ayar kaydedilemedi.')
        c.windll.user32.SendMessageTimeoutW(65535,26,0,'ImmersiveColorSet' if theme else 'ShellState',2,250,None)
        if not theme:c.windll.shell32.SHChangeNotify(0x8000000,0,None,None)
        return ('Açık tema' if q else 'Koyu tema')+' seçildi.' if theme else 'Dosya uzantısı tercihi kaydedildi. Klasörü yenile.'
    if action=='page':
        os.startfile('ms-settings:'+q)
        return 'İlgili ayar sayfası açıldı. Değişikliği buradan yapabilirsin.'
    if action=='web':os.startfile('https://www.google.com/search?q='+quote(q))
    elif action=='tool':os.startfile(str(Path(os.environ['WINDIR'])/'System32'/q))
    elif action=='snip':os.startfile('ms-screenclip:')
    elif action=='folder':os.startfile(S.writableLocation(FOLDERS[q]))
    return 'Açma isteği gönderildi.'

