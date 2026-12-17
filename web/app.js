/* Pi Assistent – responsive chat UI */
(() => {
  "use strict";

  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => navigator.serviceWorker.register("/sw.js").catch(() => {}));
  }

  const $ = (id) => document.getElementById(id);
  const chat = $("chat");
  const welcome = $("welcome");
  const input = $("chat-input");
  const sendBtn = $("send-btn");
  const talkBtn = $("talk-btn");
  const autoRead = $("autoread");
  const connectionDot = $("connection-dot");
  const connectionLabel = $("connection-label");
  const stateLabel = $("state-label");
  const toast = $("toast");

  const STATE_LABEL = { idle: "Bereit", recording: "Ich höre zu …", processing: "Ich denke nach …", speaking: "Ich spreche …" };
  let busy = false;
  let recorder = null;
  let mediaStream = null;
  let chunks = [];
  let pressHeld = false;
  let toastTimer;
  let currentAudio;
  autoRead.checked = localStorage.getItem("pi-assistant-autoread") === "true";
  autoRead.addEventListener("change", () => localStorage.setItem("pi-assistant-autoread", String(autoRead.checked)));

  function showToast(message, duration = 4200) {
    toast.textContent = message;
    toast.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove("show"), duration);
  }

  function setStatus(id, text, state = "") {
    const el = $(id);
    if (!el) return;
    el.textContent = text || "–";
    el.classList.remove("good", "warning", "bad");
    if (state) el.classList.add(state);
  }

  async function pollStatus() {
    try {
      const response = await fetch("/api/status", { cache: "no-store" });
      if (!response.ok) throw new Error("Server nicht erreichbar");
      const status = await response.json();
      connectionDot.className = "connection-dot online";
      connectionLabel.textContent = "Pi verbunden";
      const llm = status.llm || "–";
      setStatus("pill-llm", llm, llm !== "–" ? "good" : "bad");
      const stt = status.stt || "–";
      setStatus("pill-stt", stt, stt !== "–" ? "good" : "warning");
      const tts = status.tts || "–";
      setStatus("pill-tts", tts, tts !== "–" ? "good" : "warning");
      const button = status.button || "–";
      setStatus("pill-button", button, status.button_available ? "good" : "warning");
      const labels = { calendar: status.integrations?.calendar, keep: status.integrations?.keep, teams: status.integrations?.teams, webuntis: status.integrations?.webuntis };
      if (labels.calendar !== undefined) $("tool-calendar").textContent = labels.calendar ? "Verbunden" : "Nicht eingerichtet";
      if (labels.keep !== undefined) $("tool-keep").textContent = labels.keep ? "Verbunden" : "Optional";
      if (labels.teams !== undefined) $("tool-teams").textContent = labels.teams ? "Verbunden" : "Optional";
      if (labels.webuntis !== undefined) $("tool-webuntis").textContent = labels.webuntis ? "Konfiguriert" : "Optional · noch nicht eingerichtet";
      stateLabel.textContent = STATE_LABEL[status.state] || "Verbunden";
    } catch (_) {
      connectionDot.className = "connection-dot offline";
      connectionLabel.textContent = "Pi nicht erreichbar";
      stateLabel.textContent = "Verbindung prüfen";
    }
  }

  function addMessage(role, text, extraClass = "") {
    welcome.hidden = true;
    const row = document.createElement("div");
    row.className = `message-row ${role === "user" ? "user-row" : "assistant-row"}`;
    const avatar = document.createElement("span");
    avatar.className = "avatar";
    avatar.setAttribute("aria-hidden", "true");
    avatar.textContent = role === "user" ? "●" : "✳";
    const bubble = document.createElement("div");
    bubble.className = `message ${role === "user" ? "user-message" : "assistant-message"} ${extraClass}`.trim();
    const meta = document.createElement("div");
    meta.className = "message-meta";
    meta.textContent = role === "user" ? "Du · gerade eben" : "Pi Assistent · gerade eben";
    const body = document.createElement("div");
    body.className = "message-text";
    body.textContent = text;
    bubble.append(meta, body);
    row.append(avatar, bubble);
    chat.appendChild(row);
    chat.scrollTop = chat.scrollHeight;
    return row;
  }

  function setBusy(value) {
    busy = value;
    sendBtn.disabled = value;
    input.disabled = value;
    if (!value) input.focus({ preventScroll: true });
  }

  async function sendText(value) {
    const text = (value || "").trim();
    if (!text || busy) return;
    setBusy(true);
    addMessage("user", text);
    const pending = addMessage("assistant", "Einen Moment, ich denke nach …");
    pending.querySelector(".message-text").classList.add("typing");
    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });
      const result = await response.json();
      pending.remove();
      if (!response.ok || result.error) throw new Error(result.error || `Serverfehler (${response.status})`);
      const reply = result.reply || "Ich habe gerade keine Antwort erhalten.";
      addMessage("assistant", reply);
      if (autoRead.checked) speak(reply);
      pollStatus();
    } catch (error) {
      pending.remove();
      addMessage("assistant", error.message || "Die Nachricht konnte nicht gesendet werden.", "error");
    } finally {
      setBusy(false);
    }
  }

  async function speak(text) {
    try {
      const response = await fetch("/api/tts", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }),
      });
      if (!response.ok) return;
      if (currentAudio) currentAudio.pause();
      const url = URL.createObjectURL(await response.blob());
      currentAudio = new Audio(url);
      currentAudio.onended = () => URL.revokeObjectURL(url);
      currentAudio.onerror = () => URL.revokeObjectURL(url);
      await currentAudio.play();
    } catch (_) { /* TTS ist optional; Textantwort bleibt verfügbar. */ }
  }

  function submitInput() {
    const text = input.value;
    input.value = "";
    resizeInput();
    sendText(text);
  }
  function resizeInput() {
    input.style.height = "auto";
    input.style.height = `${Math.min(input.scrollHeight, 130)}px`;
  }

  function releaseRecorder() {
    pressHeld = false;
    if (recorder && recorder.state !== "inactive") recorder.stop();
    talkBtn.classList.remove("recording");
    talkBtn.setAttribute("aria-label", "Halten zum Sprechen");
  }

  async function startRecording() {
    if (busy || recorder || !pressHeld) return;
    if (!window.isSecureContext && location.hostname !== "localhost") {
      showToast("Das Browser-Mikrofon braucht HTTPS. Nutze für Spracheingabe den GPIO-Taster am Pi oder öffne die Web-App über eine sichere Verbindung.", 7000);
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      showToast("Dieser Browser unterstützt keine Mikrofonaufnahme.");
      return;
    }
    try {
      mediaStream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
      if (!pressHeld) { mediaStream.getTracks().forEach((track) => track.stop()); mediaStream = null; return; }
      chunks = [];
      const mimeType = ["audio/webm;codecs=opus", "audio/webm", "audio/ogg;codecs=opus"].find((type) => MediaRecorder.isTypeSupported?.(type));
      recorder = mimeType ? new MediaRecorder(mediaStream, { mimeType }) : new MediaRecorder(mediaStream);
      recorder.ondataavailable = (event) => { if (event.data.size) chunks.push(event.data); };
      recorder.onerror = () => { releaseRecorder(); showToast("Die Mikrofonaufnahme ist fehlgeschlagen."); };
      recorder.onstop = async () => {
        const type = recorder?.mimeType || chunks[0]?.type || "audio/webm";
        const blob = new Blob(chunks, { type });
        recorder = null;
        mediaStream?.getTracks().forEach((track) => track.stop());
        mediaStream = null;
        talkBtn.classList.remove("recording");
        if (blob.size < 1200) { showToast("Die Aufnahme war zu kurz – halte das Mikrofon etwas länger."); return; }
        await transcribeAndAsk(blob, type);
      };
      recorder.start();
      talkBtn.classList.add("recording");
      talkBtn.setAttribute("aria-label", "Aufnahme läuft – loslassen zum Senden");
      stateLabel.textContent = "Ich höre zu …";
    } catch (error) {
      mediaStream?.getTracks().forEach((track) => track.stop());
      mediaStream = null;
      showToast(error.name === "NotAllowedError" ? "Mikrofonzugriff wurde nicht erlaubt." : `Mikrofon nicht verfügbar: ${error.message}`);
    }
  }

  async function transcribeAndAsk(blob, mimeType) {
    setBusy(true);
    const pending = addMessage("assistant", "Ich höre mir deine Nachricht an …");
    try {
      const extension = mimeType.includes("ogg") ? "ogg" : mimeType.includes("mp4") ? "mp4" : "webm";
      const form = new FormData();
      form.append("file", blob, `aufnahme.${extension}`);
      const response = await fetch("/api/stt", { method: "POST", body: form });
      const result = await response.json();
      pending.remove();
      if (!response.ok || result.error) throw new Error(result.error || "Spracherkennung fehlgeschlagen.");
      if (!result.text) { addMessage("assistant", "Ich habe leider nichts verstanden. Versuch es bitte noch einmal.", "error"); return; }
      addMessage("user", result.text);
      const thinking = addMessage("assistant", "Einen Moment, ich denke nach …");
      const answerResponse = await fetch("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text: result.text }) });
      const answer = await answerResponse.json();
      thinking.remove();
      if (!answerResponse.ok || answer.error) throw new Error(answer.error || "Die Antwort konnte nicht erstellt werden.");
      const reply = answer.reply || "Ich habe gerade keine Antwort erhalten.";
      addMessage("assistant", reply);
      if (autoRead.checked) speak(reply);
      pollStatus();
    } catch (error) {
      pending.remove();
      addMessage("assistant", error.message || "Sprachverarbeitung fehlgeschlagen.", "error");
    } finally { setBusy(false); }
  }

  async function clearConversation() {
    if (busy) { showToast("Warte bitte, bis die aktuelle Antwort fertig ist."); return; }
    try {
      const response = await fetch("/api/chat/clear", { method: "POST" });
      if (!response.ok) throw new Error("Der Gesprächsverlauf konnte nicht zurückgesetzt werden.");
      chat.replaceChildren();
      welcome.hidden = false;
      if (currentAudio) currentAudio.pause();
      showToast("Gespräch zurückgesetzt.", 2200);
    } catch (error) { showToast(error.message); }
  }

  sendBtn.addEventListener("click", submitInput);
  input.addEventListener("input", resizeInput);
  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); submitInput(); }
  });
  document.querySelectorAll("[data-prompt]").forEach((button) => button.addEventListener("click", () => sendText(button.dataset.prompt)));
  $("clear-btn").addEventListener("click", clearConversation);
  talkBtn.addEventListener("pointerdown", (event) => {
    event.preventDefault();
    if (busy) return;
    pressHeld = true;
    try { talkBtn.setPointerCapture(event.pointerId); } catch (_) {}
    startRecording();
  });
  talkBtn.addEventListener("pointerup", releaseRecorder);
  talkBtn.addEventListener("pointercancel", releaseRecorder);
  talkBtn.addEventListener("lostpointercapture", releaseRecorder);
  talkBtn.addEventListener("keydown", (event) => {
    if ((event.code === "Space" || event.code === "Enter") && !event.repeat) {
      event.preventDefault();
      pressHeld = true;
      startRecording();
    }
  });
  talkBtn.addEventListener("keyup", (event) => {
    if (event.code === "Space" || event.code === "Enter") releaseRecorder();
  });
  document.addEventListener("visibilitychange", () => { if (document.hidden) releaseRecorder(); });
  window.addEventListener("blur", releaseRecorder);
  window.addEventListener("beforeunload", () => mediaStream?.getTracks().forEach((track) => track.stop()));

  pollStatus();
  window.setInterval(pollStatus, 7000);
  setInterval(() => { $("local-time").textContent = new Intl.DateTimeFormat("de-AT", { hour: "2-digit", minute: "2-digit" }).format(new Date()); }, 1000);
})();
