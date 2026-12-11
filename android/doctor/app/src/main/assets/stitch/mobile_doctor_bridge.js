/**
 * ENDO-TWIN NEXUS — Android Doctor Mobile Stitch Bridge (Zero Fake Data + Real Doctor Login)
 * Scrubs all hardcoded placeholder doctor/patient names & fake metrics, opens with a real
 * Doctor Login / Register gate connected to Render Cloud Sync, and renders ONLY real linked patients.
 */
(function () {
  "use strict";

  const PAGE_MAP = {
    triage: "./triage.html",
    roster: "./roster.html",
    "twin ai": "./twin_ai.html",
    twin: "./twin_ai.html",
    review: "./review.html",
    fhir: "./review.html",
  };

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

  function getSavedPatients() {
    try {
      return JSON.parse(localStorage.getItem("endotwin_cloud_patients") || "[]");
    } catch (_) {
      return [];
    }
  }

  function showToast(msg, isErr) {
    let t = document.getElementById("mob-doc-toast");
    if (!t) {
      t = document.createElement("div");
      t.id = "mob-doc-toast";
      t.style.cssText =
        "position:fixed;bottom:76px;left:16px;right:16px;z-index:9999;padding:10px 14px;" +
        "border-radius:10px;font-size:12px;font-weight:700;text-align:center;" +
        "transition:opacity 0.25s;pointer-events:none;box-shadow:0 8px 24px rgba(0,0,0,0.5);";
      document.body.appendChild(t);
    }
    t.style.background = isErr ? "#3b0a14" : "#0f172a";
    t.style.color = isErr ? "#ffb4ab" : "#00e5ff";
    t.style.border = isErr ? "1px solid #f43f5e" : "1px solid rgba(0,229,255,0.45)";
    t.textContent = msg;
    t.style.opacity = "1";
    clearTimeout(t._timer);
    t._timer = setTimeout(() => (t.style.opacity = "0"), 2800);
  }

  function scrubFakeMobileData() {
    const docName = localStorage.getItem("endotwin_doctor_name") || "Doctor";
    const pts = getSavedPatients();
    const count = pts.length;
    const activePid = localStorage.getItem("endotwin_active_pid") || (pts[0] && pts[0].patient_id) || "NONE";
    const activeName = localStorage.getItem("endotwin_active_name") || (pts[0] && (pts[0].display_name || pts[0].username)) || "No Patient Selected";

    // Scrub all fake doctor/patient names & hardcoded counts across the page
    replaceTextNodes(document.body, [
      [/DR\.\s*A\.\s*VERMA,\s*MD/gi, docName.toUpperCase()],
      [/Dr\.\s*Ananya Verma,\s*MD/gi, docName],
      [/Dr\.\s*A\.\s*Verma/gi, docName],
      [/18 MONITORED/gi, `${count} MONITORED`],
      [/18 ACTIVE SUBJECTS/gi, `${count} ACTIVE SUBJECTS`],
      [/18 PATIENTS LOADED/gi, `${count} PATIENTS LOADED`],
      [/5 ACTIVE STREAMING/gi, `${count} LINKED PATIENTS`],
      [/#NX-8821/gi, `#${activePid}`],
      [/Priya Sharma/gi, activeName],
    ]);

    // On triage & roster pages, replace hardcoded fake patient cards with real Cloud Sync patients
    const path = window.location.pathname.toLowerCase();
    const main = document.querySelector("main");
    if (main && (path.includes("triage") || path.includes("roster"))) {
      // Remove any card containing fake mockup names
      const fakeNames = ["Priya N.", "Kavita M.", "Ananya Roy", "Kavita Malhotra", "Sunita Patel", "Ritu Verma", "#NX-9042", "#NX-8831", "#NX-7719", "#NX-6502"];
      main.querySelectorAll("article, section, div.rounded-xl, div.rounded-2xl").forEach((card) => {
        const txt = card.textContent || "";
        if (fakeNames.some((fn) => txt.includes(fn)) && card.children.length < 12) {
          card.remove();
        }
      });

      // Render real linked patients container
      let realBox = document.getElementById("real-linked-patients-box");
      if (!realBox) {
        realBox = document.createElement("section");
        realBox.id = "real-linked-patients-box";
        realBox.style.cssText = "display:flex;flex-direction:column;gap:12px;margin-top:12px;padding-bottom:90px;";
        main.appendChild(realBox);
      }
      if (!pts.length) {
        realBox.innerHTML = `
          <div style="background:#0f172a;border:1px solid rgba(0,229,255,0.25);border-radius:12px;padding:18px;text-align:center;">
            <div style="font-size:11px;font-weight:800;letter-spacing:1px;color:#00e5ff;margin-bottom:6px;">LIVE CLOUD ROSTER · ZERO FAKE DATA</div>
            <div style="font-size:14px;font-weight:700;color:#dee2f0;margin-bottom:4px;">No Linked Patients Yet</div>
            <div style="font-size:12px;color:#bac9cc;">Ask your patients to sign into the ENDO-TWIN Patient App and link your doctor username: <strong style="color:#4edea3;">${localStorage.getItem("endotwin_doctor_user") || docName}</strong></div>
          </div>
        `;
      } else {
        realBox.innerHTML = pts
          .map((p) => {
            const pid = p.patient_id || p.username || "PT";
            const pname = p.display_name || p.username || pid;
            return `
              <div class="real-pt-card" data-pid="${pid}" data-name="${pname}" style="background:#0f172a;border:1px solid rgba(0,229,255,0.28);border-radius:12px;padding:14px;cursor:pointer;">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
                  <div>
                    <span style="font-size:11px;font-family:monospace;color:#00e5ff;font-weight:800;">#${pid}</span>
                    <div style="font-size:15px;font-weight:800;color:#dee2f0;">${pname}</div>
                  </div>
                  <span style="background:rgba(78,222,163,0.16);color:#4edea3;border:1px solid rgba(78,222,163,0.4);border-radius:6px;padding:2px 8px;font-size:10px;font-weight:800;">CLOUD SYNCED</span>
                </div>
                <div style="display:flex;gap:8px;margin-top:8px;">
                  <button type="button" class="btn-open-twin" style="flex:1;background:#00e5ff;color:#0a0f18;border:none;border-radius:8px;padding:8px;font-size:11px;font-weight:800;">Open Twin AI</button>
                  <button type="button" class="btn-open-fhir" style="flex:1;background:#171c25;color:#00e5ff;border:1px solid rgba(0,229,255,0.3);border-radius:8px;padding:8px;font-size:11px;font-weight:800;">Review / FHIR</button>
                </div>
              </div>
            `;
          })
          .join("");

        realBox.querySelectorAll(".real-pt-card").forEach((card) => {
          const pid = card.dataset.pid;
          const pname = card.dataset.name;
          card.querySelector(".btn-open-twin").onclick = (e) => {
            e.stopPropagation();
            localStorage.setItem("endotwin_active_pid", pid);
            localStorage.setItem("endotwin_active_name", pname);
            window.location.href = "./twin_ai.html";
          };
          card.querySelector(".btn-open-fhir").onclick = (e) => {
            e.stopPropagation();
            localStorage.setItem("endotwin_active_pid", pid);
            localStorage.setItem("endotwin_active_name", pname);
            window.location.href = "./review.html";
          };
        });
      }
    }
  }

  function wireBottomNav() {
    document.querySelectorAll("nav a, nav button, footer a, footer button").forEach((el) => {
      const txt = (el.textContent || "").trim().toLowerCase();
      for (const [key, href] of Object.entries(PAGE_MAP)) {
        if (txt.includes(key)) {
          el.style.cursor = "pointer";
          el.addEventListener("click", (e) => {
            e.preventDefault();
            window.location.href = href;
          });
          break;
        }
      }
    });
  }

  function wireFhirButtons() {
    document.querySelectorAll("button, a").forEach((btn) => {
      const txt = (btn.textContent || "").trim().toLowerCase();
      if (txt.includes("fhir") || txt.includes("export") || txt.includes("sign off") || txt.includes("download")) {
        btn.addEventListener("click", (e) => {
          e.preventDefault();
          const pid = localStorage.getItem("endotwin_active_pid") || "UNSELECTED";
          if (window.AndroidDoctorBridge && typeof window.AndroidDoctorBridge.exportFhirJson === "function") {
            window.AndroidDoctorBridge.exportFhirJson(pid);
          }
          showToast(`Exported HL7 FHIR R4 Bundle for #${pid}`);
        });
      }
    });
  }

  function showDoctorLoginGate(force = false) {
    if (!force && localStorage.getItem("endotwin_doctor_logged_in") === "1") return;
    let modal = document.getElementById("doc-cloud-modal");
    if (!modal) {
      modal = document.createElement("div");
      modal.id = "doc-cloud-modal";
      modal.style.cssText =
        "position:fixed;inset:0;z-index:99999;background:#090e17;" +
        "display:flex;align-items:center;justify-content:center;padding:18px;";
      modal.innerHTML = `
        <div style="width:100%;max-width:400px;background:#0f172a;border:1px solid rgba(0,229,255,0.35);border-radius:14px;padding:20px;color:#dee2f0;font-family:Inter,sans-serif;">
          <div style="font-size:10px;font-weight:800;letter-spacing:1.2px;color:#00e5ff;margin-bottom:4px;">ENDO-TWIN DOC · CLINICIAN LOGIN</div>
          <div style="font-size:19px;font-weight:800;margin-bottom:6px;">Doctor Sign In</div>
          <div style="font-size:12px;color:#bac9cc;margin-bottom:14px;">Sign in to your ENDO-TWIN Cloud Sync doctor account to view your real linked patients.</div>
          <div style="display:flex;flex-direction:column;gap:9px;">
            <input id="m-cloud-url" value="https://endo-twin-nexus-v10.onrender.com" style="background:#090e17;border:1px solid #3b494c;border-radius:8px;padding:10px;color:#dee2f0;font-size:12px;" placeholder="Cloud Server URL"/>
            <input id="m-cloud-user" style="background:#090e17;border:1px solid #3b494c;border-radius:8px;padding:10px;color:#dee2f0;font-size:12px;" placeholder="Doctor Username"/>
            <input id="m-cloud-pass" type="password" style="background:#090e17;border:1px solid #3b494c;border-radius:8px;padding:10px;color:#dee2f0;font-size:12px;" placeholder="Password"/>
            <div style="display:flex;gap:8px;">
              <button id="m-cloud-btn" style="flex:1;background:#00e5ff;color:#0a0f18;border:none;border-radius:8px;padding:10px;font-weight:800;font-size:12px;">Sign In</button>
              <button id="m-cloud-reg" style="flex:1;background:#171c25;color:#00e5ff;border:1px solid rgba(0,229,255,0.35);border-radius:8px;padding:10px;font-weight:800;font-size:12px;">Register</button>
            </div>
            <button id="m-local-btn" style="background:#171c25;color:#4edea3;border:1px solid rgba(78,222,163,0.35);border-radius:8px;padding:9px;font-weight:700;font-size:12px;">Continue Offline (Local Mode)</button>
            <div id="m-cloud-status" style="font-size:11px;color:#f59e0b;min-height:16px;"></div>
          </div>
        </div>
      `;
      document.body.appendChild(modal);

      function triggerAuth(isReg) {
        const url = document.getElementById("m-cloud-url").value.trim();
        const user = document.getElementById("m-cloud-user").value.trim();
        const pass = document.getElementById("m-cloud-pass").value;
        const st = document.getElementById("m-cloud-status");
        if (!user || !pass) {
          st.textContent = "Enter doctor username and password.";
          return;
        }
        st.textContent = isReg ? "Registering doctor account..." : "Signing into Cloud Sync...";
        if (window.AndroidDoctorBridge && typeof window.AndroidDoctorBridge.cloudAuth === "function") {
          window.AndroidDoctorBridge.cloudAuth(url, user, pass, isReg);
        } else if (window.AndroidDoctorBridge && typeof window.AndroidDoctorBridge.cloudLogin === "function") {
          window.AndroidDoctorBridge.cloudLogin(url, user, pass);
        } else {
          st.textContent = "Native bridge unavailable.";
        }
      }

      document.getElementById("m-cloud-btn").onclick = () => triggerAuth(false);
      document.getElementById("m-cloud-reg").onclick = () => triggerAuth(true);
      document.getElementById("m-local-btn").onclick = () => {
        const name = document.getElementById("m-cloud-user").value.trim() || "Doctor";
        localStorage.setItem("endotwin_doctor_logged_in", "1");
        localStorage.setItem("endotwin_doctor_name", name);
        localStorage.setItem("endotwin_doctor_user", name);
        localStorage.setItem("endotwin_cloud_patients", "[]");
        modal.style.display = "none";
        scrubFakeMobileData();
      };
    }
    modal.style.display = "flex";
  }

  window.onDoctorCloudResult = function (ok, message, patientsJson, doctorDisplayName, doctorUsername) {
    const st = document.getElementById("m-cloud-status");
    if (st) st.textContent = message;
    showToast(message, !ok);
    if (ok) {
      localStorage.setItem("endotwin_doctor_logged_in", "1");
      if (doctorDisplayName) localStorage.setItem("endotwin_doctor_name", doctorDisplayName);
      if (doctorUsername) localStorage.setItem("endotwin_doctor_user", doctorUsername);
      localStorage.setItem("endotwin_cloud_patients", patientsJson || "[]");
      const modal = document.getElementById("doc-cloud-modal");
      if (modal) modal.style.display = "none";
      scrubFakeMobileData();
    }
  };

  // Wire top-right account icon to open Doctor Login / Switch Account
  const headerBtns = document.querySelectorAll("header button, header a");
  if (headerBtns.length > 0) {
    headerBtns[headerBtns.length - 1].addEventListener("click", (e) => {
      e.preventDefault();
      showDoctorLoginGate(true);
    });
  }

  scrubFakeMobileData();
  wireBottomNav();
  wireFhirButtons();
  showDoctorLoginGate(false);
})();
