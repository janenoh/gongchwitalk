"""공공기관 취업톡(공취톡) 채용공고 자동 업데이트.

잡알리오에서 진행 중인 채용공고와 인턴 공고를 받아 같은 폴더의 index.html을 새로 고친다.
기관별 서류전형 배점, 자격증, 블라인드, 경쟁률은 바꾸지 않는다.
받은 자료가 이상하면 index.html을 그대로 두고 오류로 끝난다.

실행: python update.py   (Python 3.9 이상, 추가 설치 없음)
"""
import datetime,html,json,os,re,sys,time,urllib.parse,urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE=os.path.dirname(os.path.abspath(__file__)); PAGE=os.path.join(HERE,'index.html')
BASE='https://job.alio.go.kr/'
KST=datetime.timezone(datetime.timedelta(hours=9)); TODAY=datetime.datetime.now(KST).date()

def fetch(path,data=None):
    for t in range(4):
        try:
            q=urllib.request.Request(BASE+path,urllib.parse.urlencode(data,doseq=True).encode() if data else None,{'User-Agent':'Mozilla/5.0'})
            return urllib.request.urlopen(q,timeout=40).read().decode('utf-8','replace')
        except Exception as e: err=e; time.sleep(2+3*t)
    raise err
def rows(h):
    out=[]
    for tr in re.findall(r'<tr>(?:(?!</tr>).)*?name="idxs".*?</tr>',h,re.S):
        c=[re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',x))).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>',tr,re.S)]
        out.append(dict(idx=re.search(r'value="(\d+)"',tr).group(1),no=c[1],title=c[2],org=c[3],loc=c[4],type=c[5],reg=c[6],end=c[7][:8],st=c[8]))
    return out
def listing(days,**q):
    """등록일이 최근 days일 안인 공고 목록 전체"""
    q.update(s_date=(TODAY-datetime.timedelta(days=days)).strftime('%Y.%m.%d'),e_date=TODAY.strftime('%Y.%m.%d'))
    first=rows(fetch('recruit.do',{'pageNo':1,**q}))
    if not first: return []
    n=int(first[0]['no'].replace(',',''))
    def g(p): time.sleep(.3); return rows(fetch('recruit.do',{'pageNo':p,**q}))
    with ThreadPoolExecutor(4) as ex: rs=[r for x in ex.map(g,range(2,-(-n//10)+1)) for r in x]
    got={r['idx']:r for r in first+rs}
    if len(got)<n*.95: raise RuntimeError(f'목록을 다 받지 못함: {len(got)}/{n}')
    return list(got.values())
def text(h):
    h=re.sub(r'<!--.*?-->','',h,flags=re.S); h=re.sub(r'<(script|style).*?</\1>','',h,flags=re.S)
    return re.sub(r'\s*\n\s*','\n',html.unescape(re.sub(r'<[^>]+>','\n',h)))
def num(s):
    m=re.search(r'[\d,]+',s); return int(m.group(0).replace(',','')) if m else None
def proc(h):
    a=h.find('전형절차/방법'); e=h.find('id="tab-2"',a)
    if e<0:e=a+9000
    s=re.sub(r'<br\s*/?>','\n',h[a+12:e]); s=html.unescape(re.sub(r'<[^>]+>',' ',s))
    return re.sub(r'\s*\n\s*','\n',re.sub(r'[ \t\r]+',' ',s)).strip()
QUAL=re.compile(r'자기소개|자소서|지원동기|수행계획|계획서|능력소개서|기술서|정성|비계량|분야 적합성|책임감|성실성|발전가능성|문제해결')
QUANT=re.compile(r'어학|외국어|영어|자격증|자격사항|자격면허|교육\s*사항|경력|경험\s*(?:사항|활동)|정량|(?<!비)계량|학업성적|성적')
PASS=re.compile(r'적\s*[·ㆍ・/,.]?\s*부\b|적부|적격자?\s*전원|전원\s*(?:선발|합격)|충족자\s*(?:전원\s*)?선발|적격\s*[,/]\s*부적격|충족\s*(?:시|여부)')
START=re.compile(r'서류\s*(?:전형|심사|평가)(?!\s*(?:합격|발표|결과|일정|면제|성적|시|고득점|우수|기준|접수))|1\s*차\s*(?:전형)?\s*[:：]')
CUT=re.compile(r'2\s*차|2\s*단계|3\s*차|필기\s*(?:전형|시험)|면접|→|⇒|▶|->|인성검사|제출\s*서류|구비서류|증빙|접수\s*(?:기간|방법|처)|원서\s*접수|이메일|합격자?\s*발표|우대사항|동점자?\s*처리')
def seg(h):
    p=re.sub(r'\s+',' ',proc(h).split('<div')[0]); o=[]
    for m in START.finditer(p):
        s=p[m.end():m.end()+420]
        s=re.sub(r'^\s*\(?\s*1\s*차\s*(?:전형)?\s*\)?','',s)
        c=CUT.search(s); s=s[:c.start()] if c else s
        s=re.sub(r'동점자?[^,./)]{0,12}전원[^,./)]{0,8}','',s)
        s=re.sub(r'(?:자기소개서|입사지원서|직무능력소개서)[^,()]{0,6}\(\s*적\s*[·ㆍ/,]?\s*부[^)]*\)','적부',s)
        s=re.sub(r'(?:자격증|어학|외국어)[^,()]{0,8}(?:사본|제출)','',s)
        o.append(s)
    return o
def judge(h):
    for s in seg(h):
        a,b,c=bool(QUAL.search(s)),bool(QUANT.search(s)),bool(PASS.search(s))
        if a and b: return 'mix'
        if c and (a or not b) and not re.search(r'\d\s*배수|고득점',s): return 'pass'
        if c and a: return 'unk'
        if a: return 'qual'
        if b: return 'quant'
    return 'unk'
def field(h,k):
    t=text(h); m=re.search(re.escape(k)+r'\n([^\n]+)',t); return m.group(1).strip() if m else ''
DOC=re.compile('전문의|의사|교수|약사|약무|의무직|촉탁의|전임의|입원의학|건강증진센터|펠로우|Fellow|임상강사|전공의|응급실|수련의|인턴의|레지던트|별정직 직원모집')
def detail(i):
    try: h=fetch('recruitview.do?idx='+i); time.sleep(.2)
    except Exception: return None
    return h if '전형절차/방법' in h else None

def notice(h):
    """상세 페이지의 공고문 파일 [번호, 확장자]. 여러 개면 휴대폰에서도 잘 열리는 PDF를 먼저 고른다"""
    m=re.search(r'<th>공고문</th>\s*<td>(.*?)</td>',h,re.S); a=[]
    for no,name in re.findall(r'fileNo=(\d+)"[^>]*>([^<]*)',m.group(1) if m else ''):
        name=html.unescape(name).strip(); ext=name.rsplit('.',1)[-1].lower() if '.' in name else ''
        if not re.fullmatch('[a-z0-9]{2,5}',ext): ext='파일'
        rank={'pdf':0,'hwpx':1,'hwp':1,'docx':1,'doc':1,'jpg':2,'jpeg':2,'png':2}.get(ext,3)
        a.append((rank,bool(re.search('별첨|붙임|별지|서식|영문|직무기술|FAQ',name)),'공고' not in name,len(a),no,ext))
    return list(min(a)[4:]) if a else None
def official(h):
    """기관이 적어 둔 공고 주소 [주소, 그 공고로 바로 가면 1, 근무분야, 채용인원]. 첫 화면이나 게시판 목록이면 0"""
    f=[field(h,'근무분야')[:40],field(h,'채용인원')[:12]]
    m=re.search(r'공고 URL\s*:\s*([^\s"\'<>\\`]+)',text(h)); u=m.group(1).rstrip(',;.') if m else ''
    if u and not re.match('https?://',u,re.I): u='http://'+u if re.match(r'[\w-]+(\.[\w-]+)+',u) else ''
    try: q=urllib.parse.urlsplit(u); ok=q.scheme.lower() in('http','https') and re.fullmatch(r'[\w-]+(\.[\w-]+)+(:\d+)?',q.netloc) and len(u)<700
    except ValueError: ok=False
    if not ok: return ['',0,*f]
    return [u,direct(u),*f]
def direct(u):
    """그 공고로 바로 가는 주소면 1. 관리자용 주소나 열면 오류가 나는 곳은 0"""
    q=urllib.parse.urlsplit(u)
    if re.search(r'admin|komount\.or\.kr',q.netloc) or re.search(r'list\.\w+$',q.path,re.I): return 0
    num=[k for k,v in urllib.parse.parse_qsl(q.query) if re.fullmatch(r'\w*\d{2,}',v) and not re.search('page|menu|^mi$|^mid$|^pg|size|unit|rows|cate|code|token|ptidx|bbsid|bid|searc|^gubun',k,re.I)]
    path=re.sub(r'/page/\d+','',q.path)
    deep=bool(num or re.search(r'/(?:[\w-]*\d{2,})/?$',path) and re.search('view|detail|jobs|notice|announce|recruit|post|article|board',path,re.I))
    return int(deep)
def ids(x):
    """경쟁률 순위에 나오는 공고번호"""
    if isinstance(x,dict): return {i for v in x.values() for i in ids(v)}
    if not isinstance(x,list): return set()
    if len(x)>5 and isinstance(x[0],str) and isinstance(x[5],str) and x[5].isdigit(): return {x[5]}
    return {i for v in x for i in ids(v)}

def main():
    page=open(PAGE,encoding='utf-8').read()
    m=re.search(r'window\.DATA=(\{.*?\});\n',page,re.S)
    if not m: sys.exit('index.html에서 자료를 찾지 못했습니다')
    D=json.loads(m.group(1)); oldj={x[0]:x for x in D['jobs']}; oldi={x[0]:x for x in D['interns']}
    ing=listing(730,ing='2'); exp=listing(60,work_type=['R1060']); hire=listing(60,work_type=['R1070'])
    alive=sum(1 for x in D['jobs'] if x[6]>=TODAY.strftime('%y.%m.%d'))
    if len(ing)<max(50,alive*.5): sys.exit(f'진행 중 공고가 너무 적어 멈춥니다: {len(ing)}건 (기존 {alive}건)')
    ei={r['idx'] for r in exp}; hi={r['idx'] for r in hire}
    same=lambda o,r:o and o[1]==r['title'] and o[6]==r['end']
    inter={r['idx']:r for r in exp+hire if not re.search('전문의|교수|의사|전공의|수련의|인턴의',r['title'])}
    need=sorted({r['idx'] for r in ing if not same(oldj.get(r['idx']),r)}|{i for i,r in inter.items() if not same(oldi.get(i),r)})
    with ThreadPoolExecutor(4) as ex: H=dict(zip(need,ex.map(detail,need)))
    fail=[i for i in need if not H[i]]
    if len(fail)>max(10,len(need)*.2): sys.exit(f'상세 페이지를 너무 많이 받지 못해 멈춥니다: {len(fail)}/{len(need)}')
    # 받지 못한 공고도 목록에는 넣고 '원문 확인 필요'로 표시한다
    J=[]
    for r in ing:
        o=oldj.get(r['idx'])
        if same(o,r): J.append(o); continue
        h=H[r['idx']]
        J.append([r['idx'],r['title'],r['org'],r['loc'],r['type'],r['reg'],r['end'],judge(h) if h else 'unk',*[field(h,k) if h else '' for k in ('채용구분','학력정보','채용인원')],int(bool(DOC.search(r['title'])))])
    for i,r in inter.items():
        o=oldi.get(i); k=('e' if i in ei else '')+('h' if i in hi else '')
        if same(o,r): continue
        h=H[i]; oldi[i]=[i,r['title'],r['org'],r['loc'],k,r['reg'],r['end'],judge(h) if h else 'unk',o[8] if o else None,o[9] if o else None]
    keep=(TODAY-datetime.timedelta(days=395)).strftime('%Y.%m.%d')
    I=sorted((x for x in oldi.values() if x[5]>=keep),key=lambda x:x[5],reverse=True)
    F=D.get('files',{}); F.update({i:n for i,h in H.items() if h and (n:=notice(h))})
    use={x[0] for x in J+I}|{o[k] for o in D['orgs'] for k in ('i','si')}|ids(D['rank'])
    D['files']={i:F[i] for i in sorted(F) if i in use}
    # 접수 중인 공고는 기관 홈페이지의 공고 주소도 모은다
    W=D.get('web',{}); W.update({i:official(h) for i,h in H.items() if h}); today=TODAY.strftime('%y.%m.%d')
    live={x[0] for x in J+I if x[6]>=today}; miss=sorted(live-W.keys())
    with ThreadPoolExecutor(4) as ex: W.update({i:official(h) for i,h in zip(miss,ex.map(detail,miss)) if h})
    D['web']={i:W[i] for i in sorted(W) if i in live}
    new=len([1 for x in J if x[0] not in oldj]); D['jobs']=J; D['interns']=I; D['upd']=TODAY.isoformat()
    s=json.dumps(D,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    out=page[:m.start(1)]+s+page[m.end(1):]
    tmp=PAGE+'.tmp'
    with open(tmp,'w',encoding='utf-8',newline='\n') as f: f.write(out)
    os.replace(tmp,PAGE)
    print(f'{TODAY} 업데이트 완료: 진행 중 {len(J)}건(새 공고 {new}건), 인턴 {len(I)}건, 상세를 받지 못한 공고 {len(fail)}건')

if __name__=='__main__': main()
