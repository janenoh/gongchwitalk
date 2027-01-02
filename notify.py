"""주요 기관의 새 공채를 저장소 알림 글(Issue)로 쓴다. GitHub가 저장소 주인에게 메일을 보낸다.

GitHub Actions에서만 실제로 쓴다. 이미 알린 공고는 다시 알리지 않는다.
시험: python notify.py --dry [index.html 경로]   (글을 쓰지 않고 내용만 보여 준다)
"""
import json,os,re,sys,urllib.request
import check
sys.stdout.reconfigure(encoding='utf-8')
LINK='https://job.alio.go.kr/recruitview.do?idx='
SITE='https://janenoh.github.io/gonggong-hannune/'

def clean(t):  # 공고 제목이 글 모양을 바꾸거나 다른 사람을 부르지 못하게 한다
    return re.sub(r'\s+',' ',re.sub(r'[@#<>`*_\[\]()|\\!]',' ',str(t or ''))).strip()[:120]

def told(issues):  # 이 프로그램이 쓴 글에 있는 공고번호만 센다
    return {i for x in issues if x['user']['login']=='github-actions[bot]' for i in re.findall(r'recruitview\.do\?idx=(\d+)',x.get('body') or '')}

def message(new,owner):
    names=list(dict.fromkeys(clean(n[1]) for n in new))
    title='새 공채: '+', '.join(names[:3])+(f' 외 {len(names)-3}곳' if len(names)>3 else '')
    rows=[f'- **{clean(n)}** {clean(t)}\n  - {clean(c)}, {clean(end)} 마감\n  - 공고: {LINK}{i}' for end,n,t,c,r,i in new]
    body=f'@{owner} ‘공공기관 한눈에’ 주요 기관에 새 공채가 나왔습니다.\n\n'+'\n'.join(rows)+f'\n\n아직 사이트의 서류 전형 내용에는 반영되지 않았습니다. Claude 앱을 열어 "새 공채 확인해 줘"라고 하시면 공고문을 읽고 반영합니다. 애매한 내용은 그때 여쭤봅니다.\n\n{SITE}'
    return title,body

def api(path,data=None):
    q=urllib.request.Request(f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/{path}",data=json.dumps(data).encode() if data else None,
        headers={'Authorization':'Bearer '+os.environ['GITHUB_TOKEN'],'Accept':'application/vnd.github+json','User-Agent':'gonggong-hannune'})
    with urllib.request.urlopen(q,timeout=30) as r: return json.load(r)

def main():
    a=sys.argv[1:]
    if a and a[0]=='--dry':
        _,new=check.find(*a[1:2])
        print('\n'.join(message(new,'사용자')) if new else '새 공채 없음'); return
    owner=os.environ['GITHUB_REPOSITORY_OWNER']
    if os.environ.get('TEST_MAIL')=='true':
        x=api('issues',{'title':'메일 알림 시험','body':f'@{owner} ‘공공기관 한눈에’ 메일 알림이 잘 가는지 확인하는 글입니다. 실제 공채가 아니니 닫으셔도 됩니다.\n\n{SITE}'})
        print('시험 글을 썼습니다:',x['html_url']); return
    _,new=check.find()
    seen,p=set(),1
    while new:
        page=api(f'issues?state=all&per_page=100&page={p}')
        seen|=told(page)
        if len(page)<100: break
        p+=1
    new=[n for n in new if str(n[5]) not in seen]
    if not new: print('새로 알릴 공채가 없습니다'); return
    t,b=message(new,owner)
    print('알림 글을 썼습니다:',api('issues',{'title':t,'body':b})['html_url'])

if __name__=='__main__': main()
