import json,re,datetime,urllib.request
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor

UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36'
def fetch(path,payload=None):
    request=urllib.request.Request('https://www.youtube.com/'+path,headers={'User-Agent':UA,'Content-Type':'application/json','Accept-Language':'tr-TR'},data=json.dumps(payload).encode() if payload else None)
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

from assist import clean
from difflib import SequenceMatcher
from urllib.parse import unquote
def channel_name(t):
    prefix=re.split(r'\b(?:en )?(?:ilk|eski|son|yeni) video',clean(t))[0]
    prefix=re.sub(r'\b(?:you ?tube(?:dan|da|tan|ta)?|dan|da|tan|ta|bana|lutfen|ac|oynat|kanal\w*|attigi|atmıs|yukledigi|paylastigi|yayinladigi|isimli|adli|nin|in|nun|un)\b',' ',prefix)
    return ' '.join(prefix.split())

def elraenn(name):
    flat=clean(name).replace(' ','')
    return bool(re.fullmatch(r'(?:eldrin|elr[aeiy]+n+|elren|elran|eylul|elreyin|elrayin|elreyn|elrayn|elrein|elrenk)(?:nin|in|un)?',flat))

def transcript(result):
    options=[r['transcript'].strip() for r in result.get('alternative',[]) if r.get('transcript')] if isinstance(result,dict) else []
    if not options:raise ValueError('Söylediğini anlayamadım. Tekrar dene.')
    best=options[0]
    if re.search(r'\b(?:ilk|son|yeni|eski) video',clean(best)):
        for phrase in options:
            if elraenn(channel_name(phrase)):
                return 'Elraenn '+re.search(r'\b(?:en )?(?:ilk|son|yeni|eski) video.*',clean(best))[0]
    return best

def channel_id(name):
    if elraenn(name):return 'UC51-ljNFrvY5ZmV0C_61XcA'
    alias=clean(name).replace(' ','')
    if not alias:raise ValueError()
    html=fetch('results?search_query='+quote(name)+'&sp=EgIQAg%3D%3D&hl=tr')
    d=json.JSONDecoder().raw_decode(html.split('var ytInitialData = ',1)[1])[0]
    sections=d['contents']['twoColumnSearchResultsRenderer']['primaryContents']['sectionListRenderer']['contents']
    scores={}
    for section in sections:
        for item in section.get('itemSectionRenderer',{}).get('contents',[]):
            r=item.get('channelRenderer')
            if not r:continue
            title=r['title'].get('simpleText','')
            handle=unquote(r['navigationEndpoint']['commandMetadata']['webCommandMetadata']['url'])
            for candidate in (title,handle):
                key=clean(candidate).replace(' ','')
                score=SequenceMatcher(None,alias,key).ratio()
                if alias in (key+'in',key+'nin',key+'un',key+'nun'):score=.99
                scores[r['channelId']]=max(score,scores.get(r['channelId'],0))
    rank=sorted(scores,key=scores.get,reverse=True)
    if not rank or scores[rank[0]]<.81 or (scores[rank[0]]<.99 and len(rank)>1 and scores[rank[0]]-scores[rank[1]]<.06):raise ValueError()
    return rank[0]

def resolve(alias,first):
    cid=channel_id(alias)
    path='channel/'+cid+'/videos?hl=tr'
    html=fetch(path)
    d=json.JSONDecoder().raw_decode(html.split('var ytInitialData = ',1)[1])[0]
    meta=d['metadata']['channelMetadataRenderer']
    if meta['externalId']!=cid:raise ValueError()
    tabs=d['contents']['twoColumnBrowseResultsRenderer']['tabs']
    tab=next(i['tabRenderer'] for i in tabs if i.get('tabRenderer',{}).get('selected'))
    grid=tab['content']['richGridRenderer']
    content=grid['contents']
    chips=grid.get('header',{}).get('chipBarViewModel',{}).get('chips',[])
    if first and chips:
        chip=next(x['chipViewModel'] for x in chips if clean(x['chipViewModel']['text']) in ('oldest','en eski','ilk yuklenenler'))
        token=chip['tapCommand']['innertubeCommand']['continuationCommand']['token']
        version=re.search(r'"INNERTUBE_CLIENT_VERSION":"([^"]+)"',html)[1]
        content=json.loads(fetch('youtubei/v1/browse',{'context':{'client':{'clientName':'WEB','clientVersion':version,'hl':'tr'}},'continuation':token}))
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


