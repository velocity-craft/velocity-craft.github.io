(() => {
  const byId = id => document.getElementById(id);
  const language = byId("language");
  const currency = byId("currency");
  const key = "velocitycraft.language";
  let period = "annual";

  function match(value) {
    const code = String(value).toLowerCase().split("-")[0];
    if (code === "zh") return /-(hant|hk|mo|tw)(-|$)/i.test(value) ? "zh-Hant" : "zh-Hans";
    return code === "pt" ? "pt-BR" : code;
  }

  function preferredLanguage() {
    let saved;
    try { saved = localStorage.getItem(key); } catch {}
    if (Object.hasOwn(translations, saved)) return saved;
    const choices = navigator.languages?.length ? navigator.languages : [navigator.language];
    return choices.map(match).find(code => Object.hasOwn(translations, code)) || "en";
  }

  function render() {
    const lang = language.value;
    const words = translations[lang];
    const code = currency.value;
    const annual = period === "annual";
    const money = new Intl.NumberFormat(lang, {style: "currency", currency: code});
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    document.title = "VelocityCraft One · " + words.title;
    byId("description").content = "VelocityCraft One · " + words.preview + " · " + words.lead;
    language.setAttribute("aria-label", words.language);
    currency.setAttribute("aria-label", words.currency);
    document.querySelectorAll("[data-copy]").forEach(el => { el.textContent = words[el.dataset.copy]; });
    for (const id of ["monthly", "annual"]) byId(id).setAttribute("aria-pressed", String(period === id));
    byId("compared").hidden = !annual;
    const cards = plans.map(({gb, prices, download}, i) => {
      const card = byId("card").content.firstElementChild.cloneNode(true);
      const write = (field, value) => { card.querySelector("." + field).textContent = value; };
      const amounts = prices[code];
      write("name", words.names[i]);
      write("size", gb);
      write("unit", words.unit);
      write("amount", money.format(amounts[period]));
      write("interval", "/ " + (annual ? words.perYear : words.perMonth));
      if (annual) {
        const scale = code === "USD" ? 100 : 1;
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

  language.value = preferredLanguage();
  currency.value = language.value === "ko" ? "KRW" : "USD";
  language.addEventListener("change", () => {
    try { localStorage.setItem(key, language.value); } catch {}
    render();
  });
  currency.addEventListener("change", render);
  for (const id of ["monthly", "annual"]) {
    byId(id).addEventListener("click", () => { period = id; render(); });
  }
  render();
})();
