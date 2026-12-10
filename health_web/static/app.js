"use strict";

/* MediSense AI - istemci arayüzü.
   API sözleşmesi değişmez: GET /api/bootstrap, POST /api/chat, DELETE /api/session.
   Ek (salt okunur): GET /api/history, GET /api/history/<id> - bu tarayıcının kayıtlı sohbetleri.
   Belirti özeti yalnız sunucudan gelen gerçek sohbet verisiyle doldurulur. */

const $ = s => document.querySelector(s);

const state = {
  csrf: "",
  busy: false,
  ready: false,
  rendered: 0,
  pendingView: null,
  readingHistory: false,
  knownPositive: null,
  viewing: null,      // görüntülenen geçmiş sohbetin kimliği (salt okunur)
  liveChat: null,     // güncel sohbetin son anlık görüntüsü
  historyLoading: false,
  user: null,         // giriş yapan kullanıcı (yalnız ad ve e-posta)
  pendingDelete: null // onay bekleyen silme: {id, title}
};

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

/* Inline SVG (emoji yok). innerHTML yalnız sabit ikon dizeleri içindir. */
const ICONS = {
  logo: '<path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8l1 1L12 21l7.8-7.6 1-1a5.5 5.5 0 0 0 0-7.8z"/><polyline points="3.5 12 8 12 10 9 13 15 15 12 20.5 12"/>',
  check: '<polyline points="20 6 9 17 4 12"/>',
  care: '<path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1.1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 21l8.8-8.6a5.5 5.5 0 0 0 0-7.8Z"/>',
  doctor: '<path d="M6 3v5a6 6 0 0 0 12 0V3"/><path d="M4 3h4M16 3h4"/><path d="M12 14v2a5 5 0 0 0 10 0v-2"/><circle cx="20" cy="12" r="2"/>',
  department: '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M12 6v6M9 9h6M9 21v-5h6v5"/>',
  warning: '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/>',
  phone: '<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z"/>',
  trash: '<path d="M3 6h18M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6M10 11v6M14 11v6"/>',
  pencil: '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
  chat: '<path d="M21 11a9 9 0 0 1-9 9 10 10 0 0 1-4-.8L3 21l1.5-5A9 9 0 1 1 21 11Z"/>'
};

/* Görüntü için ilk harf büyük (Türkçe yerel ayar: "i" → "İ"); kayıtlı veri değişmez. */
function displayTitle(text) {
  const value = String(text || "").trim();
  return value ? value.charAt(0).toLocaleUpperCase("tr-TR") + value.slice(1) : value;
}

function iconSpan(className, paths) {
  const span = el("span", className);
  span.setAttribute("aria-hidden", "true");
  span.innerHTML =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" ' +
    'stroke-linecap="round" stroke-linejoin="round">' + paths + "</svg>";
  return span;
}

function busy(value) {
  state.busy = value;
  $("#message-input").disabled = value || Boolean(state.viewing);
  $("#send").disabled =
    value || !state.ready || Boolean(state.viewing) || !$("#message-input").value.trim();
  $("#new-chat").disabled = value;
  $("#typing").hidden = !value;
  $("#messages").setAttribute("aria-busy", String(value));
}

/* tone "info": bilgilendirme (ör. CSRF anahtarı yenilendi), gerçek hata gibi kırmızı görünmez. */
function error(text, tone = "error") {
  $("#connection-error").textContent = text;
  $("#connection-error").hidden = !text;
  $("#connection-error").classList.toggle("is-info", Boolean(text) && tone === "info");
}

/* Sunucu JSON hata metni yoksa (HTML hata sayfası, boş gövde) gösterilecek Türkçe
   mesajlar. Sunucu tarafındaki hata ayrıntıları hiçbir zaman gösterilmez. */
const STATUS_MESSAGES = {
  400: "İstek geçersiz. Lütfen girdiğiniz bilgiyi kontrol edin.",
  401: "Oturumunuz sona erdi. Giriş sayfasına yönlendiriliyorsunuz.",
  403: "Bu işlem için izin doğrulanamadı. Sayfayı yenileyip tekrar deneyin.",
  404: "İstenen kayıt veya işlem bulunamadı.",
  405: "Bu işlem desteklenmiyor.",
  409: "İşlem mevcut durumla çakıştı. Sayfayı yenileyip tekrar deneyin.",
  413: "Gönderilen içerik çok büyük.",
  429: "Çok fazla istek gönderildi. Lütfen biraz bekleyip tekrar deneyin.",
  500: "Beklenmeyen bir sunucu hatası oluştu. Lütfen tekrar deneyin. Acil durumda 112’yi arayın.",
  502: "Hizmet şu anda kullanılamıyor. Lütfen biraz sonra tekrar deneyin. Acil durumda 112’yi arayın.",
  503: "Hizmet şu anda kullanılamıyor. Lütfen biraz sonra tekrar deneyin. Acil durumda 112’yi arayın.",
  504: "Sunucu zamanında yanıt vermedi. Lütfen tekrar deneyin. Acil durumda 112’yi arayın."
};
const CSRF_RENEWED = "Oturum güvenlik anahtarınız yenilendi. İşleminiz gönderilmedi; lütfen tekrar deneyin.";
const OFFLINE = "Sunucuya ulaşılamadı. Bağlantınızı kontrol edip tekrar deneyin.";

function apiError(message, status, code) {
  const failure = new Error(message);
  failure.status = status;
  failure.code = code || null;
  return failure;
}

/* Giriş ekranına döner. Sohbet önce sayfadan silinir; replace() ile bu sayfa geçmişte
   kalmaz, böylece tarayıcının "geri" tuşu sohbeti yeniden göstermez. */
function leaveToLogin() {
  document.body.replaceChildren();
  window.location.replace("/login");
}

/* CSRF anahtarını /api/bootstrap ile yeniler. İstek tekrar gönderilmez. */
async function renewCsrf() {
  try {
    const response = await fetch("/api/bootstrap", { headers: { "Content-Type": "application/json" } });
    const data = await response.json();
    if (response.status === 401 && data.login_required) {
      leaveToLogin();
      return false;
    }
    if (response.ok && data.csrf_token) {
      state.csrf = data.csrf_token;
      return true;
    }
  } catch {
    // Yenilenemezse kullanıcıya sayfayı yenilemesi söylenir.
  }
  return false;
}

/* options: fetch seçenekleri; ayrıca fallback (işleme özel yedek hata metni) ve
   offline (bağlantı kurulamazsa gösterilecek metin). */
async function api(path, options = {}) {
  const { fallback, offline, ...fetchOptions } = options;
  let response;

  try {
    response = await fetch(path, {
      ...fetchOptions,
      headers: {
        "Content-Type": "application/json",
        "X-CSRF-Token": state.csrf
      }
    });
  } catch {
    throw apiError(offline || OFFLINE, 0);
  }

  let data = null;

  try {
    data = await response.json();
  } catch {
    data = null;  // HTML hata sayfası veya boş gövde: durum koduna göre mesaj
  }

  if (response.status === 401 && data && data.login_required) {
    // Oturum sona erdi (süre veya hareketsizlik): giriş ekranına dön.
    leaveToLogin();
    throw apiError(STATUS_MESSAGES[401], 401);
  }

  if (response.status === 403 && data && data.code === "csrf") {
    const renewed = await renewCsrf();
    throw apiError(renewed ? CSRF_RENEWED : STATUS_MESSAGES[403], 403, "csrf");
  }

  if (!response.ok) {
    const serverText = data && typeof data.error === "string" ? data.error : "";
    throw apiError(
      serverText || STATUS_MESSAGES[response.status] || fallback || "İşlem tamamlanamadı. Lütfen tekrar deneyin.",
      response.status,
      data && data.code
    );
  }

  if (!data) {
    throw apiError(fallback || "Sunucudan geçerli yanıt alınamadı.", response.status);
  }

  return data;
}

/* Sohbet geçmişine kayıt uyarısı (yalnız /api/chat yanıtındaki saved alanına göre).
   Sunucu bazı durumlarda kaydı bu sohbet için kalıcı olarak durdurabildiğinden
   metin yeniden denemeyi vaat etmez. */
function saveWarning(show) {
  const box = $("#save-warning");
  if (show) {
    box.replaceChildren(
      el("strong", "", "Sohbetiniz geçmişe kaydedilemedi."),
      document.createTextNode(
        " Son mesajınız değerlendirildi ancak sohbet geçmişinize (veritabanına) kaydedilemedi. " +
        "Kaydın daha sonra tamamlanacağı garanti değildir. Sayfayı kapatırsanız veya oturumunuz " +
        "sona ererse kaydedilmemiş mesajlar kaybolabilir. Kayıt başarılı olursa bu uyarı kendiliğinden kalkar."
      )
    );
  }
  box.hidden = !show;
}

/* ========================================
   SOHBET MESAJLARINI GÖSTER
   ======================================== */

function visibleAdvice(message) {
  const full = message.assessment_complete || message.presentation?.mode === "final";
  const safety = ["emergency", "urgent_assessment", "safety_clarification"].includes(message.status);
  const allowed = message.presentation?.visible_advice_sections;
  return (message.sections || []).filter(section =>
    full || safety || section.title === "Acil Durum Belirtileri" ||
    /112|acil|gecikme|hemen|araç kullanmayın/i.test(section.text || "") ||
    (Array.isArray(allowed) && allowed.includes(section.title))
  );
}

function adviceType(title) {
  const normalized = String(title || "").toLocaleLowerCase("tr-TR");
  if (normalized.includes("hangi bölüm")) return "department";
  if (normalized.includes("acil")) return "warning";
  if (normalized.includes("ne zaman") || normalized.includes("doktora")) return "doctor";
  return "care";
}

function questionCounter(message, question) {
  if (message.status === "safety_clarification" || question.safety) {
    return "Güvenlik sorusu";
  }
  const asked = Number(message.followup_count) || 0;
  const limit = Number(message.max_followup_questions) || 5;
  return asked ? `Soru ${asked} / ${limit}` : "Soru";
}

function renderMessage(message) {
  const assistant = message.role === "assistant";
  const article = el(
    "article",
    `message ${message.role} status-${message.status || "normal"}`
  );

  article.setAttribute("aria-label", assistant ? "MediSense yanıtı" : "Siz");

  const body = el("div", "message-body");

  if (assistant) {
    article.append(iconSpan("avatar", ICONS.logo));
    body.append(el("span", "assistant-name", "MediSense AI"));

    /* 1. Anladığım belirtiler (bu turda yeni kaydedilen gerçek belirtiler) */
    const detected = Array.isArray(message._detected) ? message._detected : [];
    if (detected.length) {
      const box = el("section", "detected");
      const chips = el("div", "chips");
      for (const label of detected) {
        chips.append(el("span", "chip", label));
      }
      box.append(el("div", "detected-label", "Anladığım belirtiler"), chips);
      body.append(box);
    }
  }

  let text = message.text || "";

  for (const question of message.questions || []) {
    if (text.endsWith(question.text)) {
      text = text.slice(0, -question.text.length).trimEnd();
    }
  }

  for (const section of message.sections || []) {
    text = text.replace(section.block, "").trim();
  }

  // Ayrı kartlara taşınan bloklardan kalan art arda boş satırları sadeleştir.
  text = text.replace(/\n[ \t]*\n(?:[ \t]*\n)+/g, "\n\n").trim();

  if (message.status === "emergency") {
    body.append(el("h3", "emergency-heading", "Acil Durum Belirtileri"));
  }

  /* 2. Açıklama metni */
  body.append(el("div", "message-text", text));

  /* Hastalık adayları (yalnız anlatı dışı modda) */
  const candidates = message.narrative_candidates
    ? []
    : (message.candidates || []);

  for (const [index, candidate] of candidates.slice(0, 3).entries()) {
    const card = el("section", "candidate");
    const matches = el("div", "chips");

    for (const label of candidate.matched_symptoms || []) {
      matches.append(el("span", "chip", typeof label === "string" ? label : label.label));
    }

    card.append(
      el("h3", "", `${index + 1}. ${candidate.display_name}`),
      el("p", "", candidate.explanation || ""),
      matches
    );
    body.append(card);
  }

  /* 3. Öneri ve uyarı kartları */
  for (const section of visibleAdvice(message)) {
    const title = String(section.title || "");
    const type = adviceType(title);
    const card = el("section", `candidate recommendation recommendation-${type}`);
    const content = el("div", "recommendation-content");

    content.append(
      el("h3", "", title),
      el("div", "message-text", section.text || "")
    );

    card.append(iconSpan("recommendation-icon", ICONS[type]), content);
    body.append(card);
  }

  // Kaynaklar API ve doğrulama kayıtlarında korunur; sohbet görünümünde gösterilmez.

  /* ========================================
     4. TAKİP SORULARI VE CEVAP BUTONLARI
     ======================================== */

  for (const question of message.questions || []) {
    const card = el("section", "question-card");

    card.append(
      el("div", "question-counter", questionCounter(message, question)),
      el("p", "followup-question", question.text)
    );

    const prompt = String(question.text || "")
      .toLocaleLowerCase("tr-TR");

    // Açık uçlu sorularda üç seçenek gösterme.
    const openEnded =
      question.answer_type === "text" ||
      /nerede|nereye|hangi bölge|hangi taraf|ne kadar|kaç |kaçtır|kaç gündür|ne zamandır|ne zaman|nasıl |tarif eder|açıklar mıs|anlatır mıs|belirtir mis|yazar mıs|yazabilir|hangisini|istersiniz|değeri ve birim|üstte mi.*altta mı|sağda mı.*solda mı/
        .test(prompt);

    const showButtons =
      !openEnded && !question.open_prompt && message.status !== "emergency";

    if (showButtons) {
      const choices = el("div", "answer-buttons");

      const answers = [
        { label: "Evet", value: "evet var" },
        { label: "Hayır", value: "hayır yok" },
        { label: "Emin değilim", value: "bilmiyorum" }
      ];

      for (const answer of answers) {
        const button = el("button", "answer-button");

        button.type = "button";
        button.disabled = true;
        button.setAttribute("data-answer", answer.value);
        button.setAttribute("aria-pressed", "false");
        button.append(
          iconSpan("answer-check", ICONS.check),
          el("span", "answer-label", answer.label)
        );

        button.addEventListener("click", () => {
          if (button.disabled || state.busy || !state.ready) {
            return;
          }

          markSelected(choices, button);
          send(answer.value);
        });

        choices.append(button);
      }

      card.append(choices);
    } else if (message.status !== "emergency") {
      card.append(
        el("p", "question-hint", "Yanıtınızı aşağıdaki alana kendi cümlelerinizle yazabilirsiniz.")
      );
    }

    const reason =
      typeof question.reason === "string"
        ? question.reason.trim()
        : "";

    if (reason) {
      const explanation = el("details", "question-reason");

      explanation.append(
        el("summary", "", "Bu soruyu neden soruyorum?"),
        el("p", "", reason)
      );

      card.append(explanation);
    }

    body.append(card);
  }

  /* Acil durum */

  if (message.status === "emergency") {
    article.setAttribute("role", "alert");

    const link = el(
      "a",
      "emergency-call",
      "112 Acil Çağrı’yı ara"
    );

    link.href = "tel:112";
    body.append(link);
  }

  article.append(body);
  $("#messages").append(article);

  return article;
}

/* ========================================
   SADECE SON SORUNUN BUTONLARI AKTİF
   ======================================== */

function updateQuestionButtons() {
  const messages = [
    ...document.querySelectorAll("#messages > .message")
  ];

  const last = messages[messages.length - 1];

  for (const message of messages) {
    const active =
      message === last &&
      message.classList.contains("assistant") &&
      !state.busy &&
      !state.viewing &&
      state.ready;

    for (const group of message.querySelectorAll(".answer-buttons")) {
      const answered = group.classList.contains("is-answered");

      for (const button of group.querySelectorAll(".answer-button")) {
        button.disabled = !active || answered;
      }
    }
  }
}

/* Seçilen cevap: mavi kenarlık, açık mavi zemin ve tik; diğerleri pasif. */
function markSelected(choices, selected) {
  for (const button of choices.querySelectorAll(".answer-button")) {
    const chosen = button === selected;
    button.classList.toggle("is-selected", chosen);
    button.setAttribute("aria-pressed", String(chosen));
    button.disabled = true;
  }

  choices.classList.add("is-answered");
}

function restoreSelection(article, answerText) {
  const normalized = String(answerText || "").trim().toLocaleLowerCase("tr-TR");

  for (const choices of article.querySelectorAll(".answer-buttons")) {
    for (const button of choices.querySelectorAll(".answer-button")) {
      if (button.getAttribute("data-answer") === normalized) {
        markSelected(choices, button);
      }
    }
  }
}

/* ========================================
   BELİRTİ ÖZETİ (yalnız gerçek sohbet verisi)
   ======================================== */

const VALUE_TEXT = { var: "Var", yok: "Yok", bilmiyorum: "Emin değil" };
const VALUE_CLASS = { var: "is-yes", yok: "is-no", bilmiyorum: "is-unsure" };

function shorten(text, limit) {
  const value = String(text || "").replace(/\s+/g, " ").trim();
  return value.length > limit ? `${value.slice(0, limit - 1)}…` : value;
}

function fillChips(container, labels) {
  container.replaceChildren(...labels.map(label => el("span", "chip", label)));
}

function questionAnswerPairs(messages) {
  const pairs = [];
  let pending = null;

  for (const message of messages) {
    if (message.role === "assistant") {
      pending = (message.questions || [])[0] || null;
    } else if (message.role === "user" && pending) {
      pairs.push({ question: pending, answer: message.text });
      pending = null;
    }
  }

  return { pairs, pending };
}

function triageLevel(messages) {
  const assistants = messages.filter(m => m.role === "assistant");
  const last = assistants[assistants.length - 1];

  if (last && ["emergency", "urgent_assessment"].includes(last.status)) {
    return { level: "emergency" };
  }

  if (last && (last.status === "safety_clarification" || last.safety_pending)) {
    return { level: "pending", safety: true };
  }

  // Seviyeler yalnız "pending" (değerlendirme sürüyor), "doctor" ve "emergency".
  // "Doktor" yalnız tamamlanmış değerlendirmede veya sunucu bölüm önerisi verdiğinde gösterilir.
  const doctorSignal = assistants.some(m =>
    m.assessment_complete ||
    m.presentation?.mode === "final" ||
    (m.departments || []).length
  );

  if (!doctorSignal) {
    return { level: "pending" };
  }

  const withDepartments = [...assistants].reverse().find(m => (m.departments || []).length);
  const departments = withDepartments
    ? withDepartments.departments.map(d => d.department).filter(Boolean)
    : [];

  return { level: "doctor", departments };
}

function renderTriage(messages) {
  const { level, departments = [], safety = false } = triageLevel(messages);
  const texts = {
    pending: safety
      ? ["Güvenlik soruları netleştiriliyor",
         "Önce acil bir bulgu olup olmadığını netleştiriyoruz. Ciddi veya ani bulgularda 112’yi arayın."]
      : ["Değerlendirme sürüyor",
         "Yönlendirme, yanıtlarınıza göre güncellenecek. Bu bölüm tanı değildir."],
    doctor: ["Doktora başvurun",
      "Yakınmalarınız için bir sağlık uzmanına başvurmanız önerilir." +
      (departments.length ? ` Önerilen bölüm: ${departments.join(", ")}.` : "")],
    emergency: ["Acil değerlendirme",
      "Bildirdiğiniz bulgular acil değerlendirme gerektirebilir. 112’yi arayın; sohbetin sonucunu beklemeyin."]
  };

  $("#triage-card").setAttribute("data-level", level);
  $("#triage-heading").textContent = texts[level][0];
  $("#triage-text").textContent = texts[level][1];
  renderMhrs(level, departments);
}

/* MHRS randevu butonu: yalnız "Doktor" seviyesinde (acilde 112 öne çıkar). Bölüm adı
   sunucunun önerdiği bölümlerden ilkidir; MHRS'de bölüme doğrudan bağlantı olmadığı için
   tıklanınca panoya kopyalanır. */
const MHRS_NOTE = "Alternatif: ALO 182 · e-Nabız · MHRS mobil uygulaması";
let mhrsNoteTimer = 0;

function renderMhrs(level, departments) {
  const department = departments[0] || "";
  state.mhrsDepartment = department;
  $("#mhrs-action").hidden = level !== "doctor";
  $("#mhrs-link").setAttribute("aria-label", "MHRS'den randevu al. MHRS yeni sekmede açılır." +
    (department ? ` Önerilen bölüm adı (${department}) panoya kopyalanır.` : ""));
}

function showMhrsNote(text, copied) {
  const note = $("#mhrs-note");
  clearTimeout(mhrsNoteTimer);
  note.textContent = text;
  note.classList.toggle("is-copied", copied);
  mhrsNoteTimer = setTimeout(() => {
    note.textContent = MHRS_NOTE;
    note.classList.remove("is-copied");
  }, 3000);
}

/* Bağlantının kendisi MHRS'yi yeni sekmede açar (target=_blank, noopener noreferrer);
   burada yalnız bölüm adı kopyalanır, gezinme engellenmez. */
$("#mhrs-link").addEventListener("click", () => {
  const department = state.mhrsDepartment;
  if (!department) return;
  const copy = typeof navigator !== "undefined" && navigator.clipboard && navigator.clipboard.writeText
    ? navigator.clipboard.writeText(department)
    : Promise.reject(new Error("clipboard unavailable"));
  copy.then(
    () => showMhrsNote(`'${department}' panoya kopyalandı`, true),
    // Pano erişimi yoksa kopyalandı demeyiz; bölüm adı yine de görünür.
    () => showMhrsNote(`Önerilen bölüm: ${department}`, false)
  );
});

function renderAnswers(observations, messages) {
  const byId = Object.fromEntries(observations.map(o => [o.id, o]));
  const { pairs, pending } = questionAnswerPairs(messages);
  const rows = [];

  const row = (label, value, className) => {
    const item = el("div", "answer-row");
    item.append(
      el("span", "answer-question", label),
      el("span", `answer-value ${className || ""}`.trim(), value)
    );
    rows.push(item);
  };

  for (const { question, answer } of pairs) {
    const observation = question.id ? byId[question.id] : null;

    if (observation) {
      row(observation.label, VALUE_TEXT[observation.value] || observation.value,
          VALUE_CLASS[observation.value]);
    } else {
      row(shorten(question.text, 60), shorten(answer, 40));
    }
  }

  if (pending) {
    const observation = pending.id ? byId[pending.id] : null;
    row(observation ? observation.label : shorten(pending.text, 60), "Bekleniyor…", "is-pending");
  }

  if (!rows.length) {
    rows.push(el("div", "answer-row summary-empty", "Henüz yanıtlanan soru yok."));
  }

  $("#summary-answers").replaceChildren(...rows);
  return pairs.length;
}

function renderConditions(messages) {
  const container = $("#summary-conditions");
  let source = null;

  for (let i = messages.length - 1; i >= 0; i--) {
    const message = messages[i];
    if (message.role !== "assistant") continue;
    if (message.status === "emergency") break;
    if ((message.candidates || []).length) {
      source = message;
      break;
    }
  }

  const lastAssistant = [...messages].reverse().find(m => m.role === "assistant");

  if (lastAssistant?.status === "emergency") {
    container.replaceChildren(
      el("p", "summary-empty", "Acil durumda hastalık listesi gösterilmez.")
    );
    return;
  }

  if (!source) {
    const finished = messages.some(m => m.role === "assistant" && m.assessment_complete);
    container.replaceChildren(el("p", "summary-empty", finished
      ? (endedWithInsufficientInfo(messages)
          ? "Yeterli ayırt edici bilgi bulunamadığı için hastalık adayı gösterilmedi. Yeni bir belirti ekleyebilirsiniz."
          : "Bu değerlendirmede ayrı bir aday listesi sunulmadı; ayrıntılar yanıt metnindedir.")
      : "Henüz olası durum yok."));
    return;
  }

  container.replaceChildren(...source.candidates.slice(0, 3).map(candidate => {
    const item = el("div", "condition");
    const matched = (candidate.matched_symptoms || [])
      .map(label => (typeof label === "string" ? label : label.label))
      .filter(Boolean);

    item.append(el("span", "condition-name", candidate.display_name || candidate.disease));

    if (matched.length) {
      item.append(el("span", "condition-match", `Örtüşen belirtiler: ${matched.join(", ")}`));
    }

    return item;
  }));
}

function renderWarnings(messages) {
  const assistants = messages.filter(m => m.role === "assistant").reverse();
  let items = [];

  for (const message of assistants) {
    const warnings = (message.recommendations?.warnings || [])
      .map(w => w.text)
      .filter(Boolean);

    const sections = (message.sections || [])
      .filter(s => /acil durum/i.test(s.title || ""))
      .flatMap(s => String(s.text || "").split("\n"))
      .map(line => line.replace(/^[•\-\s]+/, "").trim())
      .filter(Boolean);

    items = [...new Set([...warnings, ...sections])];
    if (items.length) break;
  }

  if (!items.length) {
    items = ["Ciddi veya ani bulgularda 112’yi arayın."];
  }

  $("#summary-warnings").replaceChildren(...items.map(text => el("li", "", text)));
}

function updateSummary(chat, archived = false) {
  const observations = chat.observations || [];
  const messages = chat.messages || [];
  const positive = observations.filter(o => o.value === "var");
  const negative = observations.filter(o => o.value === "yok");
  const unsure = observations.filter(o => o.value === "bilmiyorum");

  const firstUser = messages.find(m => m.role === "user");
  const title = firstUser ? displayTitle(shorten(firstUser.text, 48)) : "Yeni sohbet";
  const answered = renderAnswers(observations, messages);

  $("#chat-title").textContent = title;
  $("#chat-meta").textContent =
    `${positive.length} belirti algılandı · ${answered} soru yanıtlandı`;
  // "0 belirti · 0 soru" bilgi taşımaz: sayılar sıfırken satır gizlenir.
  $("#chat-meta").hidden = !positive.length && !answered;
  applySummaryVisibility(positive.length);

  // Geçmiş sohbet görüntülenirken kenar çubuğundaki güncel sohbet kartı değişmez.
  if (!archived) {
    $("#current-chat-title").textContent = title;
    $("#current-chat-meta").textContent = positive.length
      ? `${positive.length} belirti · ${chat.assessment_complete
          ? (endedWithInsufficientInfo(messages) ? "tamamlandı, bilgi yetersiz" : "tamamlandı")
          : "devam ediyor"}`
      : "Henüz belirti yok";
  }

  if (positive.length) {
    fillChips($("#summary-symptoms"), positive.map(o => o.label));
  } else {
    $("#summary-symptoms").replaceChildren(
      el("p", "summary-empty", "Henüz belirti algılanmadı.")
    );
  }

  fillChips($("#summary-negative"), negative.map(o => o.label));
  $("#summary-negative-wrap").hidden = !negative.length;
  fillChips($("#summary-unsure"), unsure.map(o => o.label));
  $("#summary-unsure-wrap").hidden = !unsure.length;

  renderTriage(messages);
  renderConditions(messages);
  renderWarnings(messages);
  renderStatus(chat, messages, archived);
}

/* Son tamamlanan değerlendirme "yeterli bilgi yok" ile mi bitti? (aday adı verilmedi) */
function endedWithInsufficientInfo(messages) {
  const last = [...messages].reverse().find(m => m.role === "assistant" && m.assessment_complete);
  return last?.completion_reason === "insufficient_information";
}

/* Üst çubuktaki durum etiketi: yalnız gerçek sohbet durumundan türetilir. */
function renderStatus(chat, messages, archived) {
  const started = messages.some(m => m.role === "user");
  const { level, safety = false } = triageLevel(messages);
  let tone = "idle";
  let label = "Yeni";

  if (archived) {
    tone = "archive"; label = "Geçmiş sohbet";
  } else if (level === "emergency") {
    tone = "emergency"; label = "Acil değerlendirme";
  } else if (safety) {
    tone = "safety"; label = "Güvenlik sorusu";
  } else if (chat.assessment_complete) {
    tone = "done";
    label = endedWithInsufficientInfo(messages) ? "Tamamlandı · bilgi yetersiz" : "Tamamlandı";
  } else if (started) {
    tone = "active"; label = "Değerlendiriliyor";
  }

  $("#chat-status").dataset.tone = tone;
  $("#chat-status").textContent = label;
}

/* ========================================
   KAYDIRMA DAVRANIŞI
   ======================================== */

function nearLatestMessage() {
  const last = $("#messages").lastElementChild;

  return !last ||
    last.getBoundingClientRect().bottom <=
    $("#chat-main").getBoundingClientRect().bottom + 80;
}

function showReplyStart(article, view) {
  if (!article || !view.follow) {
    if (state.pendingView === view) {
      state.pendingView = null;
    }
    return;
  }

  requestAnimationFrame(() => {
    if (view.follow && article.isConnected) {
      const main = $("#chat-main");

      $("#messages").style.setProperty(
        "--reply-space",
        `${Math.max(
          0,
          main.clientHeight - article.offsetHeight - 64
        )}px`
      );

      main.scrollTop +=
        article.getBoundingClientRect().top -
        main.getBoundingClientRect().top -
        16;

      previousScrollTop = main.scrollTop;
    }

    if (state.pendingView === view) {
      state.pendingView = null;
    }
  });
}

/* ========================================
   SOHBETİ YENİLE
   ======================================== */

function render(chat, initial = false, view = null) {
  state.liveChat = chat;

  const started = chat.messages.some(
    message => message.role === "user"
  );

  $("#welcome").hidden = started;

  if (initial) {
    $("#messages").replaceChildren();
    state.rendered = started ? 0 : 1;
  }

  /* Bu turda yeni kaydedilen olumlu belirtiler ("Anladığım belirtiler") */
  const positive = (chat.observations || []).filter(o => o.value === "var");
  const known = state.knownPositive;
  const detected = initial || !known
    ? []
    : positive.filter(o => !known.has(o.id)).map(o => o.label);
  state.knownPositive = new Set(positive.map(o => o.id));

  let start = state.rendered;

  if (view?.optimistic) {
    let userIndex = -1;

    for (let i = chat.messages.length - 1; i >= 0; i--) {
      if (chat.messages[i].role === "user") {
        userIndex = i;
        break;
      }
    }

    const saved = chat.messages[userIndex];

    if (saved && saved.text.trim() === view.text.trim()) {
      view.optimistic
        .querySelector(".message-text")
        .textContent = saved.text;

      start = userIndex + 1;
    }
  }

  let reply = null;
  let lastQuestionArticle = null;
  let detectedPlaced = false;

  for (const message of chat.messages.slice(start)) {
    if (message.role === "assistant" && !detectedPlaced && detected.length) {
      message._detected = detected;
      detectedPlaced = true;
    }

    const article = renderMessage(message);

    if (message.role === "assistant") {
      if (!reply) reply = article;
      lastQuestionArticle = (message.questions || []).length ? article : null;
    } else if (message.role === "user" && lastQuestionArticle) {
      restoreSelection(lastQuestionArticle, message.text);
      lastQuestionArticle = null;
    }
  }

  state.rendered = chat.messages.length;

  updateSummary(chat);
  updateQuestionButtons();

  if (view) {
    showReplyStart(reply, view);
  } else if (initial && started) {
    showReplyStart(
      $("#messages").lastElementChild,
      { follow: true }
    );
  }
}

/* ========================================
   MESAJ GÖNDER
   ======================================== */

async function send(text) {
  if (state.busy || !state.ready || state.viewing || !text.trim()) {
    return;
  }

  const view = {
    follow: !state.readingHistory,
    text,
    optimistic: null
  };

  state.pendingView = view;
  error("");

  $("#welcome").hidden = true;

  const last = $("#messages").lastElementChild;

  if (
    last?.classList.contains("send-failed") &&
    last.querySelector(".message-text")?.textContent === text
  ) {
    view.optimistic = last;
    last.classList.remove("send-failed");
    last.querySelector(".delivery-status")?.remove();
  } else {
    // Kullanıcı mesajı, asistan yanıtından önce hemen gösterilir.
    view.optimistic = renderMessage({
      role: "user",
      text
    });
  }

  $("#message-input").value = "";
  $("#message-input").style.height = "auto";

  busy(true);
  updateQuestionButtons();

  if (view.follow) {
    $("#messages").style.setProperty(
      "--reply-space",
      "0px"
    );

    $("#chat-main").scrollTop =
      $("#chat-main").scrollHeight;

    previousScrollTop =
      $("#chat-main").scrollTop;
  }

  try {
    const data = await api("/api/chat", {
      method: "POST",
      body: JSON.stringify({ message: text }),
      fallback: "Mesajınız değerlendirilemedi. Lütfen tekrar deneyin.",
      offline: "Sunucuya ulaşılamadı. Mesajınız kutuda duruyor; bağlantı sağlanınca tekrar gönderebilirsiniz."
    });

    render(data.chat, false, view);

    // saved yalnız veritabanı etkinken gelir: false -> uyarı göster, true -> kaldır.
    if (data.saved === false) {
      saveWarning(true);
    } else if (data.saved === true) {
      saveWarning(false);
    }
  } catch (e) {
    view.optimistic.classList.add("send-failed");

    if (!view.optimistic.querySelector(".delivery-status")) {
      view.optimistic
        .querySelector(".message-body")
        .append(
          el(
            "span",
            "delivery-status",
            // CSRF: sunucu isteği işlemedi, mesajın gönderilmediği kesin.
            e.code === "csrf"
              ? "Gönderilmedi. Mesajınız kutuda; tekrar gönderebilirsiniz."
              : "Gönderim doğrulanamadı. Yeniden gönderebilirsiniz."
          )
        );
    }

    $("#message-input").value = text;

    if (state.pendingView === view) {
      state.pendingView = null;
    }

    error(e.message, e.code === "csrf" ? "info" : "error");
  } finally {
    busy(false);
    updateQuestionButtons();

    $("#message-input").focus({
      preventScroll: true
    });
  }
}

/* ========================================
   OKUMA KONUMUNU KORU (otomatik kaydırma engellemez)
   ======================================== */

function preserveReadingPosition() {
  state.readingHistory = true;

  if (state.pendingView) {
    state.pendingView.follow = false;
  }
}

$("#chat-main").addEventListener(
  "wheel",
  e => {
    if (e.deltaY < 0) {
      preserveReadingPosition();
    } else if (state.pendingView) {
      state.pendingView.follow = false;
    }
  },
  { passive: true }
);

$("#chat-main").addEventListener(
  "touchmove",
  preserveReadingPosition,
  { passive: true }
);

let previousScrollTop = $("#chat-main").scrollTop;

$("#chat-main").addEventListener(
  "scroll",
  () => {
    const top = $("#chat-main").scrollTop;

    if (top < previousScrollTop - 1) {
      preserveReadingPosition();
    }

    if (nearLatestMessage()) {
      state.readingHistory = false;
    }

    previousScrollTop = top;
  },
  { passive: true }
);

document.addEventListener("keydown", e => {
  if (e.key === "Escape") {
    closePanels();
    return;
  }

  if (
    e.target.closest(
      "textarea, input, button, select, [contenteditable]"
    )
  ) {
    return;
  }

  if (
    [
      "ArrowUp",
      "ArrowDown",
      "PageUp",
      "PageDown",
      "Home",
      "End",
      " "
    ].includes(e.key)
  ) {
    preserveReadingPosition();
  }
});

/* ========================================
   MESAJ FORMU
   ======================================== */

$("#chat-form").addEventListener("submit", e => {
  e.preventDefault();
  send($("#message-input").value);
});

$("#message-input").addEventListener("input", () => {
  const input = $("#message-input");

  input.style.height = "auto";
  input.style.height =
    `${Math.min(input.scrollHeight, 160)}px`;

  $("#send").disabled =
    state.busy ||
    !state.ready ||
    !input.value.trim();
});

$("#message-input").addEventListener("keydown", e => {
  if (
    e.key === "Enter" &&
    !e.shiftKey &&
    !e.isComposing
  ) {
    e.preventDefault();
    send($("#message-input").value);
  }
});

/* ========================================
   ÖRNEK MESAJLAR
   ======================================== */

document.querySelectorAll(".starter").forEach(button => {
  button.addEventListener("click", () => {
    if (!state.ready || state.busy) return;

    $("#message-input").value = button.dataset.message;
    $("#send").disabled = false;
    $("#message-input").focus();
  });
});

/* ========================================
   YENİ SOHBET
   ======================================== */

$("#new-chat").addEventListener("click", () => {
  if (!state.busy) {
    closePanels();
    $("#reset-dialog").showModal();
  }
});

$("#cancel-reset").addEventListener("click", () => {
  $("#reset-dialog").close();
});

$("#confirm-reset").addEventListener("click", async () => {
  $("#reset-dialog").close();
  busy(true);

  try {
    await api("/api/session", {
      method: "DELETE",
      fallback: "Yeni sohbet başlatılamadı. Lütfen tekrar deneyin."
    });

    window.location.reload();
  } catch (e) {
    error(e.message, e.code === "csrf" ? "info" : "error");
    busy(false);
    updateQuestionButtons();
  }
});

/* ========================================
   MOBİL: MENÜ VE ÖZET ÇEKMECELERİ
   ======================================== */

function setPanel(panel, toggle, open) {
  $(panel).classList.toggle("open", open);
  $(toggle).setAttribute("aria-expanded", String(open));
}

/* Masaüstünde (>= 1280 px) özet paneli sabit sütundur; daha dar ekranlarda çekmecedir.
   Boş sohbette kapalı başlar, ilk belirti algılanınca sağdan kayarak açılır. "Özet" düğmesiyle
   verilen tercih oturum boyunca (sessionStorage) hatırlanır ve otomatik açılmanın önüne geçer.
   Dar ekranda çekmece sohbeti örttüğü için otomatik açılmaz; yalnız düğmeyle açılır. */
const SUMMARY_PREF_KEY = "medisense.summaryPref";
const wideScreen = typeof window !== "undefined" && window.matchMedia
  ? window.matchMedia("(min-width: 1280px)")
  : null;
const motionReduced = typeof window !== "undefined" && window.matchMedia
  ? window.matchMedia("(prefers-reduced-motion: reduce)")
  : null;
let summaryApplied = false;

function isWide() {
  return Boolean(wideScreen && wideScreen.matches);
}

function summaryPref() {
  try {
    return sessionStorage.getItem(SUMMARY_PREF_KEY);
  } catch {
    return null; // depo kapalıysa tercih yalnız bu sayfada geçerlidir
  }
}

function saveSummaryPref(open) {
  try {
    sessionStorage.setItem(SUMMARY_PREF_KEY, open ? "open" : "closed");
  } catch {
    // Tarayıcı deposu kapalıysa tercih yalnız bu sayfada geçerlidir.
  }
}

function syncSummaryToggle() {
  if (isWide()) {
    const collapsed = $("#app-layout").classList.contains("summary-collapsed");
    $("#summary-toggle").setAttribute("aria-expanded", String(!collapsed));
  }
}

/* Açarken sağdan kayarak belirir, kapatırken kayarak çekilir (yalnız transform/opacity).
   Hareket azaltmada anında açılır/kapanır. */
function setSummaryCollapsed(collapsed, animate = false) {
  const layout = $("#app-layout");
  const panel = $("#summary-panel");
  if (layout.classList.contains("summary-collapsed") === collapsed) {
    syncSummaryToggle();
    return;
  }
  const motion = animate && !(motionReduced && motionReduced.matches) && typeof panel.animate === "function";
  if (typeof panel.getAnimations === "function") {
    for (const animation of panel.getAnimations()) animation.cancel();
  }
  if (collapsed && motion) {
    panel.animate([{ transform: "none", opacity: 1 }, { transform: "translateX(24px)", opacity: 0 }],
      { duration: 160, easing: "ease-in" }).finished.then(() => {
      layout.classList.add("summary-collapsed");
      syncSummaryToggle();
    }, () => {}); // iptal edildiyse (yeniden açıldı) kapatma
    return;
  }
  layout.classList.toggle("summary-collapsed", collapsed);
  if (!collapsed && motion) {
    panel.animate([{ transform: "translateX(32px)", opacity: 0 }, { transform: "none", opacity: 1 }],
      { duration: 220, easing: "ease-out" });
  }
  syncSummaryToggle();
}

/* Her render'da: kullanıcı tercihi varsa o, yoksa belirti algılandıysa açık. */
function applySummaryVisibility(symptomCount) {
  if (!isWide()) return;
  const pref = summaryPref();
  const open = pref ? pref === "open" : symptomCount > 0;
  setSummaryCollapsed(!open, summaryApplied);
  summaryApplied = true;
}

function closePanels() {
  setPanel("#sidebar", "#menu-toggle", false);
  setPanel("#summary-panel", "#summary-toggle", false);
  $("#scrim").hidden = true;
  syncSummaryToggle();
}

if (wideScreen && wideScreen.addEventListener) {
  wideScreen.addEventListener("change", closePanels);
}

$("#menu-toggle").addEventListener("click", () => {
  const open = !$("#sidebar").classList.contains("open");
  closePanels();
  setPanel("#sidebar", "#menu-toggle", open);
  $("#scrim").hidden = !open;
});

$("#summary-toggle").addEventListener("click", () => {
  if (isWide()) {
    const open = $("#app-layout").classList.contains("summary-collapsed");
    saveSummaryPref(open);
    setSummaryCollapsed(!open, true);
    return;
  }
  const open = !$("#summary-panel").classList.contains("open");
  closePanels();
  setPanel("#summary-panel", "#summary-toggle", open);
  $("#scrim").hidden = !open;
});

$("#summary-close").addEventListener("click", () => {
  if (isWide()) {
    saveSummaryPref(false);
    setSummaryCollapsed(true, true);
  } else {
    closePanels();
  }
});
$("#scrim").addEventListener("click", closePanels);

/* ========================================
   SOHBET GEÇMİŞİ (PostgreSQL, salt okunur)
   ======================================== */

function historyStatus(text, retry = false) {
  const status = $("#history-status");
  status.replaceChildren();
  status.hidden = !text;
  if (!text) return;

  status.append(document.createTextNode(text));

  if (retry) {
    const button = el("button", "history-retry", "Tekrar dene");
    button.type = "button";
    button.addEventListener("click", loadHistory);
    status.append(el("br"), button);
  }
}

function formatDate(iso) {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleString("tr-TR", {
    day: "numeric", month: "short", hour: "2-digit", minute: "2-digit"
  });
}

/* Sol menü durum chip'i: tamamlandı (teal/gri), tamamlanmadı (amber), acil uyarı (kırmızı). */
function historyOutcome(item) {
  if (item.status === "emergency") return { label: "acil uyarı", tone: "emergency" };
  return item.assessment_complete
    ? { label: "tamamlandı", tone: "done" }
    : { label: "tamamlanmadı", tone: "open" };
}

function historyMeta(item) {
  const meta = el("span", "history-meta");
  const date = formatDate(item.updated_at);
  if (date) meta.append(el("span", "history-date", date));
  const outcome = historyOutcome(item);
  meta.append(el("span", `history-chip is-${outcome.tone}`, outcome.label));
  return meta;
}

function markActiveHistory(id) {
  const current = $("#current-chat");
  current.classList.toggle("is-active", !id);
  if (id) current.removeAttribute("aria-current");
  else current.setAttribute("aria-current", "true");

  for (const item of document.querySelectorAll("#history-list .history-item")) {
    const active = item.dataset.id === id;
    item.classList.toggle("is-active", active);
    if (active) item.setAttribute("aria-current", "true");
    else item.removeAttribute("aria-current");
  }
}

function renderDashboard(all, currentId) {
  if (!state.user) return;
  const complete = all.filter(item => item.assessment_complete).length;
  $("#stat-total").textContent = String(all.length);
  $("#stat-complete").textContent = String(complete);
  $("#stat-last").textContent = all.length ? formatDate(all[0].updated_at) : "–";
  $("#dashboard-stats").hidden = false;

  // Son sohbet listesi sol menüde zaten var. Burada yalnız tamamlanmamış en son sohbet
  // (acil uyarılı olanlar hariç) için tek bir "devam et" kartı gösterilir; yoksa hiçbir şey.
  const unfinished = all.find(item => item.id !== currentId && !item.assessment_complete
                                      && item.status !== "emergency");
  state.resumeCandidate = unfinished ? unfinished.id : null;
  $("#resume-card").hidden = !unfinished;
  if (!unfinished) return;
  $("#resume-title").textContent = displayTitle(shorten(unfinished.title || "Adsız sohbet", 70));
  const date = formatDate(unfinished.updated_at);
  $("#resume-meta").textContent = date ? `Son güncelleme: ${date}` : "";
}

/* "Devam et": sohbeti doğrudan sürdürür; sürdürülemiyorsa salt okunur görünümde açar. */
$("#resume-continue").addEventListener("click", async () => {
  const id = state.resumeCandidate;
  if (!id || state.busy || !state.ready) return;
  if (!(await resumeArchived(id))) {
    error(""); // sürdürülemeyen (eski) sohbet: hatayı göstermek yerine okunur görünümde aç
    await openArchived(id, $("#resume-continue"));
  }
});

/* Sohbet geçmişinde arama: yalnız yüklenmiş başlıklar tarayıcıda süzülür. */
function applyHistoryFilter() {
  const query = $("#history-search").value.trim().toLocaleLowerCase("tr-TR");
  let visible = 0;
  let total = 0;

  for (const row of document.querySelectorAll("#history-list .history-row")) {
    total += 1;
    const title = row.querySelector(".history-title")?.textContent.toLocaleLowerCase("tr-TR") || "";
    const match = !query || title.includes(query);
    row.hidden = !match;
    if (match) visible += 1;
  }

  if (query && total && !visible) {
    historyStatus("Aramanızla eşleşen sohbet yok.");
  } else if (total) {
    historyStatus("");
  }
}

$("#history-search").addEventListener("input", applyHistoryFilter);

function renderHistory(data) {
  const list = $("#history-list");
  // Güncel sohbet "Güncel" kartında gösterilir; listede tekrarlanmaz.
  const sessions = (data.sessions || []).filter(item => item.id !== data.current_id);

  // Arka arkaya aynı başlıklı sohbetler: saat zaten ayırt eder; ek olarak soluk "(2)", "(3)".
  let previousKey = null;
  let repeat = 0;
  list.replaceChildren(...sessions.map(item => {
    const key = String(item.title || "").trim().toLocaleLowerCase("tr-TR");
    repeat = key === previousKey ? repeat + 1 : 1;
    previousKey = key;

    const row = el("div", "history-row");
    const button = el("button", "history-item");
    button.type = "button";
    button.dataset.id = item.id;
    const line = el("span", "history-line");
    if (historyOutcome(item).tone === "emergency") line.append(iconSpan("history-alert", ICONS.warning));
    line.append(el("span", "history-title", displayTitle(shorten(item.title, 48))));
    if (repeat > 1) line.append(el("span", "history-dup", `(${repeat})`));
    button.append(line, historyMeta(item));
    button.addEventListener("click", () => openArchived(item.id, button));
    row.append(button);

    if (state.user) {
      const rename = el("button", "history-rename");
      rename.type = "button";
      rename.setAttribute("aria-label", `Yeniden adlandır: ${shorten(item.title, 40)}`);
      rename.title = "Yeniden adlandır";
      rename.append(iconSpan("history-rename-icon", ICONS.pencil));
      rename.addEventListener("click", () => startRename(row, item));
      row.append(rename);

      const remove = el("button", "history-delete");
      remove.type = "button";
      remove.setAttribute("aria-label", `Sohbeti sil: ${shorten(item.title, 40)}`);
      remove.title = "Sohbeti sil";
      remove.append(iconSpan("history-delete-icon", ICONS.trash));
      remove.addEventListener("click", () => askDelete(item));
      row.append(remove);
    }
    return row;
  }));

  historyStatus(sessions.length ? "" : "Henüz kayıtlı önceki sohbet yok.");
  markActiveHistory(state.viewing);
  renderDashboard(data.sessions || [], data.current_id);
  applyHistoryFilter();
}

/* ========================================
   SOHBETİ YENİDEN ADLANDIRMA (PATCH /api/history/<id>)
   Satır içi form: Enter/Kaydet gönderir, Esc/İptal vazgeçer.
   ======================================== */

const TITLE_MAX = 100;  // sunucudaki sınırla aynı (app.py TITLE_MAX)

function startRename(row, item) {
  if (state.busy) return;
  const original = Array.from(row.childNodes);
  const form = el("form", "history-rename-form");
  form.noValidate = true;  // sınırlar aşağıda Türkçe mesajla denetlenir

  const input = el("input", "history-rename-input");
  input.type = "text";
  input.value = item.title || "";
  input.maxLength = TITLE_MAX;
  input.required = true;
  input.setAttribute("aria-label", "Yeni sohbet başlığı");

  const save = el("button", "history-rename-save", "Kaydet");
  save.type = "submit";
  const cancel = el("button", "history-rename-cancel", "İptal");
  cancel.type = "button";

  const restore = () => {
    row.replaceChildren(...original);
    row.classList.remove("is-renaming");
  };

  cancel.addEventListener("click", () => {
    error("");
    restore();
  });
  input.addEventListener("keydown", event => {
    if (event.key === "Escape") {
      event.preventDefault();
      error("");
      restore();
    }
  });
  form.addEventListener("submit", event => {
    event.preventDefault();
    submitRename(item, input, [input, save, cancel], restore);
  });

  form.append(input, save, cancel);
  row.classList.add("is-renaming");
  row.replaceChildren(form);
  input.focus();
  input.select();
}

async function submitRename(item, input, controls, restore) {
  const title = input.value.trim();
  if (title.length < 1 || title.length > TITLE_MAX) {
    input.setAttribute("aria-invalid", "true");
    error(`Sohbet başlığı 1–${TITLE_MAX} karakter arasında olmalı.`);
    input.focus();
    return;
  }
  input.removeAttribute("aria-invalid");
  if (title === (item.title || "").trim()) {
    error("");
    restore();
    return;
  }

  controls.forEach(control => { control.disabled = true; });
  try {
    await api(`/api/history/${encodeURIComponent(item.id)}`, {
      method: "PATCH",
      body: JSON.stringify({ title }),
      fallback: "Sohbet adı değiştirilemedi. Lütfen tekrar deneyin."
    });
    error("");
    await loadHistory();  // liste ve "devam et" kartı yeni başlıkla yeniden çizilir
  } catch (e) {
    controls.forEach(control => { control.disabled = false; });
    error(e.message, e.code === "csrf" ? "info" : "error");
    input.focus();
  }
}

/* ========================================
   SOHBET SİLME (onaylı, yalnız kendi sohbetleri)
   ======================================== */

function askDelete(item) {
  if (state.busy) return;
  state.pendingDelete = { id: item.id, title: item.title };
  $("#delete-text").textContent =
    `“${shorten(item.title, 60)}” sohbeti ve tüm mesajları kalıcı olarak silinecek. Bu işlem geri alınamaz.`;
  closePanels();
  $("#delete-dialog").showModal();
}

async function confirmDelete() {
  const target = state.pendingDelete;
  $("#delete-dialog").close();
  state.pendingDelete = null;
  if (!target) return;

  busy(true);
  try {
    const data = await api(`/api/history/${encodeURIComponent(target.id)}`, {
      method: "DELETE",
      fallback: "Sohbet silinemedi. Lütfen tekrar deneyin."
    });
    if (data.active_reset) {
      // Açık sohbet silindi: ona ait kayıt uyarısı artık geçerli değil.
      saveWarning(false);
    }
    if (state.viewing === target.id) {
      // Görüntülenen sohbet silindi: güncel sohbete dön.
      state.viewing = null;
      $("#archive-banner").hidden = true;
      markActiveHistory(null);
    }
    if (data.active_reset || !state.viewing) {
      render(data.state.chat, true);
    }
    error("");
  } catch (e) {
    error(e.message, e.code === "csrf" ? "info" : "error");
  } finally {
    busy(false);
    updateQuestionButtons();
    loadHistory();
  }
}

$("#cancel-delete").addEventListener("click", () => {
  state.pendingDelete = null;
  $("#delete-dialog").close();
});
$("#confirm-delete").addEventListener("click", confirmDelete);

/* ========================================
   KULLANICI VE ÇIKIŞ
   ======================================== */

function showUser(user) {
  state.user = user;
  if (!user) return;
  const initials = String(user.name || "?").trim().split(/\s+/).slice(0, 2)
    .map(part => part.charAt(0).toLocaleUpperCase("tr-TR")).join("");
  $("#user-avatar").textContent = initials || "?";
  $("#user-name").textContent = user.name || "";
  $("#user-email").textContent = user.email || "";
  $("#user-box").hidden = false;
  const first = String(user.name || "").trim().split(/\s+/)[0];
  $("#welcome-greeting").textContent = first ? `Merhaba, ${first}` : "Merhaba";
  $("#welcome-greeting").hidden = false;
}

$("#logout").addEventListener("click", async () => {
  if (state.busy) return;
  busy(true);
  try {
    await api("/api/auth/logout", { method: "POST" });
  } catch {
    // Sunucuya ulaşılamasa da giriş ekranına dönülür; çerez süresi zaten sınırlıdır.
  }
  leaveToLogin();
});

/* ========================================
   HESABI SİLME (DELETE /api/auth/me; şifre ile onay, geri alınamaz)
   ======================================== */

function accountDeleteError(text) {
  const box = $("#account-delete-error");
  const input = $("#account-delete-password");
  box.textContent = text || "";
  box.hidden = !text;
  if (text) {
    input.setAttribute("aria-invalid", "true");
    input.setAttribute("aria-describedby", box.id);
  } else {
    input.removeAttribute("aria-invalid");
    input.removeAttribute("aria-describedby");
  }
}

$("#delete-account").addEventListener("click", () => {
  if (state.busy) return;
  closePanels();
  $("#account-delete-password").value = "";
  accountDeleteError("");
  $("#account-delete-dialog").showModal();
  $("#account-delete-password").focus();
});

$("#cancel-account-delete").addEventListener("click", () => {
  $("#account-delete-password").value = "";
  $("#account-delete-dialog").close();
});

$("#account-delete-form").addEventListener("submit", async event => {
  event.preventDefault();
  const input = $("#account-delete-password");
  const confirm = $("#confirm-account-delete");
  if (!input.value) {
    accountDeleteError("Hesabınızı silmek için şifrenizi yazın.");
    input.focus();
    return;
  }
  accountDeleteError("");
  confirm.disabled = true;
  try {
    await api("/api/auth/me", {
      method: "DELETE",
      body: JSON.stringify({ password: input.value }),
      fallback: "Hesabınız silinemedi. Lütfen tekrar deneyin."
    });
    input.value = "";
    // Hesap ve oturum sunucuda silindi; giriş ekranı bir kez bilgi notu gösterir.
    leaveToLogin();
  } catch (e) {
    accountDeleteError(e.message);
    input.select();
    confirm.disabled = false;
  }
});

async function loadHistory() {
  if (state.historyLoading) return;
  state.historyLoading = true;
  historyStatus("Geçmiş sohbetler yükleniyor…");
  $("#history-status").setAttribute("aria-busy", "true");

  try {
    const data = await api("/api/history", { fallback: "Geçmiş sohbetler yüklenemedi." });

    if (!data.enabled) {
      $("#history-list").replaceChildren();
      historyStatus("Sohbet geçmişi kapalı; sohbetler yalnız bu oturumda tutulur.");
      return;
    }

    $("#reset-dialog p").textContent =
      "Güncel sohbet geçmişe kaydedildi; yeni sohbet boş bir oturumla başlar.";
    renderHistory(data);
  } catch (e) {
    historyStatus("Geçmiş sohbetler yüklenemedi. Sohbet etmeye devam edebilirsiniz.", true);
  } finally {
    state.historyLoading = false;
    $("#history-status").removeAttribute("aria-busy");
  }
}

function showArchived(saved) {
  state.viewing = saved.id;
  state.pendingView = null;
  error("");

  // Kendi sohbetinize, konuşma bağlamı sunucuda geri yüklenerek devam edebilirsiniz.
  $("#archive-resume").hidden = !saved.resumable;
  $("#archive-text").textContent = saved.resumable
    ? "Geçmiş bir sohbeti görüntülüyorsunuz. Devam ederseniz önceki bağlam korunur."
    : "Geçmiş bir sohbeti görüntülüyorsunuz. Bu sohbet salt okunurdur.";
  $("#archive-banner").hidden = false;
  $("#welcome").hidden = true;
  $("#messages").replaceChildren();

  let lastQuestionArticle = null;

  for (const message of saved.messages || []) {
    const article = renderMessage(message);

    if (message.role === "assistant") {
      lastQuestionArticle = (message.questions || []).length ? article : null;
    } else if (message.role === "user" && lastQuestionArticle) {
      restoreSelection(lastQuestionArticle, message.text);
      lastQuestionArticle = null;
    }
  }

  if (!(saved.messages || []).length) {
    $("#messages").append(el("p", "history-empty", "Bu sohbette kayıtlı mesaj yok."));
  }

  updateSummary({
    messages: saved.messages || [],
    observations: saved.observations || [],
    assessment_complete: saved.assessment_complete
  }, true);

  markActiveHistory(saved.id);
  busy(false);
  updateQuestionButtons();
  $("#chat-main").scrollTop = 0;
}

async function openArchived(id, button) {
  if (state.busy || !state.ready) return;
  if (state.viewing === id) {
    closePanels();
    return;
  }

  button.disabled = true;
  const meta = button.querySelector(".history-meta");
  const previousMeta = meta ? [...meta.childNodes] : []; // tarih + durum chip'i geri konur
  if (meta) meta.textContent = "Yükleniyor…";

  try {
    const data = await api(`/api/history/${encodeURIComponent(id)}`, {
      fallback: "Sohbet açılamadı. Lütfen tekrar deneyin."
    });
    closePanels();
    showArchived(data.session);
  } catch (e) {
    error(e.message, e.code === "csrf" ? "info" : "error");
  } finally {
    button.disabled = false;
    if (meta) meta.replaceChildren(...previousMeta);
  }
}

function returnToLive() {
  if (!state.viewing) {
    closePanels();
    return;
  }

  state.viewing = null;
  $("#archive-banner").hidden = true;
  error("");
  markActiveHistory(null);

  if (state.liveChat) {
    render(state.liveChat, true);
  }

  busy(false);
  updateQuestionButtons();
  closePanels();
}

/* Görüntülenen (ya da "devam et" kartındaki) sohbeti sürdürür; başarıyı döndürür. */
async function resumeArchived(id = state.viewing) {
  if (!id || state.busy) return false;
  let resumed = false;
  busy(true);
  try {
    const data = await api(`/api/history/${encodeURIComponent(id)}/resume`, {
      method: "POST",
      fallback: "Sohbete devam edilemedi. Lütfen tekrar deneyin."
    });
    // Devam edilen sohbetin tamamı veritabanından geldi: önceki kayıt uyarısı geçersiz.
    saveWarning(false);
    state.viewing = null;
    $("#archive-banner").hidden = true;
    markActiveHistory(null);
    render(data.state.chat, true);
    error("");
    resumed = true;
  } catch (e) {
    error(e.message, e.code === "csrf" ? "info" : "error");
  } finally {
    busy(false);
    updateQuestionButtons();
    loadHistory();
  }
  return resumed;
}

$("#current-chat").addEventListener("click", returnToLive);
$("#archive-back").addEventListener("click", returnToLive);
$("#archive-resume").addEventListener("click", () => resumeArchived());

/* ========================================
   HAREKETSİZLİKTE OTOMATİK ÇIKIŞ
   Süreler sunucudan gelir (<body data-idle-*>, tek ayar: auth.IDLE_TIMEOUT). Hesapsız
   (auth=False) çalışmada bu öznitelikler yoktur ve zamanlayıcı kurulmaz.
   Sekmeler son hareket zamanını localStorage'da paylaşır: bir sekmedeki hareket diğerlerini
   de açık tutar. localStorage'a YALNIZ bu zaman damgası (sayı) yazılır; sohbet içeriği veya
   sağlık bilgisi hiçbir zaman yazılmaz. Asıl kontrol sunucudadır (imzalı çerezdeki
   last_active); sayfa yalnız uyarır, sunucuya hareketi bildirir ve çıkışı başlatır.
   ======================================== */

(() => {
  const config = document.body.dataset;
  const timeout = Number(config.idleTimeout) * 1000;
  const warning = Number(config.idleWarning) * 1000;
  const heartbeat = Number(config.idleHeartbeat) * 1000;
  if (!timeout || !warning || !heartbeat) return;

  const KEY = "medisense.lastActivity";
  const PASSIVE_THROTTLE = 5000; // kaydırma ve fare hareketi en çok 5 saniyede bir sayılır
  const dialog = $("#idle-dialog");
  let localLast = Date.now();
  let lastBeat = Date.now();
  let lastPassive = 0;
  let ended = false;

  function sharedLast() {
    try {
      return Number(window.localStorage.getItem(KEY)) || 0;
    } catch {
      return 0; // gizli pencere veya engelli depolama: yalnız bu sekmenin zamanı kullanılır
    }
  }

  function lastActivity() {
    return Math.max(localLast, sharedLast());
  }

  function beat() {
    lastBeat = Date.now();
    api("/api/auth/activity", { method: "POST" }).catch(() => {
      // Ulaşılamazsa bir sonraki harekette tekrar denenir; 401 ise api() giriş ekranına döner.
    });
  }

  function record(force) {
    // Uyarı açıkken yalnız "Devam et" süreyi sıfırlar; okuyan kullanıcının fare hareketi
    // uyarıyı sessizce kapatmasın.
    if (ended || (dialog.open && !force)) return;
    localLast = Date.now();
    try {
      window.localStorage.setItem(KEY, String(localLast));
    } catch {
      // Depolama yoksa sekmeler arası paylaşım olmaz; sunucu yine de bildirimi alır.
    }
    if (force || localLast - lastBeat >= heartbeat) beat();
  }

  function passive() {
    const now = Date.now();
    if (now - lastPassive < PASSIVE_THROTTLE) return;
    lastPassive = now;
    record(false);
  }

  async function expire() {
    ended = true;
    if (dialog.open) dialog.close();
    document.body.replaceChildren(); // sohbet ekranda kalmasın
    try {
      await api("/api/auth/logout", { method: "POST", body: JSON.stringify({ reason: "idle" }) });
    } catch {
      // Sunucu oturumu zaten kendi süresiyle kapatır; giriş sayfası notu yine gösterir.
    }
    window.location.replace("/login");
  }

  function check() {
    if (ended) return;
    const idleFor = Date.now() - lastActivity();
    if (idleFor >= timeout) {
      expire();
    } else if (idleFor >= timeout - warning) {
      if (!dialog.open) dialog.showModal();
    } else if (dialog.open) {
      dialog.close(); // başka bir sekmede hareket oldu
    }
  }

  for (const type of ["pointerdown", "keydown", "submit", "touchstart"]) {
    document.addEventListener(type, () => record(false), { capture: true, passive: true });
  }
  for (const type of ["pointermove", "scroll", "wheel"]) {
    document.addEventListener(type, passive, { capture: true, passive: true });
  }
  $("#idle-continue").addEventListener("click", () => {
    record(true);
    dialog.close();
  });
  // Esc uyarıyı sessizce kapatmasın; süre yalnız "Devam et" ile sıfırlanır.
  dialog.addEventListener("cancel", event => event.preventDefault());
  window.addEventListener("storage", event => {
    if (event.key === KEY) check();
  });
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) check();
  });

  record(false);
  setInterval(check, 1000);
})();

/* Tarayıcının geri/ileri önbelleğinden (bfcache) geri gelen sayfa sunucuya sorulmadan
   gösterilir; yeniden yüklenince oturum kapalıysa sunucu giriş sayfasına yönlendirir. */
window.addEventListener("pageshow", event => {
  if (event.persisted) window.location.reload();
});

/* ========================================
   UYGULAMAYI BAŞLAT
   ======================================== */

api("/api/bootstrap")
  .then(data => {
    state.csrf = data.csrf_token;
    state.ready = true;
    showUser(data.user || null);

    render(data.state.chat, true);
    busy(false);
    updateQuestionButtons();

    // Geçmiş, sohbetten bağımsız yüklenir; hatası sohbeti engellemez.
    loadHistory();
  })
  .catch(e => {
    error(e.message);
    historyStatus("Geçmiş sohbetler yüklenemedi.", true);
  });
