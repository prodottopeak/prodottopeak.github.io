// Suggest an existing same-page link. Keep the chosen language and URL intact.
// No network calls, identifiers, location lookup or stored preferences.
(() => {
  const picker = document.querySelector('.locale-picker');
  if (!picker) return;
  const links = Array.from(picker.querySelectorAll('a[data-offer]'));
  for (const tag of navigator.languages || [navigator.language]) {
    const [base] = tag.toLowerCase().split('-');
    if (base === 'en') break;
    const matches = links.filter(a => a.lang.split('-')[0] === base);
    if (!matches.length) continue;
    let choice = matches.find(a => a.lang.toLowerCase() === tag.toLowerCase());
    if (!choice && matches.length > 1) {
      const language = new Intl.Locale(tag).maximize();
      if (base === 'zh') choice = matches.find(a => a.lang === 'zh-' + language.script);
      if (base === 'es') choice = matches.find(a => a.lang === (['ES', 'GQ'].includes(language.region) ? 'es-ES' : 'es-MX'));
      if (base === 'pt') choice = matches.find(a => a.lang === (language.region === 'BR' ? 'pt-BR' : 'pt-PT'));
    }
    const offer = (choice || matches[0]).cloneNode(false);
    offer.className = 'locale-offer';
    offer.textContent = offer.dataset.offer;
    picker.after(offer);
    break;
  }
})();
