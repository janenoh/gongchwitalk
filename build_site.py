"""공개할 파일을 만든다: index.html에 사이트 주소를 넣고 기관별 페이지(org_pages.py)와 검색엔진용 sitemap.xml, robots.txt를 함께 만든다.

실행: python build_site.py https://주소 _site
시안을 볼 때는 끝에 파일 이름을 붙인다: python build_site.py http://127.0.0.1:8841/_site _site 시안.html
"""
import html,json,os,re,shutil,sys
import org_pages
base,out=sys.argv[1].rstrip('/')+'/',sys.argv[2]
if not re.fullmatch(r'https?://[^\s"<>]+/',base): sys.exit('사이트 주소가 이상합니다: '+base)
s=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),sys.argv[3] if len(sys.argv)>3 else 'index.html'),encoding='utf-8').read()
day=re.search(r'"upd":"(\d{4}-\d\d-\d\d)"',s)
if not day or s.count('</title>')<1: sys.exit('index.html 내용이 이상합니다')
u=html.escape(base,quote=True)
# 홈 화면, 바로가기, 인터넷 탭에 쓰는 로고 (icon 폴더)
ICON=f'''
<link rel="icon" type="image/png" sizes="192x192" href="{u}icon/icon-192.png">
<link rel="icon" type="image/svg+xml" href="{u}icon/favicon.svg">
<link rel="apple-touch-icon" href="{u}icon/apple-touch-icon.png">
<link rel="manifest" href="{u}manifest.webmanifest">
<meta name="apple-mobile-web-app-title" content="공공기관 한눈에">'''
s=s.replace('</title>',f'</title>\n<link rel="canonical" href="{u}">\n<meta property="og:url" content="{u}">'+ICON,1)
os.makedirs(out,exist_ok=True)
def w(n,t):
    p=os.path.join(out,*n.split('/'));os.makedirs(os.path.dirname(p),exist_ok=True)
    open(p,'w',encoding='utf-8',newline='\n').write(t)
s,pages=org_pages.build(s,base)
for n,t in pages.items(): w(n+'index.html',t.replace('</title>','</title>'+ICON,1))
w('index.html',s)
shutil.copytree(os.path.join(os.path.dirname(os.path.abspath(__file__)),'icon'),os.path.join(out,'icon'),dirs_exist_ok=True)
w('manifest.webmanifest',json.dumps({'name':'공공기관 한눈에','short_name':'공공기관 한눈에','lang':'ko','id':base,'start_url':base,'scope':base,'display':'browser','background_color':'#f8f1e3','theme_color':'#f8f1e3','icons':[{'src':f'{base}icon/icon-{n}.png','sizes':f'{n}x{n}','type':'image/png','purpose':q} for n in (192,512) for q in ('any','maskable')]},ensure_ascii=False))
urls=''.join(f'<url><loc>{x}</loc><lastmod>{day[1]}</lastmod></url>\n' for x in [u]+[u+org_pages.quote(n) for n in pages])
w('sitemap.xml',f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n')
w('robots.txt',f'User-agent: *\nAllow: /\nSitemap: {base}sitemap.xml\n')
print('만듦:',base,day[1],f'기관별 페이지 {len(pages)}곳')
