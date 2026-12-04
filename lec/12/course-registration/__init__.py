import re
from html.parser import HTMLParser
import check50
from bs4 import BeautifulSoup

TASK = 'course-registration'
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
    header=s.find('header'); nav=s.find('nav'); main=s.find('main'); form=main.find('form') if main else None
    need(header and text(header.find('h1')), 'Add a header with the academy name')
    need(nav and [a.get_text(' ',strip=True).lower() for a in nav.find_all('a')]==['home','courses','register'] and all(a.get('href')=='#' for a in nav.find_all('a')), 'Add the three navigation links')
    fields=[form.find('input',attrs={'type':'text'}),form.find('input',attrs={'type':'email'}),form.find('select')] if form else []
    need(len(fields)==3 and labels(form,fields), 'Connect labels to name, email, and track fields')
    need([o.get_text(' ',strip=True).lower() for o in fields[2].find_all('option')]==['frontend','backend','full stack'], 'Add the three track options')
    need(form.find('button',attrs={'type':'submit'}) and text(form.find('button',attrs={'type':'submit'})), 'Add a submit button')
    footer=s.find('footer'); need(footer and footer.find('p') and re.search(r'copyright\s+2026\s+\S+',footer.find('p').get_text(' ',strip=True),re.I), 'Add copyright 2026 and your name')

def check_css():
    pass
