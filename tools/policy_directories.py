"""Build language choosers separately from the policies they link to."""
from html import escape
from catalog import APPS, ORIGIN, ROOT, TEXT

LANGUAGES = {code: item['name'] for code, item in TEXT.items()}
LANGUAGES.update(zh='中文', pt='Português')
DOCUMENTS = {'privacy': 'Privacy policy', 'terms': 'Terms of service'}
TOPICS = {
    'andante': {
        'privacy': 'Check how Andante handles tasks, calendar access and reminders on your device.',
        'terms': 'Find the terms for importing tasks, using your calendar and scheduling reminders in Andante.',
    },
    'draftly': {
        'privacy': 'See how Draftly stores notes and what happens when you back them up on each platform.',
        'terms': 'Read about your rights to notes and checklists, premium features and purchases in Draftly.',
    },
    'inscape': {
        'privacy': 'Learn how Inscape stores journal entries and photos and what happens when you enable sync.',
        'terms': 'Read about journal ownership, backups, exports and reminders in Inscape for Android.',
    },
    'jeter-player': {
        'privacy': 'Check the permissions Jeter Player uses to access videos and photos on your device.',
        'terms': 'Review the terms for managing your media library, playlists and photo albums in Jeter Player.',
    },
    'klave': {
        'privacy': 'See where Klave keeps your Markdown files and how connecting a Dropbox folder affects them.',
        'terms': 'Read about editing notes in local folders or Dropbox and your rights to files you create in Klave.',
    },
    'omniwake': {
        'privacy': 'Check how OmniWake stores alarm schedules and accesses the media you choose for an alarm.',
        'terms': 'Find the terms for setting alarms, using your own media and making purchases in OmniWake.',
    },
}


def language_group(folder, label, group_id):
    # Only list translations present for this platform. OmniWake iOS serves
    # English at the directory URL. Other editions have a separate en.html.
    files = {p.stem: p.name for p in folder.glob('*.html') if p.name != 'index.html'}
    if 'en' not in files and group_id != 'android' and (folder / 'index.html').is_file():
        files['en'] = ''
    if 'en' not in files or files.keys() - LANGUAGES.keys():
        raise ValueError(f'Check English and supported languages in {folder}: {sorted(files)}')
    base = '/' + folder.relative_to(ROOT).as_posix() + '/'
    links = '\n'.join(
        f'    <li><a href="{base}{files[lang]}" lang="{lang}" hreflang="{lang}" '
        f'aria-describedby="{group_id}" dir="auto">{escape(name)}</a></li>'
        for lang, name in LANGUAGES.items() if lang in files
    )
    return f'''  <h2 id="{group_id}">{label}</h2>
  <ul>
{links}
  </ul>'''


def render(app, kind):
    name, icon, *_ = APPS[app]
    heading = DOCUMENTS[kind]
    # Draftly includes its App Store terms and Android terms in every translation.
    label = 'Android, iPhone, iPad and Mac' if (app, kind) == ('draftly', 'terms') else 'Android'
    groups = [language_group(ROOT / app / kind, label, 'android')]
    for platform, label in [('ios', 'iPhone and iPad'), ('mac', 'Mac'), ('apple', 'iPhone, iPad and Mac')]:
        folder = ROOT / app / platform / kind
        if not folder.is_dir():
            continue
        if app == 'andante' and platform == 'ios':
            # The Apple page groups its iOS policy with its Mac policy and support.
            continue
        if app == 'draftly' and platform == 'apple':
            label = 'Apple privacy overview'
        groups.append(language_group(folder, label, platform))
    choice = 'device and language' if len(groups) > 1 else 'language'
    description = TOPICS[app][kind]
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name} {heading.lower()} by {choice}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{ORIGIN}/{app}/{kind}/">
<link rel="stylesheet" href="/assets/policies.css">
</head>
<body>
<main>
  <a class="app" href="/{app}/"><img src="/assets/icons/{icon}.png" alt="" width="36" height="36">{name}</a>
  <h1>{name} {heading.lower()}</h1>
  <p>{description}</p>
{chr(10).join(groups)}
</main>
</body>
</html>
'''


def generate_directories():
    selectors = set()
    for app in APPS:
        for kind in DOCUMENTS:
            path = ROOT / app / kind / 'index.html'
            if not path.with_name('en.html').is_file():
                continue
            html = render(app, kind)
            if not path.exists() or path.read_text() != html:
                path.write_text(html)
            selectors.add(path)
    return selectors
