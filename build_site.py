"""공개할 파일을 만든다: index.html에 사이트 주소를 넣고 기관별 페이지(org_pages.py)와 검색엔진용 sitemap.xml, robots.txt를 함께 만든다.

실행: python build_site.py https://주소 _site
시안을 볼 때는 끝에 파일 이름을 붙인다: python build_site.py http://127.0.0.1:8841/_site _site 시안.html
"""
import html,os,re,sys
import org_pages
base,out=sys.argv[1].rstrip('/')+'/',sys.argv[2]
if not re.fullmatch(r'https?://[^\s"<>]+/',base): sys.exit('사이트 주소가 이상합니다: '+base)
s=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),sys.argv[3] if len(sys.argv)>3 else 'index.html'),encoding='utf-8').read()
day=re.search(r'"upd":"(\d{4}-\d\d-\d\d)"',s)
if not day or s.count('</title>')<1: sys.exit('index.html 내용이 이상합니다')
u=html.escape(base,quote=True)
s=s.replace('</title>',f'</title>\n<link rel="canonical" href="{u}">\n<meta property="og:url" content="{u}">',1)
os.makedirs(out,exist_ok=True)
def w(n,t):
    p=os.path.join(out,*n.split('/'));os.makedirs(os.path.dirname(p),exist_ok=True)
    open(p,'w',encoding='utf-8',newline='\n').write(t)
s,pages=org_pages.build(s,base)
for n,t in pages.items(): w(n+'index.html',t)
w('index.html',s)
urls=''.join(f'<url><loc>{x}</loc><lastmod>{day[1]}</lastmod></url>\n' for x in [u]+[u+org_pages.quote(n) for n in pages])
w('sitemap.xml',f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n')
w('robots.txt',f'User-agent: *\nAllow: /\nSitemap: {base}sitemap.xml\n')
print('만듦:',base,day[1],f'기관별 페이지 {len(pages)}곳')
