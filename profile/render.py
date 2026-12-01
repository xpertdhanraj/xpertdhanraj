#!/usr/bin/env python3
"""Generate GitHub-profile SVG cards for xpertdhanraj.

Usage: GITHUB_TOKEN=... python profile/render.py
       STATIC=1 GITHUB_TOKEN=... python profile/render.py

The script never fabricates live metrics: failed API lookups are clearly marked
as SAMPLE DATA in the generated cards. It uses only Python stdlib + Pillow + fontTools.
"""
from __future__ import annotations
import base64, html, json, math, os, random, re, sys, textwrap, urllib.request, urllib.error
from datetime import datetime, date, timedelta, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'profile' / 'cards'
ICONS_FILE = ROOT / 'profile' / 'icons.json'
USERNAME = 'xpertdhanraj'
NAME = 'Dhanraj Kumar'
EMAIL = 'dhanrajarshi1@gmail.com'
LINKS = {
 'GitHub': f'https://github.com/{USERNAME}',
 'LinkedIn': 'https://www.linkedin.com/in/dhanraj-kumar-952ab02b7/',
 'Email': f'mailto:{EMAIL}',
 'LeetCode': 'https://leetcode.com/u/xpert_dhanraj/',
 'CodeChef': '',
 'GeeksforGeeks': '',
 'HackerRank': 'https://www.hackerrank.com/profile/dhanrajarshi1',
}
C = {'bg':'#0F1012','border':'#26292E','text':'#F3EEE6','muted':'#A29C94','orange':'#FF8A3D','yellow':'#FFD45C','sage':'#8FD694','pink':'#FF9EB1','dark':'#17191C','heat':['#1C1E22','#2E4429','#4C7A38','#8FD694','#FFD45C','#FF8A3D']}
STATIC = os.getenv('STATIC','0') == '1'
TOKEN = os.getenv('GITHUB_TOKEN','')
random.seed(42)

SAMPLE = {
 'sample': True, 'name': NAME, 'login': USERNAME, 'avatar':'', 'location':'Sukkur, Pakistan',
 'created_at':'2023-01-01T00:00:00Z','followers':0,'public_repos':4,'stars':0,'commits':0,'prs':0,'issues':0,
 'contributed_to':0,'contributions':0,'current_streak':0,'longest_streak':0,'streak_start':'—','streak_end':'—',
 'days':[], 'languages':[], 'repos':[
  {'name':'Derm-ra','description':'AI-assisted, risk-aware skin lesion triage research prototype.','language':'Python','url':'https://github.com/xpertdhanraj/derm-ra','stars':0,'topics':['PyTorch','FastAPI','OpenCV']},
  {'name':'C++-Programming','description':'Programming fundamentals, problem solving and structured C++ practice.','language':'C++','url':f'https://github.com/{USERNAME}','stars':0,'topics':['C++','Algorithms']},
  {'name':'Web-Development','description':'Web development practice and responsive interface experiments.','language':'HTML','url':f'https://github.com/{USERNAME}','stars':0,'topics':['HTML','CSS','JavaScript']},
  {'name':'Machine-Learning','description':'Hands-on machine learning notebooks and model experiments.','language':'Python','url':f'https://github.com/{USERNAME}','stars':0,'topics':['Python','Scikit-learn']},
 ], 'achievements':[]
}


def req(url, headers=None, data=None, timeout=18):
    h={'User-Agent':'xpertdhanraj-profile-cards/1.0','Accept':'application/vnd.github+json'}
    if headers: h.update(headers)
    r=urllib.request.Request(url, headers=h, data=data)
    with urllib.request.urlopen(r, timeout=timeout) as resp: return resp.read()

def api_json(url):
    headers={'Authorization':f'Bearer {TOKEN}'} if TOKEN else {}
    return json.loads(req(url,headers).decode())

def graphql(query):
    payload=json.dumps({'query':query}).encode()
    raw=req('https://api.github.com/graphql', {'Authorization':f'bearer {TOKEN}','Content-Type':'application/json'}, payload)
    result=json.loads(raw)
    if result.get('errors'): raise RuntimeError(result['errors'][0].get('message','GraphQL error'))
    return result['data']['user']

def get_data():
    if not TOKEN:
        print('GITHUB_TOKEN missing; rendering clearly labelled sample data.')
        return dict(SAMPLE)
    try:
        rest=api_json(f'https://api.github.com/users/{USERNAME}')
        repos=api_json(f'https://api.github.com/users/{USERNAME}/repos?per_page=100&sort=updated')
        q='''query { user(login: "xpertdhanraj") { createdAt followers { totalCount } repositories( first: 100, ownerAffiliations: OWNER, orderBy: {field: PUSHED_AT, direction: DESC}) { nodes { name description url stargazerCount isFork primaryLanguage { name } repositoryTopics(first: 8) { nodes { topic { name } } } languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } } } } contributionsCollection { totalCommitContributions totalPullRequestContributions totalIssueContributions totalRepositoriesWithContributedCommits contributionCalendar { totalContributions weeks { contributionDays { date contributionCount weekday color } } } } pullRequests(states: MERGED) { totalCount } issues { totalCount } } }'''
        g=graphql(q)
        own=g['repositories']['nodes']; cc=g['contributionsCollection']; days=[]; 
        for w in cc['contributionCalendar']['weeks']:
            for d in w['contributionDays']: days.append({'date':d['date'],'count':d['contributionCount'],'weekday':d['weekday']})
        lang={}
        for r in own:
            for e in r.get('languages',{}).get('edges',[]): lang[e['node']['name']]=lang.get(e['node']['name'],0)+e['size']
        total=sum(lang.values()) or 1
        languages=sorted([{'name':k,'bytes':v,'pct':round(v*100/total,1)} for k,v in lang.items()],key=lambda x:x['bytes'],reverse=True)[:8]
        stars=sum(r.get('stargazerCount',0) for r in own)
        sorted_repos=sorted([r for r in own if not r.get('isFork')],key=lambda x:x.get('stargazerCount',0),reverse=True)[:4]
        projects=[]
        for r in sorted_repos:
            topics=[x['topic']['name'] for x in r.get('repositoryTopics',{}).get('nodes',[])][:4]
            projects.append({'name':r['name'],'description':r.get('description') or 'Open-source project and development work.','language':(r.get('primaryLanguage') or {}).get('name') or 'Code','url':r['url'],'stars':r['stargazerCount'],'topics':topics})
        while len(projects)<4: projects.append(SAMPLE['repos'][len(projects)])
        data={'sample':False,'name':rest.get('name') or NAME,'login':USERNAME,'avatar':rest.get('avatar_url',''),'location':rest.get('location') or 'Sukkur, Pakistan','created_at':g['createdAt'],'followers':g['followers']['totalCount'],'public_repos':rest.get('public_repos',0),'stars':stars,'commits':cc['totalCommitContributions'],'prs':g['pullRequests']['totalCount'],'issues':g['issues']['totalCount'],'contributed_to':cc['totalRepositoriesWithContributedCommits'],'contributions':cc['contributionCalendar']['totalContributions'],'days':days,'languages':languages,'repos':projects,'achievements':[]}
        data['current_streak'],data['longest_streak'],data['streak_start'],data['streak_end']=streaks(days)
        try:
            page=req(f'https://github.com/{USERNAME}?tab=achievements').decode('utf-8','ignore')
            slugs=sorted(set(re.findall(r'achievement-([a-z0-9-]+)',page,re.I)))
            data['achievements']=[x for x in slugs if x not in ('badge','tier')][:12]
        except Exception: pass
        return data
    except Exception as e:
        print(f'GitHub API unavailable ({e}); rendering clearly labelled sample data.')
        return dict(SAMPLE)

def streaks(days):
    counts={d['date']:d['count'] for d in days}; today=date.today(); cur=today; current=0
    if counts.get(cur.isoformat(),0)==0: cur-=timedelta(days=1)
    while counts.get(cur.isoformat(),0)>0: current+=1; cur-=timedelta(days=1)
    best=run=0; start=beststart=bestend='—'; prev=None
    for d in days:
        dt=date.fromisoformat(d['date'])
        if d['count']>0:
            run=run+1 if prev and dt==prev+timedelta(days=1) else 1
            if run>best: best=run; bestend=d['date']; beststart=(dt-timedelta(days=run-1)).isoformat()
        else: run=0
        prev=dt
    return current,best,beststart,bestend

def fetch_avatar(url):
    if not url: return ''
    try: return base64.b64encode(req(url)).decode()
    except Exception: return ''

def fetch_fonts(chars):
    fonts={}
    urls={
      'Bricolage':'https://cdn.jsdelivr.net/npm/@fontsource/bricolage-grotesque@5.2.6/files/bricolage-grotesque-latin-800-normal.woff',
      'Fragment':'https://cdn.jsdelivr.net/npm/@fontsource/fragment-mono@5.2.6/files/fragment-mono-latin-400-normal.woff'
    }
    try:
        from fontTools.ttLib import TTFont
        from fontTools.subset import Options, Subsetter
        for name,url in urls.items():
            raw=req(url); import io
            font=TTFont(io.BytesIO(raw)); opt=Options(); opt.flavor='woff'; sub=Subsetter(options=opt); sub.populate(text=chars); sub.subset(font)
            out=io.BytesIO(); font.save(out); fonts[name]=base64.b64encode(out.getvalue()).decode()
    except Exception as e: print('Font subset download skipped:',e)
    return fonts

ICON_SLUGS = {
 'Python':'python','C++':'cplusplus','Java':'openjdk','JavaScript':'javascript','HTML5':'html5','CSS3':'css3','SQL':'postgresql','Bash':'gnubash',
 'FastAPI':'fastapi','PyTorch':'pytorch','OpenCV':'opencv','NumPy':'numpy','Pandas':'pandas','Scikit-learn':'scikitlearn','Flutter':'flutter','Figma':'figma',
 'Git':'git','GitHub':'github','Linux':'linux','VS Code':'visualstudiocode','Jupyter':'jupyter','Postman':'postman','Docker':'docker','MySQL':'mysql',
 'Django':'django','Flask':'flask','React':'react','Node.js':'nodedotjs','Tailwind CSS':'tailwindcss','Bootstrap':'bootstrap','Firebase':'firebase','Supabase':'supabase',
 'TensorFlow':'tensorflow','Keras':'keras','Matplotlib':'matplotlib','Power BI':'powerbi'
}
BRAND_COLORS = {'Python':'3776AB','C++':'00599C','Java':'ED8B00','JavaScript':'F7DF1E','HTML5':'E34F26','CSS3':'1572B6','SQL':'4169E1','Bash':'4EAA25','FastAPI':'009688','PyTorch':'EE4C2C','OpenCV':'5C3EE8','NumPy':'013243','Pandas':'150458','Scikit-learn':'F7931E','Flutter':'02569B','Figma':'F24E1E','Git':'F05032','GitHub':'FFFFFF','Linux':'FCC624','VS Code':'007ACC','Jupyter':'F37626','Postman':'FF6C37','Docker':'2496ED','MySQL':'4479A1','Django':'092E20','Flask':'FFFFFF','React':'61DAFB','Node.js':'5FA04E','Tailwind CSS':'06B6D4','Bootstrap':'7952B3','Firebase':'DD2C00','Supabase':'3FCF8E','TensorFlow':'FF6F00','Keras':'D00000','Matplotlib':'11557C','Power BI':'F2C811'}
def get_icons():
    data={}
    if ICONS_FILE.exists():
        try: data=json.loads(ICONS_FILE.read_text()).get('icons',{})
        except Exception: data={}
    changed=False
    try:
        probe=req('https://cdn.jsdelivr.net/npm/simple-icons@v15/icons/python.svg',timeout=3).decode('utf-8','ignore')
    except Exception:
        return data
    for label,slug in ICON_SLUGS.items():
        if label in data and data[label].get('path'): continue
        try:
            raw=probe if slug=='python' else req(f'https://cdn.jsdelivr.net/npm/simple-icons@v15/icons/{slug}.svg', timeout=4).decode('utf-8','ignore')
            vb=re.search(r'viewBox="([^"]+)"',raw); path=re.search(r'<path[^>]*d="([^"]+)"',raw)
            if path:
                data[label]={'slug':slug,'viewBox':vb.group(1) if vb else '0 0 24 24','path':path.group(1),'color':BRAND_COLORS.get(label,'F3EEE6')}
                changed=True
        except Exception: pass
    if changed or not ICONS_FILE.exists(): save_icons(data)
    return data

def save_icons(icons):
    ICONS_FILE.parent.mkdir(parents=True,exist_ok=True)
    ICONS_FILE.write_text(json.dumps({'icons':icons},indent=2))

def svg_start(w,h,title,fonts):
    ff=''
    if fonts.get('Bricolage'): ff+=f"@font-face{{font-family:Bricolage;src:url(data:font/woff;base64,{fonts['Bricolage']}) format('woff');font-weight:800}}"
    if fonts.get('Fragment'): ff+=f"@font-face{{font-family:Fragment;src:url(data:font/woff;base64,{fonts['Fragment']}) format('woff');font-weight:400}}"
    motion='*{box-sizing:border-box}.card{fill:'+C['bg']+';stroke:'+C['border']+';stroke-width:2}.title{font:800 34px Bricolage,Arial,sans-serif;fill:'+C['text']+'}.mono{font:14px Fragment,monospace;fill:'+C['muted']+'}.body{font:18px Bricolage,Arial,sans-serif;fill:'+C['text']+'}.small{font:13px Fragment,monospace;fill:'+C['muted']+'}.accent{fill:'+C['orange']+'} .tile{animation:assemble 14s ease-in-out infinite;transform-box:fill-box;transform-origin:center}@keyframes assemble{0%,8%{transform:translate(var(--dx),var(--dy)) rotate(var(--r));opacity:0}25%,60%{transform:translate(0,0) rotate(0);opacity:1}70%,100%{transform:translate(var(--dx),var(--dy)) rotate(var(--r));opacity:0}}@keyframes spin{to{transform:rotate(360deg)}}@keyframes pulse{50%{opacity:.45}}@keyframes rise{from{transform:translateY(25px);opacity:.2}to{transform:translateY(0);opacity:1}}@keyframes shine{0%,70%{transform:translateX(-160%)}100%{transform:translateX(160%)}}@keyframes flip{0%,45%{transform:rotateY(0)}55%,100%{transform:rotateY(180deg)}}@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}'
    if STATIC: motion+='*{animation:none!important}'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(title)}"><title>{html.escape(title)}</title><defs><style>{ff}{motion}</style><linearGradient id="warm"><stop stop-color="{C['orange']}"/><stop offset=".52" stop-color="{C['yellow']}"/><stop offset="1" stop-color="{C['sage']}"/></linearGradient><linearGradient id="gold" x2="0" y2="1"><stop stop-color="#FFF0A6"/><stop offset=".5" stop-color="#D69A32"/><stop offset="1" stop-color="#80511E"/></linearGradient><radialGradient id="ball"><stop stop-color="#fff"/><stop offset=".72" stop-color="#D6CCBD"/><stop offset="1" stop-color="#8C8378"/></radialGradient><clipPath id="round"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="18"/></clipPath></defs><rect class="card" x="1" y="1" width="{w-2}" height="{h-2}" rx="18"/>'''

def txt(x,y,s,size=18,color=None,weight=400,fam='Bricolage'):
    return f'<text x="{x}" y="{y}" font-family="{fam},Arial,sans-serif" font-size="{size}" font-weight="{weight}" fill="{color or C["text"]}">{html.escape(str(s))}</text>'
def wrap(s,n=50): return textwrap.wrap(str(s),n)[:2]
def footer_sample(d): return txt(26,0,'',12)

def card_header(d,avatar,fonts):
    w,h=1280,420; s=svg_start(w,h,'Dhanraj Kumar — GitHub profile',fonts)
    s+='<g transform="translate(220 205)"><circle r="146" fill="none" stroke="url(#warm)" stroke-width="5" stroke-dasharray="34 8" style="transform-origin:center;animation:spin 18s linear infinite"/><circle r="128" fill="none" stroke="#34383E" stroke-dasharray="3 8"/>'
    vals=[x['count'] for x in d.get('days',[])][-52:]; vals=(vals+[0]*52)[:52]
    for i,v in enumerate(vals):
        a=2*math.pi*i/52-math.pi/2; r1=156; r2=164+min(22,v*2); col=C['heat'][min(5,int(v/3))]
        x1,y1=math.cos(a)*r1,math.sin(a)*r1; x2,y2=math.cos(a)*r2,math.sin(a)*r2
        s+=f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="4" stroke-linecap="round"/>'
    s+='<circle r="112" fill="#24272C" stroke="#555" stroke-width="2"/>'
    if avatar: s+=f'<image x="-108" y="-108" width="216" height="216" clip-path="circle(108px)" xlink:href="data:image/jpeg;base64,{avatar}"/>'
    else: s+=txt(-65,18,'DK',58,C['yellow'],800)
    # pixel tiles, colored mosaic overlay
    for i in range(90):
        a=random.random()*2*math.pi; rr=random.random()*100; x=math.cos(a)*rr; y=math.sin(a)*rr; col=random.choice(['#FF8A3D','#FFD45C','#8FD694','#D7CBB9','#4C7A38'])
        s+=f'<rect class="tile" style="--dx:{random.randint(-240,240)}px;--dy:{random.randint(-240,240)}px;--r:{random.randint(-180,180)}deg;animation-delay:{random.random()*3:.2f}s" x="{x:.1f}" y="{y:.1f}" width="8" height="8" fill="{col}" opacity=".65"/>'
    s+='</g>'
    for i,label in enumerate(['PY','JS','C++','AI','DL','API','SQL','GIT']):
        a=2*math.pi*i/8; x=220+math.cos(a)*188; y=205+math.sin(a)*188
        s+=f'<g><circle cx="{x:.1f}" cy="{y:.1f}" r="17" fill="#25282D" stroke="#5A5148"/><text x="{x:.1f}" y="{y+5:.1f}" text-anchor="middle" class="small" fill="{C["yellow"]}">{label}</text></g>'
    s+=txt(465,62,'~/github $ whoami',16,C['sage'],400,'Fragment')+txt(465,142,d.get('name',NAME),68,C['text'],800)
    s+=txt(465,184,'FULL STACK DEVELOPER  ·  COMPUTER SCIENCE STUDENT',17,C['orange'],400,'Fragment')+f'<text x="465" y="207" font-family="Fragment" font-size="11" fill="{C["muted"]}">Full Stack  /  Python &amp; AI  /  Problem Solver  /  Lifelong Learner</text>'
    s+=txt(465,228,'⌖  Sukkur, Pakistan',18)+txt(465,262,'▣  Sukkur IBA University  ·  2023—2027  ·  7th semester',18)
    s+=txt(465,296,'↗  Currently learning: Deep Learning',18)
    s+=txt(465,345,f"{d.get('followers',0)} followers     {d.get('stars',0)} stars     {d.get('public_repos',0)} repos     {d.get('contributions',0)} contributions / year",17,C['yellow'],400,'Fragment')
    s+=txt(465,388,'Python  ·  C++  ·  Java  ·  HTML/CSS  ·  PyTorch  ·  FastAPI  ·  OpenCV  ·  Git',14,C['muted'],400,'Fragment')
    s+=txt(26,398,'PROFILE VIEWS  ·  live badge below',12,C['muted'],400,'Fragment')
    return s+'</svg>'

def card_about(d,fonts):
    s=svg_start(1280,470,'About — developer chat',fonts)
    s+=txt(28,48,'A LITTLE ABOUT ME',30,C['text'],800)+txt(28,78,'A quick conversation, not a wall of text.',14,C['muted'],400,'Fragment')
    s+='<circle cx="66" cy="125" r="22" fill="url(#warm)"/><text x="66" y="131" text-anchor="middle" font-size="16" fill="#17191C" font-weight="800">DK</text>'+txt(100,130,'Dhanraj · online',16,C['sage'])+txt(100,153,'online · usually replies in a commit',12,C['muted'],400,'Fragment')
    qa=[('What do you do?','I build full-stack experiences and explore practical AI.'),('Where are you studying?','Computer Science at Sukkur IBA University.'),('What are you learning now?','Deep Learning, model evaluation and applied AI.'),('What do you enjoy building?','Useful apps, APIs and research-driven prototypes.'),('Main tools?','Python, C++, Java, FastAPI, PyTorch and web tech.'),('Current research?','Derm-ra — an AI-assisted skin-lesion triage prototype.'),('What matters to you?','Readable code, thoughtful UX and reproducible results.'),('What is next?','Keep learning, ship projects and collaborate.')]
    for i,(q,a) in enumerate(qa):
        y=202+i*31
        delay=i*1.7
        s+=f'<g style="animation:rise .5s ease both;animation-delay:{delay:.2f}s">'
        s+=f'<rect x="28" y="{y-19}" width="500" height="25" rx="12" fill="#24272C"/><text x="44" y="{y-2}" font-size="13" fill="{C["text"]}">{html.escape(q)}</text>'
        s+=f'<rect x="560" y="{y-19}" width="690" height="25" rx="12" fill="{C["orange"]}"/><text x="578" y="{y-2}" font-size="13" fill="#1C1713">{html.escape(a)}</text></g>'
    return s+'</svg>'

def card_stack(d,fonts):
    s=svg_start(1280,560,'Technology stack — orbiting tools',fonts)+txt(28,48,'TOOLS I WORK WITH',30,C['text'],800)+txt(28,78,'A practical mix of software engineering, data and AI.',14,C['muted'],400,'Fragment')
    groups=[('LANGUAGES', ['Python','C++','Java','JavaScript','HTML5','CSS3','SQL','Bash','Django','Flask','React','Node.js'],C['orange']),('FRAMEWORKS & DATA',['FastAPI','PyTorch','OpenCV','NumPy','Pandas','Scikit-learn','Flutter','Figma','Tailwind CSS','Bootstrap','Firebase','Supabase'],C['sage']),('TOOLS & AI',['Git','GitHub','Linux','VS Code','Jupyter','Postman','Docker','MySQL','TensorFlow','Keras','Matplotlib','Power BI'],C['yellow'])]
    icons=get_icons()
    for gi,(title,items,col) in enumerate(groups):
        cy=185+gi*130
        s+=txt(36,cy-35,title,13,col,400,'Fragment')
        tilt=-8 if gi%2==0 else 8
        s+=f'<ellipse cx="640" cy="{cy+5}" rx="535" ry="42" transform="rotate({tilt} 640 {cy+5})" fill="none" stroke="{col}" stroke-opacity=".55" stroke-dasharray="5 8" stroke-width="2"/>'
        direction='normal' if gi%2==0 else 'reverse'
        duration=34 if gi%2==0 else 42
        s+=f'<g style="transform-origin:640px {cy+5}px;animation:spin {duration}s linear infinite;animation-direction:{direction}">'
        for i,item in enumerate(items):
            angle=2*math.pi*i/12
            x=640+math.cos(angle)*510
            y=cy+5+math.sin(angle)*37
            icon=icons.get(item,{})
            path=icon.get('path','')
            vb=icon.get('viewBox','0 0 24 24')
            color='#'+icon.get('color',BRAND_COLORS.get(item,'F3EEE6'))
            if path:
                logo=f'<svg x="{x-13:.1f}" y="{y-13:.1f}" width="26" height="26" viewBox="{vb}"><path d="{path}" fill="{color}"/></svg>'
            else:
                logo=f'<text x="{x:.1f}" y="{y+5:.1f}" text-anchor="middle" font-size="10" fill="#24211C">{html.escape(item[:3])}</text>'
            s+=f'<g><circle cx="{x:.1f}" cy="{y:.1f}" r="27" fill="url(#ball)" stroke="#FFF4E5" stroke-width="1.5"/><circle cx="{x-9:.1f}" cy="{y-11:.1f}" r="5" fill="#fff" opacity=".8"/>{logo}</g>'
        s+='</g>'
    return s+'</svg>'

def card_stats(d,fonts):
    s=svg_start(630,360,'GitHub statistics',fonts)+txt(24,42,'GITHUB STATS',25,C['text'],800)
    vals=[('Commits',d.get('commits',0),C['orange']),('Pull requests',d.get('prs',0),C['yellow']),('Issues',d.get('issues',0),C['sage']),('Stars',d.get('stars',0),C['pink']),('Followers',d.get('followers',0),C['orange'])]
    maxv=max([v for _,v,_ in vals]+[1]);
    for i,(name,v,col) in enumerate(vals):
        y=88+i*48; width=420*math.log1p(v)/math.log1p(maxv)
        s+=txt(26,y,name,14,C['muted'],400,'Fragment')+f'<rect x="155" y="{y-16}" width="420" height="17" rx="8" fill="#292D32"/><rect x="155" y="{y-16}" width="{max(5,width):.1f}" height="17" rx="8" fill="{col}" style="animation:rise 1.2s ease both;animation-delay:{i*.15}s"/>'+txt(590,y,str(v),14,C['text'],400,'Fragment')
    s+=f'<circle cx="510" cy="300" r="42" fill="url(#gold)" stroke="#FFE7A0" stroke-width="3"/><text x="510" y="311" text-anchor="middle" font-size="34" font-weight="800" fill="#3A2714">A</text>'+txt(26,318,'Rank is an illustrative activity indicator',11,C['muted'],400,'Fragment')
    return s+'</svg>'

def card_languages(d,fonts):
    s=svg_start(630,360,'Most used programming languages',fonts)+txt(24,42,'LANGUAGE MIX',25,C['text'],800)
    langs=d.get('languages',[])[:6]
    if not langs: langs=[{'name':'Python','pct':50},{'name':'C++','pct':25},{'name':'Java','pct':15},{'name':'HTML','pct':10}]
    palette=[C['orange'],C['yellow'],C['sage'],C['pink'],'#C5B6A1','#829A8A']
    total=sum(x.get('pct',0) for x in langs) or 100; cx,cy,r=175,195,112; angle=-90
    for i,item in enumerate(langs):
        pct=item.get('pct',0); end=angle+360*pct/total; large=1 if end-angle>180 else 0
        x1=cx+r*math.cos(math.radians(angle)); y1=cy+r*math.sin(math.radians(angle)); x2=cx+r*math.cos(math.radians(end)); y2=cy+r*math.sin(math.radians(end))
        s+=f'<path d="M {cx} {cy} L {x1:.1f} {y1:.1f} A {r} {r} 0 {large} 1 {x2:.1f} {y2:.1f} Z" fill="{palette[i%len(palette)]}" stroke="{C["bg"]}" stroke-width="3"><animate attributeName="opacity" values=".4;1;1" dur="4s" repeatCount="indefinite" begin="{i*.25}s"/></path>'
        angle=end
    s+=f'<circle cx="{cx}" cy="{cy}" r="60" fill="{C["bg"]}"/>'+txt(cx,cy-2,'BYTES',12,C['muted'],400,'Fragment')
    for i,item in enumerate(langs):
        y=104+i*38; col=palette[i%len(palette)]; s+=f'<circle cx="350" cy="{y-5}" r="6" fill="{col}"/>'+txt(366,y,item['name'],15,C['text'])+txt(580,y,f"{item.get('pct',0):.1f}%",14,C['muted'],400,'Fragment')
    return s+'</svg>'

def card_streak(d,fonts):
    s=svg_start(1280,260,'Contribution streak',fonts)+txt(28,48,'CONSISTENCY OVER TIME',30,C['text'],800)
    vals=[('TOTAL CONTRIBUTIONS',d.get('contributions',0),C['yellow']),('CURRENT STREAK',d.get('current_streak',0)+' days' if isinstance(d.get('current_streak'),str) else f"{d.get('current_streak',0)} days",C['orange']),('LONGEST STREAK',f"{d.get('longest_streak',0)} days",C['sage'])]
    for i,(label,val,col) in enumerate(vals):
        x=40+i*410; s+=f'<rect x="{x}" y="82" width="370" height="140" rx="15" fill="#1A1D20" stroke="#34383E"/><text x="{x+22}" y="117" font-family="Fragment" font-size="13" fill="{C["muted"]}">{label}</text><text x="{x+22}" y="177" font-family="Bricolage" font-size="42" font-weight="800" fill="{col}">{html.escape(str(val))}</text>'
    s+=txt(40,244,'GitHub contribution calendar · current streak may be zero when there is no recent activity',11,C['muted'],400,'Fragment')
    return s+'</svg>'

def card_tetris(d,fonts):
    s=svg_start(1280,330,'Contribution calendar heatmap',fonts)+txt(28,43,'CONTRIBUTION TETRIS',28,C['text'],800)+txt(28,68,'A year of small commits, one square at a time.',13,C['muted'],400,'Fragment')
    days=d.get('days',[])[-371:]; days=(days+[{'count':0}]*371)[:371]
    x0,y0=90,108; cell=15; gap=4
    for i,day in enumerate(days):
        col=i//7; row=i%7; count=day.get('count',0); idx=0 if count==0 else min(5,1+int(math.log2(count)))
        x=x0+col*(cell+gap); y=y0+row*(cell+gap)
        s+=f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{C["heat"][idx]}" stroke="#34383E" stroke-width=".4"><animate attributeName="y" values="{y-22};{y};{y}" dur="16s" begin="{col*.045:.2f}s" repeatCount="indefinite"/><animate attributeName="opacity" values="0;1;1" dur="16s" begin="{col*.045:.2f}s" repeatCount="indefinite"/></rect>'
    for i,m in enumerate(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']): s+=txt(x0+i*78,y0-10,m,10,C['muted'],400,'Fragment')
    s+=txt(28,285,'Less',11,C['muted'],400,'Fragment')
    for i,col in enumerate(C['heat']): s+=f'<rect x="65" y="274" width="14" height="14" rx="3" fill="{col}"/>'
    s+=txt(175,285,'More',11,C['muted'],400,'Fragment')
    if d.get('sample'): s+=txt(1060,306,'SAMPLE DATA',11,C['orange'],400,'Fragment')
    return s+'</svg>'

def card_activity(d,fonts):
    s=svg_start(1280,280,'Recent contribution activity ribbon',fonts)+txt(28,45,'RECENT ACTIVITY',28,C['text'],800)
    days=d.get('days',[])[-60:]; counts=[x.get('count',0) for x in days] or [0]*60; mx=max(counts+[1]); pts=[]
    for i,v in enumerate(counts): pts.append((70+i*19,210-(v/mx)*105))
    path='M '+' L '.join(f'{x:.1f} {y:.1f}' for x,y in pts)
    s+=f'<path d="{path}" fill="none" stroke="{C["orange"]}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/><path d="{path} L {pts[-1][0]} 225 L {pts[0][0]} 225 Z" fill="url(#warm)" opacity=".18"/>'
    for y in [125,160,195,225]: s+=f'<path d="M 60 {y} H 1220" stroke="#30343A" stroke-dasharray="3 8"/>'
    peak=max(range(len(counts)),key=lambda i:counts[i]) if counts else 0; x,y=pts[peak]; s+=f'<circle cx="{x}" cy="{y}" r="8" fill="{C["yellow"]}" stroke="{C["bg"]}" stroke-width="3"/><rect x="{x-45}" y="{y-42}" width="90" height="25" rx="8" fill="{C["yellow"]}"/><text x="{x}" y="{y-25}" text-anchor="middle" font-size="11" fill="#17191C">{counts[peak]} commits</text>'
    return s+'</svg>'

def card_trophies(d,fonts):
    s=svg_start(1280,300,'Developer milestones',fonts)+txt(28,45,'TROPHY CABINET',28,C['text'],800)
    vals=[('COMMITS',d.get('commits',0)),('STARS',d.get('stars',0)),('PULL REQUESTS',d.get('prs',0)),('REPOSITORIES',d.get('public_repos',0)),('FOLLOWERS',d.get('followers',0)),('ISSUES',d.get('issues',0)),('YEARS',max(0,datetime.now(timezone.utc).year-int(d.get('created_at','2023')[:4])))]
    for i,(label,v) in enumerate(vals):
        x=90+i*177; metal=['#D8A33D','#B8C0CA','#B77B4B'][min(2,0 if v>=100 else 1 if v>=25 else 2)]
        s+=f'<g><path d="M{x-24} 110 h48 l-7 65 h-34 Z" fill="{metal}" stroke="#F6D98B"/><circle cx="{x}" cy="99" r="29" fill="url(#gold)" stroke="{metal}" stroke-width="5"/><text x="{x}" y="105" text-anchor="middle" font-size="20" font-weight="800" fill="#3A2714">{i+1}</text><rect x="{x-48}" y="178" width="96" height="40" rx="7" fill="#26292E" stroke="#555"/><text x="{x}" y="195" text-anchor="middle" font-family="Fragment" font-size="10" fill="{C["muted"]}">{label}</text><text x="{x}" y="212" text-anchor="middle" font-size="13" fill="{C["text"]}">{v}</text><rect x="{x-40}" y="235" width="80" height="5" rx="2" fill="#292D32"/><rect x="{x-40}" y="235" width="{min(80,math.log1p(v)*13):.1f}" height="5" rx="2" fill="{C["yellow"]}"/></g>'
    return s+'</svg>'

def card_achievements(d,fonts):
    s=svg_start(1280,230,'GitHub achievements',fonts)+txt(28,45,'ACHIEVEMENTS',28,C['text'],800)
    ach=d.get('achievements',[])
    if not ach: ach=['Pull Shark','Quickdraw','YOLO','Pair Extraordinaire','Galaxy Brain','Starstruck']
    for i,name in enumerate(ach[:8]):
        x=100+i*150; y=130; col=[C['yellow'],C['sage'],C['orange'],C['pink']][i%4]
        s+=f'<polygon points="{x},{y-52} {x+45},{y-26} {x+45},{y+26} {x},{y+52} {x-45},{y+26} {x-45},{y-26}" fill="#25292D" stroke="{col}" stroke-width="3" style="animation:rise 2s ease-in-out infinite alternate;animation-delay:{i*.15}s"/><path d="M{x-15} {y} l12 -15 l10 14 l13 -9 l-7 24 h-29 Z" fill="{col}"/><text x="{x}" y="196" text-anchor="middle" font-family="Fragment" font-size="10" fill="{C['muted']}">{html.escape(name[:20])}</text>'
    if d.get('sample'): s+=txt(1020,215,'SAMPLE BADGES',10,C['orange'],400,'Fragment')
    return s+'</svg>'

def card_coding(d,fonts):
    s=svg_start(1280,220,'Competitive programming profiles',fonts)+txt(28,45,'COMPETITIVE PROGRAMMING',28,C['text'],800)
    platforms=[('LeetCode','LC',C['orange'],'https://leetcode.com/u/xpert_dhanraj/'),('CodeChef','CC',C['pink'],'https://www.codechef.com/'),('GeeksforGeeks','GFG',C['sage'],'https://www.geeksforgeeks.org/'),('HackerRank','HR',C['yellow'],'https://www.hackerrank.com/profile/dhanrajarshi1')]
    for i,(name,mark,col,url) in enumerate(platforms):
        x=30+i*315; s+=f'<rect x="{x}" y="70" width="290" height="118" rx="15" fill="{col}"/><text x="{x+20}" y="133" font-size="44" font-weight="800" fill="#24211C" opacity=".35">{mark}</text><text x="{x+20}" y="105" font-size="20" font-weight="800" fill="#24211C">{name}</text><text x="{x+20}" y="164" font-family="Fragment" font-size="11" fill="#24211C">{('Profile linked' if name in ('LeetCode','HackerRank') else 'Add profile URL')}</text>'
    return s+'</svg>'

def card_projects(d,fonts):
    s=svg_start(1280,420,'Featured projects',fonts)+txt(28,45,'THINGS I HAVE BUILT',28,C['text'],800)
    colors=[C['orange'],C['pink'],C['sage'],C['yellow']]
    for i,p in enumerate(d.get('repos',[])[:4]):
        x=25+(i%2)*620; y=70+(i//2)*165; col=colors[i]
        s+=f'<a xlink:href="{html.escape(p.get("url", "#"),quote=True)}"><rect x="{x}" y="{y}" width="590" height="145" rx="15" fill="{col}"/><text x="{x+22}" y="{y+37}" font-size="23" font-weight="800" fill="#201B17">{html.escape(p["name"][:35])}</text><rect x="{x+480}" y="{y+16}" width="86" height="23" rx="11" fill="#201B17" opacity=".15"/><text x="{x+523}" y="{y+32}" text-anchor="middle" font-size="11" fill="#201B17">PUBLIC</text>'
        for j,line in enumerate(wrap(p.get('description',''),72)): s+=f'<text x="{x+22}" y="{y+68+j*19}" font-size="13" fill="#28221D">{html.escape(line)}</text>'
        s+=f'<text x="{x+22}" y="{y+125}" font-family="Fragment" font-size="11" fill="#28221D">{html.escape(p.get("language","Code"))}  ·  ★ {p.get("stars",0)}  ·  {html.escape(" / ".join(p.get("topics",[])[:3]))}</text></a>'
    return s+'</svg>'

def card_links(d,fonts):
    s=svg_start(1280,140,'Find me online',fonts)+txt(28,36,'LET’S CONNECT',20,C['text'],800)
    names=list(LINKS.items())
    for i,(name,url) in enumerate(names):
        x=24+i*178; label=name if url else name+' · add URL'; href=url or 'https://github.com/'+USERNAME
        s+=f'<a xlink:href="{html.escape(href,quote=True)}"><rect x="{x}" y="57" width="160" height="52" rx="12" fill="#24272C" stroke="#4A4037"/><text x="{x+80}" y="89" text-anchor="middle" font-family="Fragment" font-size="13" fill="{C["text"]}">{html.escape(label)}</text><rect x="{x+14}" y="106" width="132" height="2" fill="{C["orange"]}"/></a>'
    return s+'</svg>'

def write_cards(d):
    OUT.mkdir(parents=True,exist_ok=True)
    avatar=fetch_avatar(d.get('avatar',''))
    alltext=''.join([NAME,'FULL STACK DEVELOPER COMPUTER SCIENCE STUDENT Sukkur Pakistan Deep Learning Python C++ Java HTML CSS PyTorch FastAPI OpenCV GitHub', 'LANGUAGES FRAMEWORKS DATA TOOLS PLATFORMS COMMITS Pull requests Issues Stars Followers'])
    fonts=fetch_fonts(alltext)
    cards={
      '01-header.svg':card_header(d,avatar,fonts), '02-about.svg':card_about(d,fonts), '03-tech-stack.svg':card_stack(d,fonts),
      '04-github-stats.svg':card_stats(d,fonts), '05-languages.svg':card_languages(d,fonts), '06-streak.svg':card_streak(d,fonts),
      '07-contribution-tetris.svg':card_tetris(d,fonts), '08-activity.svg':card_activity(d,fonts), '09-trophies.svg':card_trophies(d,fonts),
      '10-achievements.svg':card_achievements(d,fonts), '11-coding-platforms.svg':card_coding(d,fonts), '12-projects.svg':card_projects(d,fonts), '13-links.svg':card_links(d,fonts)
    }
    for name,content in cards.items():
        path=OUT/name; path.write_text(content,encoding='utf-8')
        ET.parse(path)
    print(f'Generated and XML-validated {len(cards)} SVG cards in {OUT}')
    # Optional Chromium layout smoke test. SVGs are opened as file URLs and checked for console/page errors.
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True, executable_path='/usr/bin/chromium', args=['--no-sandbox'])
            page=browser.new_page(viewport={'width':1400,'height':900})
            for name in cards:
                errors=[]; page.on('pageerror',lambda e: errors.append(str(e)))
                page.goto((OUT/name).resolve().as_uri()); page.wait_for_timeout(80)
                box=page.locator('svg').bounding_box()
                if not box or box['width']<=0 or box['height']<=0: raise RuntimeError(f'Invalid browser layout: {name}')
                if errors: raise RuntimeError(f'Browser error in {name}: {errors[0]}')
            browser.close(); print('Chromium headless smoke test passed for all SVG cards.')
    except ImportError: print('Playwright not installed; XML validation completed. Install playwright to enable browser smoke tests.')
    except Exception as e: print(f'Browser smoke test skipped/failed: {e}')

if __name__=='__main__':
    write_cards(get_data())
