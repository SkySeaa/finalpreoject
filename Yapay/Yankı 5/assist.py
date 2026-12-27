import ctypes as c, re, json, subprocess, os, urllib.request, unicodedata, math
from urllib.parse import quote
from collections import Counter

def clean(s):
    return ' '.join(re.findall('[a-z0-9]+',re.sub(r'[\u0300-\u036f]','',unicodedata.normalize('NFKD',s.lower().replace('ı','i')))))

def display(mode='read',n=0):
    def target(old):
        return max(1,min(100,{'set':n,'up':old+n,'down':old-n,'read':old}[mode]))
    # Primary external display via DDC/CI
    class Monitor(c.Structure):
        _fields_=[('handle',c.c_void_p),('name',c.c_wchar*128)]
    dx=c.windll.dxva2
    monitor=c.windll.user32.MonitorFromPoint
    monitor.restype=c.c_void_p
    h=c.c_void_p(monitor(c.c_longlong(0),1))
    count=c.c_ulong()
    if dx.GetNumberOfPhysicalMonitorsFromHMONITOR(h,c.byref(count)) and count.value:
        items=(Monitor*count.value)()
        if dx.GetPhysicalMonitorsFromHMONITOR(h,count,items):
            try:
                for item in items:
                    handle=c.c_void_p(item.handle)
                    low,now,high=c.c_ulong(),c.c_ulong(),c.c_ulong()
                    def read():
                        if dx.GetMonitorBrightness(handle,c.byref(low),c.byref(now),c.byref(high)) and high.value>low.value:
                            return round((now.value-low.value)*100/(high.value-low.value))
                    old=read()
                    if old is None:continue
                    if mode=='read':return old
                    raw=low.value+round(target(old)*(high.value-low.value)/100)
                    if dx.SetMonitorBrightness(handle,raw):
                        level=read()
                        if level==old and target(old)!=old:
                            import time
                            time.sleep(.5);level=read()
                            if level==old:raise ValueError('Ekran değişikliği uygulamadı. DDC/CI ayarını kontrol et.')
                        if level is not None:return f'Parlaklık  %{old} → %{level}'
            finally:dx.DestroyPhysicalMonitors(count,items)
    def wmi(code):
        r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',code],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=9)
        return r.stdout.strip()
    query='(Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightness | Select-Object -First 1).CurrentBrightness'
    val=wmi(query)
    if val.isdigit():
        if mode=='read':return int(val)
        new=target(int(val))
        result=wmi('Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightnessMethods | Select-Object -First 1 | Invoke-CimMethod -MethodName WmiSetBrightness -Arguments @{Timeout=[uint32]0;Brightness=[byte]'+str(new)+'} | Out-Null; '+query)
        if result.isdigit():return 'Parlaklık  %'+result.decode()
    raise ValueError('Ekran parlaklığına erişilemedi. Monitör menüsünde DDC/CI desteğini kontrol et.')

def draft(text):
    s=re.sub(r"(?i)\b(?:whats? ?app|vatsap)(?:['’ ]?(?:tan|dan|ta|da|ten|den))?\b",'',text).strip()
    explicit=re.match(r"(?i)^(.+?)\s+(?:isimli |adlı )?kişiye\s+(.+)$",s)
    if explicit:
        who,msg=explicit.groups()
        msg=re.sub(r'(?i)^(?:mesaj )?(?:yaz|gönder|at)\b[ ,:]*','',msg)
        msg=re.sub(r'(?i)(?: diye)?(?: mesaj)? (yaz|gönder|at)$','',msg)
        return who.strip(),msg.strip()
    m=re.match(r"(?i)^(.+?)\s+(?:şu |bir )?mesaj(?:ı|ını)?\s+(?:yaz|hazırla|at|gönder)\b(.*)",s)
    if m:who,msg=m.groups()
    else:
        m=re.match(r"(?i)^(.+?)(?:['’]y?[ae]|\s+y?[ae])\s+(.+?)\s+(?:diye )?(?:mesaj )?(?:yaz|gönder|at)$",s)
        if not m:raise ValueError("Örnek: WhatsApp'tan Ali'ye mesaj yaz, birazdan geliyorum.")
        who,msg=m.groups()
    return re.sub(r"(?i)(?:['’]|\s)y?[ae]$",'',who.strip()),msg.strip(' ,:.')

# Local nearest-neighbour intent model with character trigrams.
def features(t):
    t=' '+clean(t)+' '
    return Counter(t[i:i+3] for i in range(len(t)-2))
samples={
'down':['ses cok yuksek','kulagim agriyor sesi biraz azalt','biraz daha sessiz olsun','sesi hafiflet'],
'up':['seni duyamiyorum','ses cok dusuk','ses cok az geliyor','biraz daha yuksek ses','sesini yukselt'],
'mute':['tamamen sessize al','bilgisayari sessize al','ses cikmasin'],
'lightup':['ekran cok karanlik','ekrani aydinlat','ekrani biraz daha aydinlik yap'],
'lightdown':['ekran cok parlak','ekran gozumu aliyor','ekrani karart','ekranin isigini azalt'],
'gallery':['fotograflarimi goster','galerimi goster','resimlerime bakmak istiyorum']}
model=[(intent,features(s)) for intent,phrases in samples.items() for s in phrases]
def infer(text):
    a=features(text)
    def score(b):
        return sum(a[k]*b[k] for k in a)/math.sqrt(max(1,sum(x*x for x in a.values())*sum(x*x for x in b.values())))
    value,intent=max((score(b),intent) for intent,b in model)
    if value>=.68:return intent,10


