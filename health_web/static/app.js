
"use strict";

const $ = s => document.querySelector(s);

const state = {
  csrf: "",
  busy: false,
  ready: false,
  rendered: 0,
  pendingView: null,
  readingHistory: false
};

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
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

function renderMessage(message) {
  const article = el(
    "article",
    `message ${message.role} status-${message.status || "normal"}`
  );

  article.setAttribute(
    "aria-label",
    message.role === "user" ? "Siz" : "MediSense yanıtı"
  );

  if (message.role === "assistant") {
    const avatar = el("span", "assistant-avatar", "m");
    avatar.setAttribute("aria-hidden", "true");
    avatar.append(el("span", "", "+"));
    article.append(avatar);
  }

  const body = el("div", "message-body");

  if (message.role === "assistant") {
    body.append(el("span", "assistant-name", "MediSense AI"));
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

  if (message.status === "emergency") {
    body.append(el("h3", "", "Acil Durum Belirtileri"));
  }

  body.append(el("div", "message-text", text));

  /* Hastalık adayları */

  const candidates = message.narrative_candidates
    ? []
    : (message.candidates || []);

  for (const [index, candidate] of candidates.slice(0, 3).entries()) {
    const card = el("section", "candidate");

    card.append(
      el("h3", "", `${index + 1}. ${candidate.display_name}`),
      el("p", "", candidate.explanation)
    );

    const matches = el("div", "matches");

    for (const label of candidate.matched_symptoms || []) {
      matches.append(el("span", "match", label));
    }

    card.append(matches);
    body.append(card);
  }

  /* Öneriler ve doktora başvuru */


for (const section of visibleAdvice(message)) {
  const title = String(section.title || "");
  const normalized = title.toLocaleLowerCase("tr-TR");

  let type = "care";

  if (normalized.includes("hangi bölüm")) {
    type = "department";
  } else if (
    normalized.includes("ne zaman") ||
    normalized.includes("doktora")
  ) {
    type = "doctor";
  }

  const icons = {
    care: `
      <path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1.1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 21l8.8-8.6a5.5 5.5 0 0 0 0-7.8Z"/>
      <path d="M3 12h5l2-3 3 6 2-3h6"/>
    `,
    doctor: `
      <path d="M6 3v5a6 6 0 0 0 12 0V3"/>
      <path d="M4 3h4M16 3h4"/>
      <path d="M12 14v2a5 5 0 0 0 10 0v-2"/>
      <circle cx="20" cy="12" r="2"/>
    `,
    department: `
      <rect x="4" y="3" width="16" height="18" rx="2"/>
      <path d="M12 6v6M9 9h6M9 21v-5h6v5"/>
    `
  };

  const card = el(
    "section",
    `candidate recommendation recommendation-${type}`
  );

  const iconBox = el("span", "recommendation-icon");
  iconBox.setAttribute("aria-hidden", "true");

  const svg = document.createElementNS(
    "http://www.w3.org/2000/svg",
    "svg"
  );

  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "1.8");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("stroke-linejoin", "round");

  svg.innerHTML = icons[type];
  iconBox.append(svg);

  const content = el("div", "recommendation-content");

  content.append(
    el("h3", "", title),
    el("div", "message-text", section.text || "")
  );

  card.append(iconBox, content);
  body.append(card);
}


  // Kaynaklar API ve doğrulama kayıtlarında korunur; sohbet görünümünde gösterilmez.

  /* ========================================
     TAKİP SORULARI VE CEVAP BUTONLARI
     ======================================== */

  for (const question of message.questions || []) {
    const card = el("section", "question-card");

    card.append(
      el("div", "question-card-title", "Size bir sorum var"),
      el("p", "followup-question", question.text)
    );

    const prompt = String(question.text || "")
      .toLocaleLowerCase("tr-TR");

    // Açık uçlu sorularda üç seçenek gösterme.
    const openEnded =
      question.answer_type === "text" ||
      /nerede|nereye|hangi bölge|hangi taraf|ne kadar|kaç |kaçtır|kaç gündür|ne zamandır|nasıl |tarif eder|açıklar mıs|belirtir mis|üstte mi.*altta mı|sağda mı.*solda mı/
        .test(prompt);

    if (!openEnded && message.status !== "emergency") {
      const choices = el("div", "answer-buttons");

      const answers = [
        {
          label: "Var",
          value: "evet var",
          className: "answer-yes"
        },
        {
          label: "Yok",
          value: "hayır yok",
          className: "answer-no"
        },
        {
          label: "Bilmiyorum",
          value: "bilmiyorum",
          className: "answer-unknown"
        }
      ];

      for (const answer of answers) {
        const button = el(
          "button",
          `answer-button ${answer.className}`,
          answer.label
        );

        button.type = "button";
        button.dataset.answer = answer.value;
        button.disabled = true;

        button.addEventListener("click", () => {
          if (
            button.disabled ||
            state.busy ||
            !state.ready
          ) {
            return;
          }

          send(answer.value);
        });

        choices.append(button);
      }

      card.append(choices);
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

    for (const button of message.querySelectorAll(".answer-button")) {
      button.disabled = !active;
    }
  }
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
          main.clientHeight - article.offsetHeight - 28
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

  for (const message of chat.messages.slice(start)) {
    const article = renderMessage(message);

    if (message.role === "assistant" && !reply) {
      reply = article;
    }
  }

  state.rendered = chat.messages.length;

  /* Öğrenilen belirtiler */

  $("#facts").replaceChildren();

  $("#fact-count").textContent =
    String(chat.observations.length);

  const values = {
    var: "Var",
    yok: "Yok",
    bilmiyorum: "Belirsiz"
  };

  for (const fact of chat.observations) {
    const row = el("div", "fact");

    row.append(
      el("span", "", fact.label),
      el("span", "fact-value", values[fact.value] || fact.value)
    );

    $("#facts").append(row);
  }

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
   OKUMA KONUMUNU KORU
   ======================================== */

$("#chat-form").before($("#typing"));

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
    `${Math.min(input.scrollHeight, 130)}px`;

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
   MOBİL MENÜ
   ======================================== */

$("#menu-toggle").addEventListener("click", () => {
  const open = $("#sidebar").classList.toggle("open");

  $("#menu-toggle").setAttribute(
    "aria-expanded",
    String(open)
  );
});

document.addEventListener("click", e => {
  if (
    !$("#sidebar").contains(e.target) &&
    !$("#menu-toggle").contains(e.target)
  ) {
    $("#sidebar").classList.remove("open");

    $("#menu-toggle").setAttribute(
      "aria-expanded",
      "false"
    );
  }
});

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
