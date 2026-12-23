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
            schema = json.loads(obj)
            assert schema['url']==url
            if schema['@type']=='SoftwareApplication':
                assert schema['downloadUrl']==stores(app)[1], (url,'store links')
                platforms = schema['operatingSystem']
                assert ('iOS' in platforms)==bool(APPS[app][3]), (url,'iOS')
                assert ('iPadOS' in platforms)==bool(APPS[app][3]), (url,'iPadOS')
print('Verified',len(TEXT)*(len(APPS)+1),'catalog pages and',len(sitemap),'sitemap URLs')

# Compare against the hand-authored page, including inline demos and auxiliary links.
from product_pages import BOOKS, messages, metadata
from catalog import render, GUIDES

required = set().union(*(messages(app) for app in APPS))
for lang in TEXT:
    if lang!='en':
        book=json.loads((BOOKS/f'{lang}.json').read_text())
        assert set(book)==required, (lang,required-set(book),set(book)-required)
        for src,target in book.items():
            assert target.strip() and (len(src)<18 or src!=target), (lang,src)
            for token in re.findall(r'Draftly|Andante|OmniWake|Inscape|Klave|Jeter|Google Play|App Store|Android|iPhone|iPad|Dropbox|Spark|Mac|@@|60|30|70|76',src):
                assert token in target,(lang,token,src)
    for app in APPS:
        path=ROOT/route(lang,app).lstrip('/')/'index.html'
        raw=path.read_text()
        assert raw==render(lang,app,path), ('stale',path)
        base=Tags((ROOT/app/'index.html').read_text())
        page=Tags(raw)
        shape=lambda doc: [(tag,a.get('class')) for tag,a in doc.tags]
        assert shape(base)==shape(page),('structure',path)
        images=lambda doc:[a['src'] for a in doc.find('img') if not a['src'].startswith('/assets/screens/')]
        assert images(base)==images(page),('images',path)
        if app in GUIDES:
            assert 'vc-guide' in raw
        meta={a.get('property'):a.get('content') for a in page.find('meta')}
        assert metadata(raw)==[meta['og:title'],meta['og:description']],path
        assert meta['og:url']==ORIGIN+route(lang,app),path
        assert len(page.find('img'))==len(base.find('img')),path
print('Full product structure, images, metadata and',len(required),'translated strings verified for all locales')

for lang in TEXT:
    path = ROOT/route(lang, 'klave').lstrip('/')/'index.html'
    page = Tags(path.read_text())
    assert {'tour','dropbox'} <= {a.get('id') for a in page.find('section')}, path
    steps = [a for a in page.find('button') if a.get('aria-controls') == 'demo']
    assert [a['aria-pressed'] for a in steps] == ['true','false','false','false'],path
    shots = [a for a in page.find('img') if a['src'].startswith('/klave/screens/')]
    assert all(a.get('alt') for a in shots),path
    assert {a['src'] for a in shots}=={'/klave/screens/'+name+'.webp' for name in ('folder','write','read','linked','connect')},path
print('Klave tour steps and Dropbox guide verified for all locales')
