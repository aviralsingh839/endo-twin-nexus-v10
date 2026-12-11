/**
 * ENDO-TWIN NEXUS — Patient Workstation Live Bridge (Zero Fake Data + Real Login Gate)
 * Scrubs hardcoded mockup names/values, enforces real Patient Login (Cloud Sync or Local),
 * and binds all live telemetry & controls to the Python FastAPI + WebSocket backend.
 */
(function () {
  "use strict";

  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  const wsUrl = `${proto}//${window.location.host}/ws/telemetry`;
  let ws = null;
  let reconnectTimer = null;

  function replaceTextNodes(root, replacements) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) {
      let val = node.nodeValue;
      if (!val) continue;
      let changed = false;
      for (const [pattern, target] of replacements) {
        if (pattern.test(val)) {
          val = val.replace(pattern, target);
          changed = true;
        }
      }
      if (changed) node.nodeValue = val;
    }
  }

  function scrubMockupPlaceholders(patientName, patientId) {
    const cleanName = patientName || "Patient";
    const cleanId = patientId || "LOCAL-001";
    replaceTextNodes(document.body, [
      [/Priya Sharma,\s*26F/gi, cleanName],
      [/Priya Sharma/gi, cleanName],
      [/#NX-8821/gi, `#${cleanId}`],
      [/Dr\.\s*A\.\s*Verma\s*\(Endocrinology\):/gi, "Clinician Sync:"],
      [/Baseline established;\s*continue luteal phase monitoring\./gi, "Connect Cloud Sync in Settings to receive clinician notes."],
    ]);
  }

  function buildSvgWavePath(samples, width, height, baselineY) {
    if (!samples || samples.length < 2) {
      return `M0,${baselineY} L${width},${baselineY}`;
    }
    let min = Infinity;
    let max = -Infinity;
    for (let i = 0; i < samples.length; i++) {
      const v = Number(samples[i]);
      if (v < min) min = v;
      if (v > max) max = v;
    }
    const rawSpan = max - min;
    if (rawSpan < 1.5) {
      return `M0,${baselineY} L${width},${baselineY}`;
    }
    const mid = (min + max) * 0.5;
    const halfSpan = Math.max(rawSpan * 0.5, 6.0);
    const lo = mid - halfSpan;
    const span = halfSpan * 2.0;
    const step = width / (samples.length - 1);
    const pad = 10;
    const amp = Math.max(8, height - pad * 2);
    const pts = [];
    for (let i = 0; i < samples.length; i++) {
      const x = (i * step).toFixed(1);
      const norm = Math.max(0, Math.min(1, (Number(samples[i]) - lo) / span));
      const y = (height - pad - norm * amp).toFixed(1);
      pts.push(i === 0 ? `M${x},${y}` : `L${x},${y}`);
    }
    return pts.join(" ");
  }

  function applyState(state) {
    if (!state) return;
    const pt = state.patient || {};
    const hw = state.hardware || {};
    const tel = state.telemetry || {};
    const waves = state.waves || {};
    const isConnected = Boolean(hw.connected);
    const isDemo = hw.provenance === "DEMO_SIMULATION";

    // Scrub any remaining placeholder identity with real logged-in patient
    const savedName = localStorage.getItem("endotwin_patient_name") || pt.name || "Patient";
    const savedId = localStorage.getItem("endotwin_patient_id") || pt.id || "PT-001";
    scrubMockupPlaceholders(savedName, savedId);

    // 1. Hardware connection pill in top bar
    const connDot = document.getElementById("conn-indicator-dot");
    const connText = document.getElementById("conn-text");
    if (connDot && connText) {
      if (isConnected && !isDemo) {
        connDot.innerHTML =
          '<span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-secondary opacity-75"></span>' +
          '<span class="relative inline-flex rounded-full h-2 w-2 bg-secondary"></span>';
        connText.textContent = hw.detail || "ESP32-S3 Connected";
        connText.className = "font-label-mono text-label-mono text-secondary tracking-wide";
      } else if (isConnected && isDemo) {
        connDot.innerHTML =
          '<span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-[#F2C078] opacity-75"></span>' +
          '<span class="relative inline-flex rounded-full h-2 w-2 bg-[#F2C078]"></span>';
        connText.textContent = hw.detail || "DEMO SIMULATION (Synthetic — No Hardware)";
        connText.className = "font-label-mono text-label-mono text-[#F2C078] tracking-wide";
      } else {
        connDot.innerHTML = '<span class="relative inline-flex rounded-full h-2 w-2 bg-error"></span>';
        connText.textContent = hw.detail || "ESP32-S3 Disconnected — Awaiting Hardware";
        connText.className = "font-label-mono text-label-mono text-error tracking-wide";
      }
    }

    // 2. Stream validation badge & watchdog
    const streamBadge = document.getElementById("stream-status-badge");
    const watchdogStatus = document.getElementById("watchdog-header-status");
    if (streamBadge) {
      if (isConnected && !isDemo) {
        streamBadge.innerHTML =
          '<span class="w-2 h-2 rounded-full bg-secondary animate-pulse" id="stream-ping-dot"></span> STREAM: $CP3 VALIDATED';
        streamBadge.className =
          "flex items-center gap-space-xs px-space-sm py-1 bg-surface-container-high rounded text-secondary font-label-status text-label-status uppercase tracking-wider";
      } else if (isDemo) {
        streamBadge.innerHTML =
          '<span class="w-2 h-2 rounded-full bg-[#F2C078] animate-pulse" id="stream-ping-dot"></span> STREAM: DEMO SIMULATION (SYNTHETIC)';
        streamBadge.className =
          "flex items-center gap-space-xs px-space-sm py-1 bg-surface-container-high rounded text-[#F2C078] font-label-status text-label-status uppercase tracking-wider";
      } else {
        streamBadge.innerHTML =
          '<span class="w-2 h-2 rounded-full bg-error" id="stream-ping-dot"></span> STREAM: AWAITING ESP32-S3 HARDWARE';
        streamBadge.className =
          "flex items-center gap-space-xs px-space-sm py-1 bg-error-container/30 rounded text-error font-label-status text-label-status uppercase tracking-wider";
      }
    }
    if (watchdogStatus && !window.flatlineActive) {
      watchdogStatus.textContent = isConnected ? "1.5s WATCHDOG NOMINAL" : "AWAITING STREAM";
      watchdogStatus.className = isConnected ? "text-primary-fixed" : "text-error font-bold";
    }

    // 3. Live Vitals (strict hardware honesty: show "--" when disconnected)
    const hrVal = document.getElementById("vitals-hr");
    const hrBadge = document.getElementById("hr-status-badge");
    const gsrVal = document.getElementById("vitals-gsr");

    if (!window.flatlineActive) {
      if (hrVal) {
        if (isConnected && tel.hr_bpm !== null && tel.hr_bpm !== undefined) {
          hrVal.textContent = Math.round(Number(tel.hr_bpm));
          hrVal.classList.remove("text-error");
        } else {
          hrVal.textContent = "--";
        }
      }
      if (hrBadge) {
        if (isConnected && tel.hr_bpm != null) {
          hrBadge.textContent = isDemo ? "DEMO" : "NORM";
          hrBadge.className = isDemo
            ? "px-space-xs py-0.5 rounded bg-[#F2C078]/20 text-[#F2C078] text-label-status font-label-status uppercase"
            : "px-space-xs py-0.5 rounded bg-secondary-container/20 text-secondary text-label-status font-label-status uppercase";
        } else {
          hrBadge.textContent = "OFFLINE";
          hrBadge.className =
            "px-space-xs py-0.5 rounded bg-error-container/30 text-error text-label-status font-label-status uppercase";
        }
      }
      if (gsrVal) {
        gsrVal.textContent =
          isConnected && tel.gsr_uS !== null && tel.gsr_uS !== undefined
            ? Number(tel.gsr_uS).toFixed(1)
            : "--";
      }
    }

    // 4. Live Oscilloscope PPG Waveform
    const ppgPath = document.getElementById("ch1-ppg-path");
    const peaks = document.getElementById("systolic-peaks");
    if (ppgPath && !window.isFrozen && !window.flatlineActive) {
      if (isConnected && waves.ppg && waves.ppg.length >= 4) {
        ppgPath.setAttribute("d", buildSvgWavePath(waves.ppg, 1000, 120, 60));
        if (peaks) peaks.style.display = "none";
      } else if (!isConnected) {
        ppgPath.setAttribute("d", "M0,60 L1000,60");
        if (peaks) peaks.style.display = "none";
      }
    }

    const epochEl = document.getElementById("epoch-counter");
    if (epochEl) {
      epochEl.textContent = hw.sample_count > 0 ? `SAMPLES #${hw.sample_count}` : "SAMPLES #0";
    }

    // Update Cloud status pill if mounted
    const cloud = state.cloud;
    const pill = document.getElementById("cloud-sync-pill");
    const det = document.getElementById("cloud-sync-detail");
    if (cloud && pill) {
      if (cloud.connected) {
        pill.textContent = `CLOUD CONNECTED · ${cloud.username || ""}`;
        pill.className = "px-space-sm py-1 rounded bg-secondary-container/20 text-secondary font-label-status text-label-status uppercase";
      } else {
        pill.textContent = "OFFLINE / LOCAL ONLY";
        pill.className = "px-space-sm py-1 rounded bg-surface-container-high text-on-surface-variant font-label-status text-label-status uppercase";
      }
    }
    if (cloud && det) {
      det.textContent = cloud.connected
        ? `Last sync: ${cloud.last_sync || "just now"} · Mobile events pulled: ${cloud.mobile_events_count} · Local LAN Mobile URL: ${state.lan_url || ""}`
        : `Local LAN Mobile URL (offline same Wi-Fi): ${state.lan_url || ""}${cloud.error ? " · " + cloud.error : ""}`;
    }
  }

  // Real Patient Login Gate (Cloud Account OR Local Offline Profile)
  function mountPatientLoginGate() {
    if (localStorage.getItem("endotwin_patient_logged_in") === "1") return;
    const overlay = document.createElement("div");
    overlay.id = "patient-login-gate";
    overlay.style.cssText =
      "position:fixed;inset:0;z-index:99999;background:rgba(21,18,32,0.96);" +
      "display:flex;align-items:center;justify-content:center;padding:20px;";
    overlay.innerHTML = `
      <div style="width:100%;max-width:440px;background:#1C182B;border:1px solid rgba(184,161,245,0.35);border-radius:14px;padding:24px;color:#F2EDF8;font-family:'Space Grotesk',Inter,sans-serif;">
        <div style="font-size:10px;font-weight:800;letter-spacing:1.2px;color:#B8A1F5;margin-bottom:4px;">ENDO-TWIN NEXUS · PATIENT WORKSTATION</div>
        <h2 style="font-size:20px;font-weight:800;margin:0 0 6px 0;">Patient Sign In</h2>
        <p style="font-size:12px;color:#A49BB8;margin:0 0 16px 0;">Sign in to your Cloud Sync account (same as Android Mobile App) or continue offline with your local profile. Zero placeholder data.</p>
        <div style="display:flex;flex-direction:column;gap:10px;">
          <input id="pl-url" value="https://endo-twin-nexus-v10.onrender.com" style="background:#151220;border:1px solid #30283F;border-radius:8px;padding:10px;color:#F2EDF8;font-size:12px;" placeholder="Cloud Sync Server URL"/>
          <input id="pl-user" style="background:#151220;border:1px solid #30283F;border-radius:8px;padding:10px;color:#F2EDF8;font-size:12px;" placeholder="Username / Your Full Name"/>
          <input id="pl-pass" type="password" style="background:#151220;border:1px solid #30283F;border-radius:8px;padding:10px;color:#F2EDF8;font-size:12px;" placeholder="Password (for Cloud Sync)"/>
          <div style="display:flex;gap:8px;margin-top:4px;">
            <button id="pl-cloud-in" type="button" style="flex:1;background:#B8A1F5;color:#0D0B14;border:none;border-radius:8px;padding:10px;font-weight:800;font-size:12px;cursor:pointer;">Cloud Sign In</button>
            <button id="pl-cloud-reg" type="button" style="flex:1;background:#1C182B;color:#B8A1F5;border:1px solid rgba(184,161,245,0.35);border-radius:8px;padding:10px;font-weight:800;font-size:12px;cursor:pointer;">Register Cloud</button>
          </div>
          <button id="pl-local" type="button" style="background:#1C182B;color:#6DD6A0;border:1px solid rgba(109,214,160,0.35);border-radius:8px;padding:10px;font-weight:700;font-size:12px;cursor:pointer;">Continue Offline (Local Profile)</button>
          <div id="pl-status" style="font-size:11px;color:#F2C078;min-height:16px;"></div>
        </div>
      </div>
    `;
    document.body.appendChild(overlay);

    async function doCloud(isRegister) {
      const server_url = document.getElementById("pl-url").value.trim();
      const username = document.getElementById("pl-user").value.trim();
      const password = document.getElementById("pl-pass").value;
      const st = document.getElementById("pl-status");
      if (!username || !password) {
        st.textContent = "Please enter username and password.";
        return;
      }
      st.textContent = isRegister ? "Registering cloud account..." : "Signing into Cloud Sync...";
      try {
        const res = await fetch("/api/cloud/login", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ server_url, username, password, register: isRegister, display_name: username }),
        }).then((r) => r.json());
        if (res.ok) {
          const disp = (res.user && res.user.display_name) || username;
          const pid = (res.user && res.user.patient_id) || username;
          await fetch("/api/patient/local_login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ name: disp, patient_id: pid }),
          });
          localStorage.setItem("endotwin_patient_logged_in", "1");
          localStorage.setItem("endotwin_patient_name", disp);
          localStorage.setItem("endotwin_patient_id", pid);
          scrubMockupPlaceholders(disp, pid);
          overlay.remove();
          fetch("/api/state").then((r) => r.json()).then(applyState).catch(() => {});
        } else {
          st.textContent = res.error || "Cloud login failed.";
        }
      } catch (e) {
        st.textContent = `Offline / unreachable: ${e}`;
      }
    }

    document.getElementById("pl-cloud-in").onclick = () => doCloud(false);
    document.getElementById("pl-cloud-reg").onclick = () => doCloud(true);
    document.getElementById("pl-local").onclick = async () => {
      const name = document.getElementById("pl-user").value.trim() || "Patient";
      const pid = "PT-" + name.toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, 6) + "-01";
      await fetch("/api/patient/local_login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, patient_id: pid }),
      }).catch(() => {});
      localStorage.setItem("endotwin_patient_logged_in", "1");
      localStorage.setItem("endotwin_patient_name", name);
      localStorage.setItem("endotwin_patient_id", pid);
      scrubMockupPlaceholders(name, pid);
      overlay.remove();
      fetch("/api/state").then((r) => r.json()).then(applyState).catch(() => {});
    };
  }

  function connectWS() {
    try {
      ws = new WebSocket(wsUrl);
      ws.onmessage = (evt) => {
        try {
          applyState(JSON.parse(evt.data));
        } catch (_) {}
      };
      ws.onclose = () => {
        clearTimeout(reconnectTimer);
        reconnectTimer = setTimeout(connectWS, 1500);
      };
      ws.onerror = () => {
        try { ws.close(); } catch (_) {}
      };
    } catch (_) {
      clearTimeout(reconnectTimer);
      reconnectTimer = setTimeout(connectWS, 2000);
    }
  }

  // Wire interactive controls to real Python FastAPI backend
  window.changeDiseaseBranch = async function (branch) {
    try {
      const res = await fetch("/api/branch", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ branch }),
      });
      const data = await res.json();
      applyState(data);
      if (typeof window.showToast === "function") {
        window.showToast(`Switched Digital Twin to ${data.branch?.display_name || branch}`, "hub");
      }
    } catch (err) {
      if (typeof window.showToast === "function") window.showToast(`Branch error: ${err}`, "warning", true);
    }
  };

  window.exportPacketLog = function () {
    if (typeof window.showToast === "function") window.showToast("Exporting live $CP3 telemetry CSV...", "download");
    window.location.href = "/api/export/cp3";
  };

  window.triggerCalibration = async function (btn) {
    if (btn) btn.classList.add("animate-pulse");
    try {
      await fetch("/api/calibrate/start", { method: "POST" });
      if (typeof window.showToast === "function") window.showToast("Started 60s Gated Baseline Calibration...", "timer");
    } catch (_) {}
    setTimeout(() => { if (btn) btn.classList.remove("animate-pulse"); }, 2500);
  };

  window.downloadDossier = function () {
    if (typeof window.showToast === "function") window.showToast("Generating SHA-256 Clinical Dossier...", "lock");
    window.location.href = "/api/export/dossier";
  };

  window.exportFhirBundle = function () {
    if (typeof window.showToast === "function") window.showToast("Exporting HL7 FHIR R4 Bundle...", "description");
    window.location.href = "/api/export/fhir";
  };

  function mountCloudSyncPanel() {
    const settingsTab = document.getElementById("tab-settings");
    if (!settingsTab || document.getElementById("nexus-cloud-sync-card")) return;
    const card = document.createElement("div");
    card.id = "nexus-cloud-sync-card";
    card.className = "mt-space-lg bg-surface-container-lowest p-space-lg rounded-xl border border-primary/30 shadow-lg";
    card.innerHTML = `
      <div class="flex flex-wrap items-center justify-between gap-space-md mb-space-md">
        <div>
          <div class="font-label-status text-label-status uppercase tracking-wider text-primary">CLOUD SYNC &amp; MOBILE BRIDGE</div>
          <h3 class="font-headline-sm text-headline-sm text-on-surface">Two-Way Mobile &amp; PC Cloud Sync</h3>
          <p class="font-body-sm text-body-sm text-on-surface-variant">Sign in with the same account as your Android Mobile App. Works 100% offline locally when disconnected.</p>
        </div>
        <div class="flex items-center gap-2">
          <span id="cloud-sync-pill" class="px-space-sm py-1 rounded bg-surface-container-high text-on-surface-variant font-label-status text-label-status uppercase">OFFLINE / LOCAL ONLY</span>
          <button id="btn-patient-signout" type="button" class="px-3 py-1 rounded bg-error-container/30 text-error text-xs font-bold">Switch Account</button>
        </div>
      </div>
      <div class="grid grid-cols-1 md:grid-cols-4 gap-space-sm">
        <input id="cloud-server-url" type="text" value="https://endo-twin-nexus-v10.onrender.com" class="bg-surface-container-low border border-outline-variant/40 rounded-lg px-3 py-2 text-body-sm text-on-surface" />
        <input id="cloud-username" type="text" placeholder="Username" class="bg-surface-container-low border border-outline-variant/40 rounded-lg px-3 py-2 text-body-sm text-on-surface" />
        <input id="cloud-password" type="password" placeholder="Password" class="bg-surface-container-low border border-outline-variant/40 rounded-lg px-3 py-2 text-body-sm text-on-surface" />
        <div class="flex gap-2">
          <button id="btn-cloud-login" type="button" class="flex-1 px-3 py-2 rounded-lg bg-primary-container text-on-primary-container font-bold text-body-sm">Sign In</button>
          <button id="btn-cloud-sync-now" type="button" class="px-3 py-2 rounded-lg bg-surface-container-high text-primary border border-primary/30 font-bold text-body-sm">Sync</button>
        </div>
      </div>
      <div id="cloud-sync-detail" class="mt-2 font-label-mono text-label-mono text-on-surface-variant"></div>
    `;
    settingsTab.appendChild(card);

    document.getElementById("btn-patient-signout").onclick = () => {
      localStorage.removeItem("endotwin_patient_logged_in");
      mountPatientLoginGate();
    };
    document.getElementById("btn-cloud-login").onclick = async () => {
      const server_url = document.getElementById("cloud-server-url").value.trim();
      const username = document.getElementById("cloud-username").value.trim();
      const password = document.getElementById("cloud-password").value;
      if (!username || !password) return;
      const res = await fetch("/api/cloud/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ server_url, username, password }),
      }).then((r) => r.json());
      if (typeof window.showToast === "function") {
        window.showToast(res.ok ? `Cloud Sync connected as ${username}` : (res.error || "Login failed"), res.ok ? "cloud_done" : "cloud_off", !res.ok);
      }
      fetch("/api/state").then((r) => r.json()).then(applyState).catch(() => {});
    };
    document.getElementById("btn-cloud-sync-now").onclick = async () => {
      const res = await fetch("/api/cloud/sync", { method: "POST" }).then((r) => r.json());
      if (typeof window.showToast === "function") {
        window.showToast(res.ok ? `Synced (${res.pulled_events} mobile events)` : (res.error || "Sign in first"), res.ok ? "sync" : "cloud_off", !res.ok);
      }
      fetch("/api/state").then((r) => r.json()).then(applyState).catch(() => {});
    };
  }

  function mountWearableConnectPanel() {
    const tab = document.getElementById("tab-wearable-device");
    if (!tab || document.getElementById("nexus-ble-connect-card")) return;
    const card = document.createElement("div");
    card.id = "nexus-ble-connect-card";
    card.className = "bg-surface-container-lowest p-space-lg rounded-xl border border-secondary/40 shadow-lg";
    card.innerHTML = `
      <div class="flex flex-wrap items-center justify-between gap-space-md mb-space-md">
        <div>
          <div class="font-label-status text-label-status uppercase tracking-wider text-secondary">ESP32-S3 WIRELESS &amp; SERIAL CONNECT</div>
          <h3 class="font-headline-sm text-headline-sm text-on-surface">Connect ESP32-S3 via Bluetooth LE (BLE GATT), USB Serial, or Wi-Fi</h3>
          <p class="font-body-sm text-body-sm text-on-surface-variant">Scan for ENDO-TWIN-BLE on your PC Bluetooth adapter or connect directly over USB/Wi-Fi.</p>
        </div>
        <button id="btn-hw-disconnect" type="button" class="px-3 py-1.5 rounded-lg bg-error-container/30 text-error font-label-status text-xs uppercase font-bold">Disconnect</button>
      </div>
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-space-md">
        <div class="p-3 rounded-lg bg-surface-container-low border border-secondary/30 flex flex-col gap-2">
          <div class="text-xs font-bold text-secondary uppercase">1. Bluetooth LE (BLE GATT)</div>
          <div class="flex gap-2">
            <select id="hw-ble-select" class="flex-1 bg-surface-container border border-outline-variant/40 rounded-lg px-2 py-1.5 text-xs text-on-surface">
              <option value="ENDO-TWIN-BLE">ENDO-TWIN-BLE (Auto-Discover)</option>
            </select>
            <button id="btn-ble-scan" type="button" class="px-3 py-1.5 rounded-lg bg-surface-container-high text-primary border border-primary/30 text-xs font-bold">Scan BLE</button>
          </div>
          <button id="btn-ble-connect" type="button" class="w-full py-2 rounded-lg bg-secondary text-[#0D0B14] font-bold text-xs">Connect ESP32 via BLE</button>
          <div id="hw-ble-status" class="text-[11px] font-label-mono text-on-surface-variant">Ready to scan ENDO-TWIN-BLE.</div>
        </div>
        <div class="p-3 rounded-lg bg-surface-container-low border border-outline-variant/30 flex flex-col gap-2">
          <div class="text-xs font-bold text-primary uppercase">2. USB Serial ($CP3)</div>
          <input id="hw-serial-port" type="text" placeholder="Auto-detect (/dev/ttyACM0 or COMx)" class="bg-surface-container border border-outline-variant/40 rounded-lg px-2 py-1.5 text-xs text-on-surface" />
          <button id="btn-serial-connect" type="button" class="w-full py-2 rounded-lg bg-primary-container text-on-primary-container font-bold text-xs">Connect USB Serial</button>
        </div>
        <div class="p-3 rounded-lg bg-surface-container-low border border-outline-variant/30 flex flex-col gap-2">
          <div class="text-xs font-bold text-primary uppercase">3. Wi-Fi TCP ($CP3)</div>
          <div class="flex gap-2">
            <input id="hw-wifi-host" type="text" value="192.168.4.1" class="flex-1 bg-surface-container border border-outline-variant/40 rounded-lg px-2 py-1.5 text-xs text-on-surface" />
            <input id="hw-wifi-port" type="number" value="7777" class="w-20 bg-surface-container border border-outline-variant/40 rounded-lg px-2 py-1.5 text-xs text-on-surface" />
          </div>
          <button id="btn-wifi-connect" type="button" class="w-full py-2 rounded-lg bg-surface-container-high text-on-surface border border-outline-variant/40 font-bold text-xs">Connect Wi-Fi TCP</button>
        </div>
      </div>
    `;
    if (tab.children.length >= 1) {
      tab.insertBefore(card, tab.children[1]);
    } else {
      tab.appendChild(card);
    }

    const bleSel = document.getElementById("hw-ble-select");
    const bleStatus = document.getElementById("hw-ble-status");
    const scanBtn = document.getElementById("btn-ble-scan");

    scanBtn.onclick = async () => {
      scanBtn.disabled = true;
      scanBtn.textContent = "Scanning…";
      bleStatus.textContent = "Scanning nearby Bluetooth LE devices (4s)…";
      try {
        const res = await fetch("/api/wearable/ble/scan?timeout=4").then((r) => r.json());
        if (res.ok && Array.isArray(res.devices) && res.devices.length > 0) {
          bleSel.innerHTML = "";
          res.devices.forEach((d) => {
            const opt = document.createElement("option");
            opt.value = d.address;
            opt.textContent = d.label || `${d.name} (${d.address})`;
            bleSel.appendChild(opt);
          });
          bleStatus.textContent = `Found ${res.devices.length} BLE device(s). Select ENDO-TWIN-BLE and click Connect.`;
        } else {
          bleStatus.textContent = res.error || "No BLE devices found. Power on ESP32-S3 and ensure PC Bluetooth is ON.";
        }
      } catch (err) {
        bleStatus.textContent = `BLE scan error: ${err}`;
      } finally {
        scanBtn.disabled = false;
        scanBtn.textContent = "Scan BLE";
      }
    };

    document.getElementById("btn-ble-connect").onclick = async () => {
      const ble_device = bleSel.value || "ENDO-TWIN-BLE";
      bleStatus.textContent = `Connecting via BLE GATT to ${ble_device}…`;
      const st = await fetch("/api/wearable/connect", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mode: "ble", ble_device }),
      }).then((r) => r.json());
      applyState(st);
      if (typeof window.showToast === "function") {
        window.showToast(`Connecting ESP32-S3 via BLE (${ble_device})…`, "bluetooth");
      }
    };

    document.getElementById("btn-serial-connect").onclick = async () => {
      const port = (document.getElementById("hw-serial-port").value || "").trim();
      const st = await fetch("/api/wearable/connect", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mode: "serial", port }),
      }).then((r) => r.json());
      applyState(st);
      if (typeof window.showToast === "function") {
        window.showToast("Connecting ESP32-S3 via USB Serial…", "usb");
      }
    };

    document.getElementById("btn-wifi-connect").onclick = async () => {
      const host = (document.getElementById("hw-wifi-host").value || "192.168.4.1").trim();
      const tcp_port = Number(document.getElementById("hw-wifi-port").value || 7777);
      const st = await fetch("/api/wearable/connect", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mode: "wifi", host, tcp_port }),
      }).then((r) => r.json());
      applyState(st);
      if (typeof window.showToast === "function") {
        window.showToast(`Connecting ESP32-S3 Wi-Fi ${host}:${tcp_port}…`, "wifi");
      }
    };

    document.getElementById("btn-hw-disconnect").onclick = async () => {
      const st = await fetch("/api/wearable/connect", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mode: "disconnect" }),
      }).then((r) => r.json());
      applyState(st);
      bleStatus.textContent = "Disconnected.";
    };
  }

  scrubMockupPlaceholders(
    localStorage.getItem("endotwin_patient_name") || "Patient",
    localStorage.getItem("endotwin_patient_id") || "LOCAL"
  );
  mountWearableConnectPanel();
  mountCloudSyncPanel();
  mountPatientLoginGate();
  fetch("/api/state").then((r) => r.json()).then(applyState).catch(() => {});
  connectWS();
})();
