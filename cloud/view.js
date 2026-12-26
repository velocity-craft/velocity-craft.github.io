(() => {
  const byId = id => document.getElementById(id);
  const language = byId("language");
  const currency = byId("currency");
  const languageKey = "velocitycraft.language";
  const currencyKey = "velocitycraft.one.currency";
  const locales = navigator.languages?.length ? navigator.languages : [navigator.language];
  const codes = Object.keys(currencies).sort();
  let period = "annual";

  function match(value) {
    const code = String(value).toLowerCase().split("-")[0];
    if (code === "zh") return /-(hant|hk|mo|tw)(-|$)/i.test(value) ? "zh-Hant" : "zh-Hans";
    return code === "pt" ? "pt-BR" : code;
  }

  function preference(key, options) {
    try {
      const saved = localStorage.getItem(key);
      if (Object.hasOwn(options, saved)) return saved;
    } catch {}
  }

  function suggestedCurrency() {
    // Use an explicit browser region, independent of the language selected on this site.
    // Never infer a country (or a tax rate) from a language or an IP address.
    for (const tag of locales) {
      let region;
      try { region = new Intl.Locale(tag).region; } catch { continue; }
      if (region) return codes.find(code => currencies[code].countries.includes(region)) || "USD";
    }
    // Display defaults only, for browsers reporting a bare language without a region.
    const defaults = {
      ko: "KRW", ja: "JPY", "zh-Hans": "CNY", "zh-Hant": "TWD", hi: "INR", vi: "VND",
      fr: "EUR", es: "EUR", de: "EUR", it: "EUR", nl: "EUR", "pt-BR": "BRL",
      cs: "CZK", da: "DKK", he: "ILS", hu: "HUF", nb: "NOK", no: "NOK", pl: "PLN",
      sv: "SEK", th: "THB", tr: "TRY", uk: "UAH"
    };
    return defaults[match(locales[0])] || "USD";
  }

  function showCurrencies(selected) {
    const names = Intl.DisplayNames && new Intl.DisplayNames(language.value, {type: "currency"});
    const options = codes.map(code => {
      const name = names?.of(code);
      const option = new Option(name && name !== code ? code + " · " + name : code, code);
      option.dir = "auto";
      return option;
    });
    currency.replaceChildren(...options);
    currency.value = selected;
  }

  function render() {
    const lang = language.value;
    const words = translations[lang];
    const code = currency.value;
    const annual = period === "annual";
    const {decimals, plans: prices} = currencies[code];
    const money = new Intl.NumberFormat(lang, {
      style: "currency", currency: code, minimumFractionDigits: decimals, maximumFractionDigits: decimals
    });
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    document.title = "VelocityCraft One · " + words.title;
    byId("description").content = "VelocityCraft One · " + words.preview + " · " + words.lead;
    language.setAttribute("aria-label", words.language);
    currency.setAttribute("aria-label", words.currency);
    document.querySelectorAll("[data-copy]").forEach(el => { el.textContent = words[el.dataset.copy]; });
    for (const id of ["monthly", "annual"]) byId(id).setAttribute("aria-pressed", String(period === id));
    byId("compared").hidden = !annual;
    const cards = plans.map(({gb, download}, i) => {
      const card = byId("card").content.firstElementChild.cloneNode(true);
      const write = (field, value) => { card.querySelector("." + field).textContent = value; };
      const amounts = prices[gb];
      write("name", words.names[i]);
      write("size", gb);
      write("unit", words.unit);
      write("amount", money.format(amounts[period]));
      write("interval", "/ " + (annual ? words.perYear : words.perMonth));
      if (annual) {
        const scale = 10 ** decimals;
        const saved = 12 * Math.round(amounts.monthly * scale) - Math.round(amounts.annual * scale);
        write("saving", words.savings.replace("{amount}", money.format(saved / scale)));
      }
      write("access", words.access);
      write("download", words.download.replace("{gb}", download));
      write("recovery", words.recovery);
      write("shared", words.shared);
      return card;
    });
    byId("plans").replaceChildren(...cards);
    byId("tools").hidden = false;
  }

  language.value = preference(languageKey, translations) ||
    locales.map(match).find(code => Object.hasOwn(translations, code)) || "en";
  showCurrencies(preference(currencyKey, currencies) || suggestedCurrency());
  language.addEventListener("change", () => {
    try { localStorage.setItem(languageKey, language.value); } catch {}
    showCurrencies(currency.value);
    render();
  });
  currency.addEventListener("change", () => {
    try { localStorage.setItem(currencyKey, currency.value); } catch {}
    render();
  });
  for (const id of ["monthly", "annual"]) {
    byId(id).addEventListener("click", () => { period = id; render(); });
  }
  render();
})();
