#!/usr/bin/env python3
"""Adds each new full-length YouTube video to the website as a story (Shorts become a row of tall pictures on the home page).
Runs by itself from .github/workflows/new-videos.yml. No key needed: the story is the video's own description.
If a GEMINI_API_KEY secret is added, the story is written up as a full article instead."""
import re,os,sys,json,html,io,time,urllib.request,urllib.parse,datetime
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); C=json.load(open(ROOT+'/tools/site.json')); T=C['host']=='techinthecar.com'
E=lambda x: html.escape(x or '',quote=True); BASE='https://'+C['host']
def rd(p): return open(ROOT+p,encoding='utf-8').read()
def wr(p,t): os.makedirs(os.path.dirname(ROOT+p),exist_ok=True); open(ROOT+p,'w',encoding='utf-8').write(t)
def get(u,n=4):
    for i in range(n):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read()
        except Exception as e:
            if i==n-1: raise
            time.sleep(4*(i+1))
def short(x,n): w=x.split(); return ' '.join(w[:n])+('…' if len(w)>n else '')
def opening(x,n=210):
    """whole sentences, never cut in the middle"""
    o=''
    for y in re.split(r'(?<=[.!?])\s+',x):
        if o and len(o)+len(y)>n: break
        o=(o+' '+y).strip()
        if len(o)>=90: break
    return o if len(o)<=n+60 else short(o,32)
slug=lambda x: re.sub(r'-+','-',re.sub(r'[^a-z0-9]+','-',x.lower().replace("'",'').replace('’','').replace('&','and'))).strip('-')
# ---------- how every list, card and home page looks (shared by both websites) ----------
def size(src,w,h):
    """a light copy of a picture at the size it is shown, never blown up"""
    b,e=os.path.splitext(src); o=f'{b}-c{w}.webp'
    if not os.path.exists(ROOT+urllib.parse.unquote(o)):
        im=Image.open(ROOT+urllib.parse.unquote(src)).convert('RGB'); k=w/h; W,H=im.size
        if W/H>k: n=round(H*k); im=im.crop(((W-n)//2,0,(W-n)//2+n,H))
        else: n=round(W/k); im=im.crop((0,(H-n)//2,W,(H-n)//2+n))
        if im.width>w: im=im.resize((w,h),Image.LANCZOS)
        im.save(ROOT+urllib.parse.unquote(o),quality=66 if w<900 else 74,method=6)
    return o
def img(p,w,eager=False): return f'<img src="{size(p["img"],w,w*9//16)}" width="{w}" height="{w*9//16}" alt="{E(p["title"])}" {chr(102)+"etchpriority=high" if eager else "loading=lazy"} decoding="async">'
def day(p): d=datetime.datetime.fromisoformat(p['date']); return f'{d.day} {d:%b %Y}'
def hue(p): return 'travel' if p.get('travel') else 'cars'
PLAY='<span class="play" aria-hidden="true"></span>'
def meta(p,read=False): return f'<p class="meta"><a class="cat" href="/category/{p["cat"][0]}/">{E(p["cat"][1])}</a><time datetime="{p["date"]}">{day(p)}</time>'+(f'<span>{p["read"]} min read</span>' if read and p['read']>1 else '')+(f'<b class="score">{p["score"]}/10</b>' if p.get('score') else '')+'</p>'
def shot(p,w,eager=False):
    return f'<a class="pic" href="{p["url"]}" tabindex="-1" aria-hidden="true">{img(p,w,eager)}{PLAY if p.get("yt") else ""}</a>'
def card(p,h='h3'): return f'<article class="card {hue(p)}">{shot(p,640)}<{h}><a href="{p["url"]}">{E(p["title"])}</a></{h}>{meta(p)}</article>'
def lead(p):
    go='Watch the video' if p.get('yt') else 'Read the story'
    return f'<section class="lead {hue(p)}">{shot(p,1024,True)}<div class="say"><p class="new">Newest</p><h2><a href="{p["url"]}">{E(p["title"])}</a></h2>{meta(p)}<a class="btn" href="{p["url"]}">{go}</a></div></section>'
def shelf(title,link,items,cls=''):
    if not items: return ''
    return f'<section class="shelf {cls}"><div class="head"><h2>{E(title)}</h2><a href="{link}">See all</a></div><div class="cards n{len(items)}">'+''.join(card(p) for p in items)+'</div></section>'
def shorts(): 
    try: return json.load(open(ROOT+'/tools/shorts.json'))
    except FileNotFoundError: return []
def small(v): return f'<a class="yt tall" data-yt-id="{v["id"]}" href="https://www.youtube.com/shorts/{v["id"]}"><span class="up"><img src="{v["img"]}" width="360" height="640" alt="" loading="lazy" decoding="async">{PLAY}</span><b>{E(v["title"])}</b></a>'
def row(n=12):
    """the newest Shorts, with at least three from every channel"""
    L=shorts(); keep=[x for c in {v['from'] for v in L} for x in [v for v in L if v['from']==c][:3]]; keep+=[v for v in L if v not in keep][:max(0,n-len(keep))]
    n=n if len(L)>=n else len(L)//6*6 or len(L); keep=keep[:n]   # whole rows only
    keep.sort(key=lambda v:v['date'],reverse=True); return f'<section class="shelf shorts"><div class="head"><h2>Shorts</h2><a href="/shorts/">See all</a></div><div class="talls">{"".join(map(small,keep[:n]))}</div></section>' if keep else ''
MAKES='alfa-romeo audi bentley bmw byd cadillac chevrolet citroen cupra dacia ferrari fiat fisker ford genesis honda hyundai jeep kia lamborghini leapmotor lucid mercedes mg mini nissan polestar porsche renault rivian seat smart tesla toyota vauxhall vw xpeng'.split()
def pips(n):
    at={1:[(12,12)],2:[(7,7),(17,17)],3:[(6.5,6.5),(12,12),(17.5,17.5)],5:[(6.5,6.5),(17.5,6.5),(12,12),(6.5,17.5),(17.5,17.5)]}[n]
    return '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="1" y="1" width="22" height="22" rx="6" fill="#fff"/>'+''.join(f'<circle cx="{x}" cy="{y}" r="2.3" fill="currentColor"/>' for x,y in at)+'</svg>'
FIRST=7 if T else 6   # the newest stories already on the home page; /page/2/ carries on from there
def mark(k,n,u): return f'<a href="{u}"'+(' target="_blank" rel="noopener"' if u!='/' else '')+f'><img src="/assets/apps/{k}.webp" width="56" height="56" alt=""><b>{n}</b></a>'
def family():
    c=mark('tech-in-the-car','Tech in the Car','/' if T else 'https://techinthecar.com/'); i=mark('uncharted','The Uncharted Itinerary','https://uncharteditinerary.com/')
    return f'<section class="family" aria-label="Who we are"><p>'+('Partners in cars and travel' if T else 'Gazedice is from')+f'</p><div>{c if T else i}<span aria-hidden="true">{"&times;" if T else "+"}</span>{i if T else c}</div></section>'
def home(posts):
    used={p['url'] for p in posts[:FIRST]}
    def pick(cats,n=3):
        L=[p for p in posts if p['url'] not in used and (p.get('travel') if cats=='travel' else (not p.get('travel') and set(cats)&set(p['cats'])))][:n]; used.update(p['url'] for p in L); return L
    if T:
        n={m:sum(m in p['cats'] for p in posts) for m in MAKES}; top=sorted(sorted(MAKES,key=lambda m:-n[m])[:21],key=lambda m:C['categories'].get(m,m).lower())
        plates=''.join(f'<a href="/category/{m}/">{E(C["categories"][m])}</a>' for m in top if n[m] and m in C['categories'])
        x='<h1 class="sr">Tech in the Car: car tech, CarPlay and electric car reviews</h1>'+lead(posts[0])+family()+shelf('Latest','/page/2/',posts[1:FIRST])+row()
        x+=f'<section class="shelf plates"><div class="head"><h2>Find your car</h2></div><nav aria-label="Car makes">{plates}</nav></section>'
        x+=shelf('Infotainment guides','/category/infotainment-guides/',pick(['infotainment-guides']))+shelf('Electric cars','/category/electric-cars/',pick(['electric-cars']))
        x+='<section class="promo"><h2>Free guide to car technology</h2><p>CarPlay, Android Auto, charging and screens, explained.</p><a class="btn" href="/ebook/">Get the free eBook</a></section>'
        return x+shelf('CarPlay and Android Auto','/category/android-auto/',pick(['android-auto','apple-carplay']))+shelf('Phones and gadgets','/category/android/',pick(['android','iphone','apple','samsung']))
    side=''.join(card(p) for p in posts[1:3])
    x='<h1 class="sr">Gazedice: the coolest tech, cars and travel</h1><div class="front">'+lead(posts[0])+f'<div class="side">{side}</div></div>'
    tile=lambda c,n,t,u: f'<a class="tile {c}" href="{u}">{pips(n)}<b>{t}</b></a>'
    x+='<nav class="dice" aria-label="Pick a subject">'+tile('cars',1,'Cars','/category/cars-tech/')+tile('travel',2,'Travel','/category/travel-hotels/')+tile('tech',3,'Tech','/category/android/')+f'<button class="tile roll" type="button" data-roll>{pips(5)}<b>Roll the dice</b></button></nav>'+family()
    x+=shelf('Latest','/page/2/',posts[3:FIRST])+row()+shelf('Travel and hotels','/category/travel-hotels/',pick('travel'),'travel')
    return x+shelf('Cars','/category/cars-tech/',pick(['cars-tech','car-reviews']),'cars')+shelf('Electric cars','/category/electric-cars/',pick(['electric-cars']),'cars')+shelf('Phones and gadgets','/category/android/',pick(['android','mobile','apple','iphone','samsung']),'tech')
def related(p,posts):
    dull={'youtube','news','reviews','automotive','car-reviews','cars-tech','tech-in-the-car','tech'}; mine=set(p['cats'])-dull; other=[q for q in posts if q['url']!=p['url'] and bool(q.get('travel'))==bool(p.get('travel'))]
    L=sorted(other,key=lambda q:-len(mine&(set(q['cats'])-dull)))[:3]   # sorted keeps the newest first
    if len(L)<3: L+=[q for q in posts if q['url']!=p['url'] and q not in L][:3-len(L)]
    return ''.join(card(q) for q in L)
def player(p):
    if not p.get('yt'): return f'<figure class="hero">{img(p,1024,True)}</figure>'
    return f'<a class="yt hero" data-yt-id="{p["yt"]}" href="https://www.youtube.com/watch?v={p["yt"]}" aria-label="Play {E(p["title"])}">{img(p,1024,True)}{PLAY}</a>'
MAIN=re.compile(r'(<main[^>]*>)[\s\S]*?(</main>)')
def fill(f,x): t=rd(f); wr(f,MAIN.sub(lambda m:m.group(1)+x+m.group(2),t,count=1))
def lists(p,posts):
    """home page, the older-stories pages and (for a new story p) its section pages"""
    fill('/index.html',home(posts))
    N=sorted(int(d) for d in os.listdir(ROOT+'/page') if d.isdigit()); rest=posts[FIRST:]; per=max(12,-(-len(rest)//len(N)))
    for i,n in enumerate(N):
        part=rest[i*per:(i+1)*per]; nav='<nav class="pages" aria-label="Pages">'+(f'<a href="{"/" if n==2 else f"/page/{n-1}/"}">Newer</a>')+f'<span>Page {n} of {N[-1]}</span>'+(f'<a href="/page/{n+1}/">Older</a>' if n<N[-1] else '')+'</nav>'
        fill(f'/page/{n}/index.html','<header class="band"><h1>All stories</h1></header><div class="cards">'+''.join(card(q,'h2') for q in part)+'</div>'+nav)
    for c in (p['cats'] if p else []):
        f=f'/category/{c}/index.html'
        if os.path.exists(ROOT+f):
            t=rd(f)
            if '<div class="cards">' in t and f'href="{p["url"]}"' not in t: wr(f,t.replace('<div class="cards">','<div class="cards">'+card(p,'h2'),1))
def page(p,body,more):
    t=rd('/tools/story.html'); full=BASE+p['url']; pic=BASE+p['img']
    ld={"@context":"https://schema.org","@graph":[{"@type":"Article","headline":p['title'],"datePublished":p['date'],"dateModified":p['date'],"mainEntityOfPage":full,"image":pic,"author":{"@type":"Person","name":"Oliver"},"publisher":{"@type":"Organization","name":C['name'],"url":BASE+'/'}},{"@type":"VideoObject","name":p['title'],"description":p['excerpt'],"thumbnailUrl":pic,"uploadDate":p['date'],"embedUrl":"https://www.youtube.com/embed/"+p['yt']}]}
    r={'TITLE':E(p['title']),'EXCERPT':E(p['excerpt']),'URL':full,'CANONICAL':p.get('canonical') or full,'PIC':pic,'DATE':p['date'],'READ':str(p['read']),'CATSLUG':p['cat'][0],'CAT':E(p['cat'][1]),'HUE':hue(p),'META':meta(p,True),'LD':json.dumps(ld,ensure_ascii=False).replace('</','<\\/'),'HERO':player(p),'BODY':body,'RELATED':more,'YT':p['yt'],'SOURCE':p.get('source',''),'SOURCENAME':'The Uncharted Itinerary' if p.get('travel') else 'Tech in the Car','SOURCELINE':'Luxury hotel reviews and travel films.' if p.get('travel') else 'Read full 8K car reviews, EV guides, and infotainment walkthroughs.','SHAREURL':urllib.parse.quote(full,safe=''),'SHARETITLE':urllib.parse.quote(p['title'],safe=''),'SHAREPIC':urllib.parse.quote(pic,safe='')}
    wr(p['url']+'index.html',re.sub(r'\{\{([A-Z]+)\}\}',lambda m:r[m.group(1)],t))
def tidy(desc):
    keep=[]
    desc=re.split(r'\n[\s]*[─━—_=*\-]{5,}',desc)[0]   # below a dividing line it is only links
    for para in re.split(r'\n\s*\n',desc):
        lines=[]
        for l in para.split('\n'):
            l=l.strip()
            if re.search(r'https?://|www\.|subscribe|follow me|affiliate|sponsor.*link|^#|#\w+\s+#|@\w+|^\d{1,2}:\d\d|business enquir|join this channel|discount code|chapters?:?$|timestamps?:?$',l,re.I): continue
            l=re.sub(r'\s*#\w+','',l); l=re.sub('[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D]','',l).strip()
            if l.endswith(':') or (l.isupper() and len(l)<80): continue   # a label for a link, or a heading with nothing under it
            if l: lines.append(l)
        x=' '.join(lines)
        if len(x)>25 or (keep and len(x)>25): keep.append(x)
    return keep[:8]
def written(title,desc,travel):
    key=os.environ.get('GEMINI_API_KEY','').strip()
    if not key: return None
    ask=f'''You are the editor of {C["name"]}. Turn this YouTube video description into an original 400 to 600 word article in plain British English. Only state facts supported by the source; never invent numbers, prices or opinions. Return ONLY JSON: {{"headline": "max 78 characters", "excerpt": "130 to 155 characters", "intro": "2 to 3 sentences", "highlights": ["4 short facts"], "sections": [{{"heading": "", "paragraphs": ["", ""]}}, {{"heading": "", "paragraphs": ["", ""]}}], "takeaway": "one closing paragraph"}}
Title: {title}
Source: {desc[:5000]}'''
    for m in ('gemini-3.8-flash','gemini-flash-latest'):
        try:
            q=urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent',data=json.dumps({'contents':[{'parts':[{'text':ask}]}],'generationConfig':{'responseMimeType':'application/json','maxOutputTokens':4096}}).encode(),headers={'Content-Type':'application/json','x-goog-api-key':key})
            d=json.loads(urllib.request.urlopen(q,timeout=90).read()); a=json.loads(''.join(x.get('text','') for x in d['candidates'][0]['content']['parts'] if not x.get('thought')))
            if a.get('headline') and a.get('sections'): return a
        except Exception as e: print('AI writing not used:',type(e).__name__)
    return None
def add(v,posts):
    travel=v['travel']; a=written(v['title'],v['desc'],travel); paras=tidy(v['desc']) or [v['title']]
    title=a['headline'] if a else v['title']; P=lambda x:f'<p class="wp-block-paragraph">{E(x)}</p>'
    if a:
        box=('titc-summary-box','Key Takeaways','The Verdict') if T else ('gazedice-highlights'+(' is-travel' if travel else ''),'Gazedice Highlights','The Gazedice Take')
        body=P(a.get('intro',''))+f'<div class="{box[0]}"><h2>{box[1]}</h2><ul>'+''.join(f'<li>{E(x)}</li>' for x in a.get('highlights',[]))+'</ul></div>'
        for s in a['sections']: body+=f'<h2 class="wp-block-heading">{E(s.get("heading"))}</h2>'+''.join(P(x) for x in s.get('paragraphs',[]))
        if a.get('takeaway'): body+=f'<h2 class="wp-block-heading">{box[2]}</h2>'+P(a['takeaway'])
        ex=a.get('excerpt') or opening(paras[0])
    else: body=P(paras[0])+''.join(P(x) for x in paras[1:]); ex=opening(' '.join(paras))
    d=datetime.datetime.fromisoformat(v['date']); f=f'/wp-content/uploads/{d:%Y/%m}/{v["id"]}.jpg'; os.makedirs(os.path.dirname(ROOT+f),exist_ok=True)
    for q in ('maxresdefault','sddefault','hqdefault'):
        try: raw=get(f'https://i.ytimg.com/vi/{v["id"]}/{q}.jpg',2); Image.open(io.BytesIO(raw)).load(); open(ROOT+f,'wb').write(raw); break
        except Exception: pass
    else: raise SystemExit('no picture for '+v['id'])
    hay=(v['title']+' '+' '.join(paras)).lower(); cats=[]
    for sl,name in C['categories'].items():
        if len(name)>2 and re.search(r'(?<![a-z0-9])'+re.escape(name.lower())+r'(?![a-z0-9])',v['title'].lower()): cats.append(sl)
    if not travel and re.search(r'\b(ev|electric|kwh)\b',hay) and 'electric-cars' in C['categories']: cats.append('electric-cars')
    main=['travel-hotels','luxury-hotels'] if travel else (['car-reviews','youtube'] if T else ['car-reviews','cars-tech'])
    cats=list(dict.fromkeys([c for c in main+cats if c in C['categories']])); first=next(c for c in main if c in C['categories'])
    if not travel and T and re.search('infotainment|guide|how to',v['title'],re.I) and 'infotainment-guides' in C['categories']: cats.append('infotainment-guides'); first='infotainment-guides'
    u='/'+slug(title)[:90].strip('-')+'/'
    if os.path.exists(ROOT+u): u=u[:-1]+'-'+v['id'].lower().strip('-_')+'/'
    words=len(re.sub('<[^>]+>',' ',body).split())
    p={'url':u,'title':title,'excerpt':ex,'date':v['date'],'img':f,'cat':[first,C['categories'][first]],'cats':cats,'read':max(1,round(words/220)),'yt':v['id'],'travel':travel}
    if not T:
        p['source']=('https://www.youtube.com/watch?v='+v['id']) if travel or not v.get('page') else v['page']
        if not a and v.get('page'): p['canonical']=v['page']
    page(p,body,related(p,posts)); posts.insert(0,p); posts.sort(key=lambda x:x['date'],reverse=True); lists(p,posts); print('added',p['date'][:10],title); return p
def search(posts): json.dump([{'u':p['url'],'t':p['title'],'e':short(p['excerpt'],40),'d':p['date'][:10],'i':size(p['img'],640,360),'c':p['cat'][1],'h':hue(p),'v':1 if p.get('yt') else 0} for p in posts],open(ROOT+'/search.json','w'),ensure_ascii=False,separators=(',',':'))
def outputs(posts):
    search(posts)
    m=rd('/sitemap.xml'); add=''.join(f'<url><loc>{BASE}{p["url"]}</loc><lastmod>{p["date"][:10]}</lastmod></url>\n' for p in posts if f'{BASE}{p["url"]}<' not in m); m=m.replace('</urlset>',add+'</urlset>'); wr('/sitemap.xml',m); wr('/wp-sitemap.xml',m)
    f=rd('/feed.xml'); i=f.find('<item>'); new=''.join(f'<item><title>{E(p["title"])}</title><link>{BASE}{p["url"]}</link><pubDate>{datetime.datetime.fromisoformat(p["date"]).strftime("%a, %d %b %Y %H:%M:%S %z")}</pubDate><guid isPermaLink="true">{BASE}{p["url"]}</guid><description>{E(p["excerpt"])}</description></item>\n' for p in posts[:10] if p.get('yt') and p['url'] not in f)
    if new: f=f[:i]+new+f[i:]; L=[x.end() for x in re.finditer('</item>',f)]; f=f[:L[19]]+f[L[-1]:] if len(L)>20 else f; wr('/feed.xml',f); wr('/feed/index.html',f)
def add_shorts(S):
    """Shorts have no story of their own: a tall picture on the home page and on /shorts/ that plays when tapped"""
    L=shorts(); have={v['id'] for v in L}; new=[v for v in S if v['id'] not in have]
    for v in new:
        f=f'/wp-content/uploads/shorts/{v["id"]}.webp'; os.makedirs(ROOT+'/wp-content/uploads/shorts',exist_ok=True)
        for q in ('oardefault','oar2','maxresdefault','hqdefault'):
            try: im=Image.open(io.BytesIO(get(f'https://i.ytimg.com/vi/{v["id"]}/{q}.jpg',2))).convert('RGB'); break
            except Exception: im=None
        if not im: continue
        w,h=im.size; k=min(w,h*9/16); im.crop((round((w-k)/2),round((h-k*16/9)/2),round((w+k)/2),round((h+k*16/9)/2))).resize((360,640),Image.LANCZOS).save(ROOT+f,quality=66,method=6)
        t=re.sub('[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D]','',re.sub(r'#\w+','',v['title'])); v['title']=re.sub(r'\s+',' ',t).strip() or 'Short'; v['img']=f; L.append(v); print('added Short',v['date'][:10],v['title'][:60])
    if not new: return False
    L.sort(key=lambda v:v['date'],reverse=True); json.dump(L[:120],open(ROOT+'/tools/shorts.json','w'),ensure_ascii=False,indent=0)
    if os.path.exists(ROOT+'/shorts/index.html'): fill('/shorts/index.html','<header class="band"><h1>Shorts</h1></header><div class="talls">'+''.join(map(small,shorts()))+'</div>')
    return True
def main():
    posts=json.load(open(ROOT+'/tools/posts.json')); done={p.get('yt') for p in posts}|set(C.get('skip',[])); V=[]; S=[]; bad=0
    pages={}
    if not T:
        try: pages={x['yt']:'https://techinthecar.com'+x['url'] for x in json.loads(get('https://techinthecar.com/tools/posts.json')) if x.get('yt')}
        except Exception: pass
    for ch in C['channels']:
        try: x=get('https://www.youtube.com/feeds/videos.xml?channel_id='+ch['id'],5).decode()
        except Exception as e: print('YouTube did not answer for',ch['id'],e); bad+=1; continue
        for e in re.findall(r'<entry>.*?</entry>',x,re.S):
            g=lambda r:(html.unescape(m.group(1)) if (m:=re.search(r,e,re.S)) else ''); i=g(r'<yt:videoId>(.*?)<')
            if '/shorts/' in g(r'rel="alternate" href="([^"]+)') or re.search(r'#shorts?\b',g('<title>(.*?)</title>'),re.I): S.append({'id':i,'title':g('<title>(.*?)</title>'),'date':g('<published>(.*?)<'),'from':ch['id']}); continue
            if i in done or g('<published>(.*?)<')<C['since']: continue
            V.append({'id':i,'title':g('<title>(.*?)</title>'),'desc':g('<media:description>(.*?)</media:description>'),'date':g('<published>(.*?)<'),'travel':ch['travel'],'page':pages.get(i)})
    more=add_shorts(S)
    for v in sorted(V,key=lambda v:v['date']): add(v,posts)
    if V: outputs(posts); json.dump(posts,open(ROOT+'/tools/posts.json','w'),ensure_ascii=False,indent=0)
    elif more: fill('/index.html',home(posts))
    else: print('nothing new')
    if bad==len(C['channels']): sys.exit('YouTube could not be reached')
if __name__=='__main__': main()
