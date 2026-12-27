import json,re,datetime,urllib.request
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor

UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36'
def fetch(path,payload=None):
    request=urllib.request.Request('https://www.youtube.com/'+path,headers={'User-Agent':UA,'Content-Type':'application/json','Accept-Language':'en-US'},data=json.dumps(payload).encode() if payload else None)
    with urllib.request.urlopen(request,timeout=9) as response:return response.read(6000000).decode('utf8','replace')

def rows(obj):
    if isinstance(obj,list):
        for x in obj:yield from rows(x)
    elif isinstance(obj,dict):
        if 'richItemRenderer' in obj:yield obj['richItemRenderer']['content']
        else:
            for x in obj.values():yield from rows(x)

def published(item):
    code,title=item
    try:
        html=fetch('watch?v='+code)
        date=re.search(r'"publishDate":\s*"([^"]+)"',html) or re.search(r'itemprop="datePublished" content="([^"]+)"',html)
        if date:return datetime.datetime.fromisoformat(date[1]).astimezone(),code,title
    except (ValueError,OSError):pass

def resolve(alias,first):
    known=alias in ('eldrin','elrean','elraen','elraenn','elreann','elran','elraennin','elreanin','elraenin')
    path=('channel/UC51-ljNFrvY5ZmV0C_61XcA' if known else '@'+quote(alias))+'/videos?hl=en'
    html=fetch(path)
    d=json.JSONDecoder().raw_decode(html.split('var ytInitialData = ',1)[1])[0]
    meta=d['metadata']['channelMetadataRenderer']
    if known and meta['externalId']!='UC51-ljNFrvY5ZmV0C_61XcA':raise ValueError()
    tabs=d['contents']['twoColumnBrowseResultsRenderer']['tabs']
    tab=next(i['tabRenderer'] for i in tabs if i.get('tabRenderer',{}).get('selected'))
    grid=tab['content']['richGridRenderer']
    content=grid['contents']
    chips=grid.get('header',{}).get('chipBarViewModel',{}).get('chips',[])
    if first and chips:
        chip=next(x['chipViewModel'] for x in chips if x['chipViewModel']['text']=='Oldest')
        token=chip['tapCommand']['innertubeCommand']['continuationCommand']['token']
        version=re.search(r'"INNERTUBE_CLIENT_VERSION":"([^"]+)"',html)[1]
        content=json.loads(fetch('youtubei/v1/browse',{'context':{'client':{'clientName':'WEB','clientVersion':version,'hl':'en'}},'continuation':token}))
    candidates=[]
    for obj in rows(content):
        if 'upcomingEventData' in str(obj) or 'BADGE_STYLE_TYPE_LIVE_NOW' in str(obj):continue
        v=obj.get('lockupViewModel',{})
        code=v.get('contentId') or obj.get('videoRenderer',{}).get('videoId','')
        if re.fullmatch(r'[\w-]{11}',code):
            title=v.get('metadata',{}).get('lockupMetadataViewModel',{}).get('title',{}).get('content','')
            candidates.append((code,title))
        if len(candidates)==3 and chips:break
    if not candidates:raise ValueError()
    if first and not chips:candidates=candidates[::-1][:3]
    with ThreadPoolExecutor(3) as pool:dates=list(pool.map(published,candidates[:3]))
    now=datetime.datetime.now().astimezone()
    available=[x for x in dates if x and x[0]<=now]
    if available and dates[0]:
        dt,code,title=(min if first else max)(available,key=lambda x:x[0])
        return code,meta['title']+' · '+dt.strftime('%d.%m.%Y')+' · '+title
    if dates[0]:raise ValueError()
    return candidates[0][0],meta['title']+' · YouTube sıralaması · '+candidates[0][1]

