"""Render the public directory and product summaries from tools/catalog.json.
Run python3 tools/update-seo.py after editing the catalog or English product pages.
"""
from html import escape
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://velocitycraft.app'
TEXT = json.loads((ROOT/'tools/catalog.json').read_text())
# Name, icon, Android package, optional App Store ID
APPS = {
    'draftly': ('Draftly', 'draftly', 'com.draftly.app', '6816679085'),
    'jeter-player': ('Jeter Player', 'jeter', 'com.jeter.player', None),
    'omniwake': ('OmniWake', 'omniwake', 'app.velocitycraft.omniwake', None),
    'klave': ('Klave', 'klave', 'app.velocitycraft.klave', None),
    'andante': ('Andante', 'andante', 'app.velocitycraft.andante', '6816678401'),
    'inscape': ('Inscape', 'inscape', 'app.velocitycraft.inscape', '6827082985'),
}
GUIDES = {'jeter-player':'jeter-player-vault-bookmarks','omniwake':'omniwake-video-alarm'}


def route(lang, app=''):
    return ('/' if lang=='en' else f'/{lang.lower()}/') + (app+'/' if app else '')


def alternates(app):
    return {code: ORIGIN+route(code,app) for code in TEXT}


def chrome(lang, app):
    urls = alternates(app)
    t = TEXT[lang]
    links = []
    for code, other in TEXT.items():
        selected = ' aria-current="page"' if code==lang else ''
        links.append(f'<a href="{route(code,app)}" lang="{code}" hreflang="{code}" dir="auto"{selected}>{escape(other["name"])}</a>')
    urls['x-default'] = urls['en']
    head = '\n'.join(f'<link rel="alternate" hreflang="{c}" href="{url}">' for c,url in urls.items())
    head += '\n<link rel="stylesheet" href="/assets/locales.css">\n<script defer src="/assets/locales.js"></script>'
    back = f'<a href="{route(lang)}">{"→" if lang=="ar" else "←"} {escape(t["all"])}</a>' if app else ''
    nav = f'''<nav class="vc-bar" aria-label="{escape(t['language'])}">{back}
<details><summary aria-label="{escape(t['language'])} · {escape(t['name'])}">
<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="12" cy="12" r="10"/><ellipse cx="12" cy="12" rx="4.5" ry="10"/><path d="M2 12h20"/></svg>
{escape(t["name"])}</summary><div class="vc-options">{''.join(links)}</div></details></nav>'''
    return head, nav


def stores(app):
    name, _, package, apple = APPS[app]
    items = {'Google Play': 'https://play.google.com/store/apps/details?id='+package}
    if apple:
        items['App Store (iPhone & iPad)'] = 'https://apps.apple.com/app/id'+apple+'?platform=iphone'
    if app == 'inscape':
        items['Mac App Store'] = 'https://apps.apple.com/app/id'+apple+'?platform=mac'
    links = ''.join(f'<a href="{url}" dir="ltr" aria-label="{name} · {escape(label)}">{escape(label)}</a>' for label,url in items.items())
    return '<div class="platform">'+links+'</div>', list(items.values())


def icon(app):
    return f'<img class="app-icon" src="/assets/icons/{APPS[app][1]}.png" alt="" width="56" height="56">'


def home(lang):
    t = TEXT[lang]
    cards = []
    for app,(name,*_) in APPS.items():
        info = t['apps'][app]
        cards.append(f'''<article class="app-card">{icon(app)}
<div class="app-info"><h2><a class="app-link" href="{route(lang,app)}"><bdi>{name}</bdi> · {escape(info['tag'])}</a></h2>
<p>{escape(info['desc'])}</p>{stores(app)[0]}</div>
<span class="app-arrow" aria-hidden="true">→</span></article>''')
    return f'''<main class="page">
<div class="brand"><div class="logo" aria-hidden="true">V</div>
<h1>{escape(t['title'])}</h1><p>{escape(t['intro'])}</p></div>
<div class="apps">{''.join(cards)}</div></main>'''


def product(lang,app):
    t = TEXT[lang]
    info = t['apps'][app]
    name = APPS[app][0]
    screen = guide = ''
    if app in GUIDES:
        edition = 'en' if lang=='de' else lang
        screen = f'<img class="screen" src="/assets/screens/{app}-{edition.lower()}.webp" alt="{name} · {escape(info["tag"])}">'
        guide = f'<a class="guide" href="https://blog.divib.io/product-notes/{edition}/{GUIDES[app]}/">{escape(t["guide"])}{" (EN)" if edition!=lang else ""} ↗</a>'
    elif app=='inscape':
        screen = '<img class="screen wide" src="/inscape/assets/01-photo-journal.jpg" alt="Inscape · Mac">'
    tips = ''.join(f'<p>{escape(tip)}</p>' for tip in info['tips'])
    return f'''<main class="product{' with-screen' if screen else ''}"><div>{icon(app)}
<h1>{name}<small>{escape(info['tag'])}</small></h1>
<p>{escape(info['desc'])}</p>{stores(app)[0]}
<h2>{escape(t['tips'])}</h2>{tips}{guide}</div>{screen}</main>'''


def footer(lang, app):
    t = TEXT[lang]
    links = []
    if app:
        for platform, folder in [('Android',app)] + ({
            'draftly':[('Apple','draftly/apple')],
            'andante':[('Apple','andante/apple')],
            'inscape':[('iOS','inscape/ios'),('Mac','inscape/mac')],
        }.get(app,[])):
            for kind in ('privacy','terms'):
                directory = ROOT/folder/kind
                key = lang.split('-')[0]
                locale = key if (directory/(key+'.html')).is_file() else 'en'
                if not (directory/(locale+'.html')).is_file():
                    continue
                label = platform+' · '+t[kind]+(' (EN)' if locale!=key else '')
                links.append(f'<a href="/{folder}/{kind}/{locale}.html" hreflang="{locale}">{escape(label)}</a>')
    else:
        edition = 'en' if lang=='de' else lang
        links.append(f'<a href="https://divib.io/?lang={edition}" dir="ltr">divib.io{" (EN)" if edition!=lang else ""} ↗</a>')
    links.append(f'<a href="mailto:velocitycraft.app+support@gmail.com">{escape(t["contact"])} · <bdi>velocitycraft.app+support@gmail.com</bdi></a>')
    return '<footer>'+'\n'.join(links)+'</footer>'


def render(lang, app, path):
    head, nav = chrome(lang,app)
    if app and lang=='en':
        # Preserve hand-authored long-form pages and their product metadata.
        html = re.sub(r'<!--vc-lang-->.*?<!--/vc-lang-->\n?', '', path.read_text(), flags=re.S)
        for marker, block in [('</head>',head),('<body>\n',nav)]:
            assert html.count(marker)==1
            wrapped = '<!--vc-lang-->'+block+'<!--/vc-lang-->\n'
            html = html.replace(marker,wrapped+marker if marker=='</head>' else marker+wrapped)
        return html
    t = TEXT[lang]
    url = ORIGIN+route(lang,app)
    schema = {'@context':'https://schema.org','@type':'WebPage' if not app else 'SoftwareApplication',
              'name':t['title'],'url':url,'inLanguage':lang}
    if app:
        info = t['apps'][app]
        name = APPS[app][0]
        title = name+' · '+info['tag']+' | Velocity Craft'
        desc = info['desc']
        platforms = ['Android']+(['iOS','iPadOS'] if APPS[app][3] else [])+(['macOS'] if app=='inscape' else [])
        schema.update(name=name,operatingSystem=platforms,downloadUrl=stores(app)[1],image=ORIGIN+'/assets/icons/'+APPS[app][1]+'.png')
        content = product(lang,app)
    else:
        title,desc = t['title']+' · Android, iPhone, iPad, Mac',t['intro']
        if lang=='en':
            schema.update(name='Velocity Craft',**{'@type':'WebSite'})
        content = home(lang)
    schema['description']=desc
    return f'''<!doctype html>
<html lang="{lang}" dir="{'rtl' if lang=='ar' else 'ltr'}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title>
<link rel="canonical" href="{url}">
<meta name="description" content="{escape(desc)}">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(desc)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Velocity Craft">
<meta property="og:url" content="{url}">
<script type="application/ld+json">{json.dumps(schema,ensure_ascii=False)}</script>
<link rel="stylesheet" href="/assets/catalog.css">
{head}
</head>
<body>
{nav}
{content}
{footer(lang,app)}
</body>
</html>
'''


def generate():
    families = {}
    for app in ['',*APPS]:
        for lang in TEXT:
            path = ROOT/route(lang,app).lstrip('/')/'index.html'
            path.parent.mkdir(exist_ok=True,parents=True)
            html = render(lang,app,path)
            if not path.exists() or path.read_text()!=html:
                path.write_text(html)
            families[path]=alternates(app)
    return families
