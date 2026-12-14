"""Public web index search, never a LinkedIn scraper."""
import json, os, re
from datetime import datetime, timezone, date
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from html import unescape
import engine

def activity_date(url):
    match=re.search(r'activity-(\d{16,22})',url)
    if not match: return ''
    try:
        day=datetime.fromtimestamp((int(match[1])>>22)/1000,timezone.utc).date()
        return day.isoformat() if date(2010,1,1)<=day<=date.today() else ''
    except (ValueError,OverflowError,OSError): return ''

def plain(s): return unescape(re.sub(r'<[^>]*>','',str(s or ''))).strip()

def search(phrase):
    phrase=engine.clean(phrase,200)
    if not phrase: raise engine.InputError('Enter a search phrase.')
    key=os.getenv('TAVILY_API_KEY','').strip()
    headers={'Accept':'application/json','Content-Type':'application/json'}
    if key: headers['Authorization']='Bearer '+key
    else: headers['X-Tavily-Access-Mode']='keyless'
    query={'query': 'site:linkedin.com/posts/ '+phrase, 'search_depth':'basic',
           'max_results':20, 'include_domains':['linkedin.com'],
           'include_answer':False, 'include_raw_content':False,
           'include_published_date':True, 'auto_parameters':False}
    req=Request('https://api.tavily.com/search',data=json.dumps(query).encode('utf-8'),headers=headers,method='POST')
    try:
        with urlopen(req,timeout=30) as res: data=json.load(res)
    except HTTPError as e:
        if e.code in (401,403,429,432,433):
            raise engine.InputError(f'Tavily access or quota limit (HTTP {e.code}). Switch to Browser search / manual links or Public snapshot. Optional: a free Tavily key provides a separate allowance.') from None
        raise engine.InputError(f'Tavily returned HTTP {e.code}. Use Browser search / manual links or try later.') from None
    except (URLError, OSError, ValueError) as e:
        raise engine.InputError('Tavily unavailable. Check your connection or use Browser search / manual links.') from e
    if not isinstance(data,dict) or not isinstance(data.get('results'),list):
        raise engine.InputError('Tavily did not return search results. Keyless quota may be exhausted; use Browser search / manual links.')
    rows=[]; seen=set()
    for r in data['results']:
        if not isinstance(r,dict): continue
        try: url=engine.canonical(r.get('url'))
        except engine.InputError: continue
        if not url.startswith('https://www.linkedin.com/posts/') or url in seen: continue
        seen.add(url); title=plain(r.get('title')); snippet=plain(r.get('content')) or title
        if not snippet: continue
        bits=title.split(' | '); author=bits[-2] if len(bits)>2 else (bits[-1] if len(bits)>1 and bits[-1]!='LinkedIn' else '')
        if not author or author=='LinkedIn' or 'comments' in author.lower(): author='Not confirmed'
        rows.append({'post_url':url,'author':author[:300],'date':activity_date(url),'snippet':snippet[:3000],'commenters':[],'coverage':'Not collected','date_basis':'Estimated from activity ID; verify on post' if activity_date(url) else 'Publication date not confirmed','match_type':'Exact phrase in indexed text' if phrase.casefold() in (title+' '+snippet).casefold() else 'Related search result; exact phrase not verified'})
    return sorted(rows,key=lambda p:p['date'],reverse=True)[:5]

def snapshot(phrase):
    if ' '.join(phrase.casefold().split())!='k12 b2b sales': raise engine.InputError('Public snapshot is for K12 B2B Sales only. Use Live search, Browser search or Import for other phrases.')
    return json.loads((engine.ROOT/'data'/'public_snapshot.json').read_text(encoding='utf-8'))['posts']

def selected(payload):
    if payload.get('authorized') is not True: raise engine.InputError('Confirm authorised use before ranking professional records.')
    raw=payload.get('posts')
    if not isinstance(raw,list) or not 1<=len(raw)<=5: raise engine.InputError('Supply 1 to 5 discovered posts.')
    # Reuse original validator, but permit unknown dates in externally indexed results.
    rows=[]
    for p in raw:
        if not isinstance(p,dict): raise engine.InputError('Invalid post.')
        unknown=not p.get('date'); v=engine.validate([{**p,'date':p.get('date') or '1970-01-01','author':p.get('author') or 'Not confirmed'}])[0]
        if unknown: v['date']=''
        v['coverage']='User-supplied / partial; completeness not verified'
        v['date_basis']=engine.clean(p.get('date_basis'),300) or 'Supplied date; verify on post'
        v['match_type']=engine.clean(p.get('match_type'),300) or 'User-supplied post; verify phrase'
        rows.append(v)
    if len({p['post_url'] for p in rows})!=len(rows): raise engine.InputError('Duplicate post URL.')
    return rows


def attach_commenters(posts, payload):
    """Match known records only by canonical post URL; never guess an identity."""
    if payload.get('raw') is not None:
        if payload.get('authorized') is not True:
            raise engine.InputError('Confirm authorised use before attaching commenter data.')
        supplied=engine.parse_import(payload['raw'],payload.get('format'))
    else:
        supplied=[]
    path=engine.ROOT/'data'/'public_snapshot.json'
    known=json.loads(path.read_text(encoding='utf-8'))['posts'] if path.exists() else []
    by_url={engine.canonical(p['post_url']):p['commenters'] for p in known}
    imported={p['post_url']:p['commenters'] for p in supplied}
    for p in posts:
        url=engine.canonical(p['post_url'])
        # Authorised upload takes precedence over old snapshot records for this post.
        if url in imported:
            p['commenters']=imported[url]
            p['coverage']='Authorised uploaded records; completeness not verified'
        elif not p.get('commenters') and url in by_url:
            p['commenters']=by_url[url]
            p['coverage']='Matched prior public snapshot; partial, not freshly retrieved'
    return posts
