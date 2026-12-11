(() => {
  const { userAgent, platform, maxTouchPoints } = navigator;
  const isIPadDesktop = /MacIntel/.test(platform) && maxTouchPoints > 1;
  let store;
  if (/Android/i.test(userAgent)) {
    store = 'android';
  } else if (/iPhone|iPad|iPod/i.test(userAgent) || isIPadDesktop) {
    store = 'ios';
  } else if (/Macintosh/i.test(userAgent)) {
    store = 'mac';
  }
  if (store) {
    const link = document.querySelector('[data-store="' + store + '"]');
    if (link) window.location.replace(link.href);
  }
})();
