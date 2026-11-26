/**
 * ENDO-TWIN NEXUS — Clinical Multi-Domain Digital Twin Platform
 * Interactive Real-Time Client-Side Inference Simulator & Wave Engine
 * Author: Aviral Singh (Lead Researcher & Architect)
 */

document.addEventListener('DOMContentLoaded', () => {
  initWaveCanvas();
  initSimulator();
  initUltrasoundViewer();
  initFaqAccordion();
  initSmoothScroll();
  initActiveNavTabs();
});

/* ==========================================================================
   1. LIVE BIOSENSOR TELEMETRY WAVE CANVAS ($CP3 PROTOCOL VISUALIZER)
   ========================================================================== */

function initWaveCanvas() {
  const canvas = document.getElementById('heroWaveCanvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  let width = canvas.width;
  let height = canvas.height;

  function resizeCanvas() {
    const rect = canvas.getBoundingClientRect();
    if (rect.width > 0) {
      canvas.width = rect.width * window.devicePixelRatio;
      canvas.height = 120 * window.devicePixelRatio;
      ctx.scale(window.devicePixelRatio, window.devicePixelRatio);
      width = rect.width;
      height = 120;
    }
  }

  window.addEventListener('resize', resizeCanvas);
  resizeCanvas();

  let phase = 0;
  const points = [];
  const maxPoints = 250;
  // Smooth Catmull-Rom interpolation between raw samples for jitter-free rendering
  function catmullRom(p0, p1, p2, p3, t) {
    const t2 = t * t;
    const t3 = t2 * t;
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3);
  }

  function generateSignal(t) {
    // Physiological PPG + ECG-like composite waveform
    const baseSine = Math.sin(t * 0.04) * 8;
    const pulseCycle = t % 75;
    let pulse = 0;
    if (pulseCycle < 6) {
      pulse = -Math.sin(pulseCycle / 6 * Math.PI) * 12; // Q dip
    } else if (pulseCycle >= 6 && pulseCycle < 14) {
      pulse = Math.sin((pulseCycle - 6) / 8 * Math.PI) * 44; // R peak
    } else if (pulseCycle >= 14 && pulseCycle < 24) {
      pulse = -Math.sin((pulseCycle - 14) / 10 * Math.PI) * 16; // S dip
    } else if (pulseCycle >= 30 && pulseCycle < 50) {
      pulse = Math.sin((pulseCycle - 30) / 20 * Math.PI) * 14; // T wave
    }
    return height / 2 - baseSine - pulse;
  }

  function draw() {
    ctx.clearRect(0, 0, width, height);

    // Subtle grid lines
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.04)';
    ctx.lineWidth = 1;
    for (let x = 0; x < width; x += 35) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, height);
      ctx.stroke();
    }
    for (let y = 0; y < height; y += 25) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(width, y);
      ctx.stroke();
    }

    // Step waveform points
    points.push(generateSignal(phase));
    if (points.length > maxPoints) {
      points.shift();
    }
    phase += 1;

    const step = width / (maxPoints - 1);

    // Build smoothed samples (upsampled 2x for silky curves)
    const samples = [];
    const n = points.length;
    for (let i = 0; i < n; i++) {
      const p0 = points[(i - 1 + n) % n];
      const p1 = points[i];
      const p2 = points[(i + 1) % n];
      const p3 = points[(i + 2) % n];
      samples.push({ x: i * step, y: p1 });
      if (i < n - 1) {
        for (let s = 1; s <= 2; s++) {
          const frac = s / 3;
          samples.push({
            x: i * step + frac * step,
            y: catmullRom(p0, p1, p2, p3, frac)
          });
        }
      }
    }

    // Soft filled gradient under the curve
    const grad = ctx.createLinearGradient(0, 0, 0, height);
    grad.addColorStop(0, 'rgba(56, 189, 248, 0.35)');
    grad.addColorStop(1, 'rgba(56, 189, 248, 0.0)');
    ctx.beginPath();
    ctx.moveTo(samples[0].x, height);
    for (let i = 0; i < samples.length; i++) {
      const s = samples[i];
      if (i === 0) ctx.lineTo(s.x, s.y);
      else {
        const prev = samples[i - 1];
        const mx = (prev.x + s.x) / 2;
        ctx.lineTo(mx, prev.y);
        ctx.quadraticCurveTo(prev.x, prev.y, s.x, s.y);
      }
    }
    ctx.lineTo(samples[samples.length - 1].x, height);
    ctx.closePath();
    ctx.fillStyle = grad;
    ctx.fill();

    // Glowing Cyan PPG Trace (smooth)
    ctx.beginPath();
    ctx.lineWidth = 2.4;
    ctx.strokeStyle = '#38bdf8';
    ctx.shadowColor = '#0284c7';
    ctx.shadowBlur = 12;
    for (let i = 0; i < samples.length; i++) {
      const s = samples[i];
      if (i === 0) {
        ctx.moveTo(s.x, s.y);
      } else {
        const prev = samples[i - 1];
        const mx = (prev.x + s.x) / 2;
        ctx.quadraticCurveTo(prev.x, prev.y, mx, prev.y);
        ctx.quadraticCurveTo(s.x, s.y, s.x, s.y);
      }
    }
    ctx.stroke();
    ctx.shadowBlur = 0;

    // Leading Pulse Head
    const last = samples[samples.length - 1];
    ctx.beginPath();
    ctx.arc(last.x, last.y, 4.5, 0, Math.PI * 2);
    ctx.fillStyle = '#f43f5e';
    ctx.shadowColor = '#f43f5e';
    ctx.shadowBlur = 14;
    ctx.fill();
    ctx.shadowBlur = 0;

    requestAnimationFrame(draw);
  }

  draw();
}

/* ==========================================================================
   2. ULTRASOUND VIEWPORT CONTROLS
   ========================================================================== */

function initUltrasoundViewer() {
  const btnToggle = document.getElementById('btnToggleOverlay');
  const overlayGroup = document.getElementById('follicleContours');
  if (btnToggle && overlayGroup) {
    let visible = true;
    btnToggle.addEventListener('click', () => {
      visible = !visible;
      overlayGroup.style.display = visible ? 'inline' : 'none';
      btnToggle.textContent = visible ? 'Overlay: AI Bounding Contours' : 'Overlay: Off (Raw Acoustic Beam)';
      btnToggle.classList.toggle('active', visible);
    });
  }

  const btnReset = document.getElementById('btnResetView');
  const svg = document.getElementById('usSvg');
  if (btnReset && svg) {
    btnReset.addEventListener('click', () => {
      svg.style.transform = 'scale(1)';
    });
  }
}

/* ==========================================================================
   3. INTERACTIVE DIGITAL TWIN SIMULATOR & INFERENCE ENGINE
   ========================================================================== */

function initSimulator() {
  // Input elements
  const simAge = document.getElementById('simAge');
  const simBmi = document.getElementById('simBmi');
  const simGlucose = document.getElementById('simGlucose');
  const simBp = document.getElementById('simBp');
  const simHr = document.getElementById('simHr');
  const simHrv = document.getElementById('simHrv');
  const simTemp = document.getElementById('simTemp');
  const simCycleLen = document.getElementById('simCycleLen');

  // Value display spans
  const valAge = document.getElementById('valAge');
  const valBmi = document.getElementById('valBmi');
  const valGlucose = document.getElementById('valGlucose');
  const valBp = document.getElementById('valBp');
  const valHr = document.getElementById('valHr');
  const valHrv = document.getElementById('valHrv');
  const valTemp = document.getElementById('valTemp');
  const valCycleLen = document.getElementById('valCycleLen');

  // Regularity toggles
  const btnToggleIrreg = document.getElementById('btnToggleIrreg');
  const btnToggleReg = document.getElementById('btnToggleReg');
  const btnResetDefaults = document.getElementById('btnResetDefaults');

  // Outputs
  const simScorePct = document.getElementById('simScorePct');
  const simGaugeFill = document.getElementById('simGaugeFill');
  const simVerdictBadge = document.getElementById('simVerdictBadge');
  const simVerdictTitle = document.getElementById('simVerdictTitle');
  const simVerdictDesc = document.getElementById('simVerdictDesc');

  // Complication elements
  const compPctGlycemic = document.getElementById('compPctGlycemic');
  const barGlycemic = document.getElementById('barGlycemic');
  const compPctCardio = document.getElementById('compPctCardio');
  const barCardio = document.getElementById('barCardio');
  const compPctMetabolic = document.getElementById('compPctMetabolic');
  const barMetabolic = document.getElementById('barMetabolic');
  const compPctEndometrial = document.getElementById('compPctEndometrial');
  const barEndometrial = document.getElementById('barEndometrial');
  const compPctAutonomic = document.getElementById('compPctAutonomic');
  const barAutonomic = document.getElementById('barAutonomic');
  const simRecommendationText = document.getElementById('simRecommendationText');

  let isIrregular = 1;

  if (btnToggleIrreg && btnToggleReg) {
    btnToggleIrreg.addEventListener('click', () => {
      isIrregular = 1;
      btnToggleIrreg.classList.add('active');
      btnToggleReg.classList.remove('active');
      recalculate();
    });
    btnToggleReg.addEventListener('click', () => {
      isIrregular = 0;
      btnToggleReg.classList.add('active');
      btnToggleIrreg.classList.remove('active');
      recalculate();
    });
  }

  // Bind input listeners
  const inputs = [simAge, simBmi, simGlucose, simBp, simHr, simHrv, simTemp, simCycleLen];
  inputs.forEach(input => {
    if (input) {
      input.addEventListener('input', recalculate);
    }
  });

  if (btnResetDefaults) {
    btnResetDefaults.addEventListener('click', () => {
      simAge.value = 24;
      simBmi.value = 27.2;
      simGlucose.value = 104;
      simBp.value = 124;
      simHr.value = 78;
      simHrv.value = 32;
      simTemp.value = 34.2;
      simCycleLen.value = 42;
      isIrregular = 1;
      if (btnToggleIrreg) btnToggleIrreg.classList.add('active');
      if (btnToggleReg) btnToggleReg.classList.remove('active');
      recalculate();
    });
  }

  function recalculate() {
    const age = parseFloat(simAge.value);
    const bmi = parseFloat(simBmi.value);
    const glucose = parseFloat(simGlucose.value);
    const bp = parseFloat(simBp.value);
    const hr = parseFloat(simHr.value);
    const hrv = parseFloat(simHrv.value);
    const temp = parseFloat(simTemp.value);
    const cycleLen = parseFloat(simCycleLen.value);

    // Update labels
    if (valAge) valAge.textContent = `${age} yrs`;
    if (valBmi) valBmi.textContent = `${bmi.toFixed(1)} kg/m²`;
    if (valGlucose) valGlucose.textContent = `${glucose} mg/dL`;
    if (valBp) valBp.textContent = `${bp} mmHg`;
    if (valHr) valHr.textContent = `${hr} bpm`;
    if (valHrv) valHrv.textContent = `${hrv} ms`;
    if (valTemp) valTemp.textContent = `${temp.toFixed(1)} °C`;
    if (valCycleLen) valCycleLen.textContent = `${cycleLen} days`;

    // 1. Logistic scoring model mirroring trained Ensemble
    // z = intercept + w1*(bmi-22) + w2*(glucose-90) + w3*(bp-115) - w4*(hrv-45) + w5*(cycle-28) + w6*irreg
    let z = -3.8;
    z += 0.082 * (bmi - 22.0);
    z += 0.046 * (glucose - 90.0);
    z += 0.028 * (bp - 115.0);
    z -= 0.038 * (hrv - 45.0);
    z += 0.048 * (cycleLen - 28.0);
    z += isIrregular ? 1.75 : -0.85;

    // Sigmoid transformation
    const prob = 1 / (1 + Math.exp(-z));
    const pcosScore = Math.min(99, Math.max(8, Math.round(prob * 100)));

    // Update circular gauge
    if (simScorePct) simScorePct.textContent = `${pcosScore}%`;
    if (simGaugeFill) {
      // Circumference for r=68 is 2 * PI * 68 = 427.25
      const offset = (1 - pcosScore / 100) * 427.25;
      simGaugeFill.style.strokeDashoffset = offset;
    }

    // Verdict Badge & Description
    if (simVerdictBadge && simVerdictTitle && simVerdictDesc) {
      if (pcosScore >= 68) {
        simVerdictBadge.className = 'verdict-pill status-elevated';
        simVerdictBadge.textContent = 'HIGH PROBABILITY PCOS PHENOTYPE';
        simVerdictTitle.textContent = isIrregular ? 'Oligomenorrheic Hyperandrogenic Pattern' : 'Metabolic Endocrine Anovulatory Cluster';
        simVerdictDesc.textContent = `Simulation indicates a high likelihood of Rotterdam Phenotype A or B criteria, characterized by cycle interval extension (${cycleLen}d), reduced autonomic parasympathetic tone (${hrv}ms), and insulin-mediated metabolic resistance.`;
      } else if (pcosScore >= 42) {
        simVerdictBadge.className = 'verdict-pill status-moderate';
        simVerdictBadge.textContent = 'MODERATE / SUBCLINICAL RISK';
        simVerdictTitle.textContent = 'Borderline Infradian Regulatory Strain';
        simVerdictDesc.textContent = 'Early neuroendocrine markers detected. Elevated BMI or mild fasting dysglycemia are contributing to subtle ovulatory delays.';
      } else {
        simVerdictBadge.className = 'verdict-pill status-normal';
        simVerdictBadge.textContent = 'PHYSIOLOGICAL HOMEOSTASIS';
        simVerdictTitle.textContent = 'Normal Ovulatory Rhythm Baseline';
        simVerdictDesc.textContent = 'Biomarkers align with regular menstrual homeostasis. Robust vagal HRV parasympathetic tone and stable glycemic fasting parameters.';
      }
    }

    // 2. Multi-Domain Complication Risk Calculations
    // Domain A: Glycemic (glucose, bmi, age)
    let glyScore = (glucose - 80) * 1.05 + (bmi - 22) * 1.6 + (age > 30 ? 6 : 0);
    glyScore = Math.min(98, Math.max(10, Math.round(glyScore)));

    // Domain B: Cardio (bp, hr, hrv)
    let cardScore = (bp - 110) * 1.25 + (hr - 68) * 0.7 - (hrv - 45) * 0.5;
    cardScore = Math.min(98, Math.max(12, Math.round(cardScore)));

    // Domain C: Metabolic Adiposity (bmi, glucose)
    let metScore = (bmi - 20) * 3.4 + (glucose - 90) * 0.45;
    metScore = Math.min(99, Math.max(10, Math.round(metScore)));

    // Domain D: Endometrial (cycle length, irregularity)
    let endoScore = (cycleLen - 28) * 1.35 + (isIrregular ? 35 : 5);
    endoScore = Math.min(99, Math.max(8, Math.round(endoScore)));

    // Domain E: Autonomic (hrv, hr, skin temp)
    let autoScore = (80 - hrv) * 1.1 + (hr - 70) * 0.8 + (temp > 35.0 ? 8 : 0);
    autoScore = Math.min(96, Math.max(14, Math.round(autoScore)));

    // Update Progress Bars
    updateBar(compPctGlycemic, barGlycemic, glyScore);
    updateBar(compPctCardio, barCardio, cardScore);
    updateBar(compPctMetabolic, barMetabolic, metScore);
    updateBar(compPctEndometrial, barEndometrial, endoScore);
    updateBar(compPctAutonomic, barAutonomic, autoScore);

    // Update Recommendations
    if (simRecommendationText) {
      if (glyScore > 65 && endoScore > 65) {
        simRecommendationText.textContent = `Prioritize 75g 2-hour Oral Glucose Tolerance Test (OGTT), pelvic ultrasound follicle survey, and anovulation-targeted inositol/metformin therapy review.`;
      } else if (cardScore > 60 || autoScore > 65) {
        simRecommendationText.textContent = `Schedule 24-hour ambulatory blood pressure monitoring (ABPM) and nocturnal sleep-disordered breathing evaluation to address autonomic vagal withdrawal.`;
      } else if (pcosScore > 60) {
        simRecommendationText.textContent = `Comprehensive fasting hormone panel recommended (Total Testosterone, DHEA-S, SHBG, AMH, LH/FSH) along with continuous basal body temperature tracking.`;
      } else {
        simRecommendationText.textContent = `Continue routine longitudinal lifestyle surveillance. Maintain balanced macronutrient intake and regular sleep-wake circadian rhythm.`;
      }
    }
  }

  function updateBar(labelEl, barEl, score) {
    if (labelEl) labelEl.textContent = `${score}%`;
    if (barEl) barEl.style.width = `${score}%`;
  }

  // Run initial calculation
  recalculate();
}

/* ==========================================================================
   4. FAQ ACCORDION INTERACTIVITY
   ========================================================================== */

function initFaqAccordion() {
  const faqItems = document.querySelectorAll('.faq-item');
  faqItems.forEach(item => {
    const question = item.querySelector('.faq-question');
    if (question) {
      question.addEventListener('click', () => {
        const isOpen = item.classList.contains('active');
        // Close others
        faqItems.forEach(other => other.classList.remove('active'));
        if (!isOpen) {
          item.classList.add('active');
        }
      });
    }
  });
}

/* ==========================================================================
    5. SMOOTH SCROLLING & ACTIVE NAV TABS
    ========================================================================== */

function initSmoothScroll() {
  document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function(e) {
      const targetId = this.getAttribute('href');
      if (targetId === '#') return;
      const target = document.querySelector(targetId);
      if (target) {
        e.preventDefault();
        target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    });
  });
}

function initActiveNavTabs() {
  const tabs = Array.from(document.querySelectorAll('.nav-tab'));
  if (!tabs.length) return;

  // Resolve section targets (overview -> hero)
  const sections = tabs.map(tab => {
    let id = tab.getAttribute('data-section');
    let el = document.getElementById(id);
    if (!el && id === 'overview') el = document.getElementById('hero');
    return { tab, el };
  }).filter(s => s.el);

  if (!sections.length) return;

  const spy = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        const match = sections.find(s => s.el === entry.target);
        if (match) {
          tabs.forEach(t => t.classList.remove('active'));
          match.tab.classList.add('active');
        }
      }
    });
  }, { rootMargin: '-45% 0px -50% 0px', threshold: 0 });

  sections.forEach(s => spy.observe(s.el));
}
