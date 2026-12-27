import os,re,subprocess,base64,time
from pathlib import Path
from assist import clean
from PyQt5.QtCore import QStandardPaths as S

def powershell(script,**env):
    payload=base64.b64encode(script.encode('utf-16-le')).decode()
    if len(payload)>31900:raise ValueError('Denetim komutu Windows sınırını aşıyor.')
    try:
        p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-EncodedCommand',payload],
          env=dict(os.environ,**env),capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=32)
        return p.returncode
    except subprocess.TimeoutExpired:raise ValueError('Zaman aşımı. Yeniden denemeden önce uygulamanın durumunu kontrol et.')

def message(text):
    t=clean(text)
    if not re.search(r'\b(discord\w*|diskord\w*|whats? ?app\w*|vatsap\w*|kisiye|grubuna|grubu)\b',t):return
    if not re.search(r'\b(yaz|gonder|at|yolla)\b',t):return
    platform='Discord' if re.search(r'\b(discord|diskord)',t) else 'WhatsApp'
    s=re.sub(r"(?i)\b(?:discord|diskord|whats? ?app|vatsap)(?:['’ ]?(?:tan|dan|ta|da|ten|den))?\b",'',text,count=1).strip(' ,.')
    if clean(s) in ('mesaj yaz','mesaj gonder','bir mesaj yaz','bir mesaj gonder') and platform=='WhatsApp':return
    group=bool(re.search(r'\bgrub\w*',clean(s)))
    m=re.match(r"(?i)^(.+?)\s+(?:(?:isimli|nesilmik|isimlik|adlı)\s+)?(?:kişiye|grubuna|grubu(?:na)?|grubundakilere)\s+(.+)$",s)
    if not m:m=re.match(r"(?i)^(.+?)(?:['’]y?[ae]|\s+y?[ae])\s+(.+)$",s)
    if not m:m=re.match(r'(?i)^(.+?)\s+((?:mesaj )?(?:yaz|gönder|at|yolla)\b.*)$',s)
    if m:
        who,body=m.groups()
        body=re.sub(r'(?i)^(?:şu )?(?:mesaj(?:ı)? )?(?:yaz|gönder|at|yolla)\b[ ,:]*','',body)
        body=re.sub(r'(?i)(?: diye)?(?: mesaj)? (yaz|gönder|at|yolla)$','',body)
    else:who,body='',''
    return 'chat',dict(platform=platform,group=group,who=who.strip(' @,'),body=body.strip())

_last_recorder=None

def detect(text):
    t=clean(text)
    chat=message(text)
    if chat:return chat
    if re.search(r'\b(?:spotify|youtube|you tube|spotifay|discord|whatsapp|mesaj|e posta|mail)\w*',t) and not t.startswith('discord'):return
    if t in ('discord ac','discordu ac','discord u ac'):return 'discord',''
    if t.startswith('discord'):return
    if re.search(r'\b(bluetooth|blutut|bulutut|blututh|wi fi|wifi)\w*',t) and not re.search(r'\b(ayarlari|ayarlarini|sayfasi\w*|bolumu\w*)\b',t):
        kind='WiFi' if re.search('wi ?fi',t) else 'Bluetooth'
        if re.search(r'\b(kapa|kapat|devre disi birak|sondur)\b',t):return 'radio',(kind,'Off')
        if re.search(r'\b(ac|etkinlestir|devreye al)\b',t):return 'radio',(kind,'On')
    if t in ('kaydi durdur','kayit durdur','kaydi bitir','kaydi sonlandir'):return 'record',('auto','stop')
    if re.search(r'\b(kaydi\w*|kayit\w*|kaydini|kayda)\b',t) and re.search(r'\b(obs\w*|o b s|ekran\w*|video|alinti\w*)\b',t):
        app='snip' if 'alinti' in t or 'goruntu' in t or 'snipping' in t else ('obs' if 'obs' in t or 'o b s' in t else 'auto')
        if re.search(r'\b(baslat|basla|kaydet|ac)\b',t):return 'record',(app,'start')
        if re.search(r'\b(durdur|bitir|kapat|sonlandir)\b',t):return 'record',(app,'stop')
    if re.search(r'\b(ekran goruntu\w*|ekran alinti\w*|screenshot)\b',t) and re.search(r'\b(al|cek|kaydet)\b',t):
        x='sol' if re.search(r'\bsol\w*',t) else 'sağ' if re.search(r'\bsag\w*',t) else ''
        y='alt' if re.search(r'\balt\w*',t) else 'üst' if re.search(r'\bust\w*',t) else ''
        return 'capture',(x+' '+y).strip() or 'tam'
    if t in ('discord ac','discordu ac','discord u ac'):return 'discord',''

def save_image(image,part,folder=None):
    w,h=image.width(),image.height()
    if not w or not h:raise ValueError('Ekran görüntüsü alınamadı.')
    x=w//2 if 'sağ' in part else 0
    y=h//2 if 'alt' in part else 0
    image=image.copy(x,y,w//2 if 'sol' in part else w-x,h//2 if 'üst' in part else h-y)
    folder=folder or Path(S.writableLocation(S.PicturesLocation))/'Yankı'
    folder.mkdir(exist_ok=True,parents=True)
    file=folder/('Ekran '+time.strftime('%Y-%m-%d %H-%M-%S')+' '+str(time.time_ns()%1000000)+'.png')
    if not image.save(str(file),'PNG'):raise ValueError('Görüntü kaydedilemedi.')
    return file

def send(data):
    rc=powershell(BASE+CHAT,Y_CHAT=data['platform'],Y_GROUP=str(int(data.get('group',False))),Y_WHO=data['who'],Y_BODY=data['body'])
    return {0:'Gönder komutu uygulandı. Mesaj kutusu boşaldı.',3:'Uygulama bulunamadı.',7:'Pencere değişti. İşlem durdu.',8:'Arama alanı bulunamadı. Uygulama veya WhatsApp Web oturumunu kontrol et.',9:'Tek ve tam eşleşme bulunamadı. Gönderilmedi.',10:'Alıcı veya metin geçersiz.',11:'Sohbet başlığı doğrulanamadı. Gönderilmedi.',12:'Mesaj kutusu boş değil veya okunamadı. Gönderilmedi.',13:'Metin doğrulanamadı. Taslağı kontrol et.',14:'Gönderim doğrulanamadı. Tekrar denemeden önce sohbeti kontrol et.'}.get(rc,'Sohbet denetimi başarısız. Uygulamayı kontrol et.')

def run(action,q):
    global _last_recorder
    if action=='discord':
        os.startfile('shell:AppsFolder\\com.squirrel.Discord.Discord')
        return 'Discord açma isteği gönderildi.'
    if action=='radio':
        kind,state=q
        rc=powershell(RADIO,Y_KIND=kind,Y_STATE=state)
        if rc==0:return kind+(' kapatıldı.' if state=='Off' else ' açıldı.')
        return kind+{3:' adaptörü Windows tarafından bulunamadı.',4:' değişikliği için Windows izin vermedi.',5:' durumu doğrulanamadı.'}.get(rc,' denetimi bu cihazda kullanılamadı.')
    app,mode=q
    paths=[Path(os.environ.get(d,''))/'obs-studio/bin/64bit/obs64.exe' for d in ('ProgramFiles','ProgramW6432','LOCALAPPDATA')]
    path=next((str(p) for p in paths if p.is_file()),'')
    if app=='auto':
        app=_last_recorder if mode=='stop' and _last_recorder else ('obs' if path else 'snip')
    if not path and app=='obs':return 'OBS standart kurulum klasöründe bulunamadı.'
    rc=powershell(BASE+RECORD,Y_APP=app,Y_RECORD=mode,Y_OBS=path)
    if rc in (0,20):_last_recorder=app if mode=='start' else None
    if app=='obs':
        if rc==0:return 'OBS · '+('Kayıt etkin.' if mode=='start' else 'Kayıt durdu.')
        return 'OBS kayıt durumu doğrulanamadı. OBS penceresini kontrol et.'
    if rc==20:return 'Ekran Alıntısı Aracı’na kayıt komutu gönderildi. Sayacı kontrol et.'
    return 'Kayıt doğrulanamadı. Ekran Alıntısı Aracı’nda alanı ve kayıt düğmesini kontrol et.'


# embedded scripts
BASE=r"""
$ErrorActionPreference='Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
Add-Type -AssemblyName System.Windows.Forms
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
using System.Collections.Generic;
public class YankiUI {
 public delegate bool Callback(IntPtr h,IntPtr p);
 [DllImport("user32.dll")] static extern bool EnumChildWindows(IntPtr h,Callback cb,IntPtr p);
 [DllImport("user32.dll")] static extern int GetClassName(IntPtr h,System.Text.StringBuilder b,int n);
 [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
 [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
 public static List<IntPtr> Children(IntPtr h){
 var a=new List<IntPtr>();
 EnumChildWindows(h,(c,p)=>{var b=new System.Text.StringBuilder(256);GetClassName(c,b,256);if(b.ToString().Contains("Chrome_"))a.Add(c);return true;},IntPtr.Zero);
 return a;}
 [StructLayout(LayoutKind.Explicit,Size=40)] struct Key{
 [FieldOffset(0)] public int kind;
 [FieldOffset(10)] public ushort ch;
 [FieldOffset(12)] public uint flags;}
 [DllImport("user32.dll")] static extern uint SendInput(uint n,Key[] k,int size);
 public static bool TypeText(IntPtr h,string text){
 if(GetForegroundWindow()!=h)return false;
 List<Key> keys=new List<Key>();foreach(char ch in text){keys.Add(new Key{kind=1,ch=ch,flags=4});keys.Add(new Key{kind=1,ch=ch,flags=6});}
 return SendInput((uint)keys.Count,keys.ToArray(),40)==keys.Count;}
}
"@
$E=[Windows.Automation.AutomationElement]
$desc=[Windows.Automation.TreeScope]::Descendants
$all=[Windows.Automation.Condition]::TrueCondition
function Nodes($root,$type){
 $cond=[Windows.Automation.PropertyCondition]::new($E::ControlTypeProperty,[Windows.Automation.ControlType]::$type)
 $root.FindAll($desc,$cond)
}
function Get-WindowRoot($handle){
 $root=$E::FromHandle($handle)
 if($root.FindAll($desc,$all).Count -lt 15){
 foreach($h in [YankiUI]::Children($handle)){
 try{
 $child=$E::FromHandle($h)
 if($child.FindAll($desc,$all).Count -gt 15){return $child}
 }catch{}
 }
 }
 return $root
}
function Normal([string]$s){
 return (($s.ToLowerInvariant().Replace('ı','i').Replace('İ','i').Normalize([Text.NormalizationForm]::FormD) -replace '\p{Mn}','') -replace '[^a-z0-9]+',' ').Trim()
}
function Focus-Target($handle){
 if([YankiUI]::IsIconic($handle)){[void][YankiUI]::ShowWindow($handle,9)}
 [void][YankiUI]::SetForegroundWindow($handle)
 Start-Sleep -Milliseconds 350
 if([YankiUI]::GetForegroundWindow() -ne $handle){exit 7}
}

"""
RADIO=r"""
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$radio=[Windows.Devices.Radios.Radio,Windows.System.Devices,ContentType=WindowsRuntime]
$access=[Windows.Devices.Radios.RadioAccessStatus,Windows.System.Devices,ContentType=WindowsRuntime]
function Wait-Radio($op,$type){
 $method=[System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {$_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -like 'IAsyncOperation?1'} | Select-Object -First 1
 $task=$method.MakeGenericMethod($type).Invoke($null,@($op))
 $task.GetAwaiter().GetResult()
}
function Find-Radio {
 Wait-Radio ($radio::GetRadiosAsync()) ([System.Collections.Generic.IReadOnlyList[Windows.Devices.Radios.Radio]]) | Where-Object { $_.Kind.ToString() -eq $env:Y_KIND }
}
$devices=@(Find-Radio)
if(!$devices.Count){exit 3}
if($env:Y_STATE -eq 'Read'){$devices | ForEach-Object {$_.State.ToString()};exit 0}
if((Wait-Radio ($radio::RequestAccessAsync()) $access).ToString() -ne 'Allowed'){exit 4}
foreach($device in $devices){
 if((Wait-Radio ($device.SetStateAsync($env:Y_STATE)) $access).ToString() -ne 'Allowed'){exit 4}
}
Start-Sleep -Milliseconds 750
$after=@(Find-Radio)
if(!$after.Count -or @($after | Where-Object {$_.State.ToString() -ne $env:Y_STATE}).Count){exit 5}
exit 0

"""
CHAT=r"""
$discord=$env:Y_CHAT -eq 'Discord'
$who=$env:Y_WHO.Trim()
$body=$env:Y_BODY.Trim()
if(!$body -or !$who -or $body -match '[\x00-\x1f]' -or $who -match '[\x00-\x1f]'){exit 10}
function Exact([string]$name){
 return ($name.Trim().Normalize() -ieq $who.Normalize())
}
function Assert-App {
 if([YankiUI]::GetForegroundWindow() -ne $h){exit 7}
}
function Press-Key($key){
 Assert-App
 [Windows.Forms.SendKeys]::SendWait($key)
 Start-Sleep -Milliseconds 180
}
function Text-Of($el){
 try{return $el.GetCurrentPattern([Windows.Automation.ValuePattern]::Pattern).Current.Value.Trim()}catch{}
 try{return $el.GetCurrentPattern([Windows.Automation.TextPattern]::Pattern).DocumentRange.GetText(-1).Trim()}catch{}
 return $null
}
function Find-Search($root){
 Nodes $root Edit | Where-Object {$_.Current.Name -match 'Search|Ara|Sohbet bul' -and !$_.Current.IsOffscreen} | Select-Object -First 1
}
function Select-Item($item){
 Assert-App
 try{$item.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke();return}catch{}
 try{$item.SetFocus(); Start-Sleep -Milliseconds 200;if($item.Current.HasKeyboardFocus){Press-Key '{ENTER}';return}}catch{}
 exit 9
}
function Check-Box($box){
 if(!$box -or $box.Current.IsOffscreen){return $false}
 $label=$box.Current.Name.Trim()
 if($discord){
  $recipient=$label -replace '(?i)^(Message\s+@|@)','' -replace '(?i)\s+(kullanıcısına mesaj gönder|kişisine mesaj gönder|mesaj gönder)$',''
  return ($label -match '@' -and (Exact $recipient))
 }
 if($label -notmatch 'Type a message|Mesaj yaz|Bir mesaj|Mesaj gir'){return $false}
 $rect=$box.Current.BoundingRectangle
 foreach($n in (Nodes $root Button)){
  $pos=$n.Current.BoundingRectangle
  if($pos.IsEmpty -or $n.Current.IsOffscreen -or $pos.Left -lt ($rect.Left-160) -or $pos.Top -gt ($root.Current.BoundingRectangle.Top+145)){continue}
  if((Exact $n.Current.Name) -or ($n.Current.Name -match 'contact info|group info|kişi bilgileri|grup bilgileri' -and @(Nodes $n Text | Where-Object {Exact $_.Current.Name}).Count)){return $true}
 }
 foreach($n in (Nodes $root Text)){
  if(!(Exact $n.Current.Name)){continue}
  $pos=$n.Current.BoundingRectangle
  if(!$pos.IsEmpty -and !$n.Current.IsOffscreen -and $pos.Left -ge ($rect.Left-60) -and $pos.Top -lt ($root.Current.BoundingRectangle.Top+90)){return $true}
 }
 return $false
}
$app=if($discord){'Discord'}else{'WhatsApp*'}
$p=Get-Process $app -ErrorAction SilentlyContinue | Where-Object {$_.MainWindowHandle -ne 0} | Select-Object -First 1
if(!$p){
 $id=if($discord){'com.squirrel.Discord.Discord'}else{'5319275A.WhatsAppDesktop_cv1g1gvanyjgm!App'}
 Start-Process ('shell:AppsFolder\'+$id)
 Start-Sleep -Seconds 5
 $p=Get-Process $app -ErrorAction SilentlyContinue | Where-Object {$_.MainWindowHandle -ne 0} | Select-Object -First 1
}
if(!$p -and $discord){exit 3}
if($p){$h=$p.MainWindowHandle;Focus-Target $h;$root=Get-WindowRoot $h}
if($discord){
 $switch=Nodes $root Button | Where-Object {$_.Current.Name -match 'Find or start a conversation|Bir konuşma bul|Bir sohbet bul|Sohbet bul|Konuşma bul'} | Select-Object -First 1
 if($switch){Select-Item $switch}else{Press-Key '^k'}
 Start-Sleep -Milliseconds 450
 $search=$E::FocusedElement
 if($search.Current.ControlType -ne [Windows.Automation.ControlType]::ComboBox){exit 8}
 $query='@'+$who
}else{
 if($p){$search=Find-Search $root}
 if(!$search){
  Start-Process 'https://web.whatsapp.com/'
  for($i=0;$i -lt 15;$i++){
   Start-Sleep -Milliseconds 650
   $h=[YankiUI]::GetForegroundWindow()
   $browser=$E::FromHandle($h)
   $root=Nodes $browser Document | Where-Object {$_.Current.Name -match 'WhatsApp' -and !$_.Current.IsOffscreen} | Select-Object -First 1
   if(!$root){continue}
   try{$url=$root.GetCurrentPattern([Windows.Automation.ValuePattern]::Pattern).Current.Value}catch{continue}
   if($url -notmatch '^https://web\.whatsapp\.com/'){continue}
   $search=Find-Search $root
   if($search){break}
  }
 }
 if(!$search){exit 8}
 $query=$who
}
$search.SetFocus()
Start-Sleep -Milliseconds 170
if(!$search.Current.HasKeyboardFocus){exit 8}
Press-Key '^a'
if(!$search.Current.HasKeyboardFocus -or ![YankiUI]::TypeText($h,$query)){exit 7}
Start-Sleep -Milliseconds 1300
if((Text-Of $search) -ne $query){exit 8}
if($discord){
 $rows=@(Nodes $root ListItem | Where-Object {$_.Current.ClassName -match 'result_' -and !$_.Current.IsOffscreen})
}else{
 $rows=@(Nodes $root DataItem | Where-Object {!$_.Current.IsOffscreen -and $_.Current.BoundingRectangle.Left -lt ($search.Current.BoundingRectangle.Right)})
 if(!$rows.Count){$rows=@(Nodes $root ListItem | Where-Object {!$_.Current.IsOffscreen -and $_.Current.BoundingRectangle.Left -lt $search.Current.BoundingRectangle.Right})}
}
$hits=@()
foreach($row in $rows){
 $parts=@(Nodes $row Text | Where-Object {!$_.Current.IsOffscreen})
 if((Exact $row.Current.Name) -or ($parts.Count -and (Exact $parts[0].Current.Name)) -or ($discord -and @($parts | Where-Object {Exact ($_.Current.Name.TrimStart('@'))}).Count)){
  $hits+=$row
 }
}
if($hits.Count -ne 1){exit 9}
if(!$discord -and $env:Y_GROUP -eq '1' -and $hits[0].Current.Name -match '(^|, )(Contact|Kişi)(,|$)'){exit 9}
if($discord -and $rows.Count -eq 1 -and $search.Current.HasKeyboardFocus){Press-Key '{ENTER}'}else{Select-Item $hits[0]}
Start-Sleep -Milliseconds 950
Assert-App
$box=Nodes $root Edit | Where-Object {Check-Box $_} | Select-Object -First 1
if(!$box){exit 11}
$box.SetFocus()
Start-Sleep -Milliseconds 150
$before=Text-Of $box
if(!$box.Current.HasKeyboardFocus -or $null -eq $before -or $before.Length){exit 12}
if(![YankiUI]::TypeText($h,$body)){exit 7}
Start-Sleep -Milliseconds 450
if(!$box.Current.HasKeyboardFocus -or (Text-Of $box) -cne $body -or !(Check-Box $box)){exit 13}
Press-Key '{ENTER}'
Start-Sleep -Milliseconds 600
$after=Text-Of $box
if($null -ne $after -and !$after.Length){exit 0}
exit 14

"""
RECORD=r"""
function Button($win,$pattern){
 Nodes $win Button | Where-Object { $_.Current.Name -match $pattern -and $_.Current.IsEnabled } | Select-Object -First 1
}
function Invoke-One($button){
 if(!$button){exit 8}
 $button.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke()
}
$start=$env:Y_RECORD -eq 'start'
if($env:Y_APP -eq 'obs'){
 $p=Get-Process obs64,obs32 -ErrorAction SilentlyContinue | Select-Object -First 1
 $fresh=!$p
 if(!$p){
  if(!$start){exit 3}
  $path=$env:Y_OBS
  if(!(Test-Path -LiteralPath $path)){exit 4}
  Start-Process -FilePath $path -WorkingDirectory (Split-Path $path) -ArgumentList '--startrecording'
 }
 for($i=0;$i -lt 28;$i++){
  Start-Sleep -Milliseconds 500
  $p=Get-Process obs64,obs32 -ErrorAction SilentlyContinue | Where-Object {$_.MainWindowHandle -ne 0} | Select-Object -First 1
  if(!$p){continue}
  $win=$E::FromHandle($p.MainWindowHandle)
  $on=Button $win '^(Kaydı Başlat|Kayıt Başlat|Start Recording)$'
  $off=Button $win '^(Kaydı Durdur|Kayıt Durdur|Stop Recording)$'
  if(($start -and $off) -or (!$start -and $on)){exit 0}
  if(!$fresh -and !$sent -and ($on -or $off)){
    if($start){Invoke-One $on}else{Invoke-One $off}
    $sent=$true
  }
 }
 exit 5
}
function SnipWindow {
 foreach($p in (Get-Process SnippingTool,ScreenClippingHost -ErrorAction SilentlyContinue)){
  if($p.MainWindowHandle -ne 0){$E::FromHandle($p.MainWindowHandle)}
 }
}
if(!$start){
 foreach($w in (SnipWindow)){
  $b=Button $w '^(Stop recording|Stop|Durdur|Kaydı durdur|Kaydı sonlandır)(\s*\(.*\))?$'
  if($b){Invoke-One $b;exit 20}
 }
 exit 8
}
Add-Type -TypeDefinition @"
using System.Runtime.InteropServices;
public class RecordKeys {
 [DllImport("user32.dll")]public static extern void keybd_event(byte key,byte scan,uint flags,int extra);
 [DllImport("user32.dll")]public static extern bool SetCursorPos(int x,int y);
 [DllImport("user32.dll")]public static extern void mouse_event(uint flag,int x,int y,uint data,int extra);
}
"@
foreach($k in 91,16,82){[RecordKeys]::keybd_event($k,0,0,0)}
foreach($k in 82,16,91){[RecordKeys]::keybd_event($k,0,2,0)}
Start-Sleep -Milliseconds 1350
$fg=[YankiUI]::GetForegroundWindow()
$w=$E::FromHandle($fg)
$proc=Get-Process -Id $w.Current.ProcessId
if($proc.ProcessName -notin @('SnippingTool','ScreenClippingHost')){exit 8}
$r=[Windows.Forms.Screen]::PrimaryScreen.Bounds
if($w.Current.BoundingRectangle.Width -lt $r.Width*.88){exit 8}
$old=[Windows.Forms.Cursor]::Position
[void][RecordKeys]::SetCursorPos(2,2)
if([YankiUI]::GetForegroundWindow() -ne $fg){exit 8}
[RecordKeys]::mouse_event(2,0,0,0,0)
try{Start-Sleep -Milliseconds 110;[void][RecordKeys]::SetCursorPos(($r.Width-3),($r.Height-3));Start-Sleep -Milliseconds 180}
finally{[RecordKeys]::mouse_event(4,0,0,0,0);[Windows.Forms.Cursor]::Position=$old}
Start-Sleep -Milliseconds 700
foreach($win in (@($w)+@(SnipWindow))){
 $b=Button $win '^(Başlat|Kaydı başlat|Start|Start recording)(\s*\(.*\))?$'
 if($b){Invoke-One $b;exit 20}
}
exit 8

"""
