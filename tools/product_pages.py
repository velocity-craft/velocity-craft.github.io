"""Render translations in the original English product HTML without altering its markup."""
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path
import json
import re

BASE = Path(__file__).resolve().parents[1]
BOOKS = BASE / 'tools' / 'translations'
BAR = re.compile(r'<!--vc-lang-->.*?<!--/vc-lang-->\n?', re.S)
IDENTIFIERS = {'Draftly', 'Klave', 'Andante', 'Inscape', 'OmniWake', 'Jeter Player',
               'Google Play', 'Velocity Craft', 'VelocityCraft', 'Android · iPhone · iPad',
               'MainScreen.kt', '](url)', '{color:red}', '- [x]', 'i.', 'ii.', 'iii.',
               'Jeter Lifetime', 'OmniWake Lifetime'}


class Copy(HTMLParser):
    """Track source ranges so entities, inline styling, SVGs and examples stay intact."""
    def __init__(self, html):
        super().__init__()
        self.html = html
        self.lines = [0] + [m.end() for m in re.finditer('\n',html)]
        self.items = []
        self.in_body = False
        self.feed(html)
        self.close()

    def start(self):
        line, col = self.getpos()
        return self.lines[line-1] + col

    def add(self, start, raw, kind='text'):
        text = unescape(raw).strip()
        if kind == 'text' and (not re.search('[a-zA-Z]',text) or text in IDENTIFIERS or '@gmail.com' in text):
            return
        self.items.append((start, start+len(raw), kind, text))

    def handle_starttag(self, tag, attrs):
        if tag=='body':
            self.in_body = True
        if self.in_body:
            for m in re.finditer(r'\b(alt|aria-label|href)="([^"]+)"', self.get_starttag_text()):
                attr, value = m.groups()
                if attr != 'href' or value.startswith('/'):
                    self.add(self.start()+m.start(2),value,'link' if attr=='href' else 'text')

    def handle_data(self, data):
        if not self.in_body or not data.strip():
            return
        start = self.start()
        raw = self.html[start:self.html.index('<',start)]
        self.add(start+len(raw)-len(raw.lstrip()),raw.strip())


def source(app):
    return BAR.sub('',(BASE/app/'index.html').read_text())


def metadata(html):
    return [unescape(re.search(pattern,html)[1]) for pattern in
            [r'<title>(.*?)</title>',r'<meta name="description" content="(.*?)">']]


def messages(app):
    html = source(app)
    return list(dict.fromkeys(metadata(html)+[v for _,_,k,v in Copy(html).items if k=='text']))


def destination(href, lang, app, home, page):
    if href=='/':
        return home
    if href==f'/{app}/':
        return page
    if href.endswith('/en.html') or href.endswith('/ios/'):
        directory = href.removesuffix('en.html')
        for code in [lang, lang.split('-')[0]]:
            candidate = directory+code+'.html'
            if (BASE/candidate[1:]).is_file():
                return candidate
    return href


def localized(app, lang, origin, home, page):
    html = source(app)
    if lang == 'en':
        return html
    book = json.loads((BOOKS/f'{lang}.json').read_text())
    for start,end,kind,value in reversed(Copy(html).items):
        result = destination(value,lang,app,home,page) if kind=='link' else book[value]
        if not result.strip():
            raise ValueError(f'{lang} / {app}: {value}')
        html = html[:start]+escape(result)+html[end:]
    # The English footer has an extra link for Korean readers. Avoid duplicate destinations.
    if app == 'inscape':
        if lang == 'ko':
            html = html.replace('<a href="/inscape/mac/privacy/ko.html">개인정보처리방침</a>',
                                '<a href="/inscape/mac/privacy/en.html" lang="en">Mac Privacy (EN)</a>')
        else:
            html = html.replace('>개인정보처리방침</a>', '>'+escape(book['Mac Privacy'])+' (한국어)</a>')
    title, desc = metadata(html)
    schema_pattern = r'<script type="application/ld\+json">(.*?)</script>'
    def schema(m):
        data = json.loads(m[1])
        data.update(url=origin+page,inLanguage=lang,description=book[desc])
        data['@id'] = origin+page+'#app'
        return '<script type="application/ld+json">'+json.dumps(data,ensure_ascii=False,indent=2).replace('<',r'\u003c')+'</script>'
    html = re.sub(schema_pattern,schema,html,flags=re.S)
    for field in [title,desc]:
        html = html.replace(escape(field,quote=False),escape(book[field]))
    html = html.replace('href="'+origin+'/'+app+'/"','href="'+origin+page+'"')
    html = html.replace('content="'+origin+'/'+app+'/"','content="'+origin+page+'"')
    direction = 'rtl' if lang=='ar' else 'ltr'
    return html.replace('<html lang="en">',f'<html lang="{lang}" dir="{direction}">')
