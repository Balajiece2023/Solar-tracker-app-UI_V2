/**
 * Solar Tracker Mobile Web Dashboard - Pure Vanilla JavaScript
 * Real-time monitoring via Firebase Realtime Database Server-Sent Events (SSE) / REST Listeners.
 * Ultra-low bandwidth, zero external framework overhead, resilient offline handling.
 */

// Configurable timing constants (in seconds)
const STALE_THRESHOLD_SECONDS = 90;
const OFFLINE_THRESHOLD_SECONDS = 180;

// Local persistence keys
const STORAGE_KEY_DB_URL = "st_firebase_db_url";
const STORAGE_KEY_DEVICE_ID = "st_firebase_device_id";
const STORAGE_KEY_AUTH = "st_firebase_auth_token";

// App state
let currentDeviceId = localStorage.getItem(STORAGE_KEY_DEVICE_ID) || "TRACKER001";
let currentDbUrl = localStorage.getItem(STORAGE_KEY_DB_URL) || "https://solartracker-76e55-default-rtdb.firebaseio.com";
let currentAuthToken = localStorage.getItem(STORAGE_KEY_AUTH) || "";

let eventSource = null;
let lastHeartbeatTimestamp = 0;
let healthCheckInterval = null;
let eventsCache = [];

// DOM Element References
const dom = {
  connBadge: document.getElementById("connBadge"),
  connText: document.getElementById("connText"),
  txtDeviceId: document.getElementById("txtDeviceId"),
  txtLastUpdate: document.getElementById("txtLastUpdate"),
  txtDeviceStatus: document.getElementById("txtDeviceStatus"),
  txtThresholdStatus: document.getElementById("txtThresholdStatus"),
  angleAlignBadge: document.getElementById("angleAlignBadge"),
  txtCurrentAngle: document.getElementById("txtCurrentAngle"),
  txtTargetAngle: document.getElementById("txtTargetAngle"),
  txtMinAngle: document.getElementById("txtMinAngle"),
  txtMaxAngle: document.getElementById("txtMaxAngle"),
  motorCard: document.getElementById("motorCard"),
  motorBadge: document.getElementById("motorBadge"),
  txtMotorCurrent: document.getElementById("txtMotorCurrent"),
  txtThresholdCurrent: document.getElementById("txtThresholdCurrent"),
  pvCard: document.getElementById("pvCard"),
  pvBadge: document.getElementById("pvBadge"),
  txtPvVoltage: document.getElementById("txtPvVoltage"),
  voltageCard: document.getElementById("voltageCard"),
  voltageBadge: document.getElementById("voltageBadge"),
  txtVoltage: document.getElementById("txtVoltage"),
  txtLatitude: document.getElementById("txtLatitude"),
  txtLongitude: document.getElementById("txtLongitude"),
  btnOpenMaps: document.getElementById("btnOpenMaps"),
  tabDashboard: document.getElementById("tabDashboard"),
  tabEvents: document.getElementById("tabEvents"),
  pageDashboard: document.getElementById("pageDashboard"),
  pageEvents: document.getElementById("pageEvents"),
  eventsList: document.getElementById("eventsList"),
  eventCountBadge: document.getElementById("eventCountBadge"),
  btnClearEventsView: document.getElementById("btnClearEventsView"),
  configModalBtn: document.getElementById("configModalBtn"),
  configDialog: document.getElementById("configDialog"),
  btnCloseModal: document.getElementById("btnCloseModal"),
  cfgDbUrl: document.getElementById("cfgDbUrl"),
  cfgDeviceId: document.getElementById("cfgDeviceId"),
  cfgAuthKey: document.getElementById("cfgAuthKey"),
  btnSaveConfig: document.getElementById("btnSaveConfig")
};

// =============================================================================
// 1. Initialization
// =============================================================================
document.addEventListener("DOMContentLoaded", () => {
  setupTabs();
  setupConfigModal();

  // Populate config inputs from storage
  dom.cfgDbUrl.value = currentDbUrl;
  dom.cfgDeviceId.value = currentDeviceId;
  dom.cfgAuthKey.value = currentAuthToken;
  dom.txtDeviceId.textContent = currentDeviceId;

  // Start connection
  if (currentDbUrl) {
    connectToFirebase(currentDbUrl, currentDeviceId, currentAuthToken);
  } else {
    updateConnectionBadge("OFFLINE", "badge-disconnected");
    // If no URL configured yet, prompt user
    setTimeout(() => {
      if (!currentDbUrl && dom.configDialog.showModal) {
        dom.configDialog.showModal();
      }
    }, 600);
  }

  // Liveness evaluation timer (checks heartbeat freshness every 5s)
  healthCheckInterval = setInterval(evaluateConnectionHealth, 5000);
});

// =============================================================================
// 2. Tab Navigation
// =============================================================================
function setupTabs() {
  dom.tabDashboard.addEventListener("click", () => switchTab("dashboard"));
  dom.tabEvents.addEventListener("click", () => switchTab("events"));
  dom.btnClearEventsView.addEventListener("click", () => {
    eventsCache = [];
    renderEvents();
  });
}

function switchTab(tabName) {
  if (tabName === "dashboard") {
    dom.tabDashboard.classList.add("active");
    dom.tabEvents.classList.remove("active");
    dom.pageDashboard.classList.add("active");
    dom.pageEvents.classList.remove("active");
  } else {
    dom.tabEvents.classList.add("active");
    dom.tabDashboard.classList.remove("active");
    dom.pageEvents.classList.add("active");
    dom.pageDashboard.classList.remove("active");
    // Fetch recent events on demand if tab opened
    fetchRecentEvents();
  }
}

// =============================================================================
// 3. Settings Modal
// =============================================================================
function setupConfigModal() {
  dom.configModalBtn.addEventListener("click", () => dom.configDialog.showModal());
  dom.btnCloseModal.addEventListener("click", () => dom.configDialog.close());
  dom.btnSaveConfig.addEventListener("click", () => {
    const newUrl = dom.cfgDbUrl.value.trim().replace(/\/$/, "");
    const newDev = dom.cfgDeviceId.value.trim() || "TRACKER001";
    const newAuth = dom.cfgAuthKey.value.trim();

    localStorage.setItem(STORAGE_KEY_DB_URL, newUrl);
    localStorage.setItem(STORAGE_KEY_DEVICE_ID, newDev);
    localStorage.setItem(STORAGE_KEY_AUTH, newAuth);

    currentDbUrl = newUrl;
    currentDeviceId = newDev;
    currentAuthToken = newAuth;
    dom.txtDeviceId.textContent = currentDeviceId;

    dom.configDialog.close();
    connectToFirebase(currentDbUrl, currentDeviceId, currentAuthToken);
  });
}

// =============================================================================
// 4. Firebase Realtime Connection (Server-Sent Events / EventSource)
// =============================================================================
function connectToFirebase(baseUrl, deviceId, authToken) {
  if (eventSource) {
    eventSource.close();
    eventSource = null;
  }

  updateConnectionBadge("CONNECTING...", "badge-stale");

  // Firebase Realtime Database Server-Sent Events URL
  let streamUrl = `${baseUrl}/trackers/${encodeURIComponent(deviceId)}/state.json`;
  if (authToken) {
    streamUrl += `?auth=${encodeURIComponent(authToken)}`;
  }

  try {
    eventSource = new EventSource(streamUrl);

    // Initial snapshot or patch event
    eventSource.addEventListener("put", (e) => {
      try {
        const payload = JSON.parse(e.data);
        if (payload && payload.data) {
          // If payload.path === "/" or subpath
          if (payload.path === "/" && typeof payload.data === "object") {
            applyStateUpdate(payload.data);
          } else {
            // Partial patch from root
            applyPartialUpdate(payload.path, payload.data);
          }
        }
      } catch (err) {
        console.warn("Error parsing Firebase state update:", err);
      }
    });

    eventSource.addEventListener("patch", (e) => {
      try {
        const payload = JSON.parse(e.data);
        if (payload && payload.data) {
          applyStateUpdate(payload.data);
        }
      } catch (err) {
        console.warn("Error parsing patch event:", err);
      }
    });

    eventSource.onerror = (err) => {
      console.warn("Firebase stream disconnected or connection error:", err);
      evaluateConnectionHealth();
    };

    eventSource.onopen = () => {
      evaluateConnectionHealth();
    };

  } catch (err) {
    console.error("Failed to initialize EventSource:", err);
    updateConnectionBadge("ERROR", "badge-disconnected");
  }
}

// =============================================================================
// 5. State Processing & UI Updates
// =============================================================================
function applyStateUpdate(state) {
  if (!state || typeof state !== "object") return;

  // Timestamp & Heartbeat
  if (state.timestamp) {
    lastHeartbeatTimestamp = Number(state.timestamp);
  } else {
    lastHeartbeatTimestamp = Math.floor(Date.now() / 1000);
  }

  if (state.lastUpdate) {
    dom.txtLastUpdate.textContent = state.lastUpdate;
  }
  if (state.deviceId) {
    dom.txtDeviceId.textContent = state.deviceId;
  }

  // Angle Display (snap if within ±3°)
  let currentAngle = typeof state.angle === "number" ? state.angle : 0;
  const targetAngle = typeof state.targetAngle === "number" ? state.targetAngle : 0;
  if (Math.abs(currentAngle - targetAngle) <= 3) {
    currentAngle = targetAngle;
  }
  dom.txtCurrentAngle.textContent = Math.round(currentAngle);
  dom.txtTargetAngle.textContent = Math.round(targetAngle);

  // Alignment badge (±5°)
  const diff = Math.abs(currentAngle - targetAngle);
  if (diff <= 5) {
    dom.angleAlignBadge.textContent = "ALIGNED (±5°)";
    dom.angleAlignBadge.className = "badge badge-aligned";
  } else {
    dom.angleAlignBadge.textContent = `ALIGNING (Δ ${Math.round(diff)}°)`;
    dom.angleAlignBadge.className = "badge badge-aligning";
  }

  // Angle limits
  if (state.minAngle !== undefined) dom.txtMinAngle.textContent = Number(state.minAngle).toFixed(1);
  if (state.maxAngle !== undefined) dom.txtMaxAngle.textContent = Number(state.maxAngle).toFixed(1);

  // Motor Current & Threshold Monitor
  const motorAmps = typeof state.motorCurrent === "number" ? state.motorCurrent : 0.0;
  const thAmps = typeof state.thresholdCurrent === "number" ? state.thresholdCurrent : 5.0;
  dom.txtMotorCurrent.textContent = motorAmps.toFixed(2);
  dom.txtThresholdCurrent.textContent = thAmps.toFixed(2);

  const isOvercurrent = state.thresholdActive || (motorAmps >= thAmps);
  if (isOvercurrent) {
    dom.txtThresholdStatus.textContent = "⚠ ACTIVE";
    dom.txtThresholdStatus.className = "status-chip chip-alert";
    dom.motorBadge.textContent = "OVERCURRENT";
    dom.motorBadge.className = "badge-mini alert";
  } else {
    dom.txtThresholdStatus.textContent = "NORMAL";
    dom.txtThresholdStatus.className = "status-chip chip-normal";
    dom.motorBadge.textContent = "NOMINAL";
    dom.motorBadge.className = "badge-mini";
  }

  // PV Solar Input Voltage (0V between 18:15 evening and 06:15 morning)
  if (typeof state.pvVoltage === "number") {
    let displayPv = state.pvVoltage;
    let isNight = false;

    // Check if current time or telemetry lastUpdate falls into 18:15 to 06:15
    const now = new Date();
    const curMinutes = now.getHours() * 60 + now.getMinutes();
    if (curMinutes >= (18 * 60 + 15) || curMinutes < (6 * 60 + 15)) {
      isNight = true;
      displayPv = 0.0;
    }

    dom.txtPvVoltage.textContent = displayPv.toFixed(2);
    if (isNight || displayPv === 0) {
      dom.pvBadge.textContent = "NIGHT (0V)";
      dom.pvBadge.className = "badge-mini alert";
    } else if (displayPv < 2.0) {
      dom.pvBadge.textContent = "LOW (<2V)";
      dom.pvBadge.className = "badge-mini alert";
    } else {
      dom.pvBadge.textContent = "ACTIVE";
      dom.pvBadge.className = "badge-mini";
    }
  }

  // Battery Voltage
  if (typeof state.voltage === "number") {
    dom.txtVoltage.textContent = state.voltage.toFixed(2);
    if (state.voltage < 3.6 && state.voltage > 0) {
      dom.voltageBadge.textContent = "LOW (<3.6V)";
      dom.voltageBadge.className = "badge-mini alert";
    } else {
      dom.voltageBadge.textContent = "HEALTHY";
      dom.voltageBadge.className = "badge-mini";
    }
  }

  // Device Status
  if (state.deviceStatus) {
    dom.txtDeviceStatus.textContent = state.deviceStatus;
    if (state.deviceStatus === "NORMAL") {
      dom.txtDeviceStatus.className = "status-chip chip-normal";
    } else {
      dom.txtDeviceStatus.className = "status-chip chip-alert";
    }
  }

  // Location Coordinates & Maps link
  const lat = typeof state.latitude === "number" ? state.latitude : 13.0827;
  const lon = typeof state.longitude === "number" ? state.longitude : 80.2707;
  dom.txtLatitude.textContent = `${lat.toFixed(4)}°`;
  dom.txtLongitude.textContent = `${lon.toFixed(4)}°`;
  dom.btnOpenMaps.href = `https://maps.google.com/?q=${lat},${lon}`;

  // Evaluate connection status immediately after state arrives
  evaluateConnectionHealth();
}

function applyPartialUpdate(path, data) {
  // Handles granular path updates e.g. path = "/motorCurrent"
  const cleanPath = path.replace(/^\//, "");
  const update = {};
  update[cleanPath] = data;
  applyStateUpdate(update);
}

// =============================================================================
// 6. Connection Status & Liveness Evaluation
// =============================================================================
function evaluateConnectionHealth() {
  if (!currentDbUrl) {
    updateConnectionBadge("CONFIG REQUIRED", "badge-disconnected");
    return;
  }

  if (!lastHeartbeatTimestamp) {
    updateConnectionBadge("CONNECTING...", "badge-stale");
    return;
  }

  const nowSecs = Math.floor(Date.now() / 1000);
  const elapsed = nowSecs - lastHeartbeatTimestamp;

  if (elapsed < STALE_THRESHOLD_SECONDS) {
    updateConnectionBadge("CONNECTED", "badge-connected");
  } else if (elapsed < OFFLINE_THRESHOLD_SECONDS) {
    updateConnectionBadge("STALE", "badge-stale");
  } else {
    updateConnectionBadge("OFFLINE", "badge-disconnected");
  }
}

function updateConnectionBadge(text, badgeClass) {
  dom.connText.textContent = text;
  dom.connBadge.className = `badge ${badgeClass}`;
}

// =============================================================================
// 7. Events Log (Lazy Loaded, Bounded)
// =============================================================================
function fetchRecentEvents() {
  if (!currentDbUrl) return;

  let eventsUrl = `${currentDbUrl}/trackers/${encodeURIComponent(currentDeviceId)}/events.json?orderBy="$key"&limitToLast=25`;
  if (currentAuthToken) {
    eventsUrl += `&auth=${encodeURIComponent(currentAuthToken)}`;
  }

  fetch(eventsUrl)
    .then((res) => {
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json();
    })
    .then((data) => {
      if (data && typeof data === "object") {
        eventsCache = Object.values(data).reverse(); // newest first
        renderEvents();
      }
    })
    .catch((err) => {
      console.warn("Could not fetch events:", err);
    });
}

function renderEvents() {
  dom.eventCountBadge.textContent = eventsCache.length;
  if (eventsCache.length === 0) {
    dom.eventsList.innerHTML = `<li class="event-empty">No events recorded yet.</li>`;
    return;
  }

  dom.eventsList.innerHTML = eventsCache.map((ev) => {
    const isAlert = ev.eventType && (ev.eventType.includes("EXCEEDED") || ev.eventType.includes("ERROR"));
    return `
      <li class="event-item ${isAlert ? 'alert' : ''}">
        <div class="event-header">
          <span class="event-type">${escapeHtml(ev.eventType || 'INFO')}</span>
          <span class="event-time">${escapeHtml(ev.timeStr || '--:--:--')}</span>
        </div>
        <div class="event-msg">${escapeHtml(ev.message || '')}</div>
      </li>
    `;
  }).join("");
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}


