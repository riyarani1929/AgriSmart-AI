(function () {
  window.AgriApp.initAppShell("assistant");

  const chatMessages = document.getElementById("chatMessages");
  const chatInput = document.getElementById("chatInput");
  const chatLang = document.getElementById("chatLangSelect");
  const chipsBox = document.getElementById("suggestedChips");
  const voiceBtn = document.getElementById("voiceInputBtn");

  const savedChatLang = localStorage.getItem("agrismart_assistant_lang");
  chatLang.value = savedChatLang || window.getCurrentLang();

  const SUGGESTIONS = {
    en: [
      "How should I prepare soil before sowing?",
      "How to save water in Tomato irrigation?",
      "What are early signs of leaf blight?",
      "Which fertilizer dosage should I apply?",
    ],
    hi: [
      "बुवाई से पहले मिट्टी की तैयारी कैसे करें?",
      "टमाटर की सिंचाई में पानी कैसे बचाएं?",
      "पत्ती झुलसा रोग के शुरुआती लक्षण क्या हैं?",
      "खाद की सही मात्रा कैसे तय करें?",
    ],
    mr: [
      "पेरणीपूर्वी मातीची तयारी कशी करावी?",
      "टोमॅटो सिंचनात पाण्याची बचत कशी करावी?",
      "पानांवरील करपा रोगाची लक्षणे कोणती?",
      "रासायनिक खताची मात्रा कशी ठरवावी?",
    ],
  };

  function renderSuggestions() {
    const list = SUGGESTIONS[chatLang.value] || SUGGESTIONS.en;
    chipsBox.innerHTML = "";
    list.forEach((q) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "chip-btn";
      btn.textContent = q;
      btn.addEventListener("click", () => sendQuestion(q));
      chipsBox.appendChild(btn);
    });
  }

  const SPEECH_LOCALES = {
    en: "en-IN",
    hi: "hi-IN",
    as: "as-IN",
    bn: "bn-IN",
    brx: "hi-IN",
    doi: "hi-IN",
    gu: "gu-IN",
    kn: "kn-IN",
    ks: "ur-IN",
    kok: "mr-IN",
    mai: "hi-IN",
    ml: "ml-IN",
    mni: "bn-IN",
    mr: "mr-IN",
    ne: "ne-NP",
    or: "or-IN",
    pa: "pa-IN",
    sa: "hi-IN",
    sat: "hi-IN",
    sd: "ur-IN",
    ta: "ta-IN",
    te: "te-IN",
    ur: "ur-IN",
  };

  function speakText(text, lang) {
    if (!("speechSynthesis" in window)) {
      window.AgriApp.toast("Read-aloud is not supported in this browser.", true);
      return;
    }
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = SPEECH_LOCALES[lang] || "en-IN";
    window.speechSynthesis.speak(utter);
  }

  function appendBubble(text, role, lang = "en") {
    const div = document.createElement("div");
    div.className = `chat-bubble ${role === "user" ? "chat-user" : "chat-bot"}`;
    const body = document.createElement("div");
    body.style.whiteSpace = "pre-line";
    body.textContent = text;
    div.appendChild(body);

    if (role === "bot") {
      const actions = document.createElement("div");
      actions.style.marginTop = "8px";
      const readBtn = document.createElement("button");
      readBtn.type = "button";
      readBtn.className = "btn btn-ghost btn-sm";
      readBtn.textContent = "🔊 Read Aloud";
      readBtn.addEventListener("click", () => speakText(text, lang));
      actions.appendChild(readBtn);
      div.appendChild(actions);
    }

    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  async function loadHistory() {
    try {
      const farmerId = encodeURIComponent(window.AgriApp.getFarmerId());
      const res = await window.AgriApp.apiFetch(`/api/assistant/history?farmer_id=${farmerId}`);
      chatMessages.innerHTML = "";
      if (!res.history.length) {
        appendBubble("Namaste! Ask me about crops, soil preparation, irrigation, diseases, or harvesting.", "bot", chatLang.value);
      } else {
        res.history.forEach((h) => {
          appendBubble(h.question, "user");
          appendBubble(h.answer, "bot", h.language || "en");
        });
      }
    } catch (_) {}
  }

  async function sendQuestion(questionText) {
    const q = questionText.trim();
    if (!q) return;
    appendBubble(q, "user");
    chatInput.value = "";
    const sendBtn = document.getElementById("chatSendBtn");
    sendBtn.disabled = true;

    try {
      const res = await window.AgriApp.apiFetch("/api/assistant", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          farmer_id: window.AgriApp.getFarmerId(),
          language: chatLang.value,
          question: q,
        }),
      });
      const rep = res.reply;
      window.AgriApp.renderModeBadge(
        document.getElementById("assistantModeBadge"),
        false,
        "",
        "AgriSmart AI Active"
      );
      appendBubble(rep.answer, "bot", rep.language);
    } catch (err) {
      window.AgriApp.toast(err.message, true);
    } finally {
      sendBtn.disabled = false;
    }
  }

  document.getElementById("chatForm").addEventListener("submit", (e) => {
    e.preventDefault();
    sendQuestion(chatInput.value);
  });

  chatLang.addEventListener("change", () => {
    window.setCurrentLang(chatLang.value);
    renderSuggestions();
  });

  window.addEventListener("agrismart:langchange", (e) => {
    if (e.detail && e.detail.lang) {
      chatLang.value = e.detail.lang;
      renderSuggestions();
    }
  });

  // Web Speech API voice input
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (SpeechRec) {
    voiceBtn.addEventListener("click", () => {
      const rec = new SpeechRec();
      rec.lang = SPEECH_LOCALES[chatLang.value] || "en-IN";
      rec.interimResults = false;
      voiceBtn.textContent = "🎙️ Listening...";
      rec.onresult = (event) => {
        chatInput.value = event.results[0][0].transcript;
      };
      rec.onerror = () => {
        window.AgriApp.toast("Could not capture voice input. Please type your question.", true);
      };
      rec.onend = () => {
        voiceBtn.textContent = "🎙️ Speak";
      };
      rec.start();
    });
  } else {
    voiceBtn.title = "Voice input not supported in this browser";
    voiceBtn.addEventListener("click", () => {
      window.AgriApp.toast("Voice input requires Chrome/Edge Web Speech API support.", true);
    });
  }

  const clearChatBtn = document.getElementById("clearChatHistoryBtn");
  if (clearChatBtn) {
    clearChatBtn.addEventListener("click", () => {
      const farmerId = encodeURIComponent(window.AgriApp.getFarmerId());
      window.AgriApp.confirmAndDelete(
        `/api/assistant/history?farmer_id=${farmerId}`,
        "Delete ALL saved AI assistant conversation history?",
        loadHistory
      );
    });
  }

  renderSuggestions();
  loadHistory().then(() => {
    const params = new URLSearchParams(window.location.search);
    const prefilled = params.get("q");
    if (prefilled && prefilled.trim()) {
      window.history.replaceState({}, document.title, window.location.pathname);
      sendQuestion(prefilled.trim());
    }
  });
})();
