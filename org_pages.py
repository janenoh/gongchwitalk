"""기관별 페이지를 만든다. 검색할 때 "한국전력공사 서류전형"처럼 기관 이름으로도 찾을 수 있게 한다.

내용은 index.html의 DATA에서만 가져오므로 따로 고칠 것이 없다. build_site.py가 공개할 때마다 부른다.
한 기관의 자료가 이상하면 그 기관만 건너뛰고, 첫 화면의 링크는 원래대로 둔다.
"""
import datetime,html,json,re
from urllib.parse import quote
e=lambda x:html.escape(str(x if x is not None else ''),quote=True)
M={'quant':'정량','qual':'정성','mix':'종합','pass':'적부','unk':'원문 확인 필요'}
MD={'quant':'어학·자격증·교육 등 점수 위주','qual':'자소서·논술 등 서술형 위주','mix':'정량과 정성을 함께 평가','pass':'기준만 맞으면 서류 통과','unk':'배점이 상세 페이지에 없음'}
G={'need':'기준 점수 필요','score':'점수에 반영','free':'요건 없음·언급 없음','unk':'원문 확인 필요'}
key=lambda n:re.sub(r'\(주\)|㈜|주식회사|\s','',n)
num=lambda n:'–' if n is None else f'{int(n) if n==int(n) else n:,}'
ALIO='https://job.alio.go.kr/recruitview.do?idx='
CSS='''.ob{background:#f8f1e3;border-bottom:1px solid #ece2cd}.ob .w{display:flex;justify-content:space-between;align-items:center;gap:12px;padding-top:14px;padding-bottom:14px}.ob a{text-decoration:none;color:var(--ink)}.ob .hm{font-size:22px;font-weight:800;letter-spacing:-.03em}.ob .hm i{font-style:normal;color:var(--quant)}.ob .al{font-weight:600;color:var(--quant)}
.op{max-width:760px;margin:0 auto;padding:28px 16px 48px}.op h1{display:block;font-size:clamp(25px,5vw,34px);line-height:1.3;letter-spacing:-.03em;margin:0 0 8px}.op .ld{margin:0 0 18px;color:var(--sub);font-size:17px}.op .dl{background:#fff;border:1px solid var(--line);border-radius:16px}.op h2{font-size:20px;margin:30px 0 10px}.op .dl h2{font-size:17px;margin:0 0 8px}.op .list{display:grid;gap:10px}.op .fd{margin-top:10px}.op .fd summary{font-weight:600;color:var(--quant)}.op .fo a{color:var(--quant)}
@media(max-width:640px){.op table{font-size:14px}.op th,.op td,.op td:first-child{padding-left:4px;padding-right:4px;min-width:0}.op td:first-child{white-space:normal}}'''

def kind(x):
    n=x[0]
    if x[2]=='S': return 'essay' if re.search('자기소개서|자소서',n) else 'text'
    g=[k for k,p in (('lang','어학|외국어|영어'),('cert','자격|사무자동화|한국사'),('edu','교육')) if re.search(p,n)]
    return g[0] if len(g)==1 and '우대사항' not in n else 'etc'

def build(s,base,today=None):
    """(링크를 바꾼 첫 화면, {'org/기관/': 페이지})"""
    today=today or (datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(hours=9)).date()
    D=json.loads(re.search(r'window\.DATA=(\{.*?\});\n',s,re.S)[1])
    AL=json.loads(re.search(r'const AL=(\{.*?\});',s)[1])
    IMG=set(re.findall(r"'([^']+)'",re.search(r'const IMG=new Set\(\[(.*?)\]\)',s)[1]))
    style=s[s.index('<style>')+7:s.index('</style>')]
    font=re.search(r'<link rel="stylesheet"[^>]+>',s)[0]
    files,web=D.get('files',{}),D.get('web',{})
    def nm(n):
        k=n.replace('(주)','').replace('주식회사','').strip()
        return 'IBK기업은행(중소기업은행)' if k=='중소기업은행' else f'{k}({AL[k]})' if k in AL else n
    doc=lambda i:'https://www.alio.go.kr/download/download.json?fileNo='+quote(str(files[i][0])) if i in files else ALIO+quote(i)
    go=lambda i:web[i][0] if web.get(i) and web[i][1] else doc(i)
    end=lambda x:datetime.date(2000+int(x[6][:2]),int(x[6][3:5]),int(x[6][6:8]))
    def page(o):
        u,al=o.get('u'),e(ALIO+quote(o['i']))
        detail=f'<a class="go talk" href="{al}" target="_blank" rel="noopener">공고 상세 보기</a>'
        if u:
            name='공고 상세 보기' if u[1] else '기관 홈페이지 열기'
            note=['이 공고의 기관 원문 주소를 찾지 못했습니다. 원문 확인 필요.','기관이 올린 공고로 연결됩니다.','인크루트에 올라온 공고로 연결됩니다.'][u[1]]
            detail=(f'<a class="go talk" href="{e(u[0])}" target="_blank" rel="noopener">{name}</a>'
                f'<small style="color:var(--sub)">{note} 안 보이면 <a href="{al}" target="_blank" rel="noopener">여기서 공고 보기</a></small>')
        n,name=o['n'],nm(o['n']); ym=f"{o['reg'][:4]}년 {int(o['reg'][5:7])}월"
        title=f'{name} 채용 서류전형, 토익·자격증, 경쟁률 - 공취톡'
        top=f" 경쟁률은 {o['top'][0]} {num(o['top'][3])} 대 1입니다." if o.get('top') else ''
        lead=f'{name} 신입 공채의 서류전형 방식과 어학·자격증 기준, 필기, 최근 경쟁률을 {ym} 공고 기준으로 정리했습니다.'
        desc=f"{name} 채용 준비: 서류전형은 {M[o['m']]}({o['sm']}), 어학은 {o['ld']}.{top} {ym} 공고 기준."
        unit='%' if '%' in o['sm'] else '점'
        sc=''.join(f'<li><span><i class="dot k-{kind(x)}"></i>{e(x[0])}</span><b>{e(x[1])}{unit}</b></li>' for x in o['sc'])
        meter='<div class="meter" aria-hidden="true">'+''.join(f'<i class="k-{kind(x)}" style="flex:{float(x[1])}"></i>' for x in o['sc'])+'</div>' if o['sc'] else ''
        rows=[('선발 배수',e(o['ba'])),('어학',f"<b>{G[o['lg']]}</b><br>{e(o['ld'])}"),('자격증',e(o['cd'])),('필기',e(o['w'])),('블라인드',(f"이전 직장 이름: {e(o['bl'][1])}<br>" if o['bl'][1] else '')+e(o['bl'][2]))]+([('알아두기',e(o['memo']))] if o['memo'] else [])
        tr=''.join(f'<tr><td>{e(t[0])}</td><td>{num(t[1])}</td><td>{num(t[2])}</td><td>{num(t[3])} : 1</td></tr>' for t in o['tr'])
        seen,op=set(),[]
        for x in sorted(D['jobs']+D['interns'],key=lambda x:(x[6],x[0])):
            if key(x[2])==key(n) and x[0] not in seen and end(x)>=today: seen.add(x[0]);op.append(x)
        jobs=[f'<article class="row"><div><a href="{e(go(x[0]))}" target="_blank" rel="noopener">{e(x[1])}</a><div class="m"><span>{e(x[3])}</span></div></div><div class="d">20{e(x[6])} 마감</div></article>' for x in op]
        more=f'<details class="fd"><summary>나머지 {len(jobs)-5}건 더 보기</summary><div class="list">{"".join(jobs[5:])}</div></details>' if len(jobs)>5 else ''
        other=' '.join(f'<a href="../{quote(p["n"])}/">{e(nm(p["n"]))}</a>' for p in D['orgs'] if p['f']==o['f'] and p is not o)
        warn=('이 기관은 공고문이 그림이라 글자 인식으로 읽었습니다. 숫자나 조건이 잘못 읽혔을 수 있습니다. ' if n in IMG else '빠지거나 잘못 옮긴 내용이 있을 수 있습니다. ')+'<b>지원 전에 원문을 꼭 확인하세요.</b>'
        u=e(base+'org/'+quote(n)+'/')
        return f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<link rel="canonical" href="{u}">
<meta name="description" content="{e(desc)}">
<meta name="robots" content="index,follow">
<meta property="og:type" content="article">
<meta property="og:locale" content="ko_KR">
<meta property="og:site_name" content="공기업·공공기관 취업톡">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{u}">
{font}
<style>{style}{CSS}</style>
</head>
<body>
<div class="ob"><div class="w"><a class="hm" href="../../">공취<i>톡</i></a><a class="al" href="../../#org">전체 기관 보기</a></div></div>
<main class="op">
<h1>{e(name)} 채용 서류전형과 경쟁률</h1>
<p class="ld">{e(lead)}</p>
<div class="dl"><div><span class="tag {o['m']}">{M[o['m']]}</span> {MD[o['m']]}</div>
<div><h2>서류에서 보는 것</h2>{meter}{f'<ul class="sc">{sc}</ul>' if sc else f'<div class="sum">{e(o["sm"])}</div>'}</div>
<dl class="meta">{''.join(f'<dt>{a}</dt><dd>{b}</dd>' for a,b in rows)}</dl>
{f'<div><h2>최근 경쟁률</h2><div class="tw"><table><thead><tr><th>모집 분야</th><th>응시</th><th>선발</th><th>경쟁률</th></tr></thead><tbody>{tr}</tbody></table></div><small style="color:var(--sub)">{e(o["st"])} 기준. 주요 분야 최대 10개</small></div>' if tr else '<div>아직 최종 결과가 공개되지 않았습니다.</div>'}
<a class="go" href="{e(doc(o['i']))}" target="_blank" rel="noopener">공고문 열기</a>{detail}<a class="go talk" href="https://www.interviewtalk.kr/" target="_blank" rel="noopener">면접톡에서 면접 연습하기</a>
<small style="color:var(--sub)">{e(o['ti'])} ({e(o['reg'])} 등록)</small><p class="note">{warn}</p></div>
{f'<h2>접수 중인 공고 {len(jobs)}건</h2><div class="list">{"".join(jobs[:5])}</div>{more}' if jobs else ''}
{f'<h2>{e(o["f"])} 분야 다른 기관</h2><p class="fo">{other}</p>' if other else ''}
</main>
<footer><div class="w"><p>{e(n)}의 공식 사이트가 아닌 취업 상담용 참고 자료입니다. 자료: 잡알리오와 기관 채용공고문.</p><p>공취톡은 전문 직업상담사가 취업준비생들을 위해 만든 사이트입니다.</p></div></footer>
<script>if(/iPhone|iPod|Android|BlackBerry|Symbian|Windows CE/i.test(navigator.userAgent))document.querySelectorAll('a[href^="{ALIO}"]').forEach(a=>a.href=a.href.replace('/recruitview.do','/mobile2021/recruit/recruitView.do'))</script>
</body>
</html>
'''
    pages={}
    for o in D['orgs']:
        try:
            if not re.fullmatch(r'[가-힣A-Za-z0-9()·]+',o['n']): raise ValueError('이름에 주소로 쓸 수 없는 글자')
            pages[f"org/{o['n']}/"]=page(o)
        except Exception as x: print('건너뜀:',o.get('n'),repr(x))
    for o in D['orgs']:
        if f"org/{o['n']}/" in pages: s=s.replace(f'href="#org={quote(o["n"])}" target="_blank"',f'href="org/{quote(o["n"])}/"')
    return s,pages
