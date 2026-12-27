import assist
import os, re, ctypes as c, subprocess, unicodedata, urllib.request, uuid
from urllib.parse import quote
from pathlib import Path

def norm(s):
    return ' '.join(re.findall('[a-z0-9]+', re.sub(r'[\u0300-\u036f]','',unicodedata.normalize('NFKD',s.lower().replace('ı','i')))))

def volume(action, n):
    ole=c.OleDLL('ole32')
    ole.CoInitialize(None)
    P=c.c_void_p
    def guid(s): return c.create_string_buffer(uuid.UUID(s).bytes_le)
    def call(obj,i,args=(),values=()):
        table=c.cast(obj,c.POINTER(c.POINTER(P)))[0]
        return c.WINFUNCTYPE(c.HRESULT,P,*args)(table[i])(obj,*values)
    enum,device,endpoint=P(),P(),P()
    try:
        ole.CoCreateInstance(guid('bcde0395-e52f-467c-8e3d-c4579291692e'),None,23,guid('a95664d2-9614-4f35-a746-de8db63617e6'),c.byref(enum))
        call(enum,4,[c.c_int,c.c_int,P],[0,1,c.byref(device)])
        call(device,3,[P,c.c_int,P,P],[guid('5cdf2c82-841e-4546-9722-0cf74078229a'),23,None,c.byref(endpoint)])
        level=c.c_float()
        call(endpoint,9,[P],[c.byref(level)])
        old=round(level.value*100)
        if action=='read': return old
        if action=='mute':
            call(endpoint,14,[c.c_int,P],[1,None])
            return 'Ses kapatıldı.'
        target=max(0,min(100,{'set':n,'down':old-n,'up':old+n,'restore':old}[action]))
        call(endpoint,7,[c.c_float,P],[target/100,None])
        call(endpoint,14,[c.c_int,P],[0,None])
        call(endpoint,9,[P],[c.byref(level)])
        return f'Ses düzeyi  %{old}  →  %{round(level.value*100)}'
    finally:
        for obj in (endpoint,device,enum):
            if obj: c.WINFUNCTYPE(c.c_ulong,P)(c.cast(obj,c.POINTER(c.POINTER(P)))[0][2])(obj)
        ole.CoUninitialize()

def parse(text):
    t=norm(text).replace('spotifyi','spotify i').replace('youtubeu','youtube i')
    if re.search(r'\b(whats? ?app|vatsap)',t) and re.search(r'\b(mesaj\w*|yaz|gonder|at)\b',t):
        return 'draft',assist.draft(text)
    if re.search(r'\b(son|en yeni|en son) video',t):
        name=re.sub(r'\b(you ?tube|youtube)(dan|da|tan|ta)?\b|\b(dan|da|tan|ta|bana|lutfen|ac|oynat)\b',' ',t)
        name=re.split(r'\b(?:en )?(?:son|yeni) video',name)[0]
        name=re.sub(r'\b(attigi|yukledigi|paylastigi|kanalinin|kanalinda|kanalindan|nin|in|nun|un)\b',' ',name).strip()
        if not name:raise ValueError('Kanal adını da söyle.')
        return 'latest',name
    if 'parlakli' in t or 'ekran isigi' in t:
        action,n=parse('ses '+re.sub(r'\b(parlakli\w*|ekran\w*|isigi\w*)\b','',t))
        if action in ('set','up','down'):return 'light'+action,n
        raise ValueError('Örnek: Parlaklığı yüzde 50 yap.')
    if re.search(r'\b(fotograf\w*|resim\w*|resmi\w*|galeri\w*)\b',t):
        q=re.sub(r'\b(fotograf\w*|resim\w*|resmi\w*|galeri\w*|adli|isimli|ac|goster|bana|lutfen|benim|uygulamasini)\b',' ',t)
        q=' '.join(q.split())
        return ('photo',q) if q else ('gallery',0)
    if not re.search(r'\d|yuzde|video|spotify|youtube',t):
        inferred=assist.infer(t)
        if inferred:return inferred
    for service,pattern in [('youtube',r'you ?tube'),('spotify',r'spotify|spotifay')]:
        m=re.search(r'\b(?:'+pattern+r')(?: ?(?:dan|den|tan|ten|da|de|u|yu|i|yi))?\b',t)
        if m:
            q=re.sub(r"(?i)\b(?:you ?tube|spotify|spotifay)(?:['’ ]?(?:dan|den|tan|ten|da|de|u|yu|ı|i|yi|yı))?\b",' ',text)
            q=re.sub(r'(?i)\b(?:aç|ac|çal|oynat|ara|lütfen|şarkısını|şarkıyı|parçasını|videosunu|isimli|adlı)\b',' ',q)
            return service,' '.join(q.split())
    if not re.search(r'\b(video|videosunu|videoyu)\b',t) and re.search(r'\b(ses|sesi|sesini|sesin|sesi[n]?i[n]?)\b',t):
        units="sifir bir iki uc dort bes alti yedi sekiz dokuz".split()
        tens="x on yirmi otuz kirk elli altmis yetmis seksen doksan".split()
        words=t.replace("yuzde","").split()
        if not re.search(r"\d",t):
            for i,w in enumerate(words):
                if w in tens[1:]:
                    extra=units.index(words[i+1]) if i+1<len(words) and words[i+1] in units else 0
                    t+=" "+str(tens.index(w)*10+extra)
                    break
                if w in units or w=="yuz":
                    t+=" "+str(100 if w=="yuz" else units.index(w))
                    break
        num=re.search(r'\d+',t)
        n=int(num[0]) if num else 10
        if n>100: raise ValueError('0 ile 100 arasında bir değer söyle.')
        if 'kapa' in t or 'sustur' in t: return 'mute',0
        if 'geri ac' in t: return 'restore',0
        if num and (re.search(r'\d+ ?(?:e|a|ye|ya)\b',t) or re.search('ayarla|yap|getir|olsun',t)): return 'set',n
        if re.search(r'\b(kis|azalt|dusur|indir)',t): return 'down',n
        if re.search(r'\b(ac|art|yukselt)',t): return 'up',n
        if num: return 'set',n
    if re.search(r'\b(oynatmayi duraklat|duraklat|devam et|sonraki sarki|onceki sarki)\b',t):
        return 'media',176 if 'sonraki' in t else 177 if 'onceki' in t else 179
    name=re.sub(r'\b(lutfen|ac|oynat|cal|adli|isimli|isimdeki|videosunu|videoyu|video|uygulamasini|dosyasini)\b',' ',t)
    name=' '.join(name.split())
    if re.fullmatch(r'whats? ?app(?: ?i)?|vatsap(?: ?i)?',name): return 'whatsapp',''
    if name in APPS: return 'app',name
    if name and 'ac' in t.split() and not re.search(r'\b(video\w*|dosya\w*)\b',t):
        for env in ('APPDATA','PROGRAMDATA'):
            root=Path(os.getenv(env,'C:/ProgramData'))/'Microsoft/Windows/Start Menu/Programs'
            for path in root.rglob('*.lnk'):
                if norm(path.stem)==name and not re.search(r'\b(uninstall|kaldir|remove|sil|setup|install)\b',name):
                    return 'shortcut',str(path)
    if name and re.search(r'\b(ac|oynat|cal)\b',t): return 'video',name
    raise ValueError('Komutu anlayamadım. Rehberdeki örneklerden birini dene.')

APPS={'hesap makinesini':'calc.exe','hesap makinesi':'calc.exe','not defterini':'notepad.exe','not defteri':'notepad.exe','dosya gezgini':'explorer.exe','ayarlar':'ms-settings:','tarayici':'https://www.google.com/'}

def videos(q,roots,photo=False):
    extensions=('.jpg','.jpeg','.png','.webp','.bmp','.gif','.heic','.tif','.tiff','.avif') if photo else ('.mp4','.mkv','.avi','.mov','.webm','.wmv','.m4v','.mpeg','.mpg','.flv')
    found={}
    for root in roots:
        for folder,dirs,files in os.walk(root):
            dirs[:]=[d for d in dirs if not d.startswith('.') and d not in ('node_modules','AppData') and not os.path.isjunction(os.path.join(folder,d))]
            for f in files:
                p=Path(folder)/f
                if p.suffix.lower() not in extensions: continue
                name=norm(p.stem)
                if all(w in name.split() for w in q.split()) or q in name:
                    found[p]=name!=q
    return sorted(found,key=lambda p:(found[p],len(p.name)))[:30]

def launch(service,q):
    if service=='shortcut':
        os.startfile(q);return 'Başlat menüsündeki uygulama açıldı.'
    if service=='latest':return assist.latest(q)
    if service.startswith('light'):return assist.display(service[5:],q)
    if service=='gallery':
        try:os.startfile('ms-photos:')
        except OSError:os.startfile(str(Path.home()/'Pictures'))
        return 'Fotoğraflar açıldı.'
    if service=='youtube':
        url='https://www.youtube.com/'
        if q:
            url+='results?search_query='+quote(q)
            try:
                req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Accept-Language':'tr-TR'})
                with urllib.request.urlopen(req,timeout=6) as response:
                    match=re.search(rb'"videoRenderer":\s*\{\s*"videoId":"([\w-]{11})"',response.read(4000000))
                if match:
                    os.startfile('https://www.youtube.com/watch?v='+match[1].decode())
                    return 'İlk YouTube sonucu tarayıcıya gönderildi.'
            except OSError: pass
        os.startfile(url)
        return 'YouTube araması açıldı. Videoyu sonuçlardan seç.' if q else 'YouTube açıldı.'
    if service in ('spotify','whatsapp'):
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT,service): pass
            os.startfile('whatsapp://' if service=='whatsapp' else 'spotify:search:'+quote(q) if q else 'spotify:')
        except OSError:
            os.startfile('https://web.whatsapp.com/' if service=='whatsapp' else 'https://open.spotify.com/search/'+quote(q))
            return 'Web sürümü açıldı.'+(' Şarkıyı sonuçlardan seç.' if q else '')
        if not q: return service.capitalize()+' uygulamasına açma isteği gönderildi.'
        # Only invoke a play button within Spotify's search results.
        script=r"""
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$e=[Windows.Automation.AutomationElement]
$scope=[Windows.Automation.TreeScope]::Descendants
$cond=[Windows.Automation.PropertyCondition]::new($e::ControlTypeProperty,[Windows.Automation.ControlType]::Button)
Start-Sleep -Milliseconds 1800
foreach($i in 1..6){
 foreach($proc in (Get-Process Spotify -ErrorAction SilentlyContinue)){
 if(!$proc.MainWindowHandle){continue}
 $win=$e::FromHandle($proc.MainWindowHandle)
 foreach($btn in $win.FindAll($scope,$cond)){
 $name=$btn.Current.Name.ToLower()
 if($name -match '(^play |çal$|oynat$|^çal |^oynat )' -and $name.Contains($env:VOICE_TRACK.ToLower())){
 $btn.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke()
 exit 0
 }
 }
 }
 Start-Sleep -Milliseconds 650
}
exit 1"""
        try:
            if subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],env=dict(os.environ,VOICE_TRACK=q),creationflags=subprocess.CREATE_NO_WINDOW,timeout=12).returncode==0:
                return 'Spotify’a çalma komutu gönderildi.'
        except (OSError,subprocess.TimeoutExpired): pass
        return 'Spotify araması açıldı. Otomatik çalma doğrulanamadı, parçayı seç.'
    if service=='app':
        target=APPS[q]
        if target.endswith('.exe'): target=os.path.join(os.environ['WINDIR'],'System32' if target!='explorer.exe' else '',target)
        os.startfile(target)
        return 'Açma isteği gönderildi.'
    if service=='media':
        for flag in (0,2): c.windll.user32.keybd_event(q,0,flag,0)
        return 'Medya tuşu gönderildi. Oynat ve duraklat aynı tuşu kullanır.'
    return volume(service,q)





