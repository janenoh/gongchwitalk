"""공개할 파일을 만든다: index.html에 사이트 주소를 넣고 검색엔진용 sitemap.xml, robots.txt를 함께 만든다.

실행: python build_site.py https://주소 _site
"""
import html,os,re,sys
base,out=sys.argv[1].rstrip('/')+'/',sys.argv[2]
if not re.fullmatch(r'https?://[^\s"<>]+/',base): sys.exit('사이트 주소가 이상합니다: '+base)
s=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'index.html'),encoding='utf-8').read()
day=re.search(r'"upd":"(\d{4}-\d\d-\d\d)"',s)
if not day or s.count('</title>')<1: sys.exit('index.html 내용이 이상합니다')
u=html.escape(base,quote=True)
s=s.replace('</title>',f'</title>\n<link rel="canonical" href="{u}">\n<meta property="og:url" content="{u}">',1)
os.makedirs(out,exist_ok=True)
def w(n,t): open(os.path.join(out,n),'w',encoding='utf-8',newline='\n').write(t)
w('index.html',s)
w('sitemap.xml',f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{u}</loc><lastmod>{day[1]}</lastmod></url></urlset>\n')
w('robots.txt',f'User-agent: *\nAllow: /\nSitemap: {base}sitemap.xml\n')
print('만듦:',base,day[1])
