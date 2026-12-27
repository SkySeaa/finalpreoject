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

def yt(path):
    req=urllib.request.Request('https://www.youtube.com/'+path,headers={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36'})
    with urllib.request.urlopen(req,timeout=10) as r:html=r.read(6000000).decode('utf8','replace')
    return json.JSONDecoder().raw_decode(html.split('var ytInitialData = ',1)[1])[0]

def latest(name,open_url=os.startfile):
    alias=clean(name).replace(' ','')
    channel='UC51-ljNFrvY5ZmV0C_61XcA' if alias in ('elrean','elraen','elraenn','elreann','elran','elraennin','elreanin','elraenin') else ''
    path=('channel/'+channel if channel else '@'+quote(alias))+'/videos?hl=tr'
    try:
        data=yt(path)
        meta=data['metadata']['channelMetadataRenderer']
        if channel and meta['externalId']!=channel:raise ValueError()
        if not channel and clean(meta['title']).replace(' ','')!=alias:raise ValueError()
        tabs=data['contents']['twoColumnBrowseResultsRenderer']['tabs']
        tab=next(t['tabRenderer'] for t in tabs if t.get('tabRenderer',{}).get('selected'))
        if not tab['endpoint']['commandMetadata']['webCommandMetadata']['url'].split('?')[0].endswith('/videos'):raise ValueError()
        for row in tab['content']['richGridRenderer']['contents']:
            obj=row.get('richItemRenderer',{}).get('content',{})
            if 'upcomingEventData' in str(obj) or 'BADGE_STYLE_TYPE_LIVE_NOW' in str(obj):continue
            v=obj.get('lockupViewModel',{})
            code=v.get('contentId') or obj.get('videoRenderer',{}).get('videoId','')
            if re.fullmatch(r'[\w-]{11}',code):
                title=v.get('metadata',{}).get('lockupMetadataViewModel',{}).get('title',{}).get('content','')
                open_url('https://www.youtube.com/watch?v='+code)
                return meta['title']+' · '+(title or 'Son video')
    except (ValueError,KeyError,StopIteration,IndexError,OSError,TypeError):pass
    open_url('https://www.youtube.com/'+(path if channel else 'results?search_query='+quote(name+' kanal')))
    return 'Son video doğrulanamadı. Kanalı veya videoyu elle seç.'

def draft(text):
    s=re.sub(r"(?i)\b(?:whats? ?app|vatsap)(?:['’ ]?(?:tan|dan|ta|da|ten|den))?\b",'',text).strip()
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


