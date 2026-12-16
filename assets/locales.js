(() => {
  const menu = document.querySelector('.vc-bar details')
  if (!menu) return
  const links = new Map([...menu.querySelectorAll('a[hreflang]')].map(a => [a.hreflang, a]))
  const key = 'velocitycraft.language'
  let choice
  try { choice = localStorage.getItem(key) } catch {}
  const save = lang => {
    try { localStorage.setItem(key, lang); return true } catch { return false }
  }
  menu.addEventListener('click', e => {
    const a = e.target.closest('a[hreflang]')
    if (!a) return
    if (!save(a.hreflang) && a.hreflang === 'en' && a.pathname === '/') {
      a.search = '?lang=en'
    }
    if (a.pathname === location.pathname) {
      e.preventDefault()
      menu.open = false
    }
  })
  document.addEventListener('click', e => { if (!menu.contains(e.target)) menu.open = false })
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && menu.open) {
      menu.open = false
      menu.querySelector('summary').focus()
    }
  })
  // Never replace an explicit locale or a product deep link.
  if (location.pathname !== '/') return
  const url = new URL(location.href)
  function match(value) {
    const lang = value.toLowerCase().split('-')[0]
    if (lang === 'zh') return /-(hant|hk|mo|tw)(-|$)/i.test(value) ? 'zh-Hant' : 'zh-Hans'
    return lang === 'pt' ? 'pt-BR' : lang
  }
  const explicit = match(url.searchParams.get('lang') || '')
  if (links.has(explicit)) {
    choice = explicit
    save(choice)
  }
  if (!links.has(choice)) choice = (navigator.languages || [navigator.language]).map(match).find(code => links.has(code))
  if (choice && choice !== 'en') {
    url.pathname = links.get(choice).pathname
    url.searchParams.delete('lang')
    location.replace(url.href)
  }
})()
