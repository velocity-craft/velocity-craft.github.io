(() => {
  const byId = id => document.getElementById(id);
  const language = byId("language");
  const market = byId("market");
  const languageKey = "velocitycraft.language";
  const marketKey = "velocitycraft.one.country";
  const locales = navigator.languages?.length ? navigator.languages : [navigator.language];
  const countries = Object.keys(markets);
  let period = "annual";

  function match(value) {
    const code = String(value).toLowerCase().split("-")[0];
    if (code === "zh") return /-(hant|hk|mo|tw)(-|$)/i.test(value) ? "zh-Hant" : "zh-Hans";
    return code === "pt" ? "pt-BR" : code;
  }

  function preference(key) {
    try { return localStorage.getItem(key); } catch {}
  }

  function suggestedMarket() {
    const saved = preference(marketKey);
    if (Object.hasOwn(markets, saved)) return saved;
    let region;
    for (const tag of locales) {
      try { region = new Intl.Locale(tag).region; } catch { continue; }
      if (region) break;
    }
    // A previous currency selection can be ambiguous, especially for EUR.
    const oldCode = preference("velocitycraft.one.currency");
    const previous = countries.filter(country => markets[country] === oldCode);
    if (previous.length === 1) return previous[0];
    if (region) return Object.hasOwn(markets, region) ? region : "US";

    // Display defaults only, for browsers reporting a bare language.
    const defaults = {
      ko: "KR", ja: "JP", "zh-Hans": "CN", "zh-Hant": "TW", hi: "IN", vi: "VN",
      fr: "FR", es: "ES", de: "DE", it: "IT", nl: "NL", "pt-BR": "BR",
      cs: "CZ", da: "DK", he: "IL", hu: "HU", nb: "NO", no: "NO", pl: "PL",
      sv: "SE", th: "TH", tr: "TR", uk: "UA"
    };
    return defaults[match(locales[0])] || "US";
  }

  function showMarkets(selected) {
    const lang = language.value;
    const names = Intl.DisplayNames && new Intl.DisplayNames(lang, {type: "region"});
    const collation = new Intl.Collator(lang);
    const options = countries.map(country => {
      const name = names?.of(country) || country;
      const option = new Option(name + " (" + markets[country] + ")", country);
      option.dir = "auto";
      return option;
    });
    market.replaceChildren(...options.sort((a, b) => collation.compare(a.text, b.text)));
    market.value = selected;
  }

  // A quote is valid only for the exact market, period, tier and price pair reviewed.
  // A changed price requires a fresh review, even if it still compares favourably.
  function quote(country, gb, cycle) {
    if (!Object.hasOwn(markets, country) || !["monthly", "annual"].includes(cycle)) return;
    if (![5, 20, 50].includes(gb)) return;
    if (cycle === "monthly" && (gb !== 50 || !["US", "TH"].includes(country))) return;
    if (country === "PL" && gb === 5) return;
    if (typeof offers === "undefined" || !Array.isArray(offers) ||
        typeof approved === "undefined" || !(approved instanceof Set)) return;
    const rows = offers.filter(r => r?.country === country && r.gb === gb && r.period === cycle);
    if (rows.length !== 1) return;
    const {currency, web, store, eligible} = rows[0];
    if (eligible !== true || currency !== markets[country]) return;
    if (!Number.isSafeInteger(web) || !Number.isSafeInteger(store) || web <= 0 ||
        web >= store || !Number.isSafeInteger(web * 12)) return;
    if (!approved.has([country, currency, gb, cycle, web, store].join("|"))) return;
    return web;
  }

  function render() {
    const lang = language.value;
    const words = translations[lang];
    const country = market.value;
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    document.title = "VelocityCraft One · " + words.title;
    byId("description").content = "VelocityCraft One · " + words.preview + " · " + words.lead;
    language.setAttribute("aria-label", words.language);
    market.setAttribute("aria-label", words.market);
    document.querySelectorAll("[data-copy]").forEach(el => { el.textContent = words[el.dataset.copy]; });
    if (taxPending.has(country)) byId("tax").textContent = words.pending;
    const periods = ["monthly", "annual"].filter(id => plans.some(plan => quote(country, plan.gb, id)));
    if (!periods.includes(period)) period = periods[0] || "annual";
    const annual = period === "annual";
    for (const id of ["monthly", "annual"]) {
      byId(id).setAttribute("aria-pressed", String(period === id));
      byId(id).hidden = !periods.includes(id);
    }
    byId("period").hidden = !periods.length;

    const code = markets[country];
    const decimals = zeroDecimals.has(code) ? 0 : 2;
    const scale = 10 ** decimals;
    const money = code && new Intl.NumberFormat(lang, {
      style: "currency", currency: code, minimumFractionDigits: decimals, maximumFractionDigits: decimals
    });
    let savingsShown = false;
    const cards = [];
    plans.forEach(({gb, download}, i) => {
      const amount = quote(country, gb, period);
      if (!amount) return;
      const card = byId("card").content.firstElementChild.cloneNode(true);
      const write = (field, value) => { card.querySelector("." + field).textContent = value; };
      card.dataset.gb = gb;
      write("name", words.names[i]);
      if (gb === 50) write("review", words.review);
      write("size", gb);
      write("unit", words.unit);
      write("amount", money.format(amount / scale));
      write("interval", "/ " + (annual ? words.perYear : words.perMonth));
      const monthly = annual && quote(country, gb, "monthly");
      if (monthly && monthly * 12 > amount) {
        const saved = money.format((monthly * 12 - amount) / scale);
        write("saving", words.savings.replace("{amount}", saved));
        savingsShown = true;
      }
      write("access", words.access);
      write("download", words.download.replace("{gb}", download));
      write("recovery", words.recovery);
      write("shared", words.shared);
      cards.push(card);
    });
    byId("compared").hidden = !savingsShown;
    byId("empty").hidden = cards.length > 0;
    byId("plans").dataset.count = cards.length;
    byId("plans").replaceChildren(...cards);
    byId("tools").hidden = false;
    language.parentElement.hidden = false;
  }

  const saved = preference(languageKey);
  language.value = Object.hasOwn(translations, saved) ? saved :
    locales.map(match).find(code => Object.hasOwn(translations, code)) || "en";
  showMarkets(suggestedMarket());
  language.addEventListener("change", () => {
    try { localStorage.setItem(languageKey, language.value); } catch {}
    showMarkets(market.value);
    render();
  });
  market.addEventListener("change", () => {
    try { localStorage.setItem(marketKey, market.value); } catch {}
    render();
  });
  for (const id of ["monthly", "annual"]) {
    byId(id).addEventListener("click", () => { period = id; render(); });
  }
  render();
})();
