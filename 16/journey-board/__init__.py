import check50
import json
import subprocess
from bs4 import BeautifulSoup, Comment

TASK = "journey-board"

@check50.check()
def files():
    """Both required files exist"""
    check50.exists("index.html", "script.js")

@check50.check(files)
def behavior():
    """Page structure and interactive behavior meet the requirements"""
    html = open("index.html", encoding="utf-8").read()
    soup = BeautifulSoup(html, "html.parser")
    if not soup.body or not soup.find("script", src="script.js"):
        raise check50.Failure("Include a body and load script.js")
    if TASK == "empty-page":
        children = [x for x in soup.body.children if not isinstance(x, Comment) and (getattr(x, "name", None) or str(x).strip())]
        if len(children) != 2 or getattr(children[0], "name", None) != "div" or children[0].get("id") != "app" or children[0].get_text(strip=True) or children[0].find() or getattr(children[1], "name", None) != "script" or children[1].get("src") != "script.js":
            raise check50.Failure("Body must contain only the empty app div and script")
        import re
        styles = soup.find_all("style")
        css = re.sub(r"/\*.*?\*/", "", "".join(x.get_text() for x in styles), flags=re.S)
        if len(styles) != 1 or not re.fullmatch(r"\s*\.following\s*\{[^{}]*\}\s*", css) or soup.find("link", rel=lambda v: v and "stylesheet" in v):
            raise check50.Failure("The only CSS rule must be .following")
        if not soup.title or soup.title.get_text(strip=True) != "My Profile":
            raise check50.Failure("Page title must be My Profile")
    def node(tag):
        return {"tag": tag.name, "attrs": dict(tag.attrs), "children": [node(c) if getattr(c, "name", None) else str(c) for c in tag.children if not isinstance(c, Comment)]}
    tree = node(soup.body)
    source = open("script.js", encoding="utf-8").read()
    try:
        result = subprocess.run(["node", "-e", HARNESS, TASK, json.dumps(tree), source], capture_output=True, text=True, timeout=8)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise check50.Failure("Could not run JavaScript", help=str(e))
    if result.returncode:
        raise check50.Failure("Behavior did not match the task", help=(result.stderr or result.stdout)[-1800:])

HARNESS = r"""
const vm = require('vm');
const task=process.argv[1], tree=JSON.parse(process.argv[2]), source=process.argv[3];
function assert(ok, msg) { if(!ok) throw Error(msg); }
function page(saved={}) {
 let timers=new Map(), next=1;
 class Element {
  constructor(tag) {this.tagName=tag.toUpperCase(); this.children=[]; this.parentNode=null; this.attributes={}; this.style={}; this.value=''; this.listeners={}; this._text=''; this._classes=new Set();
   this.classList={add:(...a)=>a.forEach(x=>this._classes.add(x)), remove:(...a)=>a.forEach(x=>this._classes.delete(x)), contains:x=>this._classes.has(x), toggle:(x,force)=>{let yes=force===undefined?!this._classes.has(x):!!force; yes?this._classes.add(x):this._classes.delete(x);return yes;}};
  }
  set id(v){this.attributes.id=v} get id(){return this.attributes.id||''}
  set className(v){this._classes=new Set(String(v).split(/\s+/).filter(Boolean))} get className(){return [...this._classes].join(' ')}
  setAttribute(k,v){this.attributes[k]=String(v);if(k==='class')this.className=v;if(k==='value')this.value=String(v)}
  getAttribute(k){return this.attributes[k]??null} set href(v){this.setAttribute('href',v)} get href(){return this.getAttribute('href')} set target(v){this.setAttribute('target',v)} get target(){return this.getAttribute('target')}
  appendChild(c){if(c.parentNode)c.parentNode.removeChild(c);this.children.push(c);c.parentNode=this;return c} append(...xs){xs.forEach(x=>this.appendChild(typeof x==='string'?text(x):x))} removeChild(c){this.children.splice(this.children.indexOf(c),1);c.parentNode=null;return c}
  set textContent(v){this.children=[];this._text=String(v??'')} get textContent(){return this._text+this.children.map(c=>c.textContent).join('')}
  set innerText(v){this.textContent=v} get innerText(){return this.textContent}
  set innerHTML(v){this.children=[];this._text=String(v??'').replace(/<[^>]*>/g,'').replace(/&amp;/g,'&')} get innerHTML(){return this.textContent}
  addEventListener(t,f){(this.listeners[t]??=[]).push(f)}
  dispatchEvent(e){e.target=this;e.currentTarget=this;e.defaultPrevented=false;e.preventDefault=()=>{e.defaultPrevented=true};for(const f of this.listeners[e.type]||[])f.call(this,e);return !e.defaultPrevented}
  click(){return this.dispatchEvent({type:'click'})}
  querySelector(s){return find(this,s)} querySelectorAll(s){return all(this,s)}
 }
 function text(v){let x=new Element('#text');x._text=v;return x}
 function build(n){if(typeof n==='string')return text(n);let x=new Element(n.tag);for(const [k,v] of Object.entries(n.attrs))x.setAttribute(k,Array.isArray(v)?v.join(' '):v);for(const c of n.children)x.appendChild(build(c));return x}
 let body=build(tree);
 function matches(e,s){if(s.startsWith('#'))return e.id===s.slice(1);if(s.startsWith('.'))return e.classList.contains(s.slice(1));return e.tagName.toLowerCase()===s.toLowerCase()}
 function all(e,s){let out=[];for(const c of e.children){if(matches(c,s))out.push(c);out.push(...all(c,s))}return out} function find(e,s){return all(e,s)[0]||null}
 let document={body,querySelector:s=>matches(body,s)?body:find(body,s),querySelectorAll:s=>all(body,s),getElementById:id=>find(body,'#'+id),createElement:t=>new Element(t),createTextNode:text,addEventListener:(t,f)=>{if(t==='DOMContentLoaded')f()}};
 let localStorage={getItem:k=>Object.hasOwn(saved,k)?String(saved[k]):null,setItem:(k,v)=>{saved[k]=String(v)},removeItem:k=>delete saved[k],clear:()=>Object.keys(saved).forEach(k=>delete saved[k])};
 let ctx={document,localStorage,console,setInterval:(f,ms)=>{let id=next++;timers.set(id,{f,ms});return id},clearInterval:id=>timers.delete(id),setTimeout:(f)=>{f();return 1},clearTimeout:()=>{}};ctx.window=ctx;
 vm.runInNewContext(`globalThis.__counts = {each: 0, filter: 0}; const originalEach = Array.prototype.forEach, originalFilter = Array.prototype.filter; Array.prototype.forEach = function(...args) { __counts.each++; return originalEach.apply(this, args); }; Array.prototype.filter = function(...args) { __counts.filter++; return originalFilter.apply(this, args); };` + source,ctx,{timeout:1000});
 return {document,saved,counts:ctx.__counts,tick(n=1){for(let i=0;i<n;i++)for(const [id,t] of [...timers])if(timers.has(id)){assert(t.ms===1000,'interval must be 1000ms');t.f()}}, timers};
}
const get=(p,id)=>{let x=p.document.getElementById(id);assert(x,'missing #'+id);return x};
const txt=e=>e.textContent.trim(); const click=e=>e.click();
if(task==='lamp-switch') {let p=page(),l=get(p,'lamp'),b=get(p,'switch');assert(!l.classList.contains('on')&&txt(b)==='Turn on','initial lamp');click(b);assert(l.classList.contains('on')&&txt(b)==='Turn off','first click');click(b);assert(!l.classList.contains('on')&&txt(b)==='Turn on','second click')}
if(task==='name-badge') {let p=page(),i=get(p,'name'),b=get(p,'badge'),c=get(p,'counter');for(const [v,t,n,w] of [['Sara','Sara','4 / 20',false],['Mohamed Abdelrahman','Mohamed Abdelrahman','19 / 20',true],['','Your name','0 / 20',false]]){i.value=v;i.dispatchEvent({type:'input'});assert(txt(b)===t&&txt(c)===n&&c.classList.contains('warn')===w,'input '+v)}}
if(task==='remember-me') {let p=page(),f=get(p,'welcome-form'),i=get(p,'username'),g=get(p,'greeting');i.value='  ';assert(!f.dispatchEvent({type:'submit'}),'prevent default');assert(txt(g)==='Please enter your name'&&!p.saved.username,'empty submission');i.value=' Sara ';assert(!f.dispatchEvent({type:'submit'}),'prevent default');assert(p.saved.username==='Sara'&&txt(g)==='Welcome, Sara','save trimmed name');let q=page(p.saved);assert(txt(get(q,'greeting'))==='Welcome back, Sara','reload greeting')}
if(task==='empty-page') {let p=page(),a=get(p,'app'),card=a.querySelector('div');assert(card&&card.querySelector('h2')&&txt(card.querySelector('h2'))&&card.querySelector('p'),'card content');let link=card.querySelector('a'),btn=card.querySelector('button');assert(link&&txt(link)==='View my GitHub'&&link.getAttribute('href')&&link.target==='_blank'&&btn,'link and button');let ps=card.querySelectorAll('p');let followers=ps.find(x=>txt(x).startsWith('Followers:'));assert(followers&&txt(followers)==='Followers: 120'&&txt(btn)==='Follow','initial followers');for(let [label,num,on] of [['Following','121',true],['Follow','120',false]]){click(btn);assert(txt(btn)===label&&txt(followers)==='Followers: '+num&&btn.classList.contains('following')===on,'follow toggle')}for(const k of ['width','padding','backgroundColor','borderRadius','textAlign','fontFamily'])assert(card.style[k], 'card style '+k)}
if(task==='focus-timer') {let p=page({rounds:'2'}),d=get(p,'display'),r=get(p,'rounds'),m=get(p,'message'),s=get(p,'start'),pause=get(p,'pause'),reset=get(p,'reset');assert(txt(r)==='Rounds completed: 2'&&txt(d)==='1:00','initial state');click(s);p.tick();assert(txt(d)==='0:59','first tick');click(s);p.tick();assert(txt(d)==='0:58','duplicate start');click(pause);p.tick(3);assert(txt(d)==='0:58','pause');click(s);p.tick();assert(txt(d)==='0:57','resume');click(reset);assert(txt(d)==='1:00'&&!txt(m)&&!d.classList.contains('ending'),'reset');p.tick();assert(txt(d)==='1:00','reset stops timer');click(s);p.tick(50);assert(txt(d)==='0:10'&&d.classList.contains('ending'),'ending');p.tick(10);assert(txt(d)==='0:00'&&txt(m)==='Round complete! Take a break.'&&txt(r)==='Rounds completed: 3'&&p.saved.rounds==='3','completion');p.tick(5);click(s);p.tick(2);assert(txt(d)==='0:00'&&p.saved.rounds==='3','must stay at zero');click(reset);assert(!d.classList.contains('ending')&&!txt(m),'reset clears ending and message')}
if(task==='journey-board') {let p=page(),board=get(p,'board'),progress=get(p,'progress'),bar=get(p,'bar'),cert=get(p,'certificate');let items=board.querySelectorAll('li'), names=['HTML','CSS','Flexbox','JavaScript Basics','Arrays & Functions','DOM & BOM'];assert(items.length===6&&items.every((e,i)=>txt(e).includes(names[i])),'six topics');let buttons=items.map(e=>e.querySelector('button'));assert(buttons.every(b=>b&&txt(b)==='Done'),'buttons');function state(n,pct){assert(txt(progress)===`${n} / 6 topics (${pct}%)`&&bar.style.width===pct+'%','progress '+n)}state(0,0);assert(!txt(cert),'initial certificate');assert(p.counts.each === 1 && p.counts.filter > 0, 'build once using forEach and count using filter');click(buttons[0]);state(1,17);buttons.slice(1,3).forEach(click);state(3,50);assert(items.slice(0,3).every((e,i)=>e.classList.contains('done')&&txt(buttons[i])==='Undo')&&!txt(cert),'half complete');buttons.slice(3).forEach(click);state(6,100);assert(txt(cert).includes('Certificate Unlocked')&&txt(cert).includes(new Date().toLocaleDateString()),'certificate and date');click(buttons[0]);state(5,83);assert(p.counts.each === 1, 'do not rebuild the list');assert(!txt(cert)&&!items[0].classList.contains('done')&&txt(buttons[0])==='Done','undo')}
"""
