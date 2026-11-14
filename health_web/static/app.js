"use strict";

/* MediSense AI - istemci arayüzü.
   API sözleşmesi değişmez: GET /api/bootstrap, POST /api/chat, DELETE /api/session.
   Belirti özeti yalnız sunucudan gelen gerçek sohbet verisiyle doldurulur. */

const $ = s => document.querySelector(s);

const state = {
  csrf: "",
  busy: false,
  ready: false,
  rendered: 0,
  pendingView: null,
  readingHistory: false,
  knownPositive: null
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
  phone: '<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z"/>'
};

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
  $("#message-input").disabled = value;
  $("#send").disabled =
    value || !state.ready || !$("#message-input").value.trim();
  $("#new-chat").disabled = value;
  $("#typing").hidden = !value;
  $("#messages").setAttribute("aria-busy", String(value));
}

function error(text) {
  $("#connection-error").textContent = text;
  $("#connection-error").hidden = !text;
}

async function api(path, options = {}) {
  let response;

  try {
    response = await fetch(path, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        "X-CSRF-Token": state.csrf
      }
    });
  } catch {
    throw new Error(
      "Sunucuya ulaşılamadı. Mesajınız kutuda duruyor; bağlantı sağlanınca tekrar gönderebilirsiniz."
    );
  }

  let data;

  try {
    data = await response.json();
  } catch {
    throw new Error("Sunucudan geçerli yanıt alınamadı.");
  }

  if (!response.ok) {
    throw new Error(data.error || "Mesaj değerlendirilemedi.");
  }

  return data;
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

  // "Evde takip" hiçbir zaman otomatik seçilmez. "Doktor" yalnız tamamlanmış
  // değerlendirmede veya sunucu bölüm önerisi verdiğinde gösterilir.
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
}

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
      ? "Bu değerlendirmede ayrı bir aday listesi sunulmadı; ayrıntılar yanıt metnindedir."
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

function updateSummary(chat) {
  const observations = chat.observations || [];
  const messages = chat.messages || [];
  const positive = observations.filter(o => o.value === "var");
  const negative = observations.filter(o => o.value === "yok");
  const unsure = observations.filter(o => o.value === "bilmiyorum");

  const firstUser = messages.find(m => m.role === "user");
  const title = firstUser ? shorten(firstUser.text, 48) : "Yeni sohbet";
  const answered = renderAnswers(observations, messages);

  $("#chat-title").textContent = title;
  $("#chat-meta").textContent =
    `${positive.length} belirti algılandı · ${answered} soru yanıtlandı`;

  $("#current-chat-title").textContent = title;
  $("#current-chat-meta").textContent = positive.length
    ? `${positive.length} belirti · ${chat.assessment_complete ? "tamamlandı" : "devam ediyor"}`
    : "Henüz belirti yok";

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
  if (state.busy || !state.ready || !text.trim()) {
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
      body: JSON.stringify({ message: text })
    });

    render(data.chat, false, view);
  } catch (e) {
    view.optimistic.classList.add("send-failed");

    if (!view.optimistic.querySelector(".delivery-status")) {
      view.optimistic
        .querySelector(".message-body")
        .append(
          el(
            "span",
            "delivery-status",
            "Gönderim doğrulanamadı. Yeniden gönderebilirsiniz."
          )
        );
    }

    $("#message-input").value = text;

    if (state.pendingView === view) {
      state.pendingView = null;
    }

    error(e.message);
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
      method: "DELETE"
    });

    window.location.reload();
  } catch (e) {
    error(e.message);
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

function closePanels() {
  setPanel("#sidebar", "#menu-toggle", false);
  setPanel("#summary-panel", "#summary-toggle", false);
  $("#scrim").hidden = true;
}

$("#menu-toggle").addEventListener("click", () => {
  const open = !$("#sidebar").classList.contains("open");
  closePanels();
  setPanel("#sidebar", "#menu-toggle", open);
  $("#scrim").hidden = !open;
});

$("#summary-toggle").addEventListener("click", () => {
  const open = !$("#summary-panel").classList.contains("open");
  closePanels();
  setPanel("#summary-panel", "#summary-toggle", open);
  $("#scrim").hidden = !open;
});

$("#summary-close").addEventListener("click", closePanels);
$("#scrim").addEventListener("click", closePanels);

/* ========================================
   UYGULAMAYI BAŞLAT
   ======================================== */

api("/api/bootstrap")
  .then(data => {
    state.csrf = data.csrf_token;
    state.ready = true;

    render(data.state.chat, true);
    busy(false);
    updateQuestionButtons();
  })
  .catch(e => {
    error(e.message);
  });
