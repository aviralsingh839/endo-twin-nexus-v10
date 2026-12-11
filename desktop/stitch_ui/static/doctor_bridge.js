/**
 * ENDO-TWIN NEXUS — Doctor Clinical Workstation Live Bridge (Zero Fake Data + Real Doctor Login)
 * Scrubs hardcoded fake doctor/patient names, enforces Doctor Sign-In (Cloud Sync or Local),
 * renders ONLY real linked Cloud + Local patients, and opens Patient Profile on click.
 */
(function () {
  "use strict";

  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  const wsUrl = `${proto}//${window.location.host}/ws/telemetry`;
  let ws = null;
  let reconnectTimer = null;
  let realPatients = [];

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

  function scrubFakeDoctorMockup(doctorName, patientCount) {
    const doc = doctorName || "Clinician";
    replaceTextNodes(document.body, [
      [/Dr\.\s*Ananya Verma,\s*MD/gi, doc],
      [/Dr\.\s*A\.\s*Verma,\s*MD/gi, doc],
      [/Dr\.\s*A\.\s*Verma/gi, doc],
      [/18 ACTIVE SUBJECTS/gi, `${patientCount} ACTIVE SUBJECTS`],
      [/\(18 Active Subjects\)/gi, `(${patientCount} Active Subjects)`],
      [/#NX-8821\s*Priya Sharma\s*\(26F\)/gi, "No patient selected"],
      [/Priya Sharma/gi, "Unselected Patient"],
    ]);
  }

  function showDoctorToast(message, isError = false) {
    let el = document.getElementById("nexus-doc-toast");
    if (!el) {
      el = document.createElement("div");
      el.id = "nexus-doc-toast";
      el.style.cssText =
        "position:fixed;bottom:22px;right:22px;z-index:9999;padding:10px 16px;border-radius:10px;" +
        "font-family:'Space Grotesk',Inter,sans-serif;font-size:12px;font-weight:700;" +
        "transition:opacity 0.25s ease;pointer-events:none;box-shadow:0 8px 24px rgba(0,0,0,0.45);";
      document.body.appendChild(el);
    }
    el.style.background = isError ? "#482532" : "#1C182B";
    el.style.color = isError ? "#EF737F" : "#B8A1F5";
    el.style.border = isError ? "1px solid #EF737F" : "1px solid rgba(184,161,245,0.45)";
    el.textContent = message;
    el.style.opacity = "1";
    clearTimeout(el._t);
    el._t = setTimeout(() => { el.style.opacity = "0"; }, 3200);
  }

  function renderRealRoster(patients) {
    realPatients = patients || [];
    const docName = localStorage.getItem("endotwin_doctor_name") || "Clinician";
    scrubFakeDoctorMockup(docName, realPatients.length);

    const tbody = document.querySelector("#tab-patient-roster tbody");
    if (!tbody) return;
    tbody.innerHTML = "";

    if (!realPatients.length) {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td colspan="7" class="p-6 text-center text-on-surface-variant text-xs">No real patients linked yet. Sign in to Doctor Cloud Sync or create a local patient profile.</td>`;
      tbody.appendChild(tr);
      return;
    }

    realPatients.forEach((p) => {
      const pid = p.patient_id || p.id || "PT-001";
      const pname = p.display_name || p.name || pid;
      const branch = p.branch || "pcos";
      const src = p.source || "cloud";
      const tr = document.createElement("tr");
      tr.className = "patient-row hover:bg-surface-container-high/50 transition-colors cursor-pointer border-b border-outline-variant/20";
      tr.innerHTML = `
        <td class="px-4 py-3 font-mono text-xs text-primary font-bold">#${pid}</td>
        <td class="px-4 py-3 text-xs text-on-surface font-semibold">${pname}</td>
        <td class="px-4 py-3 text-xs text-secondary uppercase font-bold">${branch}</td>
        <td class="px-4 py-3 text-xs text-on-surface-variant">${p.age || "--"} yrs · BMI ${p.bmi || "--"}</td>
        <td class="px-4 py-3 text-xs text-on-surface-variant uppercase">${src}</td>
        <td class="px-4 py-3 text-right">
          <button type="button" class="px-3 py-1 rounded bg-primary-container text-on-primary-container text-xs font-bold">Open Record</button>
        </td>
      `;
      tr.addEventListener("click", () => window.selectPatient(pid, pname, branch));
      tbody.appendChild(tr);
    });
  }

  function updatePatientViews(id, name, branch, backendState) {
    const cleanId = String(id || "").replace(/^#/, "");
    const displayName = name || (backendState && backendState.patient && backendState.patient.name) || cleanId;
    const displayBranch = branch || (backendState && backendState.branch && backendState.branch.display_name) || "Endocrine Twin";

    const headerTitle = document.getElementById("headerActiveSubject");
    if (headerTitle) headerTitle.textContent = `#${cleanId} ${displayName}`;

    const profileTab = document.getElementById("tab-patient-profile");
    if (profileTab) {
      let banner = document.getElementById("active-patient-context-banner");
      if (!banner) {
        banner = document.createElement("div");
        banner.id = "active-patient-context-banner";
        banner.className = "mb-4 p-4 rounded-xl bg-surface-container-lowest border border-primary/40 flex flex-wrap items-center justify-between gap-3";
        profileTab.prepend(banner);
      }
      const p = (backendState && backendState.patient) || {};
      const hw = (backendState && backendState.hardware) || {};
      banner.innerHTML = `
        <div>
          <div class="text-[10px] font-bold uppercase tracking-wider text-primary">ACTIVE PATIENT CONTEXT · ISOLATED RECORD</div>
          <div class="text-lg font-bold text-on-surface">#${cleanId} — ${displayName}</div>
          <div class="text-xs text-on-surface-variant">Branch: <span class="text-secondary font-semibold">${displayBranch}</span> · Age: ${p.age || "--"} · BMI: ${p.bmi || "--"} · Cycle Day: ${p.cycle_day || "--"}/${p.cycle_length || 28} · Stream: ${hw.provenance || "LOCAL"}</div>
        </div>
        <div class="flex gap-2">
          <button type="button" onclick="window.downloadFhirJson()" class="px-3 py-1.5 rounded-lg bg-primary-container text-on-primary-container text-xs font-bold">Export FHIR R4</button>
          <button type="button" onclick="window.location.href='/api/export/dossier'" class="px-3 py-1.5 rounded-lg bg-surface-container-high text-primary border border-primary/30 text-xs font-bold">SHA-256 Dossier</button>
        </div>
      `;
    }
  }

  window.downloadFhirJson = function () {
    showDoctorToast("Exporting HL7 FHIR R4 Bundle...");
    window.location.href = "/api/export/fhir";
  };

  window.selectPatient = async function (patientId, name, branch) {
    const cleanId = String(patientId || "").replace(/^#/, "");
    let backendState = null;
    try {
      const res = await fetch("/api/doctor/select", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ patient_id: cleanId, name: name || "", branch: branch || "" }),
      });
      backendState = await res.json();
    } catch (_) {}

    updatePatientViews(cleanId, name, branch, backendState);

    if (typeof window.switchTab === "function") {
      try { window.switchTab("patient-profile"); } catch (_) {}
    } else {
      document.querySelectorAll("[id^='tab-']").forEach((el) => el.classList.add("hidden"));
      const prof = document.getElementById("tab-patient-profile");
      if (prof) prof.classList.remove("hidden");
    }
    showDoctorToast(`Opened patient #${cleanId} ${name || ""}`);
  };

  async function loadLocalAndCloudPatients(cloudPatients = []) {
    let localPts = [];
    try {
      const r = await fetch("/api/doctor/roster").then((x) => x.json());
      localPts = r.patients || [];
    } catch (_) {}
    const merged = [...cloudPatients.map((p) => ({ ...p, source: "cloud_mobile" })), ...localPts];
    renderRealRoster(merged);
  }

  function mountDoctorLoginGate() {
    if (localStorage.getItem("endotwin_doctor_logged_in") === "1") {
      loadLocalAndCloudPatients([]);
      return;
    }
    const overlay = document.createElement("div");
    overlay.id = "doctor-login-gate";
    overlay.style.cssText =
      "position:fixed;inset:0;z-index:99999;background:rgba(21,18,32,0.96);" +
      "display:flex;align-items:center;justify-content:center;padding:20px;";
    overlay.innerHTML = `
      <div style="width:100%;max-width:440px;background:#1C182B;border:1px solid rgba(184,161,245,0.35);border-radius:14px;padding:24px;color:#F2EDF8;font-family:'Space Grotesk',Inter,sans-serif;">
        <div style="font-size:10px;font-weight:800;letter-spacing:1.2px;color:#B8A1F5;margin-bottom:4px;">ENDO-TWIN NEXUS · DOCTOR CLINICAL WORKSTATION</div>
        <h2 style="font-size:20px;font-weight:800;margin:0 0 6px 0;">Clinician Sign In</h2>
        <p style="font-size:12px;color:#A49BB8;margin:0 0 16px 0;">Log in to your Doctor Cloud Sync account to load your real linked patients, or continue offline with local clinic records.</p>
        <div style="display:flex;flex-direction:column;gap:10px;">
          <input id="dl-url" value="https://endo-twin-nexus-v10.onrender.com" style="background:#151220;border:1px solid #30283F;border-radius:8px;padding:10px;color:#F2EDF8;font-size:12px;" placeholder="Cloud Server URL"/>
          <input id="dl-user" style="background:#151220;border:1px solid #30283F;border-radius:8px;padding:10px;color:#F2EDF8;font-size:12px;" placeholder="Doctor Username (or Display Name for local)"/>
          <input id="dl-pass" type="password" style="background:#151220;border:1px solid #30283F;border-radius:8px;padding:10px;color:#F2EDF8;font-size:12px;" placeholder="Password"/>
          <div style="display:flex;gap:8px;margin-top:4px;">
            <button id="dl-cloud-in" type="button" style="flex:1;background:#B8A1F5;color:#0D0B14;border:none;border-radius:8px;padding:10px;font-weight:800;font-size:12px;cursor:pointer;">Doctor Cloud Login</button>
            <button id="dl-cloud-reg" type="button" style="flex:1;background:#1C182B;color:#B8A1F5;border:1px solid rgba(184,161,245,0.35);border-radius:8px;padding:10px;font-weight:800;font-size:12px;cursor:pointer;">Register Doctor</button>
          </div>
          <button id="dl-local" type="button" style="background:#1C182B;color:#6DD6A0;border:1px solid rgba(109,214,160,0.35);border-radius:8px;padding:10px;font-weight:700;font-size:12px;cursor:pointer;">Continue Offline (Local Clinic)</button>
          <div id="dl-status" style="font-size:11px;color:#F2C078;min-height:16px;"></div>
        </div>
      </div>
    `;
    document.body.appendChild(overlay);

    async function doDocCloud(isRegister) {
      const server_url = document.getElementById("dl-url").value.trim();
      const username = document.getElementById("dl-user").value.trim();
      const password = document.getElementById("dl-pass").value;
      const st = document.getElementById("dl-status");
      if (!username || !password) {
        st.textContent = "Enter doctor username and password.";
        return;
      }
      st.textContent = isRegister ? "Registering doctor account..." : "Signing into Doctor Cloud...";
      try {
        const res = await fetch("/api/doctor/cloud_login", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ server_url, username, password, register: isRegister, display_name: username }),
        }).then((r) => r.json());
        if (res.ok) {
          const docName = (res.user && res.user.display_name) || username;
          localStorage.setItem("endotwin_doctor_logged_in", "1");
          localStorage.setItem("endotwin_doctor_name", docName);
          overlay.remove();
          await loadLocalAndCloudPatients(res.patients || []);
          showDoctorToast(`Signed in as ${docName} (${(res.patients || []).length} cloud patients)`);
        } else {
          st.textContent = res.error || "Doctor login failed.";
        }
      } catch (e) {
        st.textContent = `Offline / unreachable: ${e}`;
      }
    }

    document.getElementById("dl-cloud-in").onclick = () => doDocCloud(false);
    document.getElementById("dl-cloud-reg").onclick = () => doDocCloud(true);
    document.getElementById("dl-local").onclick = async () => {
      const docName = document.getElementById("dl-user").value.trim() || "Clinician";
      localStorage.setItem("endotwin_doctor_logged_in", "1");
      localStorage.setItem("endotwin_doctor_name", docName);
      overlay.remove();
      await loadLocalAndCloudPatients([]);
      showDoctorToast(`Signed in offline as ${docName}`);
    };
  }

  function connectWS() {
    try {
      ws = new WebSocket(wsUrl);
      ws.onmessage = () => {};
      ws.onclose = () => { clearTimeout(reconnectTimer); reconnectTimer = setTimeout(connectWS, 2000); };
      ws.onerror = () => { try { ws.close(); } catch (_) {} };
    } catch (_) {}
  }

  scrubFakeDoctorMockup(localStorage.getItem("endotwin_doctor_name") || "Clinician", 0);
  mountDoctorLoginGate();
  connectWS();
})();
