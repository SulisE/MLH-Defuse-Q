import { sound } from "./sound.js";

const COLOR_HEX = {
  OFF: "#1a2230",
  RED: "#ff3b5c",
  GREEN: "#2ee59d",
  BLUE: "#38bdf8",
  YELLOW: "#fbbf24",
  CYAN: "#22d3ee",
  MAGENTA: "#e879f9",
  WHITE: "#f8fafc",
};

const state = {
  role: "defuser", // "defuser" | "expert" | "judge"
  pinBuffer: "",
  lastEventId: 0,
  lastTickSec: -1,
  blinkOn: true,
  latest: null,
};

const el = (id) => document.getElementById(id);

function getGeminiKey() {
  return sessionStorage.getItem("defuse_q_gemini_key") || "";
}

function buildHeaders() {
  const headers = { "Content-Type": "application/json" };
  const key = getGeminiKey();
  if (key) headers["X-Gemini-Key"] = key;
  return headers;
}

// Initialize 8x13 Matrix grid cells once
function initMatrixGrid() {
  const grid = el("led-matrix");
  grid.innerHTML = "";
  for (let i = 0; i < 104; i++) {
    const cell = document.createElement("div");
    cell.className = "led-cell";
    grid.appendChild(cell);
  }
}

function setRole(role) {
  state.role = role;
  document.querySelectorAll(".tab-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.role === role);
  });

  const mainGrid = document.querySelector(".main-grid");
  const hwPanel = el("panel-hardware");
  const defPanel = el("panel-defuser");
  const expPanel = el("panel-expert");

  mainGrid.classList.remove("expert-only", "judge-layout");

  if (role === "defuser") {
    hwPanel.classList.remove("hidden");
    defPanel.classList.remove("hidden");
    expPanel.classList.add("hidden");
  } else if (role === "expert") {
    hwPanel.classList.add("hidden");
    defPanel.classList.add("hidden");
    expPanel.classList.remove("hidden");
    mainGrid.classList.add("expert-only");
  } else {
    hwPanel.classList.remove("hidden");
    defPanel.classList.remove("hidden");
    expPanel.classList.remove("hidden");
    mainGrid.classList.add("judge-layout");
  }
}

function formatTimer(sec) {
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

function renderHardware(hw) {
  if (!hw) return;
  const cells = el("led-matrix").children;
  const bits = hw.matrixBits || [];
  const showGlyph = hw.pulseMode === "STEADY" || state.blinkOn;

  for (let i = 0; i < 104; i++) {
    const isStrikePixel =
      (hw.strikes >= 1 && i === 7 * 13 + 0) ||
      (hw.strikes >= 2 && i === 7 * 13 + 1) ||
      (hw.strikes >= 3 && i === 7 * 13 + 2);
    const lit = isStrikePixel || (showGlyph && bits[i] === 1);
    cells[i].classList.toggle("on", lit);
  }

  const led3Color = hw.pulseMode === "STRIKE_FLASH" ? (state.blinkOn ? "RED" : "OFF") : hw.led3;
  const led4Color = hw.pulseMode === "STRIKE_FLASH" ? (state.blinkOn ? "RED" : "OFF") : hw.led4;

  const d3 = el("led3-dot");
  const d4 = el("led4-dot");
  d3.style.background = COLOR_HEX[led3Color] || "#111";
  d3.style.boxShadow = led3Color === "OFF" ? "none" : `0 0 12px ${COLOR_HEX[led3Color]}`;
  d4.style.background = COLOR_HEX[led4Color] || "#111";
  d4.style.boxShadow = led4Color === "OFF" ? "none" : `0 0 12px ${COLOR_HEX[led4Color]}`;

  el("led3-name").textContent = hw.led3;
  el("led4-name").textContent = hw.led4;
  el("glyph-name").textContent = hw.glyphName;
  el("hw-pulse-badge").textContent = hw.pulseMode;

  const hwPill = el("pill-hw-mode");
  hwPill.textContent = hw.unoQConnected ? "UNO Q BRIDGE AKTIF" : "SIMULATOR LAPTOP";
  hwPill.classList.toggle("live", hw.unoQConnected);
}

function renderState(data) {
  state.latest = data;

  // Timer
  const tEl = el("timer-display");
  tEl.textContent = formatTimer(data.timeLeft);
  tEl.classList.toggle("safe", data.status === "DEFUSED");

  if (data.status === "ARMED" && data.timeLeft !== state.lastTickSec) {
    state.lastTickSec = data.timeLeft;
    if (state.role !== "expert") {
      sound.tick(data.timeLeft <= 15);
    }
  }

  // Mission header
  el("mission-codename").textContent = data.codename;
  el("mission-taunt").textContent = data.taunt;

  const aiPill = el("pill-ai-mode");
  aiPill.textContent = data.aiSource === "gemini" ? "GEMINI 2.5 AKTIF" : "MISI LOKAL";
  aiPill.classList.toggle("live", data.aiSource === "gemini");

  // Strikes
  const pips = el("strikes-row").children;
  for (let i = 0; i < pips.length; i++) {
    pips[i].classList.toggle("lit", i < data.strikes);
  }

  const solvedCount = data.status === "DEFUSED" ? data.totalModules : data.currentModuleIndex;
  el("module-progress").textContent = `MODULES: ${solvedCount} / ${data.totalModules}`;

  // Event banner & SFX
  const ev = data.lastEvent || {};
  const evEl = el("event-banner");
  evEl.textContent = ev.message || "";
  evEl.classList.remove("strike", "ok");
  if (ev.type === "STRIKE" || ev.type === "BOOM") evEl.classList.add("strike");
  if (ev.type === "MODULE_OK" || ev.type === "DEFUSED") evEl.classList.add("ok");

  if (ev.id && ev.id !== state.lastEventId) {
    state.lastEventId = ev.id;
    if (state.role !== "expert") {
      if (ev.type === "STRIKE") sound.strike();
      else if (ev.type === "MODULE_OK") sound.moduleCleared();
      else if (ev.type === "DEFUSED") sound.defused();
      else if (ev.type === "BOOM") sound.boom();
    }
  }

  // Debrief banner
  const debriefEl = el("debrief-banner");
  if (data.status === "DEFUSED" || data.status === "EXPLODED") {
    debriefEl.classList.remove("hidden");
    const badge = el("debrief-badge");
    badge.textContent = data.status === "DEFUSED" ? "BOM DIJINAKKAN!" : "MELEDAK!";
    badge.classList.toggle("boom", data.status === "EXPLODED");
    el("debrief-text").textContent = data.debrief || ev.message;
  } else {
    debriefEl.classList.add("hidden");
  }

  // Active module highlight on Defuser Console
  const activeKind = data.activeModule ? data.activeModule.kind : null;
  el("defuser-active-pill").textContent = data.activeModule
    ? data.activeModule.title.toUpperCase()
    : data.status;

  document.querySelectorAll(".mod-card").forEach((card) => {
    card.classList.toggle("active-target", card.dataset.kind === activeKind);
  });

  // Expert manual render
  const manualEl = el("manual-list");
  if (!data.manualModules || data.manualModules.length === 0) {
    manualEl.innerHTML = `<div class="empty-manual">Pasang misi untuk membuat manual penjinalan rahasia!</div>`;
  } else {
    manualEl.innerHTML = data.manualModules
      .map(
        (m) => `
      <div class="manual-card ${m.solved ? "solved" : ""}">
        <div class="manual-card-head">
          <span class="manual-card-title">${m.title}</span>
          <span>${m.solved ? "✅ DIJINAKKAN" : "⚠️ AKTIF"}</span>
        </div>
        <div class="manual-note">${m.expertNote}</div>
        <ul class="manual-rules">
          ${m.rules.map((r) => `<li>${r}</li>`).join("")}
        </ul>
      </div>`
      )
      .join("");
  }

  renderHardware(data.hardware);
}

async function fetchState() {
  try {
    const res = await fetch("/api/state");
    if (!res.ok) return;
    const data = await res.json();
    renderState(data);
  } catch {
    // Ignore transient polling error
  }
}

async function armMission() {
  const difficulty = el("difficulty-select").value;
  el("btn-arm").disabled = true;
  el("btn-arm").textContent = "⏳ MEMBUAT MISI...";
  try {
    const res = await fetch("/api/mission/start", {
      method: "POST",
      headers: buildHeaders(),
      body: JSON.stringify({ difficulty }),
    });
    const data = await res.json();
    if (data.state) renderState(data.state);
    sound.beep();
  } finally {
    el("btn-arm").disabled = false;
    el("btn-arm").textContent = "⚡ PASANG BOM (MISI BARU)";
  }
}

async function sendAction(kind, value) {
  sound.beep();
  const res = await fetch("/api/action", {
    method: "POST",
    headers: buildHeaders(),
    body: JSON.stringify({ kind, value }),
  });
  const data = await res.json();
  if (data.state) renderState(data.state);
}

async function checkHealth() {
  try {
    const res = await fetch("/api/health");
    const h = await res.json();
    el("server-key-status").textContent = h.serverKeyConfigured
      ? `Server GEMINI_API_KEY aktif (Model: ${h.geminiModel}).`
      : `Tidak ada GEMINI_API_KEY di server. Masukkan key di atas atau main dengan misi offline.`;
  } catch {
    el("server-key-status").textContent = "Tidak dapat terhubung ke backend.";
  }
}

function bindEvents() {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => setRole(btn.dataset.role));
  });

  el("btn-arm").addEventListener("click", armMission);
  el("btn-reset").addEventListener("click", async () => {
    state.pinBuffer = "";
    el("pin-screen").textContent = "_ _ _";
    const res = await fetch("/api/mission/reset", { method: "POST" });
    const data = await res.json();
    if (data.state) renderState(data.state);
  });

  document.querySelectorAll("[data-action]").forEach((btn) => {
    btn.addEventListener("click", () => sendAction(btn.dataset.action, btn.dataset.val));
  });

  document.querySelectorAll(".kp-btn[data-digit]").forEach((btn) => {
    btn.addEventListener("click", () => {
      sound.beep();
      if (state.pinBuffer.length < 3) {
        state.pinBuffer += btn.dataset.digit;
      }
      el("pin-screen").textContent = state.pinBuffer.padEnd(3, "_").split("").join(" ");
    });
  });

  el("btn-pin-clear").addEventListener("click", () => {
    sound.beep();
    state.pinBuffer = "";
    el("pin-screen").textContent = "_ _ _";
  });

  el("btn-pin-submit").addEventListener("click", () => {
    if (state.pinBuffer.length === 0) return;
    const pin = state.pinBuffer;
    state.pinBuffer = "";
    el("pin-screen").textContent = "_ _ _";
    sendAction("cipher_keypad", pin);
  });

  el("toggle-hide-mirror").addEventListener("change", (e) => {
    el("hardware-body").classList.toggle("hidden", e.target.checked);
    el("hardware-hidden-msg").classList.toggle("hidden", !e.target.checked);
  });

  el("btn-sound-toggle").addEventListener("click", () => {
    sound.enabled = !sound.enabled;
    el("btn-sound-toggle").textContent = sound.enabled ? "🔊 Suara ON" : "🔇 Suara OFF";
  });

  el("btn-settings").addEventListener("click", () => {
    el("gemini-key-input").value = getGeminiKey();
    checkHealth();
    el("settings-modal").classList.remove("hidden");
  });

  el("btn-close-settings").addEventListener("click", () => {
    el("settings-modal").classList.add("hidden");
  });

  el("btn-save-settings").addEventListener("click", () => {
    const val = el("gemini-key-input").value.trim();
    if (val) sessionStorage.setItem("defuse_q_gemini_key", val);
    else sessionStorage.removeItem("defuse_q_gemini_key");
    el("settings-modal").classList.add("hidden");
  });
}

// Fast visual blink loop matching Arduino UNO Q pulse rates
setInterval(() => {
  state.blinkOn = !state.blinkOn;
  if (state.latest && state.latest.hardware) {
    renderHardware(state.latest.hardware);
  }
}, 220);

initMatrixGrid();
bindEvents();
setRole("defuser");
fetchState();
setInterval(fetchState, 350);
