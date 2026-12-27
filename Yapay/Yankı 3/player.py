import subprocess,base64,os
from urllib.parse import quote
SCRIPT=r"""
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$e=[Windows.Automation.AutomationElement]
$scope=[Windows.Automation.TreeScope]::Descendants
$buttons=[Windows.Automation.PropertyCondition]::new($e::ControlTypeProperty,[Windows.Automation.ControlType]::Button)
$documents=[Windows.Automation.PropertyCondition]::new($e::ControlTypeProperty,[Windows.Automation.ControlType]::Document)
function NormalizeSong([string]$s){
 return (($s.ToLowerInvariant().Replace('ı','i').Replace('İ','i').Normalize([Text.NormalizationForm]::FormD) -replace '\p{Mn}','') -replace '[^a-z0-9]+',' ').Trim()
}
$q=NormalizeSong $env:VOICE_TRACK
for($attempt=0;$attempt -lt 14;$attempt++){
 Start-Sleep -Milliseconds 600
 foreach($proc in (Get-Process Spotify -ErrorAction SilentlyContinue)){
  if($proc.MainWindowHandle -eq 0){continue}
  try{
   $win=$e::FromHandle($proc.MainWindowHandle)
   $doc=$win.FindFirst($scope,$documents)
   if(!$doc -or !(NormalizeSong $doc.Current.Name).Contains($q)){continue}
   foreach($b in $doc.FindAll($scope,$buttons)){
    $s=NormalizeSong $b.Current.Name
    if($s -notmatch '^(cal|play|oynat) (.+)$'){continue}
    $song=$Matches[2]
    if(!$song -or $song.Length -lt 2){continue}
    $words=$q.Split(' ')
    $hit=@($words | Where-Object {(" "+$song+" ").Contains(" "+$_+" ")})
    if($hit.Count -lt 1 -or ($hit.Count -lt $words.Count -and !(" "+$q+" ").Contains(" "+$song+" "))){continue}
    $act=$b.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern)
    if($env:YANKI_TEST -eq '1'){exit 0}
    $act.Invoke()
    for($j=0;$j -lt 6;$j++){
      Start-Sleep -Milliseconds 500
      $proc.Refresh()
      $title=NormalizeSong $proc.MainWindowTitle
      if($title.Contains($song) -and ($win.FindAll($scope,$buttons) | Where-Object {$_.Current.Name -match '^(Duraklat|Pause)$'})){exit 0}
    }
    exit 2
   }
  }catch{continue}
 }
}
exit 1"""
def play(q,test=False):
    if not test:
        try:os.startfile('spotify:search:'+quote(q,safe=''))
        except OSError:
            os.startfile('https://open.spotify.com/search/'+quote(q))
            return 'Masaüstü Spotify bulunamadı. Web aramasından parçayı seç.'
    try:
        r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-EncodedCommand',base64.b64encode(SCRIPT.encode('utf-16le')).decode()],env=dict(os.environ,VOICE_TRACK=q,YANKI_TEST=str(int(test))),creationflags=subprocess.CREATE_NO_WINDOW,timeout=22,capture_output=True)
        if test:return r.returncode
        if r.returncode==0:return 'Spotify çalıyor · '+q
        if r.returncode==2:return 'Çal düğmesine basıldı. Oynatma doğrulanamadı.'
    except (OSError,subprocess.TimeoutExpired):pass
    return 'Spotify’da eşleşen Çal düğmesi bulunamadı. Parçayı sonuçlardan seç.'

