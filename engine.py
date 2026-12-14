"""Data validation, discovery, deduplication and local semantic ranking."""
import csv
import io
import json
import math
import os
import re
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

ROOT = Path(__file__).resolve().parent
MODEL = os.environ.get('OLLAMA_MODEL', 'embeddinggemma')
BASE = os.environ.get('OLLAMA_URL', 'http://127.0.0.1:11434').rstrip('/')
POSITIVE = {
    'School consultant / advisor': 'School education consultant advising K-12 schools on operations, strategy, leadership and improvement.',
    'School leadership / ownership': 'Current or former school principal, school director, school owner, trustee or governing board leader with school decision-making experience.',
    'Education entrepreneurship / network': 'Education entrepreneur, K-12 school network professional working with several schools and education institutions.',
    'School partnerships / decision-maker access': 'Professional building partnerships across K-12 schools and working directly with principals, school owners and education decision-makers.',
}
NEGATIVE = [
    'Software developer or technical engineer with no school education responsibilities or school relationships.',
    'General business sales, marketing or finance professional with no evidence of K-12 school connections.',
    'University-only academic, student, or professional with no school leadership, school consulting or school network evidence.',
    'Professional background not supplied or insufficient information about school education relationships.'
]
FIELDS = ['name','profile_url','role','organisation','location','bio']
CSV_FIELDS = ['post_url','author','date','snippet', *FIELDS, 'comment_text']

class InputError(ValueError): pass
class AIError(RuntimeError): pass

def clean(value, limit=3000):
    if value is None: return ''
    if not isinstance(value, str): raise InputError('Text fields must be strings.')
    value = value.strip()
    if len(value) > limit: raise InputError(f'Text field exceeds {limit} characters.')
    return value

def canonical(value, demo=False, profile=False):
    value = clean(value, 2000)
    try:
        u = urlsplit(value)
        host = (u.hostname or '').lower()
        valid = host == 'example.invalid' if demo else (host == 'linkedin.com' or host.endswith('.linkedin.com'))
        path = u.path.rstrip('/')
        if u.scheme != 'https' or not valid or u.username or u.password or u.port or not path or not re.fullmatch(r'/[A-Za-z0-9_~%.:/@-]+', path):
            raise ValueError()
        if not demo and profile and not path.startswith('/in/'):
            raise ValueError()
        if not demo and not profile and not (path.startswith('/posts/') or path.startswith('/feed/update/') or path.startswith('/pulse/')):
            raise ValueError()
    except ValueError:
        raise InputError('Invalid HTTPS ' + ('test fixture' if demo else 'LinkedIn') + (' profile' if profile else ' post') + ' URL: ' + value[:150]) from None
    return 'https://' + ('example.invalid' if demo else 'www.linkedin.com') + path

def validate(posts, demo=False):
    if not isinstance(posts,list) or not posts or len(posts)>1000: raise InputError('Dataset must contain 1–1,000 posts.')
    out=[]; seen=set(); count=0
    for p in posts:
        if not isinstance(p,dict): raise InputError('Each post must be an object.')
        url=canonical(p.get('post_url'),demo)
        if url in seen: raise InputError('Duplicate post URL: '+url)
        seen.add(url)
        author=clean(p.get('author'),300); snippet=clean(p.get('snippet'))
        try: day=date.fromisoformat(clean(p.get('date'),10))
        except ValueError: raise InputError('Post date must be YYYY-MM-DD.') from None
        if day>date.today(): raise InputError('Post date cannot be in the future.')
        if not author or not snippet: raise InputError('Each post needs author and snippet.')
        commenters=p.get('commenters')
        if not isinstance(commenters,list): raise InputError('Each post needs a commenters array (empty if none).')
        count+=len(commenters)
        if count>10000: raise InputError('Maximum 10,000 supplied commenter rows.')
        rows=[]
        for c in commenters:
            if not isinstance(c,dict): raise InputError('Each commenter must be an object.')
            row={k:clean(c.get(k), 3000 if k=='bio' else 2000 if k=='profile_url' else 300) for k in FIELDS}
            row['profile_url']=canonical(row['profile_url'],demo,True)
            if not row['name']: raise InputError('Commenter name is required.')
            row['comment_text']=clean(c.get('comment_text'),3000)
            rows.append(row)
        out.append({'post_url':url,'author':author,'date':day.isoformat(),'snippet':snippet,'commenters':rows})
    return out

def parse_import(raw, fmt):
    if not isinstance(raw,str) or not raw.strip(): raise InputError('Choose a non-empty CSV or JSON file.')
    if fmt=='json':
        try: obj=json.loads(raw.lstrip('\ufeff'))
        except ValueError as e: raise InputError('Invalid JSON: '+str(e)) from None
        return validate(obj.get('posts') if isinstance(obj,dict) else obj)
    if fmt!='csv': raise InputError('Use CSV or JSON.')
    reader=csv.DictReader(io.StringIO(raw.lstrip('\ufeff')))
    if not reader.fieldnames or not set(CSV_FIELDS[:6]).issubset(reader.fieldnames):
        raise InputError('CSV requires columns: '+', '.join(CSV_FIELDS[:6]))
    posts={}
    for row in reader:
        if None in row: raise InputError('CSV row contains too many fields.')
        url=canonical(row.get('post_url'))
        info={k:clean(row.get(k)) for k in CSV_FIELDS[:4]}; info['post_url']=url
        p=posts.setdefault(url,{**info,'commenters':[]})
        if any(p[k]!=info[k] for k in info): raise InputError('Conflicting post metadata for '+url)
        if any(clean(row.get(k)) for k in [*FIELDS,'comment_text']): p['commenters'].append({k:row.get(k) for k in [*FIELDS,'comment_text']})
    return validate(list(posts.values()))

def fixture():
    return validate(json.loads((ROOT/'data'/'test_dataset.json').read_text(encoding='utf-8'))['posts'],True)

def discover(posts, phrase):
    phrase=' '.join(clean(phrase,200).casefold().split())
    if not phrase: raise InputError('Enter a search phrase.')
    return sorted((p for p in posts if phrase in ' '.join(p['snippet'].casefold().split())),key=lambda p:(p['date'],p['post_url']),reverse=True)[:5]

def deduplicate(posts):
    people={}
    for p in posts:
        for c in p['commenters']:
            key=c['profile_url']; row=people.setdefault(key,{**{k:c[k] for k in FIELDS},'post_urls':[], 'profile_conflicts':[], 'comments':[]})
            for k in FIELDS:
                if not row[k] and c[k]: row[k]=c[k]
                elif c[k] and c[k]!=row[k] and k not in row['profile_conflicts']: row['profile_conflicts'].append(k)
            if p['post_url'] not in row['post_urls']: row['post_urls'].append(p['post_url'])
            if c.get('comment_text'):
                item={'post_url':p['post_url'],'text':c['comment_text']}
                if item not in row['comments']: row['comments'].append(item)
    return list(people.values())

def ollama(path,payload=None,timeout=180):
    req=Request(BASE+path,data=None if payload is None else json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
    try:
        with urlopen(req,timeout=timeout) as res: return json.load(res)
    except HTTPError as e:
        raise AIError(f'Ollama HTTP {e.code}. Check the model with ollama list; run ollama pull {MODEL}.') from None
    except (URLError, TimeoutError, OSError, ValueError) as e:
        raise AIError(f'Ollama request failed: {e}. Start Ollama and check {BASE}.') from None

def status():
    try:
        tags=ollama('/api/tags',timeout=4).get('models',[])
        names=[m.get('name','') for m in tags]
        installed=MODEL in names or MODEL+':latest' in names
        return {'connected':True,'installed':installed,'model':MODEL,'models':names}
    except AIError as e: return {'connected':False,'installed':False,'model':MODEL,'message':str(e)}

def embed(texts):
    vectors=[]
    for start in range(0,len(texts),16):
        batch=texts[start:start+16]
        result=ollama('/api/embed',{'model':MODEL,'input':batch,'truncate':True})
        v=result.get('embeddings')
        if not isinstance(v,list) or len(v)!=len(batch): raise AIError('Invalid embedding response. Choose an embedding model.')
        vectors.extend(v)
    if not vectors or not isinstance(vectors[0],list) or not vectors[0]: raise AIError('Empty embeddings.')
    dim=len(vectors[0]); normalized=[]
    for v in vectors:
        if not isinstance(v,list) or len(v)!=dim or any(not isinstance(x,(float,int)) or not math.isfinite(x) for x in v): raise AIError('Invalid vector from Ollama.')
        norm=math.sqrt(sum(x*x for x in v))
        if not norm: raise AIError('Zero-length vector from Ollama.')
        normalized.append([x/norm for x in v])
    return normalized

def dot(a,b): return sum(x*y for x,y in zip(a,b))

def analyze_comments(people, phrase):
    """Independent topical engagement analysis, not proof of professional qualifications."""
    target='Substantive discussion of '+phrase+'; school partnerships, school decision-makers, education consulting or K-12 institutional sales.'
    generic='Generic acknowledgement, greeting, congratulations or job interest without discussion of the topic.'
    entries=[c for p in people for c in p['comments']]
    if entries:
        vectors=embed([target,generic]+[c['text'] for c in entries])
        for c,v in zip(entries,vectors[2:]):
            margin=dot(v,vectors[0])-dot(v,vectors[1])
            c['topic_score']=round(100/(1+math.exp(-10*margin)),1)
            c['interpretation']='Topic-related discussion' if c['topic_score']>=70 else 'Limited or mixed topic evidence' if c['topic_score']>=45 else 'Generic or off-topic engagement'
    for p in people:
        p['comment_count']=len(p['comments'])
        p['comment_topic_score']=round(sum(c['topic_score'] for c in p['comments'])/len(p['comments']),1) if p['comments'] else None
        p['comment_analysis']='Comment topic scores measure text relevance only, not professional qualifications.' if p['comments'] else 'No comment text supplied; comment topic analysis unavailable.'
    return people

def rank(people):
    if not people: return []
    valid=[p for p in people if any(p[k] for k in ('role','organisation','bio'))]
    labels=list(POSITIVE); anchors=list(POSITIVE.values())+NEGATIVE
    if valid:
        descriptions=['; '.join(k+': '+p[k] for k in ('role','organisation','bio') if p[k])[:4000] for p in valid]
        vectors=embed(anchors+descriptions); n=len(anchors)
        for p,v in zip(valid,vectors[n:]):
            sims=[dot(v,a) for a in vectors[:n]]
            best=max(range(len(labels)),key=lambda i:sims[i]); neg=max(sims[len(labels):]); margin=sims[best]-neg
            score=round(100/(1+math.exp(-10*margin)),1)
            band='High' if score>=70 else 'Medium' if score>=45 else 'Low'
            evidence='; '.join(p[k][:180] for k in ('role','organisation','bio') if p[k])
            p.update(score=score,relevance=band,indicator=labels[best] if margin>0 else 'No clear positive match',closest_target=labels[best],positive_similarity=round(sims[best],4),negative_similarity=round(neg,4),explanation=f'Semantic comparison favors {"the target: "+labels[best] if margin>0 else "a non-target or insufficient-context reference"} (margin {margin:+.3f}). Supplied evidence: {evidence}. This is an estimate, not verification of relationships.')
    for p in people:
        if not any(p[k] for k in ('role','organisation','bio')):
            p.update(score=None,relevance='Unassessed',indicator='Insufficient information',closest_target=None,positive_similarity=None,negative_similarity=None,explanation='No professional role, organisation or biography was supplied; cannot assess reliably.')
    people.sort(key=lambda p:(p['score'] is None,-(p['score'] or 0),p['profile_url']))
    for i,p in enumerate(people,1): p['rank']=i if p['score'] is not None else None
    return people

def run(payload):
    if not isinstance(payload,dict): raise InputError('Expected a JSON object.')
    mode=payload.get('mode'); phrase=clean(payload.get('phrase'),200)
    if mode=='demo': posts=fixture(); source='Synthetic test fixtures; no real people or LinkedIn URLs.'
    elif mode=='import':
        if payload.get('authorized') is not True: raise InputError('Confirm that you are authorised to use the supplied data.')
        posts=parse_import(payload.get('raw'),payload.get('format')); source='User-supplied data; completeness and access rights not independently verified.'
    elif mode in ('snapshot','live','manual'):
        import public_search
        posts=public_search.selected(payload); source={'snapshot':'Bundled public snapshot with supplied commenter records; partial coverage.', 'live':'Tavily web-index discovery with supplied commenter records; coverage is partial or unknown.', 'manual':'Browser / manually supplied post links and commenter records; coverage is partial or unknown.'}[mode]
    else: raise InputError('Choose a data source.')
    selected=posts if mode in ('snapshot','live','manual') else discover(posts,phrase); people=deduplicate(selected); analyze_comments(people,phrase); ranked=rank(people)
    return {'phrase':phrase,'mode':mode,'source':source,'model':MODEL,'method':'Ollama semantic embeddings; separate comment topic analysis and professional relevance ranking','generated_at':datetime.now(timezone.utc).isoformat(),'posts':selected,'people':ranked,'stats':{'posts':len(selected),'commenter_rows':sum(len(p['commenters']) for p in selected),'unique_profiles':len(people),'high_relevance':sum(p['relevance']=='High' for p in ranked),'assessed':sum(p['score'] is not None for p in ranked),'comments_analyzed':sum(p['comment_count'] for p in ranked),'commenters_with_text':sum(bool(p['comments']) for p in ranked)},'warnings':(['Public search results may be related rather than exact matches. Comment coverage is not complete or independently verified.'] if mode in ('snapshot','live','manual') else [])+(['Fewer than 5 matching posts in the supplied dataset.'] if len(selected)<5 else [])+(['No professional context to score.' ] if people and not any(p['score'] is not None for p in ranked) else [])}
