"""Generate canonical URLs and localized sitemap entries for GitHub Pages."""

import sys
sys.dont_write_bytecode = True
from catalog import APPS, ORIGIN, ROOT, generate
from policy_directories import generate_directories
from collections import defaultdict
import re
import runpy
import xml.etree.ElementTree as ET

SITEMAP = 'http://www.sitemaps.org/schemas/sitemap/0.9'
XHTML = 'http://www.w3.org/1999/xhtml'
UNRELEASED_APPS = {'pagecoda', 'misbah', 'stash'}
DOCUMENTS = {'privacy', 'terms', 'support', 'delete-account', 'delete-data'}
CANONICAL = re.compile(r'<link\b[^>]*\brel=["\']canonical["\'][^>]*>', re.I)


def url_for(path):
    relative = path.relative_to(ROOT).as_posix()
    if path.name == 'index.html':
        relative = relative.removesuffix('index.html')
    return f'{ORIGIN}/{relative}'


def set_canonical(path, html, url):
    tag = f'<link rel="canonical" href="{url}">'
    updated, count = CANONICAL.subn(tag, html)
    if count > 1:
        raise ValueError(f'Multiple canonical declarations in {path}')
    if not count:
        updated = html.replace('</title>', f'</title>\n{tag}', 1)
    if updated != html:
        path.write_text(updated)


catalog = generate()
selectors = generate_directories()
pages = {}
translations = defaultdict(dict)
for path in sorted(ROOT.rglob('*.html')):
    parts = path.relative_to(ROOT).parts
    if any(part.startswith('.') for part in parts) or parts[0] in UNRELEASED_APPS:
        continue
    html = path.read_text()
    redirect = 'window.location.replace(' in html or re.search(r'http-equiv=["\']refresh', html, re.I)
    if redirect:
        if parts[0] in APPS and path.parent.name in DOCUMENTS:
            raise ValueError(f'Use a static document or language selector at {path}')
        continue
    url = url_for(path)
    if 'mac-testflight' in path.parts or re.search(r'name=["\']robots["\'][^>]*noindex', html, re.I):
        continue
    set_canonical(path, html, url)
    pages[path] = url
    # A chooser and the documents it links to have different purposes. The
    # English document can itself live at a slash URL (e.g. iOS support).
    if path not in selectors and (path.parent.name in DOCUMENTS or path.parent.name == 'ios'):
        lang = re.search(r'<html\s+lang=["\']([^"\']+)', html, re.I).group(1)
        family = translations[path.parent]
        if lang in family:
            raise ValueError(f'Duplicate locale {lang} in {path.parent}')
        family[lang] = url

ET.register_namespace('', SITEMAP)
ET.register_namespace('xhtml', XHTML)
urlset = ET.Element(f'{{{SITEMAP}}}urlset')
for path, url in pages.items():
    entry = ET.SubElement(urlset, f'{{{SITEMAP}}}url')
    ET.SubElement(entry, f'{{{SITEMAP}}}loc').text = url
    family = {} if path in selectors else catalog.get(path, translations.get(path.parent, {}))
    if len(family) > 1:
        for lang, href in sorted(family.items()):
            ET.SubElement(entry, f'{{{XHTML}}}link', rel='alternate', hreflang=lang, href=href)
        if 'en' in family and 'x-default' not in family:
            ET.SubElement(entry, f'{{{XHTML}}}link', rel='alternate', hreflang='x-default', href=family['en'])

ET.indent(urlset, space='  ')
(ROOT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(urlset, encoding='unicode') + '\n')
(ROOT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {ORIGIN}/sitemap.xml\n')
print(f'{len(pages)} canonical URLs in sitemap')
runpy.run_path(str(ROOT / 'tools' / 'check-seo.py'))
