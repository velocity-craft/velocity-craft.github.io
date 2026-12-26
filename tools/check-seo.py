"""Validate generated pages and their crawl paths without executing JavaScript."""
from html.parser import HTMLParser
import re
import sys
from urllib.parse import urldefrag, urljoin
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
from catalog import APPS, ORIGIN, ROOT

HOME = ORIGIN + '/'
REDIRECT = re.compile(r'\blocation\s*(?:\.\s*(?:replace|assign)\s*\(|(?:\.href\s*)?=(?!=))', re.I)


class Page(HTMLParser):
    def __init__(self, url, html):
        super().__init__()
        self.url = url
        self.links = set()
        self.canonical = []
        self.alternates = {}
        self.lang = None
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        href = a.get('href')
        if tag == 'html':
            self.lang = a.get('lang')
        if tag == 'meta':
            assert a.get('http-equiv', '').lower() != 'refresh', ('redirect', self.url)
            if a.get('name', '').lower() in {'robots', 'googlebot'}:
                assert not re.search(r'\b(noindex|none)\b', a.get('content', ''), re.I), self.url
        if tag == 'a' and href and 'nofollow' not in a.get('rel', '').lower().split():
            self.links.add(urldefrag(urljoin(self.url, href))[0])
        if tag == 'link':
            rel = a.get('rel', '').lower().split()
            if 'canonical' in rel:
                self.canonical.append(href)
            if 'alternate' in rel and 'hreflang' in a:
                assert a['hreflang'] not in self.alternates, ('duplicate HTML locale', self.url)
                self.alternates[a['hreflang']] = href


entries = {}
pages = {}
for node in ET.parse(ROOT / 'sitemap.xml').getroot():
    url = node.findtext('{*}loc')
    assert url.startswith(HOME) and url not in entries, ('invalid or duplicate URL', url)
    path = ROOT / url.removeprefix(HOME)
    if url.endswith('/'):
        path /= 'index.html'
    relative = path.relative_to(ROOT)
    assert '..' not in relative.parts and not url.endswith('/index.html'), url
    assert relative.parts[0] not in {'pagecoda', 'misbah', 'stash', 'get'}, url
    assert 'mac-testflight' not in relative.parts, url
    html = path.read_text()
    scripts = re.findall(r'<script\b[^>]*>(.*?)</script>', html, re.I | re.S)
    assert not any(REDIRECT.search(script) for script in scripts), ('script redirect', url)
    page = pages[url] = Page(url, html)
    assert page.canonical == [url], ('canonical', url, page.canonical)
    links = node.findall('{*}link')
    family = entries[url] = {a.get('hreflang'): a.get('href') for a in links}
    assert len(family) == len(links) and None not in family, ('duplicate or missing locale', url)
    assert not page.alternates or page.alternates == family, ('HTML/XML hreflang mismatch', url)
    if family:
        assert family.get(page.lang) == url, ('missing self hreflang', url)

for url, family in entries.items():
    for target in family.values():
        assert entries.get(target) == family, ('nonreciprocal hreflang', url, target)

# A directory is a platform/language chooser, never another English translation.
for app in APPS:
    for kind in ('privacy', 'terms'):
        directory = ROOT / app / kind
        if not (directory / 'en.html').is_file():
            continue
        root = f'{HOME}{app}/{kind}/'
        assert root in entries and not entries[root], ('missing or grouped selector', root)
        docs = {root + p.name for p in directory.glob('*.html') if p.name != 'index.html'}
        assert docs <= pages[root].links, ('missing direct locale links', root, docs - pages[root].links)
        assert docs <= entries.keys(), ('missing translations', docs - entries.keys())
        for doc in docs:
            assert root in pages[doc].links, ('missing link back to selector', doc)
        family = entries[root + 'en.html']
        assert set(family.values()) == docs, ('incorrect translation group', root, family)

seen = set()
pending = {HOME}
while pending:
    url = pending.pop()
    seen.add(url)
    pending.update((pages[url].links & entries.keys()) - seen)
assert seen == entries.keys(), ('unreachable from home', sorted(entries.keys() - seen))
print(f'Checked canonical URLs, hreflang and crawl paths for {len(pages)} sitemap pages')
