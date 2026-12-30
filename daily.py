import json, calendar, html, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urljoin, urlsplit
import feedparser, requests
from bs4 import BeautifulSoup

CN = timezone(timedelta(hours=8))
GROUPS = ['官方发布','中文媒体','开发社区','开源热榜']
google = 'https://news.google.com/rss/search?q=site%3A{}.com&hl=zh-CN&gl=CN&ceid=CN%3Azh-Hans'
SOURCES = {
 'OpenAI': (0,'https://openai.com/news/rss.xml'),
 'Anthropic': (0,'https://www.anthropic.com/news'),
 'Google DeepMind': (0,'https://deepmind.google/blog/rss.xml'),
 'DeepSeek': (0,'https://api-docs.deepseek.com/zh-cn/updates/'),
 '36氪': (1,'https://www.36kr.com/feed'),
 '量子位': (1,google.format('qbitai')),
 '机器之心': (1,google.format('jiqizhixin')),
 'Hugging Face': (2,'https://huggingface.co/blog/feed.xml'),
 'Hacker News': (2,'https://hnrss.org/frontpage'),
 'GitHub Trending': (3,'https://github.com/trending')}
AI = re.compile(r'(?<![a-z])(?:ai|llms?|rag|gpt|agents?|ml)(?![a-z])|openai|chatgpt|anthropic|claude|deepseek|gemini|neural net|language model|machine learning|mistral|qwen|seedance|机器人|人工智能|大模型|智能体|神经网络|机器学习|基模|生成式|多模态|具身智能|深度学习|算力|文生视频',re.I)
def collect(name):
    group,url=SOURCES[name]
    r=requests.get(url,timeout=22,headers={'User-Agent':'AI-Daily/1.0 RSS reader'})
    r.raise_for_status()
    if name in ('Anthropic','DeepSeek','GitHub Trending'):
        doc=BeautifulSoup(r.content.decode(),'html.parser')
        if name=='Anthropic':
            for a in doc.select('article'):
                t=a.find('time')
                links=a.select('a[href]')
                if t and links:
                    link=max(links,key=lambda x:len(x.get_text(strip=True)))
                    heading=a.select_one('h2,h3,h4') or link
                    dt=datetime.strptime(t.text.strip(),'%b %d, %Y').replace(tzinfo=timezone.utc)
                    yield heading.get_text(' ',strip=True),urljoin(url,link['href']),dt.timestamp()
        elif name=='DeepSeek':
            for a in doc.select('article h2[id]'):
                m=re.search(r'\d{4}-\d\d-\d\d',a.text)
                nxt=a.find_next(['h2','h3','p'])
                if nxt and m:
                    yield nxt.text.strip(' \u200b')[:110],url+'#'+a['id'],datetime.fromisoformat(m[0]).replace(tzinfo=CN).timestamp()
        else:
            for a in doc.select('article.Box-row'):
                link=a.select_one('h2 a')
                if link and a.p:
                    yield link['href'].strip('/')+' · '+a.p.get_text(' ',strip=True)[:155],urljoin(url,link['href']),None
    else:
        for x in feedparser.parse(r.content).entries[:160]:
            t=x.get('published_parsed') or x.get('updated_parsed')
            if t and x.get('title') and x.get('link'):
                yield x.title.removesuffix(' - '+name),x.link.split('?f=rss')[0],calendar.timegm(t)
def fetch(name):
    try:
        return list(collect(name))
    except Exception as e:
        print(name,type(e).__name__)
        return []
def relevant(name,title):
    return (name not in ('36氪','Hacker News','GitHub Trending') or AI.search(title)) and not re.search('8点1氪|请完成下列验证|早报丨|板块下挫|板块拉升|指数收盘|涨停|跌停|Autonomous Hacking',title)
def pick(data,now):
    seen=set()
    rows=[]
    for name,items in data.items():
        g=SOURCES[name][0]
        count=0
        for title,url,t in sorted(items,key=lambda x:x[2] or 0,reverse=True):
            if t is not None and not 0<=now-t<86400: continue
            if urlsplit(url).scheme not in ('http','https') or not relevant(name,title): continue
            key=re.sub(r'\W','',title.lower())
            if url in seen or key in seen: continue
            seen.update((url,key))
            rows.append((g,name,title,url,t))
            count+=1
            if count==6: break
    return sorted(rows,key=lambda x:x[4] or 0,reverse=True)
def translate(texts):
    out=json.loads(Path('translations.json').read_text())
    missing=[s for s in texts if s not in out and not re.search('[一-龥]',s)]
    if missing and '--translate' in sys.argv:
        from transformers import MarianMTModel, MarianTokenizer
        model='Helsinki-NLP/opus-mt-en-zh'
        rev='dcdcca7f4944ca7a5672326a4a2e5d9f832ead7a'
        tok=MarianTokenizer.from_pretrained(model,revision=rev)
        net=MarianMTModel.from_pretrained(model,revision=rev).eval()
        for s in missing:
            pred=net.generate(**tok([s],return_tensors='pt',truncation=True,max_length=128),max_new_tokens=128,num_beams=2)
            zh=tok.decode(pred[0],skip_special_tokens=True).strip()
            if len(zh)>=len(s)*0.22 and re.search('[一-龥]',zh):
                out[s]=zh.replace('聊天点','ChatGPT').replace('语言模式','语言模型').replace('神经网路','神经网络')
    return out
def build():
    now=time.time()
    with ThreadPoolExecutor(6) as pool:
        data=dict(zip(SOURCES,pool.map(fetch,SOURCES)))
    rows=pick(data,now)
    if sum(map(bool,data.values()))<5 or not any(r[4] for r in rows):
        raise RuntimeError('有效来源不足或日报为空，保留上次发布')
    texts=[r[2].split(' · ',1)[-1] if r[0]==3 else r[2] for r in rows]
    trans=translate(texts)
    esc=html.escape
    cards=[]
    for (g,name,title,url,t),s in zip(rows,texts):
        label=datetime.fromtimestamp(t,CN).strftime('%m/%d %H:%M') if t else '本次上榜'
        if name in ('Anthropic','DeepSeek'): label=label[:5]
        h=(title.split(' · ',1)[0]+' · ' if g==3 else '')+trans.get(s,s)
        note='<small>'+esc(s)+'</small>' if s in trans else ''
        cards.append(f'<article data-g="{g}"><span>{name}　{label}</span><a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(h)} ↗</a>{note}</article>')
    health=''
    for n,v in data.items():
        c=sum(r[1]==n for r in rows)
        print(n,len(v),c)
        health+=f'<li>{n}　{str(c)+" 条" if v else "读取失败"}</li>'
    date=datetime.fromtimestamp(now,CN)
    page=Path('template.html').read_text()
    for k,v in dict(date=date.strftime('%Y.%m.%d'),clock=date.strftime('%H:%M'),count=str(len(rows)),health=health,
        tabs=''.join(f'<button data-g="{i}">{s}</button>' for i,s in enumerate(GROUPS)),cards=''.join(cards)).items():
        page=page.replace('@@'+k+'@@',v)
    Path('site').mkdir(exist_ok=True)
    Path('site/index.html').write_text(page)
if __name__=='__main__': build()
