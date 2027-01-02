"""새 공고 가운데 자기소개서 문항을 아직 확인하지 않은 것을 찾고, 확인한 결과를 index.html에 넣는다.

찾기: python essay.py
넣기: python essay.py --add 결과.json
  결과.json: {"checked":["공고번호",...], "forms":[{"ids":["공고번호",...],"len":"500자","q":["무엇을 묻는지 짧게",...],"note":""}]}
  checked에는 읽어 본 공고를 모두 적는다(문항이 없던 공고도 적어야 다시 알리지 않는다).
"""
import json,os,re,sys
sys.stdout.reconfigure(encoding='utf-8')
PAGE=os.path.join(os.path.dirname(os.path.abspath(__file__)),'index.html')
LINK='https://job.alio.go.kr/recruitview.do?idx='

def load(path=PAGE):
    s=open(path,encoding='utf-8',newline='').read();g=lambda k:json.JSONDecoder().raw_decode(s,s.index(k)+len(k))
    return s,g('window.DATA=')[0],g('window.ESSAY=')

def shown(D):  # 사이트에 보이는 접수 중 공고 (의사직 등 따로 뺀 공고 제외, 인턴과 채용공고에 겹치면 한 번만)
    day=D['upd'][2:].replace('-','.');out={}
    for x in D['interns']+D['jobs']:
        if x[6]>=day and not (len(x)>11 and x[11]): out.setdefault(x[0],(x[6],x[2],x[1],x[0]))
    return out

def pending(path=PAGE):
    """[(마감, 기관, 제목, 공고번호), ...] 마감이 가까운 것부터"""
    _,D,(E,_e)=load(path);done=set(E.get('chk',[]))|set(E['job'])
    return sorted(v for k,v in shown(D).items() if k not in done)

def add(r,path=PAGE):
    s,D,(E,end)=load(path);live=shown(D);known={x[0] for x in D['interns']+D['jobs']}
    ids=[i for f in r['forms'] for i in f['ids']]
    bad=[i for i in ids+r['checked'] if i not in known]
    if bad or len(ids)!=len(set(ids)): sys.exit(f'공고번호를 확인하세요: {bad or "겹치는 번호가 있습니다"}')
    if re.search('[<>]',json.dumps(r,ensure_ascii=False)): sys.exit('< 나 > 기호는 쓸 수 없습니다')
    for f in r['forms']:
        if not f['q'] or any(not isinstance(q,str) or not q.strip() or len(q)>60 or re.search('[<>]',q) for q in f['q']): sys.exit(f'문항을 확인하세요: {f}')
    old=[(E['form'][n],i) for i,n in E['job'].items() if i in known and i not in ids]
    form,job=[],{}
    for f,i in old+[([f.get('len',''),f['q'],f.get('note','')],i) for f in r['forms'] for i in f['ids']]:
        if f not in form: form.append(f)
        job[i]=form.index(f)
    E.update(form=form,job=job,chk=sorted((set(E.get('chk',[]))|set(r['checked'])|set(ids))&set(live)))
    a=s.index('window.ESSAY=')+len('window.ESSAY=')
    s=s[:a]+json.dumps(E,ensure_ascii=False,separators=(',',':'))+s[end:]
    with open(path,'w',encoding='utf-8',newline='') as f: f.write(s)
    print(f'문항을 넣은 공고 {len(ids)}건, 확인한 공고 {len(r["checked"])}건, 남은 공고 {len(pending(path))}건')

if __name__=='__main__':
    if sys.argv[1:2]==['--add']: add(json.load(open(sys.argv[2],encoding='utf-8')))
    else:
        p=pending();print(f'문항을 확인할 새 공고 {len(p)}건')
        for end,n,t,i in p: print(f'- {n}: {t} ({end} 마감) {LINK}{i}')
