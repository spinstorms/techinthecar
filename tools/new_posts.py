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
        if W/H<1.25:   # a square or tall picture is shown whole, on its own edge colour, so nothing written on it is cut off
            n=round(H*k); c=im.crop((0,0,max(1,W//40),H)).resize((1,1),Image.BOX).getpixel((0,0)); b=Image.new('RGB',(n,H),c); b.paste(im,((n-W)//2,0)); im=b
        elif W/H>k: n=round(H*k); im=im.crop(((W-n)//2,0,(W-n)//2+n,H))
        else: n=round(W/k); im=im.crop((0,(H-n)//2,W,(H-n)//2+n))
        if im.width>w: im=im.resize((w,h),Image.LANCZOS)
        im.save(ROOT+urllib.parse.unquote(o),quality=66 if w<900 else 74,method=6)
    return o
NONE='/assets/apps/no-picture.png'   # the site's own logo on its colour, for a story that has no picture
def pic(p): return p.get('img') or NONE
def img(p,sizes='(max-width:700px) 100vw, 420px',eager=False,big=False):
    """one picture in two or three sizes, so it is sharp on every screen and light on a phone"""
    P=pic(p); a,b=size(P,640,360),size(P,1024,576); L=[f'{a} 640w',f'{b} 1024w']
    if big:
        c=f'{os.path.splitext(P)[0]}-c1280.webp'
        if not os.path.exists(ROOT+urllib.parse.unquote(c)) and Image.open(ROOT+urllib.parse.unquote(P)).width>=1280: size(P,1280,720)
        if os.path.exists(ROOT+urllib.parse.unquote(c)): L.append(f'{c} 1280w')
    return f'<img src="{b if big else a}" srcset="{", ".join(L)}" sizes="{sizes}" width="{1024 if big else 640}" height="{576 if big else 360}" alt="{E(p["title"])}" {"fetchpriority=high" if eager else "loading=lazy"} decoding="async">'
def day(p): d=datetime.datetime.fromisoformat(p['date']); return f'{d.day} {d:%b %Y}'
MAKES='alfa-romeo audi bentley bmw byd cadillac chevrolet citroen cupra dacia ferrari fiat fisker ford genesis honda hyundai jeep kia lamborghini leapmotor lucid mercedes mg mini nissan polestar porsche renault rivian seat smart tesla toyota vauxhall vw xpeng'.split()
CARS=set(MAKES)|set('automotive car-reviews cars-tech cars electric-cars hybrids hybrids-performance suv android-auto apple-carplay android-automotive infotainment-guides pick-ups trucks commercial-vehicles'.split())
def hue(p):
    """the subject, which picks the colour"""
    if p.get('travel') or 'stayodds' in p['cats']: return 'travel'
    return 'cars' if CARS&set(p['cats']) else 'tech'
VID='<svg class="vid" viewBox="0 0 20 20" width="20" height="20" role="img" aria-label="Video"><path d="M4 2.500v15L17.500 10z" fill="currentColor"/></svg>'
BAR=f'<span class="bar">{VID}Watch the video</span>'
def go(p): return VID+'Watch the video' if p.get('yt') else 'Read the story'
def limit(p,big=''): return f'<span class="limit {big}" role="img" aria-label="Score {p["score"]} out of 10">{p["score"]}</span>' if T and p.get('score') else ''
def meta(p,read=False): return f'<p class="meta">{VID if p.get("yt") else ""}<a class="cat" href="/category/{p["cat"][0]}/">{E(p["cat"][1])}</a><time datetime="{p["date"]}">{day(p)}</time>'+(f'<span>{p["read"]} min read</span>' if read and p['read']>1 else '')+'</p>'
S1,S2,S3,S4='(max-width:1000px) 100vw, 860px','(max-width:700px) 50vw, 420px','(max-width:700px) 100vw, 420px','(max-width:700px) 50vw, 300px'
def shot(p,sizes=S3,eager=False,big=False): return f'<a class="pic" href="{p["url"]}" tabindex="-1" aria-hidden="true">{img(p,sizes,eager,big)}</a>'
def head(p,h='h3'): return f'<{h}><a href="{p["url"]}">{E(p["title"])}</a></{h}>'
def card(p,h='h3',sizes=S3,big=False): return f'<article class="card {hue(p)}">{shot(p,sizes,False,big)}<div class="cap"><div>{head(p,h)}{meta(p)}</div>{limit(p)}</div></article>'
CARDS='<div class="cards list">'   # a list of stories: the first one is shown large (see the style sheet)
def cards(L): return CARDS+''.join(card(q,'h2',S1 if i==0 else S2) for i,q in enumerate(L))+'</div>'
def three(L): return f'<div class="cards three n{len(L)}">'+''.join(card(q) for q in L)+'</div>'
def trio(L,cls=''):
    if len(L)<3: return three(L)
    return f'<div class="trio {cls}">{card(L[0],sizes=S1,big=True)}<div class="two">'+''.join(card(q,sizes=S2) for q in L[1:3])+'</div></div>'
def bar(title,link='',more='',cls=''): return f'<div class="head"><h2 class="{cls}">{E(title)}</h2>'+(f'<a class="more" href="{link}">{more}</a>' if link else '')+'</div>'
def shorts(): 
    try: return json.load(open(ROOT+'/tools/shorts.json'))
    except FileNotFoundError: return []
def small(v): return f'<a class="yt tall" data-yt-id="{v["id"]}" href="https://www.youtube.com/shorts/{v["id"]}"><span class="up"><img src="{v["img"]}" width="360" height="640" alt="" loading="lazy" decoding="async"></span><b>{E(v["title"])}</b></a>'
def row(n=6):
    """the newest Shorts, with at least three from every channel"""
    L=shorts(); keep=[x for c in {v['from'] for v in L} for x in [v for v in L if v['from']==c][:3]]; keep+=[v for v in L if v not in keep][:max(0,n-len(keep))]
    keep=sorted(keep[:n],key=lambda v:v['date'],reverse=True); return '<div class="talls">'+''.join(map(small,keep))+'</div>' if keep else ''
PIP={1:[5],2:[1,9],3:[1,5,9],4:[1,3,7,9],5:[1,3,5,7,9],6:[1,3,4,6,7,9]}
def die(n,c=''): return f'<span class="die {c}" aria-hidden="true">'+''.join(f'<i style="grid-area:{(k-1)//3+1}/{(k-1)%3+1}"></i>' for k in PIP[n])+'</span>'
def roll(cls):
    """the dice: a surprise story, shown in place (assets/site.js picks one whose picture is not on the page yet)"""
    return f'<section class="roll {cls} google-anno-skip" aria-label="Roll the dice"><div class="w"><div class="stage" aria-live="polite"><div class="cubebox" aria-hidden="true"><div class="cube">'+''.join(die(n,f'f{n}') for n in range(1,7))+'</div></div></div><div class="rtxt"><h2 class="rt">Roll for a surprise story</h2><button class="btn" type="button" data-roll>Roll the dice</button></div></div></section>'
def mark(k,n,u): return f'<a href="{u}"'+(' target="_blank" rel="noopener"' if u!='/' else '')+f'><img src="/assets/apps/{k}.webp" width="64" height="64" alt="" loading="lazy"><b>{n}</b></a>'
def family():
    c=mark('tech-in-the-car','Tech in the Car','/' if T else 'https://techinthecar.com/'); i=mark('uncharted','The Uncharted Itinerary','https://uncharteditinerary.com/')
    return '<section class="family w" aria-label="Who we are"><p>'+('Partners in cars and travel' if T else 'Gazedice is from')+f'</p><div>{c if T else i}{i if T else c}</div></section>'
def advert(where): return f'<!-- advert place: {where} -->'   # nothing shows here until there is an advert unit to put in it
def home(posts):
    n=posts[0]; used={n['url']}
    def pick(ok,k=3):
        L=[p for p in posts if p['url'] not in used and ok(p)][:k]; used.update(p['url'] for p in L); return L
    has=lambda *c: lambda p: not p.get('travel') and bool(set(c)&set(p['cats']))
    if T:
        nxt=pick(lambda p:True,4)
        x=f'<h1 class="sr">Tech in the Car: car tech, CarPlay and electric car reviews</h1><section class="gantry"><div class="ahead">{shot(n,S1,True,True)}<h2><a href="{n["url"]}">{E(n["title"])}</a></h2><div class="act"><a class="btn" href="{n["url"]}">{go(n)}</a><time datetime="{n["date"]}">{day(n)}</time></div></div><div class="route"><i class="tip"></i><ol>'+''.join(f'<li>{shot(q,"170px")}{head(q)}</li>' for q in nxt)+'</ol><a class="all" href="/page/2/">All stories</a></div></section>'
        best=sorted([p for p in posts if p.get('score') and p['url'] not in used],key=lambda p:-float(p['score']))[:3]; used.update(p['url'] for p in best)
        sec=lambda h,b,c='': f'<section class="sec {c}"><div class="w">{h}{b}</div></section>' if b else ''
        if best: x+=sec(bar('Top scores','/category/car-reviews/','All reviews','sign white'),trio(best))
        x+=advert('front page, after Top scores')+sec(bar('Shorts','/shorts/','All Shorts','sign white'),row())
        k={m:sum(m in p['cats'] for p in posts) for m in MAKES}; top=sorted(sorted(MAKES,key=lambda m:-k[m])[:21],key=lambda m:C['categories'].get(m,m).lower())
        x+=sec(bar('Find your car',cls='sign white'),'<nav class="regs" aria-label="Car makes">'+''.join(f'<a href="/category/{m}/"><i></i><b>{E(C["categories"][m])}</b></a>' for m in top if k[m] and m in C['categories'])+'</nav>')
        ev=pick(has('electric-cars')); gd=pick(has('infotainment-guides','apple-carplay','android-auto')); ph=pick(lambda p:hue(p)=='tech')
        if ev: x+=sec(bar('Electric cars','/category/electric-cars/','All electric','sign'),trio(ev),'green')
        x+='<section class="sec"><div class="divert"><div><h2>Free guide to car technology</h2><p>CarPlay, Android Auto, charging and screens, explained.</p></div><a class="btn" href="/ebook/">Get the free eBook</a></div></section>'
        if gd: x+=sec(bar('Screens and CarPlay','/category/infotainment-guides/','All guides','sign'),trio(gd))
        if ph: x+=advert('front page, before Phones and gadgets')+sec(bar('Phones and gadgets','/category/android/','All gadgets','sign white'),three(ph))
        return x+family()
    tr=pick(lambda p:hue(p)=='travel'); te=pick(lambda p:hue(p)=='tech' and p['date'][:4]>=str(int(n['date'][:4])-1) or has('infotainment-guides','apple-carplay','android-auto')(p)); ca=pick(lambda p:hue(p)=='cars',7)
    def flood(c,t,link,more,b): return f'<section class="flood {c}"><div class="w">{bar(t,link,more,"word")}{b}</div></section>' if b else ''
    x=f'<h1 class="sr">Gazedice: the coolest tech, cars and travel</h1><section class="flood ice first{" long" if len(n["title"])>58 else ""}"><div class="w hx"><div><h2><a href="{n["url"]}">{E(n["title"])}</a></h2><a class="btn" href="{n["url"]}">{go(n)}</a></div>{shot(n,S1,True,True)}</div></section>'
    if tr: x+=flood('travel','Travel','/category/travel-hotels/','All travel',trio(tr))
    x+=roll('flood')
    if ca: x+=flood('cars','Cars','/category/cars-tech/','All cars',trio(ca[:3],'flip')+('<div class="cards four">'+''.join(card(q,sizes=S4) for q in ca[3:])+'</div>' if len(ca)==7 else ''))
    x+=flood('plain','Shorts','/shorts/','All Shorts',advert('front page, above Shorts')+row())
    if te: x+=flood('tech','Tech','/category/android/','All tech',trio(te))
    return x+'<div class="flood plain last">'+advert('front page, at the end')+family()+'</div>'
def like(p,posts):
    """three stories close to this one"""
    dull={'youtube','news','reviews','automotive','car-reviews','cars-tech','tech-in-the-car','tech'}; mine=set(p['cats'])-dull; other=[q for q in posts if q['url']!=p['url'] and bool(q.get('travel'))==bool(p.get('travel'))]
    L=sorted(other,key=lambda q:-len(mine&(set(q['cats'])-dull)))[:3]   # sorted keeps the newest first
    if len(L)<3: L+=[q for q in posts if q['url']!=p['url'] and q not in L][:3-len(L)]
    return L
def related(p,posts): return three(like(p,posts))
def latest(p,posts):
    """beside a Tech in the Car story: the newest ones, never one that is already under it"""
    no={p['url']}|{q['url'] for q in like(p,posts)}; return ''.join(f'<li>{shot(q,"150px")}{head(q)}</li>' for q in [q for q in posts if q['url'] not in no][:5])
def player(p):
    if not p.get('yt') and not p.get('img'): return ''
    if not p.get('yt'): return f'<figure class="hero">{img(p,S1,True,True)}</figure>'
    return f'<a class="yt hero" data-yt-id="{p["yt"]}" href="https://www.youtube.com/watch?v={p["yt"]}" aria-label="Play {E(p["title"])}">{img(p,S1,True,True)}{BAR}</a>'
def dress(b):
    """hotel scores become dice, and a long story gets a marked place for one advert between two of its parts"""
    def f(m):
        S=[(a.strip(),int(n)) for a,n in re.findall(r'([A-Za-z][A-Za-z &;]*?)\s*(\d)\s*/\s*5',m.group(1))]
        if len(S)<3 or not all(1<=n<=5 for _,n in S): return m.group(0)
        return f'<section class="scores" aria-label="Our scores"><p><b>{sum(n for _,n in S)}</b> out of {5*len(S)}</p><ul>'+''.join(f'<li>{die(n)}<span>{a}</span><span class="sr">{n} out of 5</span></li>' for a,n in S)+'</ul></section>'
    if not T: b=re.sub(r'<p[^>]*>\s*Our scores:([^<]*)</p>',f,b,flags=re.I)
    h=[m.start() for m in re.finditer(r'<h2 class="wp-block-heading">',b)]
    if T and len(h)>2 and 'advert place' not in b: k=h[len(h)//2]; b=b[:k]+advert('in the story, small screens')+b[k:]
    return b
def words(x): return len(re.sub(r'<[^>]+>',' ',x).split())
def look(p,body): return hue(p)+(' brief' if words(body)<110 else '')+(' long' if len(p['title'])>58 else '')
def layout(kind,title,meta='',lim='',film='',lede='',wrap='',new='',more=''):
    """the whole of a story page; ordinary pages use it too, without the extras"""
    lede=f'<p class="lede">{lede}</p>' if lede else ''
    if T: x=f'<article class="read {kind}"><header class="gantry solo google-anno-skip"><div><h1>{title}</h1>{meta}</div>{lim}</header><div class="cols w"><div class="tell2">{film}{lede}{wrap}</div>'+(f'<aside class="rail google-anno-skip">{advert("beside the story, wide screens")}<h2 class="sign white">Latest</h2><ol>{new}</ol></aside>' if new else '')+'</div></article>'
    else: x=f'<article class="read {kind}"><header class="flood first google-anno-skip"><div class="w hx"><div><h1>{title}</h1>{meta}</div>{film}</div></header><div class="cols w"><div class="tell2">{lede}{wrap}</div>{roll("side") if film else ""}</div></article>'
    if more: x+=advert('after the story')*(not T)+f'<section class="sec shelf google-anno-skip"><div class="w">{bar("More to watch","/page/2/","All stories","sign white" if T else "")}{more}</div></section>'+advert('after More to watch')*T
    return x
def band(title,kind='',extra='',id=''): return f'<header class="band {kind}{"" if T else " flood first"}"><div class="w"><h1{id}{" class=sign" if T else ""}>{title}</h1>{extra}</div></header>'
MAIN=re.compile(r'(<main[^>]*>)[\s\S]*?(</main>)')
def fill(f,x): t=rd(f); wr(f,MAIN.sub(lambda m:m.group(1)+x+m.group(2),t,count=1))
def lists(p,posts):
    """home page, the All stories pages and (for a new story p) its section pages"""
    fill('/index.html',home(posts))
    N=sorted(int(d) for d in os.listdir(ROOT+'/page') if d.isdigit()); q,r=divmod(len(posts),len(N)); at=0
    for i,n in enumerate(N):
        k=q+(i<r); part=posts[at:at+k]; at+=k; nav='<nav class="pages" aria-label="Pages">'+(f'<a href="{"/" if n==2 else f"/page/{n-1}/"}">{"Front page" if n==2 else "Newer"}</a>')+f'<span>Page {i+1} of {len(N)}</span>'+(f'<a href="/page/{n+1}/">Older</a>' if n<N[-1] else '')+'</nav>'
        fill(f'/page/{n}/index.html',band('All stories','ice')+'<div class="w">'+cards(part)+nav+'</div>')
    for c in (p['cats'] if p else []):
        f=f'/category/{c}/index.html'
        if os.path.exists(ROOT+f):
            t=rd(f)
            if CARDS in t and f'href="{p["url"]}"' not in t: wr(f,t.replace(CARDS,CARDS+card(p,'h2',S1),1))
def page(p,body,posts):
    body=dress(body)
    t=rd('/tools/story.html'); full=BASE+p['url']; pic=BASE+(p.get('img') or NONE)
    ld={"@context":"https://schema.org","@graph":[{"@type":"Article","headline":p['title'],"datePublished":p['date'],"dateModified":p['date'],"mainEntityOfPage":full,"image":pic,"author":{"@type":"Person","name":"Oliver"},"publisher":{"@type":"Organization","name":C['name'],"url":BASE+'/'}},{"@type":"VideoObject","name":p['title'],"description":p['excerpt'],"thumbnailUrl":pic,"uploadDate":p['date'],"embedUrl":"https://www.youtube.com/embed/"+(p.get('yt') or '')}]}
    if not p.get('yt'): ld["@graph"].pop()
    r={'TITLE':E(p['title']),'EXCERPT':E(p['excerpt']),'URL':full,'CANONICAL':p.get('canonical') or full,'PIC':pic,'DATE':p['date'],'READ':str(p['read']),'CATSLUG':p['cat'][0],'CAT':E(p['cat'][1]),'HUE':look(p,body),'LIMIT':limit(p,'huge'),'LATEST':latest(p,posts),'META':meta(p,True),'LD':json.dumps(ld,ensure_ascii=False).replace('</','<\\/'),'HERO':player(p),'BODY':body,'RELATED':related(p,posts),'YT':p.get('yt') or '','SOURCE':p.get('source',''),'SOURCENAME':'The Uncharted Itinerary' if p.get('travel') else 'Tech in the Car','SOURCELINE':'Luxury hotel reviews and travel films.' if p.get('travel') else 'Read full 8K car reviews, EV guides, and infotainment walkthroughs.','SHAREURL':urllib.parse.quote(full,safe=''),'SHARETITLE':urllib.parse.quote(p['title'],safe=''),'SHAREPIC':urllib.parse.quote(pic,safe='')}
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
    page(p,body,posts); posts.insert(0,p); posts.sort(key=lambda x:x['date'],reverse=True); lists(p,posts); print('added',p['date'][:10],title); return p
def search(posts): json.dump([{'u':p['url'],'t':p['title'],'e':short(p['excerpt'],40),'d':p['date'][:10],'i':size(pic(p),640,360),'c':p['cat'][1],'h':hue(p),'v':1 if p.get('yt') else 0,**({'s':p['score']} if T and p.get('score') else {})} for p in posts],open(ROOT+'/search.json','w'),ensure_ascii=False,separators=(',',':'))
def outputs(posts):
    search(posts)
    m=rd('/sitemap.xml'); add=''.join(f'<url><loc>{BASE}{p["url"]}</loc><lastmod>{p["date"][:10]}</lastmod></url>\n' for p in posts if f'{BASE}{p["url"]}<' not in m); m=m.replace('</urlset>',add+'</urlset>'); wr('/sitemap.xml',m); wr('/wp-sitemap.xml',m)
    f=rd('/feed.xml'); i=f.find('<item>'); new=''.join(f'<item><title>{E(p["title"])}</title><link>{BASE}{p["url"]}</link><pubDate>{datetime.datetime.fromisoformat(p["date"]).strftime("%a, %d %b %Y %H:%M:%S %z")}</pubDate><guid isPermaLink="true">{BASE}{p["url"]}</guid><description>{E(p["excerpt"])}</description></item>\n' for p in posts[:10] if p.get('yt') and p['url'] not in f)
    if new: f=f[:i]+new+f[i:]; L=[x.end() for x in re.finditer('</item>',f)]; f=f[:L[19]]+f[L[-1]:] if len(L)>20 else f; wr('/feed.xml',f); wr('/feed/index.html',f)
def shortspage():
    n=len(shorts()); k=min((6,7,8,5),key=lambda c:-n%c)   # as many across as fills the last row best
    return band('Shorts','ice')+f'<div class="w"><div class="talls" style="--n:{k}">'+''.join(map(small,shorts()))+'</div></div>'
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
    if os.path.exists(ROOT+'/shorts/index.html'): fill('/shorts/index.html',shortspage())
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
