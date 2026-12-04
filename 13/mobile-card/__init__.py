import re
from html.parser import HTMLParser
import check50
from bs4 import BeautifulSoup

TASK = 'mobile-card'
VOID = set('area base br col embed hr img input link meta param source track wbr'.split())
def fail(message):
    raise check50.Failure(message)
def need(ok, message):
    if not ok: fail(message)
def read(path):
    with open(path, encoding='utf-8', errors='replace') as f: return f.read()
def clean_html(): return re.sub(r'<!--.*?-->', '', read('index.html'), flags=re.S)
def clean_css(): return re.sub(r'/\*.*?\*/', '', read('style.css'), flags=re.S)
class Tags(HTMLParser):
    def __init__(self):
        super().__init__(); self.stack=[]; self.errors=[]
    def handle_starttag(self, tag, attrs):
        if tag not in VOID: self.stack.append(tag)
    def handle_startendtag(self, tag, attrs): pass
    def handle_endtag(self, tag):
        if tag in VOID: return
        if not self.stack or self.stack[-1] != tag: self.errors.append(tag)
        else: self.stack.pop()
def text(el): return el and bool(el.get_text(' ', strip=True))
def image(el):
    if not el: return False
    src=el.get('src','').strip()
    return bool(src and src not in ('#','.', '/') and not re.match(r'(?i)^(javascript|data:text):', src) and el.get('alt','').strip())
def labels(form, fields):
    if not form: return False
    for field in fields:
        if not field or not field.get('id'): return False
        if not any(l.get('for') == field['id'] and text(l) for l in form.find_all('label')): return False
    return len({f['id'] for f in fields}) == len(fields)
def rules():
    result=[]
    for sels, body in re.findall(r'([^{}]+)\{([^{}]*)\}', clean_css()):
        decl={}
        for part in body.split(';'):
            if ':' in part:
                k,v=part.split(':',1); decl[k.strip().lower()]=v.strip().lower()
        result.append(([re.sub(r'\s+', ' ', s.strip().lower()) for s in sels.split(',')],decl))
    return result
def props(selector):
    out={}
    for sels, ds in rules():
        if selector in sels: out.update(ds)
    return out
def has(d, *names): return all(d.get(x,'').strip() for x in names)
def border(d): return bool(d.get('border')) or has(d,'border-width','border-style','border-color')
def space(d, name, side):
    if d.get(name+'-'+side): return True
    vals=d.get(name,'').split()
    return bool(vals)
def centered(d):
    v=d.get('margin','').split()
    return (len(v)>=2 and v[1]=='auto' and (len(v)<4 or v[3]=='auto')) or (d.get('margin-left')=='auto' and d.get('margin-right')=='auto')
def color(v):
    v=re.sub(r'\s+', '', v.lower())
    aliases={'white':'#ffffff','#fff':'#ffffff','rgb(255,255,255)':'#ffffff','black':'#000000','#000':'#000000','rgb(0,0,0)':'#000000','red':'#ff0000','#f00':'#ff0000','rgb(255,0,0)':'#ff0000','blue':'#0000ff','#00f':'#0000ff','rgb(0,0,255)':'#0000ff'}
    if re.fullmatch(r'#[0-9a-f]{3}',v): v='#'+''.join(c*2 for c in v[1:])
    return aliases.get(v,v)
def val(d,k,v): return d.get(k,'').strip()==v
def bold(d): return d.get('font-weight') in ('bold','700','800','900')
def bg(d): return d.get('background-color') or d.get('background','')
def link(s): return any('stylesheet' in [x.lower() for x in l.get('rel',[])] and l.get('href','').strip()=='style.css' for l in s.find_all('link'))
@check50.check()
def structure():
    """HTML has a doctype, closed tags, and required content"""
    check50.exists('index.html')
    raw=clean_html(); need(re.search(r'<!doctype\s+html\s*>',raw,re.I), 'Missing HTML doctype')
    parser=Tags(); parser.feed(raw); need(not parser.errors and not parser.stack, 'Close HTML tags in the correct order')
    s=BeautifulSoup(raw,'html.parser')
    check_html(s)
@check50.check(structure)
def styles():
    """Required stylesheet rules are present"""
    if TASK in ('about-me','course-catalog','course-registration'): return
    check50.exists('style.css'); need(link(BeautifulSoup(clean_html(),'html.parser')), 'Link style.css as a stylesheet'); check_css()

def check_html(s):
    cards=s.select('div.card'); need(len(cards)==1, 'Add exactly one card'); c=cards[0]; children=c.find_all(recursive=False)
    need(len(children)==5 and [x.name for x in children]==['img','h2','p','p','button'] and image(children[0]) and text(children[1]) and text(children[2]) and text(children[3]) and 'price' in children[3].get('class',[]) and children[4].get('type')=='button' and children[4].get_text(strip=True).lower()=='buy', 'Add image, brand, description, price and Buy button in order')

def check_css():
    c=props('.card'); i=props('.card > img'); p=props('.price'); b=props('button'); h=props('button:hover'); group=any('h2' in sels and 'p' in sels and d.get('font-family','').endswith('sans-serif') for sels,d in rules()); need(val(c,'max-width','400px') and centered(c) and has(c,'padding','border-radius') and border(c) and bg(c), 'Style and center the card'); need(val(i,'width','100%') and val(i,'display','block') and group and has(p,'color') and bold(p), 'Style image and text'); need(bg(b) and has(b,'color','padding') and val(b,'border','none') and val(b,'cursor','pointer') and bg(h) and color(bg(h))!=color(bg(b)), 'Style button and hover')
