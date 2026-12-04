"use strict";
/* MediSense AI tema tercihi (giriş ve sohbet ekranı ortak).
   1) <head> içinde senkron yüklenir: kayıtlı tercihi ilk boyamadan önce uygular
      (CSP satır içi betiğe izin vermez). Tercih yoksa CSS prefers-color-scheme'i izler.
   2) Sayfa hazır olunca [data-theme-toggle] düğmelerini bağlar.
   Depolama erişilemezse (gizli pencere, engelli site verisi) sessizce varsayılana döner. */
(function () {
  var KEY = "medisense-theme";
  var LEGACY_KEY = "medisense-auth-theme"; // önceki sürümde yalnız giriş ekranı kullanıyordu
  var root = document.documentElement;
  var darkQuery = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;

  function read() {
    try {
      return window.localStorage.getItem(KEY) || window.localStorage.getItem(LEGACY_KEY);
    } catch (error) {
      return null;
    }
  }

  function save(theme) {
    try {
      window.localStorage.setItem(KEY, theme);
    } catch (error) {
      /* tercih yalnız kolaylıktır; saklanamazsa bu sayfada geçerli kalır */
    }
  }

  var stored = read();
  if (stored === "dark" || stored === "light") root.setAttribute("data-theme", stored);

  function effective() {
    var chosen = root.getAttribute("data-theme");
    if (chosen === "dark" || chosen === "light") return chosen;
    return darkQuery && darkQuery.matches ? "dark" : "light";
  }

  function sync() {
    var dark = effective() === "dark";
    var buttons = document.querySelectorAll("[data-theme-toggle]");
    for (var i = 0; i < buttons.length; i++) {
      buttons[i].setAttribute("aria-pressed", String(dark));
      buttons[i].title = dark ? "Açık temaya geç" : "Koyu temaya geç";
    }
  }

  function toggle() {
    var next = effective() === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    save(next);
    sync();
  }

  window.medisenseTheme = { effective: effective, toggle: toggle, sync: sync };

  document.addEventListener("click", function (event) {
    var target = event.target && event.target.closest ? event.target.closest("[data-theme-toggle]") : null;
    if (target) toggle();
  });
  if (darkQuery && typeof darkQuery.addEventListener === "function") darkQuery.addEventListener("change", sync);
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", sync);
  } else {
    sync();
  }
})();
