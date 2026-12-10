"use strict";

/* MediSense AI - giriş, kayıt, şifremi unuttum ve yeni şifre ekranı.
   POST /api/auth/login | /api/auth/register (JSON, X-CSRF-Token): başarıda ana ekrana geçer.
   POST /api/auth/forgot-password: hesap olsun olmasın aynı bilgi notu gösterilir.
   POST /api/auth/reset-password (/reset-password?token=…): başarıda giriş ekranına döner. */

const form = document.querySelector("#auth-form");
const errorBox = document.querySelector("#auth-error");
const infoBox = document.querySelector("#auth-info");
const submit = document.querySelector("#auth-submit");
const csrf = document.querySelector('meta[name="csrf-token"]').content;
const mode = form.dataset.mode;
const consent = document.querySelector("#consent");

/* ---------- Ortak yardımcılar ---------- */
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
const card = document.querySelector(".auth-card");
const submitLabel = submit.querySelector(".auth-submit-label");
const idleLabel = submitLabel ? submitLabel.textContent : "";

/* localStorage gizli pencerede veya engelliyken hata fırlatabilir; tercih yalnız kolaylıktır. */
const prefs = {
  get(key) {
    try { return window.localStorage.getItem(key); } catch { return null; }
  },
  set(key, value) {
    try { window.localStorage.setItem(key, value); } catch { /* yok say */ }
  }
};

/* CSS animasyonunu baştan oynatır (aynı mesaj tekrar gösterildiğinde fade yeniden çalışsın). */
function replay(node) {
  if (!node || typeof node.getAnimations !== "function") return;
  for (const animation of node.getAnimations()) {
    animation.cancel();
    animation.play();
  }
}

/* ---------- Tema (koyu/açık) ----------
   Düğme mantığı theme-init.js'te; giriş ve sohbet ekranı aynı tercihi paylaşır. */
function syncThemeToggle() {
  if (window.medisenseTheme) window.medisenseTheme.sync();
}

/* ---------- Dil seçici (yalnız arayüz) ---------- */
for (const button of document.querySelectorAll(".lang-switch button")) {
  button.addEventListener("click", () => {
    // TODO(i18n): Çeviri altyapısı yok. Eklenince seçimi saklayıp metinleri buna göre yükle,
    // <html lang> değerini güncelle. Şimdilik arayüz Türkçe kalır ve TR seçili görünür.
    if (button.dataset.lang !== "tr") {
      showInfo("English interface is not available yet; the page stays in Turkish.");
    }
  });
}

/* ---------- Saate göre karşılama (yalnız giriş sekmesi) ---------- */
const greeting = document.querySelector("#auth-title[data-greeting]");
if (greeting && mode === "login") {
  const hour = new Date().getHours();
  greeting.textContent = hour >= 5 && hour < 12 ? "Günaydın" : hour >= 12 && hour < 18 ? "İyi günler" : "İyi akşamlar";
}

/* ---------- Halkalar ---------- */
const rings = (() => {
  const layer = document.querySelector("#auth-rings");
  const arcs = layer ? [...layer.querySelectorAll(".ring-arc")] : [];
  const supported = arcs.length > 0 && typeof arcs[0].animate === "function";
  // Her yay kendi merkezinde döner (CSS: transform-box: fill-box); iki halka zıt yönde.
  const spins = supported ? arcs.map(arc => {
    const turn = arc.classList.contains("ring-arc-reverse") ? -360 : 360;
    const spin = arc.animate(
      [{ transform: "rotate(0deg)" }, { transform: `rotate(${turn}deg)` }],
      { duration: 1300, iterations: Infinity, easing: "ease-in-out" }
    );
    spin.pause();
    return spin;
  }) : [];
  let rate = 0;
  let frame = 0;
  let errorTimer = 0;

  // Hızı yumuşakça değiştirir; playbackRate değişimi açıyı korur, dönüş zıplamaz.
  function rampTo(target, ms) {
    cancelAnimationFrame(frame);
    if (!spins.length) return;
    const from = rate;
    const start = performance.now();
    if (target > 0) {
      for (const spin of spins) {
        spin.playbackRate = rate;
        spin.play();
      }
    }
    const step = now => {
      const t = Math.min(1, (now - start) / ms);
      rate = from + (target - from) * (1 - Math.pow(1 - t, 3));
      for (const spin of spins) spin.playbackRate = rate;
      if (t < 1) {
        frame = requestAnimationFrame(step);
      } else if (target === 0) {
        for (const spin of spins) spin.pause();
      }
    };
    frame = requestAnimationFrame(step);
  }

  return {
    start() {
      if (!layer) return;
      clearTimeout(errorTimer);
      layer.classList.remove("is-error", "is-success");
      layer.classList.add("is-loading");
      if (!reducedMotion.matches) rampTo(1, 250);
    },
    pulse() {
      if (layer) layer.classList.add("is-success");
    },
    fail() {
      if (!layer) return;
      layer.classList.remove("is-loading");
      layer.classList.add("is-error");
      rampTo(0, 800);
      clearTimeout(errorTimer);
      errorTimer = window.setTimeout(() => layer.classList.remove("is-error"), 900);
    },
    reset() {
      if (!layer) return;
      cancelAnimationFrame(frame);
      clearTimeout(errorTimer);
      rate = 0;
      for (const spin of spins) spin.pause();
      layer.classList.remove("is-loading", "is-error", "is-success");
    }
  };
})();

/* Fare parallax'ı: yalnız hassas işaretçi + hover destekli cihazlarda, rAF ile birleştirilmiş. */
(() => {
  const groups = [...document.querySelectorAll(".rings-shift")];
  const finePointer = window.matchMedia("(hover: hover) and (pointer: fine)");
  if (!groups.length) return;
  const MAX = 7;
  let targetX = 0;
  let targetY = 0;
  let x = 0;
  let y = 0;
  let frame = 0;
  function tick() {
    x += (targetX - x) * 0.12;
    y += (targetY - y) * 0.12;
    const transform = `translate(${x.toFixed(2)}px, ${y.toFixed(2)}px)`;
    for (const group of groups) group.style.transform = transform;
    const moving = Math.abs(targetX - x) > 0.05 || Math.abs(targetY - y) > 0.05;
    frame = moving ? requestAnimationFrame(tick) : 0;
  }
  window.addEventListener("pointermove", event => {
    if (event.pointerType !== "mouse" || !finePointer.matches || reducedMotion.matches) return;
    // Fareye ters yönde hafif kayma: derinlik hissi.
    targetX = -(event.clientX / window.innerWidth - 0.5) * 2 * MAX;
    targetY = -(event.clientY / window.innerHeight - 0.5) * 2 * MAX;
    if (!frame) frame = requestAnimationFrame(tick);
  }, { passive: true });
})();

/* ---------- Nabız çizgisi ---------- */
const ekg = document.querySelector("#auth-ekg");

/* ---------- Başarı geçişi ----------
   Halka pulse'ı + nabız spike'ı ile birlikte kart 200 ms'de 8px yukarı kayıp solar, sonra
   yönlendirilir; sohbet sayfası 150 ms'de belirir (toplam ≤400 ms; sunucunun "/" sayfasını
   üretme süresi hariç). Hareket azaltmada yalnız solma. */
const LEAVE_MS = 200;

function leaveWithSuccess(next) {
  let done = false;
  const go = () => {
    if (done) return;
    done = true;
    next();
  };
  window.setTimeout(go, LEAVE_MS + 120); // güvenlik ağı: animasyon olayı gelmezse de yönlendir
  if (!card || typeof card.animate !== "function") {
    go();
    return;
  }
  const still = reducedMotion.matches;
  if (!still) {
    rings.pulse();
    if (ekg) ekg.classList.add("is-success");
  }
  const frames = still
    ? [{ opacity: 1 }, { opacity: 0 }]
    : [{ opacity: 1, transform: "translateY(0)" }, { opacity: 0, transform: "translateY(-8px)" }];
  card.animate(frames, { duration: LEAVE_MS, easing: "ease-in", fill: "forwards" }).finished.then(go, go);
}

/* ---------- Örnek sohbet önizlemesi (daktilo efekti) ---------- */
(() => {
  const preview = document.querySelector(".chat-preview");
  if (!preview) return;
  // Tanı koymayan, yalnız netleştirici soru soran örnekler.
  const SAMPLES = [
    ["3 gündür başım ağrıyor.", "Ağrıyı en çok hangi bölgede hissediyorsunuz?"],
    ["Dünden beri öksürüyorum.", "Öksürüğünüze balgam veya ateş eşlik ediyor mu?"],
    ["Bu sabahtan beri midem bulanıyor.", "Bulantıyla birlikte kusma ya da karın ağrısı var mı?"]
  ];
  const userBubble = preview.querySelector(".bubble-user");
  const botBubble = preview.querySelector(".bubble-bot");
  const userText = userBubble.querySelector(".bubble-text");
  const botText = botBubble.querySelector(".bubble-text");
  const wait = ms => new Promise(resolve => window.setTimeout(resolve, ms));
  const whenVisible = () => new Promise(resolve => {
    if (!document.hidden) {
      resolve();
      return;
    }
    const onChange = () => {
      if (document.hidden) return;
      document.removeEventListener("visibilitychange", onChange);
      resolve();
    };
    document.addEventListener("visibilitychange", onChange);
  });
  async function type(node, text, speed) {
    node.textContent = "";
    for (const char of text) {
      node.textContent += char;
      await wait(speed);
    }
  }
  async function loop() {
    for (let index = 0; ; index = (index + 1) % SAMPLES.length) {
      await whenVisible();
      const [question, answer] = SAMPLES[index];
      preview.classList.remove("is-leaving");
      userText.textContent = "";
      botText.textContent = "";
      if (reducedMotion.matches) {
        userText.textContent = question;
        botText.textContent = answer;
        userBubble.classList.add("is-shown");
        botBubble.classList.add("is-shown");
        await wait(6000);
      } else {
        userBubble.classList.add("is-shown");
        await type(userText, question, 45);
        await wait(450);
        botBubble.classList.add("is-shown", "is-typing");
        await wait(900);
        botBubble.classList.remove("is-typing");
        await type(botText, answer, 26);
        await wait(3200);
      }
      preview.classList.add("is-leaving");
      await wait(350);
      userBubble.classList.remove("is-shown");
      botBubble.classList.remove("is-shown");
      await wait(250);
    }
  }
  loop();
})();

/* ---------- Buton, sarsılma ---------- */
function setLoading(on) {
  submit.classList.toggle("is-loading", on);
  if (submitLabel) submitLabel.textContent = on ? submitLabel.dataset.busy : idleLabel;
}

/* Kayıtta ve yeni şifrede sunucunun zorunlu şifre kuralları (auth.password_problem ile aynı). */
const REQUIRED_RULES = {
  length: value => value.length >= 10,
  letter: value => /\p{L}/u.test(value),
  digit: value => /\d/.test(value)
};
function requiredRulesMet() {
  const password = form.querySelector("#password");
  if ((mode !== "register" && mode !== "reset") || !password) return true;
  return Object.values(REQUIRED_RULES).every(check => check(password.value));
}

/* Kayıtta: gerekli şifre kuralları + açık rıza sağlanmadan buton kapalı; istek sürerken de kapalı. */
function syncSubmit() {
  submit.disabled = submit.classList.contains("is-loading") ||
    (consent ? !consent.checked : false) || !requiredRulesMet();
}
if (consent) consent.addEventListener("change", syncSubmit);
syncSubmit();

function shakeCard() {
  if (!card || reducedMotion.matches || typeof card.animate !== "function") return;
  card.animate(
    [
      { transform: "translateX(0)" }, { transform: "translateX(-7px)" }, { transform: "translateX(6px)" },
      { transform: "translateX(-4px)" }, { transform: "translateX(2px)" }, { transform: "translateX(0)" }
    ],
    { duration: 300, easing: "ease-out" }
  );
}

/* ---------- Giriş yap / Kayıt ol sekmeleri (role="tablist") ---------- */
const tabs = document.querySelector(".auth-tabs");
const tabLinks = tabs ? [...tabs.querySelectorAll(".auth-tab")] : [];

function syncTabs(active) {
  if (!tabs) return;
  tabs.dataset.active = active;
  for (const tab of tabLinks) {
    const on = tab.getAttribute("href") === `/${active}`;
    tab.classList.toggle("is-active", on);
    tab.setAttribute("aria-selected", String(on));
    tab.tabIndex = on ? 0 : -1;
  }
}

/* Beyaz zemin diğer sekmeye kayar, ardından sayfa değişir (sekmeler ayrı sayfalardır). */
function activateTab(tab) {
  if (tab.classList.contains("is-active")) return;
  if (reducedMotion.matches) {
    window.location.assign(tab.href);
    return;
  }
  syncTabs(tab.getAttribute("href").slice(1));
  window.setTimeout(() => window.location.assign(tab.href), 220);
}

for (const tab of tabLinks) {
  tab.addEventListener("click", event => {
    if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    activateTab(tab);
  });
  // Ok tuşları odağı taşır, Enter/Boşluk etkinleştirir.
  tab.addEventListener("keydown", event => {
    const index = tabLinks.indexOf(tab);
    if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
      event.preventDefault();
      const step = event.key === "ArrowRight" ? 1 : -1;
      tabLinks[(index + step + tabLinks.length) % tabLinks.length].focus();
    } else if (event.key === "Home" || event.key === "End") {
      event.preventDefault();
      tabLinks[event.key === "Home" ? 0 : tabLinks.length - 1].focus();
    } else if (event.key === " ") {
      event.preventDefault();
      activateTab(tab);
    }
  });
}

/* Geri tuşuyla önbellekten dönülürse görsel durumu sıfırla. */
window.addEventListener("pageshow", event => {
  if (!event.persisted) return;
  if (mode !== "forgot") syncTabs(mode === "register" ? "register" : "login");
  rings.reset();
  if (ekg) ekg.classList.remove("is-success");
  // Çıkış animasyonu "forwards" ile soluk kalır; geri dönüldüğünde kart yeniden görünsün.
  if (card && typeof card.getAnimations === "function") {
    for (const animation of card.getAnimations()) animation.cancel();
  }
  setLoading(false);
  submit.removeAttribute("aria-busy");
  syncSubmit();
  syncThemeToggle();
});

/* ---------- Caps Lock uyarısı ---------- */
for (const input of form.querySelectorAll('input[type="password"]')) {
  const warning = document.getElementById(`${input.id}-caps`);
  if (!warning) continue;
  const update = event => {
    warning.hidden = !(event.getModifierState && event.getModifierState("CapsLock"));
  };
  input.addEventListener("keydown", update);
  input.addEventListener("keyup", update);
  input.addEventListener("blur", () => { warning.hidden = true; });
}

/* ---------- E-posta alan adı yazım önerisi (yalnız öneri; otomatik düzeltmez) ---------- */
(() => {
  const email = form.querySelector("#email");
  const box = document.querySelector("#email-suggest");
  if (!email || !box) return;
  const button = box.querySelector(".email-suggest-btn");
  const domainNode = box.querySelector(".email-suggest-domain");
  const PROVIDERS = ["gmail.com", "hotmail.com", "outlook.com", "yahoo.com", "icloud.com", "yandex.com", "hotmail.com.tr"];
  // Gerçek ama sağlayıcılara benzeyen alan adları asla "düzeltilmez".
  const KNOWN = new Set([...PROVIDERS, "mail.com", "gmx.com", "gmx.de", "live.com", "msn.com", "aol.com",
    "ymail.com", "me.com", "mac.com", "yandex.ru", "proton.me", "protonmail.com", "windowslive.com",
    "yahoo.co.uk", "outlook.com.tr", "mynet.com"]);
  const TYPOS = {
    "gmial.com": "gmail.com", "gmal.com": "gmail.com", "gmai.com": "gmail.com", "gamil.com": "gmail.com",
    "gnail.com": "gmail.com", "gmaill.com": "gmail.com", "hotmial.com": "hotmail.com", "hotmal.com": "hotmail.com",
    "hotmai.com": "hotmail.com", "homail.com": "hotmail.com", "outlok.com": "outlook.com",
    "outloo.com": "outlook.com", "outlool.com": "outlook.com", "yaho.com": "yahoo.com",
    "yahooo.com": "yahoo.com", "yhaoo.com": "yahoo.com"
  };
  let suggestion = "";

  function distance(a, b) {
    const row = Array.from({ length: b.length + 1 }, (_, i) => i);
    for (let i = 1; i <= a.length; i++) {
      let previous = row[0];
      row[0] = i;
      for (let j = 1; j <= b.length; j++) {
        const current = row[j];
        row[j] = Math.min(row[j] + 1, row[j - 1] + 1, previous + (a[i - 1] === b[j - 1] ? 0 : 1));
        previous = current;
      }
    }
    return row[b.length];
  }

  function suggestDomain(domain) {
    if (!domain || KNOWN.has(domain)) return null;
    if (TYPOS[domain]) return TYPOS[domain];
    let best = null;
    let bestScore = 3; // en fazla 2 harflik fark (".con", "gmail.co", "hotmaill.com" ...)
    for (const candidate of PROVIDERS) {
      const score = distance(domain, candidate);
      if (score < bestScore) {
        best = candidate;
        bestScore = score;
      }
    }
    // Uzantısız yazım: "ornek@gmail"
    return best || PROVIDERS.find(candidate => candidate.split(".")[0] === domain) || null;
  }

  function hide() {
    box.hidden = true;
    suggestion = "";
  }

  email.addEventListener("blur", () => {
    const value = email.value.trim();
    const at = value.lastIndexOf("@");
    const fix = at > 0 ? suggestDomain(value.slice(at + 1).toLowerCase()) : null;
    if (!fix) {
      hide();
      return;
    }
    suggestion = value.slice(0, at + 1) + fix;
    domainNode.textContent = fix;
    button.setAttribute("aria-label", `E-postayı ${suggestion} olarak düzelt`);
    box.hidden = false;
    replay(box);
  });
  email.addEventListener("input", hide);
  button.addEventListener("click", () => {
    if (!suggestion) return;
    email.value = suggestion;
    hide();
    email.focus();
  });
})();

/* ---------- Kayıt: şifre gücü ve kurallar ---------- */
(() => {
  const rules = document.querySelector("#password-rules");
  const strength = document.querySelector("#password-strength");
  const password = form.querySelector("#password");
  if (!rules || !strength || !password) return;
  const label = strength.querySelector(".strength-label");
  // Gerekli kurallar sunucuyla aynı; önerilenler (büyük harf, özel karakter) yalnız gücü artırır.
  const checks = Object.assign({}, REQUIRED_RULES, {
    upper: value => /\p{Lu}/u.test(value),
    special: value => /[^\p{L}\p{N}\s]/u.test(value)
  });
  const LEVELS = ["", "Zayıf", "Orta", "İyi", "Güçlü"];
  password.addEventListener("input", () => {
    const value = password.value;
    let optional = 0;
    for (const item of rules.querySelectorAll("li[data-rule]")) {
      const ok = checks[item.dataset.rule](value);
      item.classList.toggle("is-met", ok);
      item.querySelector(".rule-state").textContent = ok ? ", sağlandı" : ", sağlanmadı";
      if (ok && !item.hasAttribute("data-required")) optional += 1;
    }
    // Gerekliler sağlanmadan en fazla "Zayıf"; sağlanınca "Orta", önerilenlerle "İyi"/"Güçlü".
    const score = !value ? 0 : requiredRulesMet() ? 2 + optional : 1;
    strength.dataset.score = String(score);
    label.textContent = score ? `Şifre gücü: ${LEVELS[score]}` : "Şifre gücü";
    syncSubmit();
  });
})();

/* ---------- Kayıt: Aydınlatma Metni penceresi ---------- */
(() => {
  const dialog = document.querySelector("#kvkk-dialog");
  if (!dialog || typeof dialog.showModal !== "function") return;
  for (const link of document.querySelectorAll(".kvkk-open")) {
    link.addEventListener("click", event => {
      event.preventDefault();
      dialog.showModal();
    });
  }
  // Arka plana tıklayınca kapanır (içerik alanına tıklama kapatmaz).
  dialog.addEventListener("click", event => {
    if (event.target === dialog) dialog.close();
  });
})();

/* ---------- Mesajlar ve form değerleri ---------- */
function showError(text) {
  errorBox.textContent = text || "";
  errorBox.hidden = !text;
  if (text) {
    if (infoBox) infoBox.hidden = true;
    replay(errorBox);
  }
}

function showInfo(text) {
  if (!infoBox) return;
  infoBox.textContent = text || "";
  infoBox.hidden = !text;
  if (text) {
    errorBox.hidden = true;
    replay(infoBox);
  }
}

function clearFieldErrors() {
  for (const node of form.querySelectorAll(".field-error")) {
    node.textContent = "";
    node.hidden = true;
  }
  for (const input of form.querySelectorAll("input")) {
    if (input.type === "checkbox") continue; // onay kutusunun açıklama bağı korunur
    input.removeAttribute("aria-invalid");
    input.removeAttribute("aria-describedby");
  }
}

function showFieldError(field, text) {
  const input = form.querySelector(`#${field}`);
  const node = form.querySelector(`#${field}-error`);
  if (!input || !node) {
    showError(text);
    return;
  }
  node.textContent = text;
  node.hidden = false;
  replay(node);
  input.setAttribute("aria-invalid", "true");
  input.setAttribute("aria-describedby", node.id);
  input.focus();
}

function values() {
  const data = {};
  for (const input of form.querySelectorAll("input")) {
    if (input.type === "checkbox") continue; // onay kutuları aşağıda mantıksal değer olarak eklenir
    data[input.name] = input.value;
  }
  const remember = form.querySelector("#remember");
  // "E-postamı hatırla": sunucu yalnız e-posta adresini ayrı bir çerezde saklar (giriş formunu
  // doldurmak için). Oturum süresini değiştirmez; 15 dakika hareketsizlik kuralı her oturumda geçerli.
  if (remember) data.remember = remember.checked;
  // KVKK açık rıza: sunucu consent=true ve güncel metin sürümü olmadan kaydı reddeder;
  // rızanın zamanını (sunucu saati) ve sürümünü kullanıcıyla birlikte saklar.
  if (consent) {
    data.consent = consent.checked;
    data.consent_version = consent.dataset.version || "";
  }
  return data;
}

/* Şifreyi göster/gizle */
for (const toggle of document.querySelectorAll(".password-toggle")) {
  toggle.addEventListener("click", () => {
    const input = document.getElementById(toggle.dataset.target);
    const visible = input.type === "password";
    input.type = visible ? "text" : "password";
    const text = visible ? "Şifreyi gizle" : "Şifreyi göster";
    toggle.setAttribute("aria-label", text);
    toggle.title = text;
    toggle.setAttribute("aria-pressed", String(visible));
  });
}

/* ---------- Gönderim ---------- */
form.addEventListener("submit", async event => {
  event.preventDefault();
  showError("");
  showInfo("");
  clearFieldErrors();

  const data = values();
  // Kısa istemci kontrolleri; asıl doğrulama sunucudadır.
  for (const input of form.querySelectorAll("input[required]")) {
    if (!input.value.trim()) {
      showFieldError(input.id, "Bu alanı doldurun.");
      return;
    }
  }

  if ((mode === "register" || mode === "reset") && data.password !== data.password_confirm) {
    showFieldError("password_confirm", "Şifreler birbiriyle aynı değil.");
    return;
  }
  // Buton zaten kapalı; Enter ile gönderime karşı aynı koşul.
  if ((consent && !consent.checked) || !requiredRulesMet()) return;

  setLoading(true);
  submit.disabled = true;
  submit.setAttribute("aria-busy", "true");
  rings.start();
  let succeeded = false;

  try {
    const endpoint = { register: "register", forgot: "forgot-password", reset: "reset-password" }[mode] || "login";
    const response = await fetch(`/api/auth/${endpoint}`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf },
      body: JSON.stringify(data)
    });
    let body = {};
    try {
      body = await response.json();
    } catch {
      body = {};
    }
    if (response.ok && mode === "forgot") {
      // Hesap olsun olmasın aynı not; form temizlenir, sayfa değişmez.
      succeeded = true;
      form.reset();
      submit.removeAttribute("aria-busy");
      setLoading(false);
      syncSubmit();
      rings.reset();
      showInfo(body.message || "Bu e-posta adresiyle kayıtlı bir hesap varsa sıfırlama bağlantısı gönderildi.");
      return;
    }
    if (response.ok && mode === "reset") {
      // Şifre değişti: not gösterilir, kısa süre sonra giriş ekranına dönülür (buton kapalı kalır).
      succeeded = true;
      rings.reset();
      showInfo(body.message || "Şifreniz değiştirildi.");
      window.setTimeout(() => window.location.assign("/login"), 2500);
      return;
    }
    if (response.ok) {
      succeeded = true;
      // Halka pulse'ı + nabız spike'ı, ardından teal geçiş ve yönlendirme.
      leaveWithSuccess(() => window.location.assign("/"));
      return;
    }
    if (response.status === 403) {
      showError("Oturum süresi dolmuş olabilir. Sayfayı yenileyip tekrar deneyin.");
    } else if (body.field) {
      showFieldError(body.field, body.error || "Bu alanı kontrol edin.");
    } else {
      showError(body.error || "İşlem tamamlanamadı. Lütfen tekrar deneyin.");
    }
  } catch {
    showError("Sunucuya ulaşılamadı. Bağlantınızı kontrol edip tekrar deneyin.");
  } finally {
    // Başarıda yönlendirme beklenirken buton yükleniyor durumunda kalır (çift gönderim olmaz).
    if (!succeeded) {
      submit.removeAttribute("aria-busy");
      setLoading(false);
      syncSubmit();
      rings.fail();
      shakeCard();
    }
  }
});
