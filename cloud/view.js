(() => {
  const byId = id => document.getElementById(id);
  const language = byId("language");
  const market = byId("market");
  const languageKey = "velocitycraft.language";
  const marketKey = "velocitycraft.one.country";
  const locales = navigator.languages?.length ? navigator.languages : [navigator.language];
  const countries = Object.keys(quotes);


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
    if (Object.hasOwn(quotes, saved)) return saved;
    let region;
    for (const tag of locales) {
      try { region = new Intl.Locale(tag).region; } catch { continue; }
      if (region) break;
    }
    if (region) return region;
    // A previous currency selection can be ambiguous, especially for EUR.
    const oldCode = preference("velocitycraft.one.currency");
    const previous = countries.filter(country => quotes[country].currency === oldCode);
    if (previous.length === 1) return previous[0];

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
      const option = new Option(name + " (" + quotes[country].currency + ")", country);
      option.dir = "auto";
      return option;
    });
    // Show a regional review notice instead of quoting a different currency.
    if (!Object.hasOwn(quotes, selected)) {
      options.push(new Option(names?.of(selected) || selected, selected));
    }
    market.replaceChildren(...options.sort((a, b) => collation.compare(a.text, b.text)));
    market.value = selected;
  }

  function size(mb, lang) {
    const unit = mb >= 1000 ? "gigabyte" : "megabyte";
    return new Intl.NumberFormat(lang, {style: "unit", unit, unitDisplay: "short"}).format(mb >= 1000 ? mb / 1000 : mb);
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
    const policyLang = lang === "ko" ? "ko" : "en";
    const labels = lang === "ko" ? ["이용약관", "개인정보처리방침", "환불정책"] : ["Terms of service", "Privacy notice", "Refund policy"];
    byId("policies").querySelectorAll("a").forEach((link, i) => {
      link.lang = policyLang;
      link.href = "/cloud/policy/" + policyLang + ".html" + link.hash;
      link.textContent = labels[i];
    });
    const quote = Object.hasOwn(quotes, country) ? quotes[country] : null;
    if (quote?.taxPending) byId("tax").textContent = words.pending;
    const cards = [];
    plans.forEach(({mb, download}, i) => {
      const amount = quote?.amounts[i];
      if (!Number.isSafeInteger(amount) || amount < 1) return;
      const money = new Intl.NumberFormat(lang, {
        style: "currency", currency: quote.currency, minimumFractionDigits: quote.decimals,
        maximumFractionDigits: quote.decimals
      });
      const card = byId("card").content.firstElementChild.cloneNode(true);
      const write = (field, value) => { card.querySelector("." + field).textContent = value; };
      card.dataset.mb = mb;
      write("name", words.names[i]);
      write("size", size(mb, lang));
      write("amount", money.format(amount / 10 ** quote.decimals));
      write("interval", "/ " + words.perYear);
      write("access", words.access);
      write("download", words.download.replace("{size}", size(download, lang)));
      write("recovery", words.recovery);
      write("shared", words.shared);
      cards.push(card);
    });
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
  render();
})();
