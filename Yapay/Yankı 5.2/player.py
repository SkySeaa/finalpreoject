import json
from difflib import SequenceMatcher
import subprocess,base64,os,re
from urllib.parse import quote
from assist import clean

def split_song(q):
    q=re.sub(r'(?i)\btama impala\b','Tame Impala',q).strip(' .,')
    q=re.sub(r"(?i)\b(?:grubu|sanatçısı)(?:['’]?nun|nın)\s+", "’nın ",q)
    q=re.sub(r"\s+[-–—]\s+", "’nın ",q,count=1)
    parts=re.split(r"(?i)(?:['’]|\s)(?:n?[ıiuü]n)\s+",q,maxsplit=1)
    artist,title=parts if len(parts)==2 else ('',q)
    if not artist:
        m=re.match(r'(?i)^(tame impala|manga)\s+(.+)$',q)
        if m:artist,title=m.groups()
    if not artist and re.search(r"(?i)['’](?:dan|den|tan|ten)\s+",q):
        artist,title=re.split(r"(?i)['’](?:dan|den|tan|ten)\s+",q,maxsplit=1)
    if clean(artist)=='manga' and re.fullmatch(r'alisirim gozleri[ mn]i kapama\w*',clean(title)):
        title='Alışırım Gözlerimi Kapamaya'
    return re.sub(r'(?i)\s+grubu$','',artist.strip()),title.strip()

# İngilizce başlıkların Türkçe ses tanımada sık görülen karşılıkları.
SOUNDS={'the':'','da':'','all':'ol','old':'ol','my':'may','you':'yu',
        'your':'yor','love':'lav','night':'nayt','way':'wey','ways':'wey',
        'day':'dey','days':'dey','new':'nu','life':'layf','time':'taym',
        'me':'mi','we':'vi','light':'layt','baby':'beybi'}

def sound_key(text):
    return ''.join(SOUNDS.get(word,word) for word in clean(text).split())

def similarity(query,title):
    if clean(query)==clean(title):return 1.0
    left,right=sound_key(query),sound_key(title)
    if min(len(left),len(right))<4:return 0
    phonetic=SequenceMatcher(None,left,right).ratio()
    spelling=SequenceMatcher(None,clean(query),clean(title)).ratio()
    return max(spelling,0.8*phonetic+0.2*spelling)

def choose(artist,title,rows):
    scores={}
    for row in rows:
        song=clean(row['title'])
        artists=[clean(item) for item in row['artists']]
        if not song or not artists:continue
        if artist and clean(artist) not in artists:continue
        if not artist:
            if clean(title) in [song]+[v for a in artists for v in (a+' '+song,song+' '+a)]:
                return row
            continue
        score=similarity(title,song)
        if score==1:return row
        if score>=.65:scores.setdefault(song,(score,row))
    ranked=sorted(scores.values(),key=lambda pair:pair[0],reverse=True)
    if ranked and (len(ranked)==1 or ranked[0][0]-ranked[1][0]>=.065):
        return ranked[0][1]

SCRIPT=r"""
$ErrorActionPreference='Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$e=[Windows.Automation.AutomationElement]
$scope=[Windows.Automation.TreeScope]::Descendants
function FindItems($root,$type){
 $cond=[Windows.Automation.PropertyCondition]::new($e::ControlTypeProperty,[Windows.Automation.ControlType]::$type)
 $root.FindAll($scope,$cond)
}
function NormSong([string]$s){
 return (($s.ToLowerInvariant().Replace('ı','i').Replace('İ','i').Normalize([Text.NormalizationForm]::FormD) -replace '\p{Mn}','') -replace '[^a-z0-9]+',' ').Trim()
}
$q=NormSong $env:Y_TITLE
$a=NormSong $env:Y_ARTIST
$wanted=NormSong $env:Y_SEARCH
[Console]::OutputEncoding=[Text.Encoding]::UTF8
$scan=$env:Y_SCAN -eq '1'
$found=@{}

function SameArtist([string]$name,[string[]]$links){
 if(!$name){return $true}
 foreach($item in $links){
  if($item -eq $name){return $true}
 }
 return $false
}
$seen=$false
$invoked=$false
for($attempt=0;$attempt -lt 23;$attempt++){
 Start-Sleep -Milliseconds 650
 foreach($proc in (Get-Process Spotify -ErrorAction SilentlyContinue)){
  if($proc.MainWindowHandle -eq 0){continue}
  try{
   $win=$e::FromHandle($proc.MainWindowHandle)
   $doc=FindItems $win Group | Where-Object {
      $label=NormSong $_.Current.Name
      $label -eq $wanted -or $label.StartsWith("$wanted ara ") -or $label.StartsWith("$wanted search ") -or $label -eq "$wanted spotify"
   } | Select-Object -First 1
   if(!$doc){continue}
   if(!$seen -and $scan){Start-Sleep -Milliseconds 450}
   $seen=$true
   foreach($row in (FindItems $doc DataItem)){
    $song=NormSong $row.Current.Name
    if(!$song -or $row.Current.BoundingRectangle.Height -gt 135){continue}
    if($scan){
     if($found.ContainsKey($song) -or $row.Current.BoundingRectangle.Height -lt 30){continue}
     $refs=@(FindItems $row Hyperlink | ForEach-Object {$_.Current.Name})
     if($refs.Count -lt 2 -or (NormSong $refs[0]) -ne $song){continue}
     $by=$refs[1..($refs.Count-1)]
     if(!(SameArtist $a @($by | ForEach-Object {NormSong $_}))){continue}
     $found[$song]=@{title=$row.Current.Name;artists=@($by)}
     continue
    }
    $performer=$a
    if($song -ne $q){
     if($a){continue}
     if($q.EndsWith(" $song")){$performer=$q.Substring(0,$q.Length-$song.Length-1)}
     elseif($q.StartsWith("$song ")){$performer=$q.Substring($song.Length+1)}
     else{continue}
    }
    $links=@(FindItems $row Hyperlink | ForEach-Object {NormSong $_.Current.Name})
    if($links.Count -lt 2 -or $links[0] -ne $song){continue}
    $artists=$links[1..($links.Count-1)]
    if(!(SameArtist $performer $artists)){continue}
    foreach($b in (FindItems $row Button)){
     $action=NormSong $b.Current.Name
     if($action -notin @('cal','play','oynat',"cal $song","play $song","oynat $song")){continue}
     if(!$b.Current.IsEnabled){continue}
     $act=$b.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern)
     if($env:Y_TEST -eq '1'){exit 0}
     $invoked=$true
     try{
      $act.Invoke()
      for($j=0;$j -lt 16;$j++){
       Start-Sleep -Milliseconds 450
       $proc.Refresh()
       $now=NormSong $proc.MainWindowTitle
       if(!$now.EndsWith(" $song")){continue}
       $playing=$now.Substring(0,$now.Length-$song.Length-1)
       if($performer -and !(" "+$playing+" ").Contains(" "+$performer+" ")){continue}
       if(FindItems $win Button | Where-Object {$_.Current.Name -match '^(Duraklat|Pause)$'}){exit 0}
      }
     }catch{exit 2}
     exit 2
    }
   }
   if($scan -and $found.Count){
    [Console]::WriteLine((ConvertTo-Json -InputObject @($found.Values) -Compress -Depth 4))
    exit 0
   }
  }catch{if($invoked){exit 2};continue}
 }
}
if(!$seen){exit 3}
exit 4"""
def run_spotify(query,artist,title,scan=False,test=False):
    env=dict(os.environ,Y_TITLE=title,Y_ARTIST=artist,Y_SEARCH=query,
             Y_SCAN=str(int(scan)),Y_TEST=str(int(test)))
    encoded=base64.b64encode(SCRIPT.encode('utf-16le')).decode()
    return subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-EncodedCommand',encoded],
                          env=env,creationflags=subprocess.CREATE_NO_WINDOW,
                          timeout=31,capture_output=True)

def play(q,test=False):
    artist,title=split_song(q)
    if not clean(title):return 'Şarkı adını söyle.'
    query=' '.join((artist,title)).strip()
    if not test:
        try:os.startfile('spotify:search:'+quote(query,safe=''))
        except OSError:
            os.startfile('https://open.spotify.com/search/'+quote(query))
            return 'Masaüstü Spotify bulunamadı. Web aramasından parçayı seç.'
    try:
        if artist:
            results=run_spotify(query,artist,title,scan=True)
            if results.returncode:
                if test:return results.returncode
                return 'Spotify’da sanatçı doğrulanamadı · '+artist
            rows=json.loads(results.stdout.decode('utf-8-sig'))
            selected=choose(artist,title,rows)
            if not selected:
                if test:return 4
                return 'Eşleşme belirsiz. Şarkı adını tekrar söyle · '+title
            title=selected['title']
        r=run_spotify(query,artist,title,test=test)
        if test:return r.returncode
        if r.returncode==0:return 'Spotify çalıyor · '+' – '.join(filter(None,(artist,title)))
        if r.returncode==2:return 'Seçilen parçanın oynatıldığı doğrulanamadı.'
        if r.returncode==3:return 'Spotify sonucu yüklenemedi. Pencereyi açıp yeniden dene.'
        if r.returncode==4:return 'Eşleşme bulunamadı · '+query
    except subprocess.TimeoutExpired:return 'Spotify yanıt vermedi. Oynatma durumunu kontrol et.'
    except (OSError,ValueError):return 'Spotify sonuçları okunamadı.'
    return 'Şarkı ve sanatçı doğrulanamadı.'
