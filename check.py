"""주요 기관 57곳에 새 공채가 올라왔는지 찾는다 (읽기만 하고 index.html은 바꾸지 않는다).

먼저 python update.py 로 공고를 새로 받은 뒤 실행: python check.py
"""
import json,os,re,sys
sys.stdout.reconfigure(encoding='utf-8')
s=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'index.html'),encoding='utf-8').read()
D=json.loads(re.search(r'window\.DATA=(\{.*?\});\n',s,re.S).group(1))
key=lambda n:re.sub(r'\(주\)|㈜|주식회사|\s','',n)
orgs={key(o['n']):o for o in D['orgs']}
SKIP=re.compile(r'고졸|장애|보훈|제한경쟁|경력직|별정직|전문직|공무직|업무지원직|운용직|의사|재공고')
new=[]
for idx,title,org,loc,typ,reg,end,_,career,edu,cnt,*_r in D['jobs']:
    o=orgs.get(key(org))
    if o and '정규직' in typ and '비정규직' not in typ and '신입' in (career or '') and reg>o['reg'] and idx!=o['i'] and not SKIP.search(title):
        new.append((end,o['n'],title,cnt,o['reg'],idx))
print(f"공고 기준일 {D['upd']}, 새 공채 {len(new)}건")
for end,n,t,c,r,i in sorted(new): print(f"- {n}: {t} ({c}, {end} 마감)\n  사이트는 {r} 공고 기준 / https://job.alio.go.kr/recruitview.do?idx={i}")
