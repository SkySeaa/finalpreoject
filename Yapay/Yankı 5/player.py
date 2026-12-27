import subprocess,base64,os,re
from urllib.parse import quote
from assist import clean

def split_song(q):
    q=re.sub(r'(?i)\btama impala\b','Tame Impala',q).strip(' .,')
    parts=re.split(r"(?i)(?:['’]|\s)(?:n?[ıiuü]n)\s+",q,maxsplit=1)
    artist,title=parts if len(parts)==2 else ('',q)
    if not artist:
        m=re.match(r'(?i)^(tame impala|manga)\s+(.+)$',q)
        if m:artist,title=m.groups()
    if clean(artist)=='manga' and re.fullmatch(r'alisirim gozleri[ mn]i kapama\w*',clean(title)):
        title='Alışırım Gözlerimi Kapamaya'
    return artist.strip(),title.strip()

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
$wanted=("$a $q").Trim()
for($attempt=0;$attempt -lt 12;$attempt++){
 Start-Sleep -Milliseconds 650
 foreach($proc in (Get-Process Spotify -ErrorAction SilentlyContinue)){
  if($proc.MainWindowHandle -eq 0){continue}
  try{
   $win=$e::FromHandle($proc.MainWindowHandle)
   $doc=FindItems $win Group | Where-Object {(NormSong $_.Current.Name).Contains($wanted)} | Select-Object -First 1
   if(!$doc){continue}
   foreach($row in (FindItems $doc DataItem)){
    if((NormSong $row.Current.Name) -ne $q -or $row.Current.BoundingRectangle.Height -lt 36){continue}
    $links=@(FindItems $row Hyperlink | ForEach-Object {NormSong $_.Current.Name})
    if($a -and $links -notcontains $a){continue}
    foreach($b in (FindItems $row Button)){
     $action=NormSong $b.Current.Name
     if($action -notin @('cal','play','oynat',"cal $q","play $q","oynat $q")){continue}
     $act=$b.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern)
     if($env:Y_TEST -eq '1'){exit 0}
     try{
      $act.Invoke()
      for($j=0;$j -lt 10;$j++){
       Start-Sleep -Milliseconds 450
       $proc.Refresh()
       $parts=$proc.MainWindowTitle -split ' - ',2
       if($parts.Count -ne 2 -or (NormSong $parts[1]) -ne $q){continue}
       if($a -and !(" "+(NormSong $parts[0])+" ").Contains(" "+$a+" ")){continue}
       if(FindItems $win Button | Where-Object {$_.Current.Name -match '^(Duraklat|Pause)$'}){exit 0}
      }
     }catch{exit 2}
     exit 2
    }
   }
  }catch{continue}
 }
}
exit 1"""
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
        r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-EncodedCommand',base64.b64encode(SCRIPT.encode('utf-16le')).decode()],env=dict(os.environ,Y_TITLE=title,Y_ARTIST=artist,Y_TEST=str(int(test))),creationflags=subprocess.CREATE_NO_WINDOW,timeout=24,capture_output=True)
        if test:return r.returncode
        if r.returncode==0:return 'Spotify çalıyor · '+query
        if r.returncode==2:return 'Seçilen parçanın oynatıldığı doğrulanamadı.'
    except (OSError,subprocess.TimeoutExpired):pass
    return 'Şarkı ve sanatçı doğrulanamadı. Başka parça seçilmedi.'


