#!/usr/bin/env python3
"""Adds each new full-length YouTube video to the website as a story (Shorts are left out).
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
def size(src,w,h):
    b,e=os.path.splitext(src); o=f'{b}-{w}x{h}.webp'
    if not os.path.exists(ROOT+urllib.parse.unquote(o)):
        im=Image.open(ROOT+urllib.parse.unquote(src)).convert('RGB'); r=max(w/im.width,h/im.height); im=im.resize((max(w,round(im.width*r)),max(h,round(im.height*r))),Image.LANCZOS)
        x,y=(im.width-w)//2,(im.height-h)//2; im.crop((x,y,x+w,y+h)).save(ROOT+urllib.parse.unquote(o),quality=80,method=5)
    return o
def img(p,w,h,cls,extra='loading="lazy"'): return f'<img width="{w}" height="{h}" src="{size(p["img"],w,h)}" class="{cls}" alt="{E(p["title"])}" {extra} decoding="async" />'
def short(x,n): w=x.split(); return ' '.join(w[:n])+('…' if len(w)>n else '')
def day(p,f): d=datetime.datetime.fromisoformat(p['date']); return d.strftime(f).replace(' 0',' ')
def opening(x,n=210):
    """whole sentences, never cut in the middle"""
    o=''
    for y in re.split(r'(?<=[.!?])\s+',x):
        if o and len(o)+len(y)>n: break
        o=(o+' '+y).strip()
        if len(o)>=90: break
    return o if len(o)<=n+60 else short(o,32)
slug=lambda x: re.sub(r'-+','-',re.sub(r'[^a-z0-9]+','-',x.lower().replace("'",'').replace('’','').replace('&','and'))).strip('-')
# ---------- the same boxes the two designs use ----------
def story(p,kind,h):
    big=kind=='row'
    cat=f'<a class="story-cat" href="/category/{p["cat"][0]}/">{E(p["cat"][1])}</a>' if big else ''
    dek=f'<p class="story-dek">{E(short(p["excerpt"],24))}</p>' if big else ''
    pic=img(p,640,360,'attachment-titc-card') if big else img(p,150,150,'attachment-thumbnail')
    return f'<article class="story story--{kind}"><a class="story-thumb" href="{p["url"]}" tabindex="-1" aria-hidden="true">{pic}</a><div class="story-body">{cat}<{h} class="story-title"><a href="{p["url"]}">{E(p["title"])}</a></{h}>{dek}<div class="story-meta"><span class="byline-name">Oliver</span><time datetime="{p["date"]}">{day(p,"%b %d, %Y")}</time></div></div></article>'
def lead(p): return f'<article class="lead-story"><a class="lead-media" href="{p["url"]}" tabindex="-1" aria-hidden="true">{img(p,780,439,"attachment-large",chr(102)+"etchpriority=\"high\" loading=\"eager\"")}</a><div class="lead-body"><a class="story-cat" href="/category/{p["cat"][0]}/">{E(p["cat"][1])}</a><h2 class="lead-title"><a href="{p["url"]}">{E(p["title"])}</a></h2><p class="lead-dek">{E(short(p["excerpt"],34))}</p><div class="story-meta"><span class="byline-name">Oliver</span><time datetime="{p["date"]}">{day(p,"%b %d, %Y")}</time><span>{p["read"]} min read</span></div></div></article>'
def feeditem(p): return f'<article class="feed-item"><div class="feed-meta"><span class="feed-dot" aria-hidden="true"></span>{day(p,"%b %d")}</div><div class="feed-row"><div><h3 class="feed-title"><a href="{p["url"]}">{E(p["title"])}</a></h3><p class="feed-dek">{E(short(p["excerpt"],16))}</p></div><a class="feed-thumb" href="{p["url"]}" tabindex="-1" aria-hidden="true">{img(p,150,150,"attachment-thumbnail")}</a></div></article>'
def hue(p): return 'travel' if p.get('travel') else 'cars'
def card(p,label=None,h='h3'): return f'<article class="post-card {"is-travel" if p.get("travel") else ""}"><a class="card-thumb" href="{p["url"]}">{img(p,640,360,"attachment-gz-card")}</a><div class="card-body"><span class="badge-{hue(p)}">{E(label or p["cat"][1])}</span><{h} class="card-title"><a href="{p["url"]}">{E(p["title"])}</a></{h}><p class="card-excerpt">{E(short(p["excerpt"],20))}</p><div class="card-footer"><time datetime="{p["date"]}">{day(p,"%B %d, %Y")}</time><span>{p["read"]} min read</span></div></div></article>'
def cover(p): return f'<article class="cover-hero"><a class="cover-media" href="{p["url"]}">{img(p,1024,576,"attachment-large",chr(102)+"etchpriority=\"high\" loading=\"eager\"")}</a><div class="cover-body"><div class="meta-row"><span class="badge-{hue(p)}">{E(p["cat"][1])}</span><span class="source-tag">via {"Uncharted Itinerary" if p.get("travel") else "Tech in the Car"}</span><time datetime="{p["date"]}">{day(p,"%B %d, %Y")}</time></div><h1 class="cover-title"><a href="{p["url"]}">{E(p["title"])}</a></h1><p class="cover-deck">{E(short(p["excerpt"],34))}</p><div style="display:flex;flex-wrap:wrap;gap:10px;"><a class="btn btn-gold" href="{p["url"]}">Read Feature &rarr;</a></div></div></article>'
def dispatch(p,n): return f'<article class="dispatch-item"><span class="dispatch-num {"is-travel" if p.get("travel") else ""}">{n:02d}</span><div><span class="dispatch-meta" style="color:var(--{hue(p)});font-weight:800;text-transform:uppercase;">{E(p["cat"][1])}</span><h3 class="dispatch-title"><a href="{p["url"]}">{E(p["title"])}</a></h3><span class="dispatch-meta">{day(p,"%b %d, %Y")}</span></div><a class="dispatch-thumb" href="{p["url"]}">{img(p,150,150,"attachment-thumbnail")}</a></article>'
ART=lambda c: re.compile(r'<article class="'+c+r'[^"]*"[\s\S]*?</article>')
def refill(t,rx,new):
    it=iter(new); return rx.sub(lambda m: next(it,m.group(0)),t)
def prepend(t,opening,box): 
    i=t.find(opening); assert i>=0,('missing',opening); i+=len(opening); return t[:i]+'\n'+box+t[i:]
def swap_first(t,start,box):
    """puts box first in the grid after `start` and drops the grid's last one, so the row stays full"""
    i=t.index(start); g=t.index('<div class="post-grid">',i)+len('<div class="post-grid">'); e=t.find('</section>',g); e=e if e>0 else len(t); part=t[g:e]; L=[m for m in ART('post-card').finditer(part)]
    if L: part=part[:L[-1].start()]+part[L[-1].end():]
    return t[:g]+'\n'+box+part+t[e:]
def lists(p,posts):
    """home page, page 2 and the category pages"""
    home=rd('/index.html'); order=posts
    if T:
        n4=len(ART('story story--compact').findall(home)); n8=len(ART('feed-item').findall(home))
        home=refill(home,ART('lead-story'),[lead(order[0])]); home=refill(home,ART('story story--compact'),[story(x,'compact','h3') for x in order[1:1+n4]]); home=refill(home,ART('feed-item'),[feeditem(x) for x in order[1+n4:1+n4+n8]])
        off=order[1+n4+n8:2+n4+n8]
    else:
        home=refill(home,ART('cover-hero'),[cover(order[0])]); home=refill(home,ART('dispatch-item'),[dispatch(x,i+1) for i,x in enumerate(order[1:6])])
        home=swap_first(home,'class="hub-travel"' if p.get('travel') else 'class="hub-cars"',card(p,'Travel & Hotels' if p.get('travel') else 'Cars & Tech'))
        if '>More From Gazedice<' in home and len(order)>6 and order[6]['url'] not in home[home.index('>More From Gazedice<'):]: home=swap_first(home,'>More From Gazedice<',card(order[6]))
        off=[]
    if not T: home=re.sub(r'(<a class="ribbon-link" href=")[^"]*(">)[\s\S]*?(</a>)',lambda m:m.group(1)+order[0]['url']+m.group(2)+E(order[0]['title'])+' &rarr;'+m.group(3),home,count=1)
    wr('/index.html',home)
    river='<div class="river">' if T else '<div class="post-grid">'
    if off and os.path.exists(ROOT+'/page/2/index.html'):
        t=rd('/page/2/index.html')
        if off[0]['url']+'"' not in t: wr('/page/2/index.html',prepend(t,river,story(off[0],'row','h2')))
    for c in p['cats']:
        f=f'/category/{c}/index.html'
        if os.path.exists(ROOT+f):
            t=rd(f)
            if river in t and f'href="{p["url"]}"' not in t: wr(f,prepend(t,river,story(p,'row','h2') if T else card(p,h='h2')))
def page(p,body,related):
    t=rd('/tools/story.html'); full=BASE+p['url']; pic=BASE+p['img']
    ld={"@context":"https://schema.org","@graph":[{"@type":"Article","headline":p['title'],"datePublished":p['date'],"dateModified":p['date'],"mainEntityOfPage":full,"image":pic,"author":{"@type":"Person","name":"Oliver"},"publisher":{"@type":"Organization","name":C['name'],"url":BASE+'/'}},{"@type":"VideoObject","name":p['title'],"description":p['excerpt'],"thumbnailUrl":pic,"uploadDate":p['date'],"embedUrl":"https://www.youtube.com/embed/"+p['yt']}]}
    r={'TITLE':E(p['title']),'EXCERPT':E(p['excerpt']),'URL':full,'CANONICAL':p.get('canonical') or full,'PIC':pic,'DATE':p['date'],'DAY':day(p,'%b %d, %Y' if T else '%B %d, %Y'),'READ':str(p['read']),'CATSLUG':p['cat'][0],'CAT':E(p['cat'][1]),'HUE':hue(p),'LD':json.dumps(ld,ensure_ascii=False).replace('</','<\\/'),'HERO':img(p,780,439,'attachment-large',chr(102)+'etchpriority="high" loading="eager"') if T else '','BODY':body,'RELATED':related,'YT':p['yt'],'SOURCE':p.get('source',''),'SOURCENAME':'The Uncharted Itinerary' if p.get('travel') else 'Tech in the Car','SOURCELINE':'Luxury hotel reviews and travel films.' if p.get('travel') else 'Read full 8K car reviews, EV guides, and infotainment walkthroughs.','SHAREURL':urllib.parse.quote(full,safe=''),'SHARETITLE':urllib.parse.quote(p['title'],safe=''),'SHAREPIC':urllib.parse.quote(pic,safe='')}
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
def video_box(yt,title):
    if T: return f'<div class="titc-yt-facade" data-yt-id="{yt}" role="button" tabindex="0" aria-label="{E(title)}"><img src="https://i.ytimg.com/vi/{yt}/hqdefault.jpg" alt="{E(title)}" loading="lazy" decoding="async" /><button type="button" class="titc-yt-play" aria-label="Play {E(title)}"><svg width="26" height="26" viewBox="0 0 24 24" fill="#fff" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg></button></div>'
    if 0: return f'<div style="position:relative;padding-bottom:56.25%;height:0;overflow:hidden;border-radius:12px;margin:24px 0;background:#000;"><iframe src="https://www.youtube-nocookie.com/embed/{yt}?rel=0" title="{E(title)}" loading="lazy" style="position:absolute;top:0;left:0;width:100%;height:100%;border:0;" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe></div>'
    return f'<div class="gz-yt-facade" data-yt-id="{yt}" role="button" tabindex="0" aria-label="{E(title)}"><img src="https://i.ytimg.com/vi/{yt}/hqdefault.jpg" alt="{E(title)}" loading="lazy" decoding="async" /><button type="button" class="gz-yt-play" aria-label="Play {E(title)}"><svg width="26" height="26" viewBox="0 0 24 24" fill="#fff" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg></button></div>'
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
        body=P(a.get('intro',''))+video_box(v['id'],title)+f'<div class="{box[0]}"><h2>{box[1]}</h2><ul>'+''.join(f'<li>{E(x)}</li>' for x in a.get('highlights',[]))+'</ul></div>'
        for s in a['sections']: body+=f'<h2 class="wp-block-heading">{E(s.get("heading"))}</h2>'+''.join(P(x) for x in s.get('paragraphs',[]))
        if a.get('takeaway'): body+=f'<h2 class="wp-block-heading">{box[2]}</h2>'+P(a['takeaway'])
        ex=a.get('excerpt') or opening(paras[0])
    else: body=P(paras[0])+video_box(v['id'],title)+''.join(P(x) for x in paras[1:]); ex=opening(' '.join(paras))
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
    rel=''.join(story(x,'lead','h3').replace('attachment-thumbnail','attachment-titc-card') if 0 else (story(x,'row','h3') if T else card(x)) for x in posts[:3]); 
    if T: rel=rel.replace('story--row','story--lead')
    page(p,body,rel); posts.insert(0,p); posts.sort(key=lambda x:x['date'],reverse=True); lists(p,posts); print('added',p['date'][:10],title); return p
def outputs(posts):
    s=json.load(open(ROOT+'/search.json')); have={x['u'] for x in s}; s=[{'u':p['url'],'t':p['title'],'e':p['excerpt'],'d':p['date'][:10],'i':size(p['img'],640,360),'c':p['cat'][1]} for p in posts if p['url'] not in have]+s; s.sort(key=lambda x:x['d'],reverse=True); json.dump(s,open(ROOT+'/search.json','w'),ensure_ascii=False,separators=(',',':'))
    m=rd('/sitemap.xml'); add=''.join(f'<url><loc>{BASE}{p["url"]}</loc><lastmod>{p["date"][:10]}</lastmod></url>\n' for p in posts if f'{BASE}{p["url"]}<' not in m); m=m.replace('</urlset>',add+'</urlset>'); wr('/sitemap.xml',m); wr('/wp-sitemap.xml',m)
    f=rd('/feed.xml'); i=f.find('<item>'); new=''.join(f'<item><title>{E(p["title"])}</title><link>{BASE}{p["url"]}</link><pubDate>{datetime.datetime.fromisoformat(p["date"]).strftime("%a, %d %b %Y %H:%M:%S %z")}</pubDate><guid isPermaLink="true">{BASE}{p["url"]}</guid><description>{E(p["excerpt"])}</description></item>\n' for p in posts[:10] if p.get('yt') and p['url'] not in f)
    if new: f=f[:i]+new+f[i:]; L=[x.end() for x in re.finditer('</item>',f)]; f=f[:L[19]]+f[L[-1]:] if len(L)>20 else f; wr('/feed.xml',f); wr('/feed/index.html',f)
def main():
    posts=json.load(open(ROOT+'/tools/posts.json')); done={p.get('yt') for p in posts}|set(C.get('skip',[])); V=[]; bad=0
    pages={}
    if not T:
        try: pages={x['yt']:'https://techinthecar.com'+x['url'] for x in json.loads(get('https://techinthecar.com/tools/posts.json')) if x.get('yt')}
        except Exception: pass
    for ch in C['channels']:
        try: x=get('https://www.youtube.com/feeds/videos.xml?channel_id='+ch['id'],5).decode()
        except Exception as e: print('YouTube did not answer for',ch['id'],e); bad+=1; continue
        for e in re.findall(r'<entry>.*?</entry>',x,re.S):
            g=lambda r:(html.unescape(m.group(1)) if (m:=re.search(r,e,re.S)) else ''); i=g(r'<yt:videoId>(.*?)<')
            if i in done or '/shorts/' in g(r'rel="alternate" href="([^"]+)') or re.search(r'#shorts?\b',g('<title>(.*?)</title>'),re.I) or g('<published>(.*?)<')<C['since']: continue
            V.append({'id':i,'title':g('<title>(.*?)</title>'),'desc':g('<media:description>(.*?)</media:description>'),'date':g('<published>(.*?)<'),'travel':ch['travel'],'page':pages.get(i)})
    for v in sorted(V,key=lambda v:v['date']): add(v,posts)
    if V: outputs(posts); json.dump(posts,open(ROOT+'/tools/posts.json','w'),ensure_ascii=False,indent=0)
    else: print('nothing new')
    if bad==len(C['channels']): sys.exit('YouTube could not be reached')
if __name__=='__main__': main()
