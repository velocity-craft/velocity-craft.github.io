"""Run after update-seo.py to verify every public catalog route without a server."""
from html.parser import HTMLParser
import json
import re
import sys
import xml.etree.ElementTree as ET
sys.dont_write_bytecode = True
from catalog import APPS, ORIGIN, ROOT, TEXT, alternates, route, stores


class Tags(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.tags = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag,dict(attrs)))

    def find(self, kind):
        return [a for tag,a in self.tags if tag==kind]


sitemap = {node.findtext('{*}loc'):node for node in ET.parse(ROOT/'sitemap.xml').getroot()}
for app in ['',*APPS]:
    expected = alternates(app)
    expected['x-default'] = expected['en']
    for lang in TEXT:
        url = expected[lang]
        path = ROOT/route(lang,app).lstrip('/')/'index.html'
        raw = path.read_text()
        page = Tags(raw)
        assert page.find('html')[0]['lang']==lang, url
        assert (page.find('html')[0].get('dir')=='rtl')==(lang=='ar'),url
        assert [a['href'] for a in page.find('link') if a.get('rel')=='canonical']==[url],url
        assert {a['hreflang']:a['href'] for a in page.find('link') if 'hreflang' in a}==expected,url
        assert {a.get('hreflang'):a.get('href') for a in sitemap[url].findall('{*}link')}==expected,url
        assert {a['hreflang']:ORIGIN+a['href'] for a in page.find('a') if 'hreflang' in a and 'lang' in a}==alternates(app),url
        links = [a.get('href','') for a in page.find('a')]
        for key in ([app] if app else APPS):
            if not app:
                assert route(lang,key) in links
            for link in stores(key)[1]:
                assert link in links,(url,link)
        for _,attrs in page.tags:
            target=attrs.get('href') or attrs.get('src','')
            if target.startswith('/'):
                dest=ROOT/target[1:].split('#')[0].split('?')[0]
                assert dest.exists(), (url,target)
        for obj in re.findall(r'<script type="application/ld\+json">(.*?)</script>',raw,re.S):
            assert json.loads(obj)['url']==url
print('Verified',len(TEXT)*(len(APPS)+1),'catalog pages and',len(sitemap),'sitemap URLs')
