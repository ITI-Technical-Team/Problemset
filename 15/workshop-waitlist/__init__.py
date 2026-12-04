TASK = 'workshop-waitlist'
FILENAME = 'index.html'
import check50
import re
import json
import subprocess
from bs4 import BeautifulSoup

@check50.check()
def exists():
    """Required submission exists"""
    check50.exists(FILENAME)

def source():
    text = open(FILENAME, encoding='utf-8').read()
    if FILENAME.endswith('.html'):
        soup = BeautifulSoup(text, 'html.parser')
        titles = {'cafe-order':'Cafe Order Desk','access-gate':'Access Code Gate','dom-magic':'Student Grade Calculator','workshop-waitlist':'Workshop Waitlist','grade-toolkit':'Grade Toolkit','course-shelf':'Course Shelf'}
        for tag in ('title', 'h1'):
            el = soup.find(tag)
            if not el or el.get_text().strip().lower() != titles[TASK].lower():
                raise check50.Failure('Incorrect or missing ' + tag)
        scripts = soup.find_all('script')
        if not scripts: raise check50.Failure('Missing script')
        if TASK != 'access-gate':
            css = re.sub(r'/\*.*?\*/', '', ' '.join(s.get_text() for s in soup.find_all('style')), flags=re.S).lower()
            rules = dict((s.strip(), b) for s,b in re.findall(r'([^{}]+)\{([^{}]*)\}', css))
            body = ' '.join(v for k,v in rules.items() if re.search(r'\bbody\b', k))
            heading = ' '.join(v for k,v in rules.items() if re.search(r'\bh1\b', k))
            if not re.search(r'font-family\s*:',body) or not re.search(r'background(?:-color)?\s*:',body) or not re.search(r'(?<![\w-])color\s*:',heading) or not re.search(r'text-align\s*:\s*center',heading+';'+body):
                raise check50.Failure('Body and heading styling is incomplete')
        return '\n'.join(s.get_text() for s in scripts)
    return text

def clean(js):
    # Preserve quoted strings while removing comments.
    pattern = r'''("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`)|//[^\n]*|/\*[\s\S]*?\*/'''
    return re.sub(pattern, lambda m: m.group(1) or ' ', js)

def execute(js, inputs=(), extra=''):
    harness = '''const vm=require('vm'); let logs=[], alerts=[], prompts=[]; let values=INPUTS; let ctx={console:{log:(...x)=>logs.push(x.length===1?x[0]:x.join(' '))},prompt:(s)=>{prompts.push(s);return values.shift()},alert:(x)=>alerts.push(String(x)),document:{getElementById:()=>({style:{},textContent:'',innerText:''})}}; vm.createContext(ctx); try {vm.runInContext(CODE,ctx,{timeout:1000}); let result=EXTRA; process.stdout.write(JSON.stringify({logs,alerts,prompts,result}));} catch(e) {process.stderr.write(String(e)); process.exit(1)}'''.replace('INPUTS',json.dumps(list(inputs))).replace('CODE',json.dumps(js)).replace('EXTRA',json.dumps(extra))
    # Evaluate extra inside the same lexical environment.
    harness=harness.replace('let result='+json.dumps(extra), 'let result=vm.runInContext('+json.dumps(extra or 'null')+',ctx,{timeout:1000})')
    try: p=subprocess.run(['node','-e',harness],capture_output=True,text=True,timeout=4)
    except (OSError, subprocess.TimeoutExpired) as e: raise check50.Failure('Unable to execute JavaScript: '+str(e))
    if p.returncode: raise check50.Failure('JavaScript execution failed: '+p.stderr[:300])
    return json.loads(p.stdout)

def require(ok, message):
    if not ok: raise check50.Failure(message)

@check50.check(exists)
def implementation():
    """Active JavaScript uses the required constructs and produces correct results"""
    js=source(); code=clean(js)
    patterns={
      'nile-ticket':[r'\bNumber\s*\(|\+\s*adultPrice'], 'handle-cleaner':[r'\.trim\s*\(',r'\.startsWith\s*\(',r'\.includes\s*\(',r'\.toLowerCase\s*\(',r'\.slice\s*\(',r'\.indexOf\s*\('],
      'lab-door':[r'\bif\s*\(',r'\belse\b',r'\?',r'&&'], 'office-queue':[r'\.'+x+r'\s*\(' for x in ['push','unshift','includes','pop','shift','join','slice','splice']],
      'quiz-review':[r'\bfor\s*\([^;]*;[^;]*;',r'\bbreak\b',r'\bcontinue\b'], 'pricing-helpers':[r'\bfunction\s+'+x+r'\s*\(' for x in ['addTax','withCoupon']],
      'cafe-order':[r'\bswitch\s*\(',r'\bNumber\s*\(|\+\s*\(?\s*prompt\s*\(',r'\.trim\s*\(',r'\.toLowerCase\s*\('], 'access-gate':[r'\bif\s*\(',r'\belse\s+if\b',r'\belse\b',r'\.trim\s*\(',r'\.toUpperCase\s*\(',r'\.toLowerCase\s*\(',r'\.startsWith\s*\('],
      'dom-magic':[r'\bNumber\s*\(|\+\s*\(?\s*prompt\s*\(',r'\.toFixed\s*\(\s*2\s*\)'], 'workshop-waitlist':[r'\.'+x+r'\s*\(' for x in ['pop','unshift','includes','join','slice']]+[r'\bfor\s*\([^;]*;[^;]*;',r'\bbreak\b'],
      'grade-toolkit':[r'\bfunction\s+'+x+r'\s*\(' for x in ['toPercent','letterFromPercent','report']]+[r'\bNumber\s*\(|\+\s*\(?\s*prompt\s*\('], 'course-shelf':[r'\bfunction\s+labelCourse\s*\(',r'\bfor\s*\([^;]*;[^;]*;',r'\.filter\s*\(']}
    for pat in patterns[TASK]: require(re.search(pat,code) is not None,'Missing required construct: '+pat)
    if TASK=='nile-ticket':
        x=execute(js); require(x['logs']==['150901',390,'Nile Screen | tickets total: 390 EGP'], 'Incorrect ticket totals')
        changed=re.sub(r'(adultPrice\s*=\s*)["\']150["\']',r'\g<1>"100"',js); require(execute(changed)['logs'][1]==290,'Total must use the price')
    elif TASK=='handle-cleaner':
        x=execute(js)['logs']; require(len(x)==6 and x[:4]==[16,True,True,'@omar_hassan.dev'] and x[4] in ['@Omar_Hassan','@omar_hassan'] and x[5] in ['dev','Dev'],'Incorrect cleaned handle')
        changed=js.replace(' @Omar_Hassan.Dev ',' @Ali.Test '); require(execute(changed)['logs'][0]==9,'Handle output must use raw input')
    elif TASK=='lab-door':
        for badge,late,role,want in [('true','false','student',['Enter','Student PC']),('false','false','staff',['Wait outside','Staff desk']),('true','true','staff',['Wait outside','Staff desk'])]:
            s=js
            for n,v in [('hasBadge',badge),('late',late),('role',json.dumps(role))]: s=re.sub(r'(\b'+n+r'\s*=\s*)(?:true|false|["\'][^"\']*["\'])',lambda m:m.group(1)+v,s,count=1)
            require(execute(s)['logs']==want,'Incorrect door decision for changed values')
    elif TASK=='office-queue': require(execute(js)['logs']==[True,'Nour','TA-Hany','Mona -> Karim',['Mona'],['Yara','Karim']],'Incorrect queue operations')
    elif TASK=='quiz-review':
        require(execute(js)['logs']==['Keep: 14','Keep: 19','Invalid score — stop'],'Incorrect quiz output')
        s=re.sub(r'(\bscores\s*=\s*)\[[^]]*\]',r'\g<1>[11,12,20,-1,19]',js,count=1); require(execute(s)['logs']==['Keep: 12','Keep: 20','Invalid score — stop'],'Loop must process changed scores')
    elif TASK=='pricing-helpers':
        x=execute(js,extra='[addTax(100),withCoupon(100,15)]'); require(x['logs']==[228,180,205.2] and x['result']==[114,85],'Incorrect pricing functions')
    elif TASK=='cafe-order':
        for drink,price in [(' latte ',55),('TEA',25),(' Juice ',35),('water',0)]:
            x=execute(js,['Sara',drink,'3']); require(x['prompts']==['Enter your name:','Enter drink (latte / tea / juice):','Enter quantity:'] and len(x['alerts'])==1,'Incorrect prompts or alert count'); a=x['alerts'][0]; require((a=='Unknown drink') if not price else all(z.lower() in a.lower() for z in ['Sara',drink.strip(),str(price),str(3*price),'3']), 'Incorrect cafe order')
    elif TASK=='access-gate':
        for c,s,w in [(' iti-lab ',' Yes ','Staff access granted'),('ITI-LAB','no','Student access granted'),('ITI-LAB','maybe','Access denied'),('iti-room','yes','Code format ok, but not authorized'),('guest','yes','Access denied')]:
            x=execute(js,[c,s]); require(x['alerts']==[w] and x['prompts']==['Enter access code:','Are you staff? (yes/no):'],'Incorrect access decision')
    elif TASK=='dom-magic':
        for name,grades,total,avg,result in [('Alice',[60,70,80],210,'70.00','Pass'),('Bob',[50,50,50],150,'50.00','Pass'),('Charlie',[40,45,35],120,'40.00','Fail')]:
            x=execute(js,[name]+list(map(str,grades))); require(len(x['prompts'])==4 and len(x['alerts'])==1 and all(str(v) in x['alerts'][0] for v in [name,*grades,total,avg,result]),'Incorrect grade calculation')
    elif TASK=='workshop-waitlist':
        expected=[5,'Omar','Ziad','Ziad',True,'VIP-Lina | Omar | Sara | Ali | Mona',['VIP-Lina','Omar','Sara'],'Seat 1: VIP-Lina','Seat 2: Omar','Seat 3: Sara','Mona found — stop scan']
        require(execute(js)['logs']==expected,'Incorrect waitlist output')
        changed=re.sub(r'([\"\'])Omar\1',lambda m:m.group(1)+'Heba'+m.group(1),js)
        require(execute(changed)['logs']==[5,'Heba','Ziad','Ziad',True,'VIP-Lina | Heba | Sara | Ali | Mona',['VIP-Lina','Heba','Sara'],'Seat 1: VIP-Lina','Seat 2: Heba','Seat 3: Sara','Mona found — stop scan'],'Waitlist output must use the array')
    elif TASK=='grade-toolkit':
        x=execute(js,['Nour','17','20'], '[toPercent(2,3), ...[90,89,80,79,60,59].map(letterFromPercent), report("Karim",9,20)]'); require(x['result']==[67,'A','B','B','C','C','F','Karim: 45% (F) - Fail'] and (x['alerts']+x['logs'])==['Nour: 85% (B) - Pass'],'Incorrect grade functions or report')
        require(re.search(r'function\s+report\s*\([^)]*\)\s*\{[\s\S]*?\btoPercent\s*\(',code) and re.search(r'function\s+report\s*\([^)]*\)\s*\{[\s\S]*?\bletterFromPercent\s*\(',code),'report must call both helpers')
    elif TASK=='course-shelf':
        x=execute(js,extra='labelCourse({title:"Testing",hours:7,open:false})'); logs=x['logs']; require(x['result']=='Testing (7h)' and len(logs)==6 and logs[:4]==['HTML Basics (4h)','CSS Flex Nav (3h)','JS Power Tools (5h)','Git for Teams (2h)'] and [c.get('title') for c in logs[4]]==['HTML Basics','JS Power Tools','Git for Teams'] and logs[5]==3,'Incorrect course labels or filter')
