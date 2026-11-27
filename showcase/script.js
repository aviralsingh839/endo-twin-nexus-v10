/* ==========================================================================
   ENDO-TWIN NEXUS — Upgraded Showcase Interactions (Vanilla JS, zero deps)
   ========================================================================== */
(() => {
  'use strict';
  const doc = document.documentElement;
  doc.classList.add('js');
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const finePointer = matchMedia('(pointer: fine)').matches;
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const lerp = (a, b, t) => a + (b - a) * t;

  /* ---------------------------------------------------------------- POP TEXT */
  function buildPop(el) {
    const raw = el.dataset.text || el.textContent.trim();
    const lines = raw.split('|');
    const from = el.dataset.from || 'alternate';
    el.setAttribute('aria-label', lines.join(' '));
    el.textContent = '';
    const rot = [-12, -9, -6, -3, 0, 3, 6, 9, 12];
    let r = 0;
    lines.forEach((line, li) => {
      const dir = from === 'alternate' ? (li % 2 ? 'right' : 'left') : from;
      const lineEl = document.createElement('span');
      lineEl.className = 'pop-line';
      lineEl.dataset.dir = dir;
      const n = [...line].length;
      line.split(' ').forEach((word, wi, words) => {
        const w = document.createElement('span');
        w.className = 'pop-word';
        const offset = words.slice(0, wi).join(' ').length + (wi ? 1 : 0);
        [...word].forEach((ch, ci) => {
          const idx = offset + ci;
          const s = document.createElement('span');
          s.className = 'pop-letter';
          s.setAttribute('aria-hidden', 'true');
          s.textContent = ch;
          const order = dir === 'right' ? n - 1 - idx : idx;
          s.style.setProperty('--i', order + li * 3);
          s.style.setProperty('--r', rot[r++ % rot.length] + 'deg');
          if (/[.?!]/.test(ch) && idx === n - 1) s.classList.add('pop-accent');
          w.appendChild(s);
        });
        lineEl.appendChild(w);
        if (wi < words.length - 1) lineEl.appendChild(document.createTextNode(' '));
      });
      el.appendChild(lineEl);
      if (li < lines.length - 1) {
        el.appendChild(document.createTextNode(' '));
        el.appendChild(document.createElement('br'));
      }
    });
    if (!reduced) el.classList.add('pop-armed');
  }
  const popEls = $$('[data-pop]');
  popEls.forEach(buildPop);

  function playPop(el) {
    if (!el || !el.classList.contains('pop-armed') || el.classList.contains('is-in')) return;
    requestAnimationFrame(() => {
      el.classList.add('is-in');
      const count = $$('.pop-letter', el).length;
      const delay = parseFloat(getComputedStyle(el).getPropertyValue('--delay')) || 0;
      setTimeout(() => el.classList.add('is-done'), delay + count * 38 + 950);
    });
  }
  const introPending = () => doc.dataset.intro === 'playing';
  const popIO = new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (!e.isIntersecting) return;
      if (e.target.id === 'hero-title' && introPending()) return;
      playPop(e.target);
      popIO.unobserve(e.target);
    });
  }, { threshold: 0.25 });
  popEls.forEach((el) => popIO.observe(el));

  // Cursor proximity wave on headings
  if (finePointer && !reduced) {
    let mx = -9999, my = -9999, raf = 0;
    addEventListener('pointermove', (e) => {
      mx = e.clientX; my = e.clientY;
      if (!raf) raf = requestAnimationFrame(updateProx);
    }, { passive: true });
    function updateProx() {
      raf = 0;
      popEls.forEach((el) => {
        if (!el.classList.contains('is-done') && el.classList.contains('pop-armed')) return;
        const box = el.getBoundingClientRect();
        if (box.bottom < 0 || box.top > innerHeight || my < box.top - 140 || my > box.bottom + 140) {
          if (el._prox) {
            $$('.pop-letter', el).forEach((l) => l.style.removeProperty('--prox'));
            el._prox = false;
          }
          return;
        }
        el._prox = true;
        $$('.pop-letter', el).forEach((l) => {
          if (l.classList.contains('is-physics')) return;
          const b = l.getBoundingClientRect();
          const d = Math.hypot(b.left + b.width / 2 - mx, b.top + b.height / 2 - my);
          l.style.setProperty('--prox', clamp(1 - d / 135, 0, 1).toFixed(3));
        });
      });
    }
  }

  /* --------------------------------------------------- CINEMATIC INTRO */
  let introTimer = 0;
  function finishIntro() {
    if (doc.dataset.intro !== 'playing') return;
    clearTimeout(introTimer);
    const intro = $('.cinematic-intro');
    intro.classList.add('is-out');
    try { sessionStorage.setItem('et-intro-seen', '1'); } catch (e) {}
    setTimeout(() => {
      doc.dataset.intro = 'done';
      playPop($('#hero-title'));
      dispatchEvent(new Event('intro-done'));
    }, 340);
    setTimeout(() => {
      if (doc.dataset.intro === 'done') {
        intro.classList.remove('is-out');
        delete doc.dataset.intro;
      }
    }, 1250);
  }
  function startIntro(forceReplay = false) {
    if (reduced) return;
    const intro = $('.cinematic-intro');
    if (forceReplay) {
      scrollTo({ top: 0, behavior: 'instant' });
      intro.classList.remove('is-out');
      // restart line & bar animations
      $$('.intro-line > span, .intro-bar i', intro).forEach((el) => {
        el.style.animation = 'none';
        void el.offsetWidth;
        el.style.animation = '';
      });
      const ht = $('#hero-title');
      ht.classList.remove('is-in', 'is-done');
      doc.dataset.intro = 'playing';
    }
    if (introPending()) {
      clearTimeout(introTimer);
      introTimer = setTimeout(finishIntro, 2100);
    }
  }
  const introEl = $('.cinematic-intro');
  introEl.addEventListener('pointermove', (e) => {
    introEl.style.setProperty('--mx', e.clientX + 'px');
    introEl.style.setProperty('--my', e.clientY + 'px');
    introEl.style.setProperty('--tx', (e.clientX / innerWidth - 0.5) * 2);
    introEl.style.setProperty('--ty', (e.clientY / innerHeight - 0.5) * 2);
  });
  $('.intro-skip').addEventListener('click', finishIntro);
  addEventListener('keydown', (e) => {
    if (introPending() && (e.key === 'Enter' || e.key === 'Escape' || e.key === ' ')) {
      e.preventDefault();
      finishIntro();
    }
  });
  if (introPending()) startIntro(false);
  else playPop($('#hero-title'));
  $('#replay-intro').addEventListener('click', () => startIntro(true));

  /* -------------------------------------------- HEADER, RAIL, PROGRESS */
  const nav = $('#main-nav');
  const toggle = $('.menu-toggle');
  toggle.addEventListener('click', () => {
    const open = nav.classList.toggle('is-open');
    toggle.setAttribute('aria-expanded', open);
  });
  $$('a', nav).forEach((a) => a.addEventListener('click', () => {
    nav.classList.remove('is-open');
    toggle.setAttribute('aria-expanded', false);
  }));

  const sectionIds = ['home', 'twin', 'pipeline', 'branches', 'lab-sim', 'platform', 'hardware', 'contact'];
  const sections = sectionIds.map((id) => document.getElementById(id)).filter(Boolean);
  const railLinks = $$('.rail a');
  let activeSectionIdx = 0;

  function setActiveSection(id) {
    activeSectionIdx = Math.max(0, sectionIds.indexOf(id));
    $$('a', nav).forEach((a) => {
      if (a.getAttribute('href') === '#' + id) a.setAttribute('aria-current', 'location');
      else a.removeAttribute('aria-current');
    });
    railLinks.forEach((a) => {
      const on = a.getAttribute('href') === '#' + id;
      a.classList.toggle('is-on', on);
      if (on) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current');
    });
  }
  const navIO = new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (e.isIntersecting) setActiveSection(e.target.id);
    });
  }, { rootMargin: '-40% 0px -48% 0px' });
  sections.forEach((s) => navIO.observe(s));

  const progress = $('.page-progress');
  const nativeProgress = CSS.supports('animation-timeline: scroll()') && !reduced;
  const launcher = $('.query-launcher');
  const kbdTip = $('#kbd-tip');
  let tipDismissed = false;
  $('#kbd-tip-close').addEventListener('click', () => { tipDismissed = true; kbdTip.classList.remove('is-shown'); });

  function onScroll() {
    const y = scrollY;
    const max = document.body.scrollHeight - innerHeight;
    if (!nativeProgress) progress.style.transform = `scaleX(${max > 0 ? clamp(y / max, 0, 1) : 0})`;
    launcher.classList.toggle('is-visible', y > innerHeight * 0.65 && y < max - 260);
    if (!tipDismissed) kbdTip.classList.toggle('is-shown', y > innerHeight * 0.7 && y < max - 400);
  }
  addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  /* ------------------------------------- POINTER RING, GLOW & SPARKS */
  const ringEl = $('.pointer-ring');
  const glowEl = $('.pointer-glow');
  const sparksCanvas = $('.pointer-sparks');
  if (finePointer && !reduced) {
    let gx = innerWidth / 2, gy = innerHeight / 2, rx = gx, ry = gy, tx = gx, ty = gy;
    const aurora = $('.hero-aurora');
    const sparks = [];
    const sCtx = sparksCanvas.getContext('2d');
    const fitSparks = () => {
      const dpr = Math.min(devicePixelRatio || 1, 2);
      sparksCanvas.width = innerWidth * dpr;
      sparksCanvas.height = innerHeight * dpr;
      sCtx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    fitSparks();
    addEventListener('resize', fitSparks);

    addEventListener('pointermove', (e) => {
      tx = e.clientX; ty = e.clientY;
      document.body.classList.add('has-pointer');
      aurora.style.setProperty('--px', (e.clientX / innerWidth - 0.5) * 2);
      aurora.style.setProperty('--py', (e.clientY / innerHeight - 0.5) * 2);
      const interactive = e.target.closest('a, button, summary, input, textarea, [data-tilt], .sticker, .cube-face');
      ringEl.classList.toggle('over-control', Boolean(interactive));
    }, { passive: true });
    document.addEventListener('pointerleave', () => document.body.classList.remove('has-pointer'));
    addEventListener('pointerdown', (e) => {
      const colors = ['#f472b6', '#a7f3d0', '#fdf2f8'];
      for (let i = 0; i < 8; i++) {
        const a = (Math.PI * 2 * i) / 8 + Math.random() * 0.4;
        const v = 1.6 + Math.random() * 2.8;
        sparks.push({ x: e.clientX, y: e.clientY, vx: Math.cos(a) * v, vy: Math.sin(a) * v, life: 1, c: colors[i % 3] });
      }
    });

    (function ptrLoop() {
      gx = lerp(gx, tx, 0.12); gy = lerp(gy, ty, 0.12);
      rx = lerp(rx, tx, 0.28); ry = lerp(ry, ty, 0.28);
      glowEl.style.transform = `translate3d(${gx}px, ${gy}px, 0)`;
      ringEl.style.transform = `translate3d(${rx}px, ${ry}px, 0)`;
      if (sparks.length) {
        sCtx.clearRect(0, 0, innerWidth, innerHeight);
        for (let i = sparks.length - 1; i >= 0; i--) {
          const p = sparks[i];
          p.x += p.vx; p.y += p.vy; p.vx *= 0.94; p.vy *= 0.94; p.life -= 0.045;
          if (p.life <= 0) { sparks.splice(i, 1); continue; }
          sCtx.globalAlpha = p.life;
          sCtx.fillStyle = p.c;
          sCtx.beginPath();
          sCtx.arc(p.x, p.y, 2.2 * p.life, 0, Math.PI * 2);
          sCtx.fill();
        }
        sCtx.globalAlpha = 1;
      }
      requestAnimationFrame(ptrLoop);
    })();
  }

  /* -------------------------------------------- VENOM GOO CTA EFFECT */
  const venomBtn = $('.venom-btn');
  const venomCanvas = $('.venom-canvas');
  if (finePointer && !reduced && venomBtn && venomCanvas) {
    const vCtx = venomCanvas.getContext('2d');
    let drops = [], vRaf = 0, hovering = false;
    function spawnDrop() {
      const r = venomBtn.getBoundingClientRect();
      drops.push({
        x: r.left + 16 + Math.random() * (r.width - 32),
        y: r.bottom - 4,
        r: 4 + Math.random() * 5,
        vy: 0.7 + Math.random() * 1.4,
        life: 1,
      });
    }
    function venomStep() {
      vCtx.clearRect(0, 0, venomCanvas.width, venomCanvas.height);
      const r = venomBtn.getBoundingClientRect();
      if (hovering && Math.random() < 0.25) spawnDrop();
      vCtx.fillStyle = '#f5e8ff';
      // pill anchor inside goo filter
      if (drops.length) {
        vCtx.beginPath();
        vCtx.roundRect(r.left + 2, r.top + r.height * 0.5, r.width - 4, r.height * 0.52, 20);
        vCtx.fill();
      }
      for (let i = drops.length - 1; i >= 0; i--) {
        const d = drops[i];
        d.y += d.vy; d.vy += 0.06; d.life -= 0.025;
        if (d.life <= 0) { drops.splice(i, 1); continue; }
        vCtx.beginPath();
        vCtx.arc(d.x, d.y, d.r * d.life, 0, Math.PI * 2);
        vCtx.fill();
      }
      if (hovering || drops.length) {
        vRaf = requestAnimationFrame(venomStep);
      } else {
        venomCanvas.style.display = 'none';
        vRaf = 0;
      }
    }
    venomBtn.addEventListener('pointerenter', () => {
      hovering = true;
      venomBtn.classList.add('is-venom');
      venomCanvas.width = innerWidth;
      venomCanvas.height = 180;
      venomCanvas.style.cssText = 'display:block;top:0;left:0;width:100vw;height:180px;';
      spawnDrop(); spawnDrop();
      if (!vRaf) vRaf = requestAnimationFrame(venomStep);
    });
    venomBtn.addEventListener('pointerleave', () => {
      hovering = false;
      venomBtn.classList.remove('is-venom');
    });
  }

  /* -------------------------------- SPOTLIGHT, MAGNETIC & 3D TILT */
  $$('[data-spotlight]').forEach((el) => {
    el.addEventListener('pointermove', (e) => {
      const b = el.getBoundingClientRect();
      el.style.setProperty('--pointer-x', e.clientX - b.left + 'px');
      el.style.setProperty('--pointer-y', e.clientY - b.top + 'px');
      el.setAttribute('data-hover', '');
    });
    el.addEventListener('pointerleave', () => el.removeAttribute('data-hover'));
  });
  if (finePointer && !reduced) {
    $$('[data-magnetic]').forEach((el) => {
      el.addEventListener('pointermove', (e) => {
        const b = el.getBoundingClientRect();
        el.style.transform = `translate(${(e.clientX - b.left - b.width / 2) * 0.28}px, ${(e.clientY - b.top - b.height / 2) * 0.36}px)`;
      });
      el.addEventListener('pointerleave', () => { el.style.transform = ''; });
    });
    $$('[data-tilt]').forEach((el) => {
      el.addEventListener('pointermove', (e) => {
        const b = el.getBoundingClientRect();
        const rx = ((e.clientY - b.top) / b.height - 0.5) * -10;
        const ry = ((e.clientX - b.left) / b.width - 0.5) * 12;
        el.style.transform = `perspective(800px) rotateX(${rx}deg) rotateY(${ry}deg)`;
      });
      el.addEventListener('pointerleave', () => { el.style.transform = ''; });
    });
  }

  /* -------------------------------------- DESK BOT & IDLE DETECTION */
  let idleTimer = 0;
  function wakeBot() {
    doc.classList.remove('idle');
    clearTimeout(idleTimer);
    idleTimer = setTimeout(() => doc.classList.add('idle'), 8000);
  }
  ['pointermove', 'keydown', 'scroll', 'click'].forEach((ev) => addEventListener(ev, wakeBot, { passive: true }));
  wakeBot();
  $('#desk-bot').addEventListener('click', () => {
    wakeBot();
    document.getElementById('home').scrollIntoView({ behavior: reduced ? 'auto' : 'smooth' });
    setTimeout(() => $('#explore-query').focus(), 450);
  });

  /* ---------------------------------------------- REVEALS & COUNTERS */
  const revealIO = new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (e.isIntersecting) {
        e.target.classList.add('is-visible');
        revealIO.unobserve(e.target);
      }
    });
  }, { threshold: 0.14 });
  $$('[data-reveal], .section-label').forEach((el) => revealIO.observe(el));

  const countIO = new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (!e.isIntersecting) return;
      const el = e.target, target = +el.dataset.count, t0 = performance.now();
      const step = (t) => {
        const p = clamp((t - t0) / 1350, 0, 1);
        el.textContent = Math.round(target * (1 - Math.pow(1 - p, 3)));
        if (p < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
      countIO.unobserve(el);
    });
  }, { threshold: 0.5 });
  $$('[data-count]').forEach((el) => countIO.observe(el));

  /* ------------------------------------------- HERO ROTATING KICKER */
  const rotatorEl = $('#hero-rotator');
  const heroPhrases = [
    'MULTIMODAL AI · ENDOCRINOLOGY',
    'ESP32-S3 · $CP3 CRC TELEMETRY',
    'ROTTERDAM 2023 · FIVE BRANCHES',
    'V10.0 · LEAKAGE-FREE HONEST EVAL',
  ];
  let phraseIdx = 0;
  setInterval(() => {
    phraseIdx = (phraseIdx + 1) % heroPhrases.length;
    rotatorEl.textContent = heroPhrases[phraseIdx];
  }, 3200);

  /* ------------------------------------------------------- TWIN CHAT */
  const KB = [
    {
      id: 'greet',
      k: ['hello', 'hi', 'hey', 'good morning', 'good afternoon', 'good evening', 'namaste', 'sup', 'hola'],
      a: 'Hey there! 💜 I’m your <b>ENDO-TWIN NEXUS</b> guide. You can ask me anything — about <b>PCOS, irregular cycles, period pain, thyroid, stress, Lean PCOS, myths, our AI accuracy, wearable sensors, privacy</b>, or how to try the <b>Trust Game &amp; Simulator</b>. What’s on your mind?',
      go: null,
      chips: ['Why do single blood tests miss PCOS?', 'How does Lean PCOS work?', 'How private is my data?']
    },
    {
      id: 'thanks',
      k: ['thank', 'thanks', 'thx', 'awesome', 'great', 'nice', 'cool', 'love this', 'helpful'],
      a: 'You’re so welcome! 🌸 I’m here whenever you want to explore hormone rhythms, bust a myth, or test the interactive simulator.',
      go: null,
      chips: ['Play the Trust Game', 'Show me the Myth Flashmenu']
    },
    {
      id: 'identity',
      k: ['who are you', 'what are you', 'your name', 'who made', 'creator', 'author', 'aviral', 'built'],
      a: 'I’m the interactive assistant for <b>ENDO-TWIN NEXUS</b> (authored by <b>Aviral Singh</b>) — a local-first <b>multimodal AI digital hormone twin</b> built for women’s endocrine health research. I combine project documentation, Rotterdam 2023 guidelines, and V10.0 honest evaluation metrics (and I’m strictly an educational / risk-screening guide, <b>not a doctor or medical device</b>).',
      go: '#twin'
    },
    {
      id: 'twin',
      k: ['twin', 'digital', 'what is', 'about', 'project', 'nexus', 'overview', 'how does it work', 'work'],
      a: '<b>ENDO-TWIN NEXUS</b> builds a continuous <b>Digital Hormone Twin</b> by combining an ESP32-S3 wearable (PPG/HRV, skin temp, GSR, IMU) with cycle logs, lab biomarkers, and optional ultrasound scans across <b>5 isolated disease branches</b>. Instead of a 1-day clinic snapshot, it tracks your personal 28-day baseline locally. <i>Research / risk-screening prototype — never a medical device.</i>',
      go: '#twin'
    },
    {
      id: 'pcos',
      k: ['pcos', 'pcod', 'rotterdam', 'phenotype', 'cyst', 'ovary', 'ovarian', 'follicle', 'hyperandrogen', 'androgen', 'testosterone', 'lh', 'fsh'],
      a: 'Under the <b>Rotterdam 2023 consensus</b>, PCOS screening looks at <b>any 2 of 3 criteria</b>: (1) ovulatory dysfunction / irregular cycles (&gt;35 days), (2) clinical or biochemical hyperandrogenism (acne, hirsutism, elevated free testosterone), or (3) polycystic ovarian morphology (≥20 follicles). You do <b>not</b> need cysts to have PCOS. Our PCOS branch models all 4 phenotypes (A–D) with a 30-day HPO Neural ODE twin.',
      go: '#branches'
    },
    {
      id: 'irregular',
      k: ['irregular', 'period', 'cycle', 'missed', 'late', 'oligomenorrhea', 'amenorrhea', 'menstru', 'ovulat', 'luteal', 'follicular', 'days'],
      a: 'Cycles consistently longer than <b>35 days</b>, shorter than <b>21 days</b>, or unpredictable from month to month can signal ovulatory dysfunction (from PCOS, thyroid shifts, or chronic stress). ENDO-TWIN tracks your overnight basal skin temperature shift + HRV across full cycles to spot anovulatory patterns that a single blood test often misses.',
      go: '#trust-game'
    },
    {
      id: 'lean',
      k: ['lean', 'weight', 'bmi', 'thin', 'skinny', 'overweight', 'obese', 'fat', 'gain', 'lose weight'],
      a: '<b>Myth busted:</b> 20–30% of women with PCOS have a completely normal or lean BMI (<b>Lean PCOS</b>) and can still experience insulin resistance and irregular ovulation. That’s why ENDO-TWIN compares you against <b>your own self-learning personal baseline</b> rather than relying on one-size-fits-all BMI cutoffs.',
      go: '#myth-flash'
    },
    {
      id: 'endo',
      k: ['endometriosis', 'cramp', 'pain', 'pelvic', 'heavy bleeding', 'painful', 'rasrm', 'flare'],
      a: 'Severe period pain that disrupts school, work, or sleep is <b>not</b> “just normal cramps” — endometriosis takes an average of 7–10 years to be recognized. Our dedicated <b>Endometriosis branch</b> (rASRM-aligned) logs cyclic pain flares alongside autonomic HRV strain so you can bring a clear multi-cycle timeline to your OB-GYN.',
      go: '#branches'
    },
    {
      id: 'thyroid',
      k: ['thyroid', 'hypothyroid', 'tsh', 't3', 't4', 'fatigue', 'tired', 'exhaust', 'cold', 'hair fall', 'hair loss', 'barnes', 'bbt'],
      a: 'Persistent fatigue, feeling cold, brain fog, and delayed periods often overlap between <b>Thyroid dysfunction</b> and PCOS. Our <b>Thyroid branch</b> tracks resting basal skin temperature nadirs (Barnes BBT patterns) and resting heart-rate drift to help flag when a TSH / Free T4 lab panel is worth discussing with your doctor.',
      go: '#branches'
    },
    {
      id: 'diabetes',
      k: ['diabet', 'insulin', 'glucose', 'sugar', 'homa', 'tir', 'metabolic', 'craving', 'post-meal', 'sluggish', 'pre-diabet'],
      a: '<b>Insulin resistance</b> is one of the strongest hidden drivers behind PCOS and metabolic fatigue — even when fasting glucose looks “normal.” Our <b>Type 2 Diabetes / Glycemic branch</b> tracks Time-in-Range (70–140 mg/dL), HOMA-IR risk markers, and autonomic recovery patterns to flag metabolic drift months earlier.',
      go: '#branches'
    },
    {
      id: 'pots',
      k: ['pots', 'dizzy', 'dizziness', 'standing', 'heart rate', 'racing heart', 'palpitation', 'autonomic', 'orthostatic', 'faint'],
      a: 'Feeling dizzy or having a racing heart when standing up can point to <b>Autonomic / POTS</b> strain, which frequently co-occurs with hormonal flares. Our <b>Autonomic/POTS branch</b> analyzes NASA 10-minute standing ΔHR and PPG HRV (RMSSD) trends using the ESP32-S3 wearable.',
      go: '#branches'
    },
    {
      id: 'stress',
      k: ['stress', 'cortisol', 'sleep', 'insomnia', 'exam', 'anxiety', 'tired', 'burnout', 'coffee', 'caffeine', 'mental'],
      a: 'Acute stress, poor sleep, or finals week can temporarily tank HRV and delay ovulation — which is why naive health apps fire scary false alarms! ENDO-TWIN separates <b>short-term cortisol/sleep dips</b> from <b>multi-cycle endocrine drift</b>, and its <b>Uncertainty Gate</b> abstains whenever sensor quality or confounders make a reading unreliable.',
      go: '#trust-game'
    },
    {
      id: 'skin',
      k: ['acne', 'pimple', 'hair', 'hirsutism', 'facial hair', 'alopecia', 'skin', 'oily'],
      a: 'Persistent jawline/hormonal acne, excess facial/body hair (hirsutism), or scalp thinning are classic clinical signs of <b>hyperandrogenism</b> under Rotterdam 2023. Logging these symptoms alongside your cycle length and wearable rhythm helps our PCOS branch give a clearer, explainable screening summary for your dermatologist or OB-GYN.',
      go: '#branches'
    },
    {
      id: 'lifestyle',
      k: ['diet', 'food', 'eat', 'nutrition', 'exercise', 'workout', 'yoga', 'walk', 'supplement', 'inositol', 'treat', 'cure', 'medicine', 'medication', 'pill', 'birth control', 'doctor', 'ob-gyn', 'gynecologist'],
      a: 'ENDO-TWIN <b>never prescribes medication or replaces your doctor</b> — instead, it empowers your visit with a clean 28-day PDF/FHIR summary. In general women’s endocrine care, clinicians often focus on balanced low-glycemic meals, strength/walking movement, 7.5+ hrs sleep, and targeted labs (LH/FSH, Free Testosterone, TSH, fasting insulin). Always confirm treatment plans with your OB-GYN or endocrinologist.',
      go: '#lab-sim'
    },
    {
      id: 'branches',
      k: ['disease', 'branch', 'five', '5 ', 'all condition', 'what does it screen', 'screen'],
      a: 'Five isolated screening branches: <b>1) PCOS</b> (Rotterdam 2023 + 30-day HPO Neural ODE), <b>2) Endometriosis</b> (rASRM + flare radar), <b>3) Type 2 Diabetes</b> (TIR 70–140 + HOMA-IR), <b>4) Autonomic/POTS</b> (standing ΔHR + HRV), and <b>5) Thyroid</b> (Barnes BBT nadir). Each keeps its own isolated model and personal baseline.',
      go: '#branches'
    },
    {
      id: 'honest',
      k: ['honest', 'evaluat', 'accura', 'calibrat', 'uncertain', 'trust', 'leak', 'auc', 'v10', 'metric', 'score', 'reliable', 'proof', 'false alarm'],
      a: '<b>V10.0 Honest Evaluation</b> (541 real patients, Repeated Stratified 5×5 Nested CV, zero data leakage): <b>Tier A</b> (wearable+symptoms) ROC-AUC <b>0.884</b> (ECE 0.032) · <b>Tier B</b> (+labs) ROC-AUC <b>0.884</b> · <b>Tier C</b> (+ultrasound) ROC-AUC <b>0.957</b> (95% CI 0.949–0.965, Sens@90%Spec 88.6%). Plus an automatic <b>Uncertainty Gate</b> that honestly abstains instead of guessing!',
      go: '#twin'
    },
    {
      id: 'game',
      k: ['game', 'challenge', 'quiz', 'play', 'snapshot', 'ananya', 'meera', 'priya'],
      a: 'Try our <b>3-Round Trust Challenge Game</b> (section 03B)! You compare a single clinic blood test against ENDO-TWIN’s 28-day lens across 3 real women’s health cases — seeing firsthand how it catches hidden patterns and refuses to fire false alarms during stressful weeks.',
      go: '#trust-game'
    },
    {
      id: 'myth',
      k: ['myth', 'flash', 'card', 'fact', 'misconception', 'true or false', 'rumor'],
      a: 'Jump to our <b>Myth-Buster Flashmenu</b> (section 03C)! It has 8 interactive 3D flip flashcards covering PCOS, Lean PCOS, ultrasound myths, endometriosis pain, thyroid/POTS overlap, and AI privacy — each showing the clinical fact and how ENDO-TWIN helps.',
      go: '#myth-flash'
    },
    {
      id: 'wearable',
      k: ['wearable', 'hardware', 'esp32', 'sensor', 'ppg', 'gsr', 'device', 'ble', 'arduino', 'pcb', 'band', 'watch', 'bluetooth', 'wifi'],
      a: 'The <b>ESP32-S3 wearable</b> samples PPG (<code>GPIO4</code>), GSR (<code>GPIO5</code>), DS18B20 skin temp (<code>GPIO6</code>), and MPU6050 IMU (<code>I²C</code>), streaming XOR-CRC <code>$CP3</code> packets over USB, Wi-Fi TCP, or BLE GATT. Real apps enforce strict <b>hardware honesty</b> — they never fabricate sensor streams when disconnected.',
      go: '#hardware'
    },
    {
      id: 'simulator',
      k: ['simulat', 'ultrasound', 'playground', 'demo', 'test', 'try', 'slider'],
      a: 'Head down to the <b>Interactive Twin Lab</b> (section 04) to tune physiological sliders, try 4 preset profiles, inspect 5 multi-organ complication bars, or toggle the synthetic <b>Ultrasound Follicle CV</b> contour overlay!',
      go: '#lab-sim'
    },
    {
      id: 'physics',
      k: ['physics', 'gravity', 'break', 'stress test', 'fall', 'cube', 'sticker'],
      a: 'You can test the live <b>2D Gravity Physics Stress Test</b> in the “Break My Twin” lab (click to drop/blast the cards, press <kbd>G</kbd> to flip gravity, <kbd>B</kbd> to blast, <kbd>Esc</kbd> to rebuild), drag the PCB stickers, spin the 3D contact cube, and hover the falling-letter footer!',
      go: '#lab'
    },
    {
      id: 'platform',
      k: ['app', 'android', 'desktop', 'patient', 'web', 'platform', 'mobile', 'workstation', 'download', 'install'],
      a: 'ENDO-TWIN NEXUS runs across <b>PySide6 Desktop Workstations</b> (Patient App, Doctor Workstation, Unified Workstation, Model Trainer), <b>Android Kotlin/Compose</b> patient &amp; doctor apps, and local static web portals.',
      go: '#platform'
    },
    {
      id: 'xai',
      k: ['xai', 'explain', 'shap', 'counterfactual', 'dice', 'black box', 'how do i know', 'why'],
      a: 'Zero black-box mystery: every screening estimate pairs <b>SHAP</b> feature attributions (which markers mattered most), <b>DiCE counterfactual recourse</b> (what gentle changes shift the index), and <b>MAPIE conformal uncertainty</b>.',
      go: '#pipeline'
    },
    {
      id: 'privacy',
      k: ['privacy', 'private', 'secur', 'isolation', 'data', 'fhir', 'sqlite', 'cloud', 'safe', 'sell', 'track'],
      a: 'Your cycle &amp; hormone data stay <b>100% local on your device</b> in isolated SQLite databases (verified by automated multi-patient isolation tests). Zero cloud tracking, zero ad brokers — with optional <b>HL7 FHIR R4</b> export when you choose to share with a clinician.',
      go: '#twin'
    },
    {
      id: 'contact',
      k: ['contact', 'github', 'code', 'source', 'repo', 'open source', 'free', 'cost', 'price'],
      a: 'ENDO-TWIN NEXUS is an open research prototype — explore the full Python/Kotlin/ESP32 codebase, PCB Gerbers, and 38 pytest suites on <a href="https://github.com/aviralsingh839/endo-twin-nexus-v8.3" target="_blank" rel="noopener noreferrer">GitHub ↗</a> or reach out via the contact section below.',
      go: '#contact'
    }
  ];

  const chatMain = $('.chat-main');
  const thread = $('.chat-thread');
  const ta = $('#explore-query');
  const send = $('.send-query');
  const form = $('.chat-composer');
  ta.addEventListener('input', () => { send.disabled = !ta.value.trim(); });
  ta.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (ta.value.trim()) ask(ta.value.trim());
    }
  });
  const chatHistory = [];
  form.addEventListener('submit', (e) => { e.preventDefault(); ask(ta.value.trim()); });
  $$('.chat-suggestions button').forEach((b) => b.addEventListener('click', () => ask(b.dataset.q)));
  $('.new-chat').addEventListener('click', () => {
    thread.innerHTML = '';
    chatHistory.length = 0;
    chatMain.classList.remove('has-thread');
    ta.focus();
  });

  function escapeHtml(str) {
    return str.replace(/[&<>"']/g, (m) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m]));
  }

  function formatGeminiReply(rawText) {
    return escapeHtml(rawText)
      .replace(/\*\*(.+?)\*\*/g, '<b>$1</b>')
      .replace(/`([^`]+)`/g, '<code>$1</code>')
      .replace(/^\s*[-*]\s+/gm, '• ')
      .replace(/\n{2,}/g, '<br><br>')
      .replace(/\n/g, '<br>');
  }

  async function fetchGeminiReply(q) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 25000);
    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: q, history: chatHistory.slice(-10) }),
        signal: controller.signal,
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      if (!data || !data.reply) throw new Error('Empty reply');
      const modelLabel = escapeHtml(String(data.model || 'gemini').toUpperCase());
      const badge = `<div style="margin-bottom:6px;font-family:var(--font-mono);font-size:10.5px;color:var(--violet);letter-spacing:0.04em;">✨ GEMINI AI (${modelLabel}) · LIVE</div>`;
      const localHint = predictTrainedIntent(q);
      return {
        html: badge + formatGeminiReply(data.reply),
        rawText: data.reply,
        go: localHint && localHint.prob >= 0.45 ? localHint.route : null,
        chips: localHint && localHint.prob >= 0.45 && localHint.followups.length ? localHint.followups : null,
        source: 'gemini',
      };
    } finally {
      clearTimeout(timer);
    }
  }

  function predictTrainedIntent(rawQ) {
    const M = window.ENDO_TWIN_CHAT_MODEL;
    if (!M || !M.vocab || !M.coef) return null;
    const tokens = (rawQ.toLowerCase().match(/[a-z0-9]+/g) || []);
    if (!tokens.length) return null;

    // Count unigrams + bigrams (exact match to sklearn TfidfVectorizer ngram_range=(1,2))
    const tf = new Map();
    for (let i = 0; i < tokens.length; i++) {
      const u = tokens[i];
      if (Object.prototype.hasOwnProperty.call(M.vocab, u)) {
        const idx = M.vocab[u];
        tf.set(idx, (tf.get(idx) || 0) + 1);
      }
      if (i + 1 < tokens.length) {
        const bg = u + ' ' + tokens[i + 1];
        if (Object.prototype.hasOwnProperty.call(M.vocab, bg)) {
          const idx = M.vocab[bg];
          tf.set(idx, (tf.get(idx) || 0) + 1);
        }
      }
    }
    if (tf.size === 0) return null;

    // Sublinear TF-IDF + L2 normalization
    let normSq = 0;
    const vec = [];
    tf.forEach((count, idx) => {
      const w = (1 + Math.log(count)) * M.idf[idx];
      normSq += w * w;
      vec.push([idx, w]);
    });
    const invNorm = normSq > 0 ? 1 / Math.sqrt(normSq) : 1;

    // Logistic Regression logits + numerically stable softmax
    const logits = M.classes.map((_, cIdx) => {
      let sum = M.intercept[cIdx];
      const weights = M.coef[cIdx];
      for (let i = 0; i < vec.length; i++) {
        sum += weights[vec[i][0]] * (vec[i][1] * invNorm);
      }
      return sum;
    });
    const maxLogit = Math.max(...logits);
    const exps = logits.map((z) => Math.exp(z - maxLogit));
    const sumExp = exps.reduce((a, b) => a + b, 0);
    const probs = exps.map((e) => e / sumExp);

    let bestIdx = 0;
    for (let i = 1; i < probs.length; i++) {
      if (probs[i] > probs[bestIdx]) bestIdx = i;
    }
    return {
      intent: M.classes[bestIdx],
      prob: probs[bestIdx],
      responses: M.responses[M.classes[bestIdx]] || [],
      route: M.routes[M.classes[bestIdx]] || null,
      followups: M.followups[M.classes[bestIdx]] || [],
      totalRows: M.total_dataset_rows || 10000,
    };
  }

  let mlReplyTurn = 0;

  function generateReply(rawQ) {
    const lq = rawQ.toLowerCase().trim();
    const words = lq.replace(/[^a-z0-9\s-]/g, ' ').split(/\s+/).filter(Boolean);

    // Quick safe arithmetic helper if user types a simple math check (e.g. "28 + 7")
    const mathMatch = lq.match(/^\s*(\d+(?:\.\d+)?)\s*([+\-*/])\s*(\d+(?:\.\d+)?)\s*\??$/);
    if (mathMatch) {
      const a = Number(mathMatch[1]), op = mathMatch[2], b = Number(mathMatch[3]);
      const res = op === '+' ? a + b : op === '-' ? a - b : op === '*' ? a * b : (b !== 0 ? +(a / b).toFixed(3) : '∞');
      return {
        html: `Quick math: <b>${a} ${op} ${b} = ${res}</b>! Now ask me anything about PCOS, cycle rhythms, myths, or ENDO-TWIN NEXUS. 💜`,
        go: null
      };
    }

    // 1) Primary: Live in-browser ML inference trained on 10,000 Q&A pairs
    const ml = predictTrainedIntent(rawQ);
    if (ml && ml.prob >= 0.34 && ml.responses.length > 0) {
      const ans = ml.responses[mlReplyTurn++ % ml.responses.length];
      const confPct = Math.round(ml.prob * 100);
      const badge = `<div style="margin-bottom:6px;font-family:var(--font-mono);font-size:10.5px;color:var(--violet);letter-spacing:0.04em;">✨ TRAINED ML TWIN (${(ml.totalRows / 1000).toFixed(0)}K QA) · ${confPct}% CONFIDENCE</div>`;
      return {
        html: badge + ans,
        go: ml.route,
        chips: ml.followups.length ? ml.followups : null,
      };
    }

    // 2) Secondary: Weighted keyword/prefix matching for short or compound queries
    const scored = KB.map((item) => {
      let s = 0;
      item.k.forEach((kw) => {
        if (lq.includes(kw)) {
          s += kw.includes(' ') ? 3.5 : (kw.length >= 5 ? 2.2 : 1.4);
        } else {
          for (const w of words) {
            if (w.length >= 4 && (kw.startsWith(w.slice(0, 4)) || w.startsWith(kw.slice(0, 4)))) {
              s += 0.9;
              break;
            }
          }
        }
      });
      return { item, s };
    }).filter((x) => x.s > 0).sort((a, b) => b.s - a.s);

    if (scored.length > 0) {
      const top = scored[0].item;
      let html = top.a;
      if (scored.length > 1 && scored[1].s >= 1.8 && top.id !== 'greet' && top.id !== 'thanks') {
        html += `<br><br><span style="color:var(--violet);font-weight:600;">Related insight:</span> ${scored[1].item.a}`;
      }
      return { html, go: top.go, chips: top.chips || null };
    }

    // 3) Universal honest fallback — responds warmly and relevantly to ANY typed question
    const stop = new Set(['what', 'when', 'where', 'which', 'about', 'could', 'would', 'should', 'there', 'their', 'please', 'tell', 'explain', 'does', 'have', 'with', 'from', 'that', 'this', 'your', 'help', 'know', 'like']);
    const keywords = words.filter((w) => w.length >= 3 && !stop.has(w)).slice(0, 3);
    const topicLabel = keywords.length ? `<b>“${escapeHtml(keywords.join(' '))}”</b>` : 'that question';

    return {
      html: `Great question about ${topicLabel}! While I’m specialized in <b>ENDO-TWIN NEXUS</b> and women’s endocrine health (PCOS, Endometriosis, Thyroid, Diabetes, POTS, wearable signals &amp; honest AI), here’s how our platform approaches it: we track your <b>continuous 28-day personal baseline</b> locally with full explainability (SHAP + Uncertainty Gate) and never guess when evidence is outside scope. Want to explore one of these next?`,
      go: null,
      chips: ['What is Endo-Twin Nexus?', 'Bust common PCOS myths', 'How does the Trust Game work?', 'Tell me about privacy']
    };
  }

  async function ask(q) {
    if (!q) return;
    ta.value = ''; send.disabled = true;
    chatMain.classList.add('has-thread');
    const u = document.createElement('div');
    u.className = 'msg user'; u.textContent = q;
    thread.appendChild(u);
    const b = document.createElement('div');
    b.className = 'msg msg-reply';
    b.innerHTML = '<span class="typing"><i></i><i></i><i></i></span>';
    thread.appendChild(b);
    thread.scrollTop = thread.scrollHeight;

    let reply;
    try {
      reply = await fetchGeminiReply(q);
      chatHistory.push({ role: 'user', text: q });
      chatHistory.push({ role: 'model', text: reply.rawText });
    } catch {
      await new Promise((resolve) => setTimeout(resolve, 320));
      reply = generateReply(q);
    }

    let content = reply.html;
    if (reply.go && $('#guide-me')?.checked) {
      content += '<br><small style="color:var(--subtle)">Guiding you to section…</small>';
      setTimeout(() => document.querySelector(reply.go)?.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth' }), 1200);
    }
    b.innerHTML = content;
    if (reply.chips && reply.chips.length) {
      const chipWrap = document.createElement('div');
      chipWrap.style.cssText = 'display:flex;flex-wrap:wrap;gap:6px;margin-top:10px;';
      reply.chips.forEach((label) => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'flash-ctrl-btn';
        btn.textContent = label;
        btn.addEventListener('click', () => ask(label));
        chipWrap.appendChild(btn);
      });
      b.appendChild(chipWrap);
    }
    thread.scrollTop = thread.scrollHeight;
  }

  /* ------------------------------------ BENCH CONSOLE & KEYBOARD J/K */
  const consoleDlg = $('#bench-console');
  const consoleInput = $('#console-input');
  const consoleList = $('#console-list');
  const consoleCount = $('#console-count');

  // Fallback light-dismiss for browsers without closedBy
  if (!('closedBy' in HTMLDialogElement.prototype)) {
    const outside = (e, d) => {
      const r = d.getBoundingClientRect();
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    };
    let downOut = false;
    consoleDlg.addEventListener('pointerdown', (e) => { downOut = outside(e, consoleDlg); });
    consoleDlg.addEventListener('pointerup', (e) => { if (downOut && outside(e, consoleDlg)) consoleDlg.close(); });
  }

  const COMMANDS = [
    { name: 'Go to Hero & Twin Chat', tag: 'section', run: () => document.getElementById('home').scrollIntoView({ behavior: 'smooth' }) },
    { name: 'Go to Specimen PCB X-Ray', tag: 'section', run: () => document.getElementById('specimen').scrollIntoView({ behavior: 'smooth' }) },
    { name: 'Go to Stress Test (Break My Twin)', tag: 'interactive', run: () => document.getElementById('lab').scrollIntoView({ behavior: 'smooth' }) },
    { name: 'Go to 01 The Twin & V10.0 Honest Eval', tag: 'section', run: () => document.getElementById('twin').scrollIntoView({ behavior: 'smooth' }) },
    { name: 'Go to 02 Signal Pipeline Orbit', tag: 'section', run: () => document.getElementById('pipeline').scrollIntoView({ behavior: 'smooth' }) },
    { name: 'Go to 03 Five Disease Branches', tag: 'section', run: () => document.getElementById('branches').scrollIntoView({ behavior: 'smooth' }) },
    { name: 'Go to 04 Interactive Twin Simulator', tag: 'lab', run: () => { switchLab('sim'); document.getElementById('lab-sim').scrollIntoView({ behavior: 'smooth' }); } },
    { name: 'Open Ultrasound Follicle CV Demo', tag: 'lab', run: () => { switchLab('us'); document.getElementById('lab-sim').scrollIntoView({ behavior: 'smooth' }); } },
    { name: 'Go to 05 Platform Ecosystem Rail', tag: 'section', run: () => document.getElementById('platform').scrollIntoView({ behavior: 'smooth' }) },
    { name: 'Go to 06 ESP32-S3 Wearable Hardware', tag: 'section', run: () => document.getElementById('hardware').scrollIntoView({ behavior: 'smooth' }) },
    { name: 'Go to 07 Connect & 3D Cube', tag: 'section', run: () => document.getElementById('contact').scrollIntoView({ behavior: 'smooth' }) },
    { name: 'Ask Twin: V10.0 Honest Eval Metrics', tag: 'query', run: () => { document.getElementById('home').scrollIntoView({ behavior: 'smooth' }); ask('What are the honest V10.0 evaluation numbers?'); } },
    { name: 'Simulator Preset: Classic Phenotype A', tag: 'action', run: () => { switchLab('sim'); applyPreset('phenoA'); document.getElementById('lab-sim').scrollIntoView({ behavior: 'smooth' }); } },
    { name: 'Trigger Stress Test (Lift Cover)', tag: 'action', run: () => { document.getElementById('lab').scrollIntoView({ behavior: 'smooth' }); setTimeout(() => { if (!cover.classList.contains('is-open')) cover.click(); }, 500); } },
    { name: 'Replay Cinematic Opening Intro', tag: 'action', run: () => startIntro(true) },
    { name: 'Open Previous Website (v8.6 Comparison)', tag: 'link', run: () => { location.href = '../website/index.html'; } },
  ];
  let filteredCmds = COMMANDS.slice();
  let cmdIdx = 0;

  function renderConsole() {
    const q = consoleInput.value.trim().toLowerCase();
    filteredCmds = COMMANDS.filter((c) => c.name.toLowerCase().includes(q) || c.tag.includes(q));
    cmdIdx = clamp(cmdIdx, 0, Math.max(0, filteredCmds.length - 1));
    consoleCount.textContent = `${filteredCmds.length} commands`;
    if (!filteredCmds.length) {
      consoleList.innerHTML = '<li class="console-empty">No matching bench commands.</li>';
      return;
    }
    consoleList.innerHTML = filteredCmds.map((c, i) =>
      `<li><button type="button" class="${i === cmdIdx ? 'is-on' : ''}" data-ci="${i}"><span>${c.name}</span><em>${c.tag}</em></button></li>`
    ).join('');
  }
  function openConsole() {
    if (consoleDlg.open) return;
    consoleInput.value = '';
    cmdIdx = 0;
    renderConsole();
    consoleDlg.showModal();
    consoleInput.focus();
  }
  $('#open-console').addEventListener('click', openConsole);
  $('#close-console').addEventListener('click', () => consoleDlg.close());
  consoleInput.addEventListener('input', () => { cmdIdx = 0; renderConsole(); });
  consoleList.addEventListener('click', (e) => {
    const b = e.target.closest('button[data-ci]');
    if (!b) return;
    const cmd = filteredCmds[+b.dataset.ci];
    consoleDlg.close();
    cmd?.run();
  });
  consoleDlg.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); cmdIdx = (cmdIdx + 1) % Math.max(1, filteredCmds.length); renderConsole(); }
    if (e.key === 'ArrowUp') { e.preventDefault(); cmdIdx = (cmdIdx - 1 + filteredCmds.length) % Math.max(1, filteredCmds.length); renderConsole(); }
    if (e.key === 'Enter' && filteredCmds[cmdIdx]) { e.preventDefault(); const cmd = filteredCmds[cmdIdx]; consoleDlg.close(); cmd.run(); }
  });

  // Global keyboard shortcuts: / opens console, j / k hop between sections
  addEventListener('keydown', (e) => {
    if (consoleDlg.open || introPending()) return;
    const tag = document.activeElement?.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || document.activeElement?.isContentEditable) return;
    if (e.key === '/') { e.preventDefault(); openConsole(); }
    if (e.key === 'j' || e.key === 'k') {
      const next = clamp(activeSectionIdx + (e.key === 'j' ? 1 : -1), 0, sections.length - 1);
      sections[next]?.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth' });
    }
  });

  /* ------------------------------------ LIVE CLOCKS & SPECIMEN X-RAY */
  const clockEl = $('#clock');
  const sidebarClock = $('#sidebar-clock');
  const tickClock = () => {
    const now = new Date();
    clockEl.textContent = now.toLocaleTimeString('en-GB', { timeZone: 'Asia/Kolkata', hour12: false });
    if (sidebarClock) sidebarClock.textContent = now.toLocaleTimeString('en-GB', { timeZone: 'Asia/Kolkata', hour: '2-digit', minute: '2-digit', hour12: false });
  };
  tickClock();
  setInterval(tickClock, 1000);

  const specimen = $('.specimen');
  const stack = $('.specimen-stack');
  const reveal = $('.specimen-reveal');
  const specRing = $('.specimen-ring');
  const coords = $('#coords');
  let rr = 0, rTarget = 112, sx = 320, sy = 110, userHoveringSpec = false, specVisible = false;

  const specIO = new IntersectionObserver((es) => {
    specVisible = es[0].isIntersecting;
    if (specVisible) specimen.classList.add('is-scanning');
  }, { threshold: 0.15 });
  specIO.observe(specimen);

  (function specLoop(t) {
    requestAnimationFrame(specLoop);
    if (!specVisible) return;
    const b = stack.getBoundingClientRect();
    if (!userHoveringSpec && b.width > 0) {
      // Gentle auto-orbiting PCB X-Ray preview so it's alive immediately!
      const time = (t || 0) / 1000;
      sx = b.width * (0.48 + Math.sin(time * 0.55) * 0.24);
      sy = b.height * (0.46 + Math.cos(time * 0.72) * 0.18);
      rTarget = Math.min(120, Math.max(76, b.width * 0.11));
      coords.textContent = `X ${String(Math.round(sx)).padStart(4, '0')} · Y ${String(Math.round(sy)).padStart(4, '0')}`;
    }
    rr = lerp(rr, rTarget, 0.14);
    [reveal, specRing].forEach((el) => {
      el.style.setProperty('--x', sx + 'px');
      el.style.setProperty('--y', sy + 'px');
    });
    reveal.style.setProperty('--r', rr + 'px');
    specRing.style.setProperty('--d', rr * 2 + 'px');
  })();

  stack.addEventListener('pointermove', (e) => {
    const b = stack.getBoundingClientRect();
    userHoveringSpec = true;
    sx = e.clientX - b.left; sy = e.clientY - b.top;
    rTarget = 122;
    specimen.classList.add('is-scanning');
    coords.textContent = `X ${String(Math.round(sx)).padStart(4, '0')} · Y ${String(Math.round(sy)).padStart(4, '0')}`;
  });
  stack.addEventListener('pointerleave', () => {
    userHoveringSpec = false;
  });

  // Draggable tactile stickers
  $$('.sticker').forEach((st) => {
    let ox = 0, oy = 0, startX = 0, startY = 0;
    st.addEventListener('pointerdown', (e) => {
      st.setPointerCapture(e.pointerId);
      st.classList.add('is-held');
      startX = e.clientX - ox; startY = e.clientY - oy;
    });
    st.addEventListener('pointermove', (e) => {
      if (!st.classList.contains('is-held')) return;
      ox = e.clientX - startX; oy = e.clientY - startY;
      st.style.translate = `${ox}px ${oy}px`;
    });
    const up = () => st.classList.remove('is-held');
    st.addEventListener('pointerup', up);
    st.addEventListener('pointercancel', up);
  });

  /* --------------------------------------- TILTED ORANGE MARQUEE */
  const rows = $$('.marquee-row').map((row) => {
    const track = $('.marquee-track', row);
    const items = track.dataset.items.split('|');
    const ul = '<ul>' + items.map((t) => `<li><span>${t}</span><i></i></li>`).join('') + '</ul>';
    track.innerHTML = ul + ul;
    return { track, dir: +row.dataset.direction, x: 0 };
  });
  let scrollVel = 0, lastScroll = scrollY, scrollDir = 1;
  addEventListener('scroll', () => {
    const d = scrollY - lastScroll;
    scrollVel = clamp(d, -60, 60);
    if (d) scrollDir = Math.sign(d);
    lastScroll = scrollY;
  }, { passive: true });
  if (!reduced) {
    (function marqueeLoop() {
      rows.forEach((r) => {
        const half = r.track.scrollWidth / 2;
        r.x -= (0.65 + Math.abs(scrollVel) * 0.24) * r.dir * scrollDir;
        if (r.x <= -half) r.x += half;
        if (r.x > 0) r.x -= half;
        r.track.style.transform = `translate3d(${r.x}px,0,0)`;
      });
      scrollVel *= 0.92;
      requestAnimationFrame(marqueeLoop);
    })();
  }

  /* ------------------------------------ FIG. 02 STRESS TEST PHYSICS */
  const cover = $('.stress-cover');
  const stressBtn = $('.stress-btn');
  const stStatus = $('#st-status'), stG = $('#st-g'), stPieces = $('#st-pieces'), stInt = $('#st-int');
  const stFill = $('.stress-fill');
  let physics = null;

  cover.addEventListener('click', () => {
    const open = cover.classList.toggle('is-open');
    stressBtn.disabled = !open;
    cover.querySelector('span').textContent = open ? 'CLOSE COVER' : 'LIFT COVER';
  });
  stressBtn.addEventListener('click', () => {
    if (physics) return;
    let n = 3;
    stressBtn.disabled = true;
    const countEl = $('.stress-count');
    stStatus.textContent = 'ARMING'; stStatus.dataset.state = 'broken';
    const iv = setInterval(() => {
      countEl.textContent = n;
      if (n-- === 0) { clearInterval(iv); countEl.textContent = ''; breakPage(); }
    }, 380);
  });

  function breakPage() {
    const flash = document.createElement('div');
    flash.className = 'collapse-flash';
    document.body.appendChild(flash);
    setTimeout(() => flash.remove(), 500);

    const selector = '.pop-letter, .tags > span, .section-number, .text-button, .stress-row, .specimen-top > span, .sticker, .stress-warn, .monogram, .main-nav a, .venom-btn, .eyebrow, .stress-copy, .icon-button, .stat-row > div';
    const els = $$(selector).filter((el) => {
      const b = el.getBoundingClientRect();
      return b.bottom > -40 && b.top < innerHeight + 40 && b.width > 0 && !el.closest('.cinematic-intro');
    }).slice(0, 240);
    const bodies = els.map((el) => {
      const b = el.getBoundingClientRect();
      el.classList.add('is-physics');
      return { el, w: b.width, h: b.height, x0: b.left, y0: b.top, x: 0, y: 0, vx: (Math.random() - 0.5) * 5, vy: -Math.random() * 7, rot: 0, vr: (Math.random() - 0.5) * 9, held: false };
    });
    document.body.style.overflow = 'hidden';
    physics = { bodies, g: 0.62, raf: 0 };
    stStatus.textContent = 'COLLAPSED';
    stG.textContent = '1.0 G';
    stPieces.textContent = bodies.length;
    let integrity = 100;
    const intIv = setInterval(() => {
      integrity = Math.max(0, integrity - 8);
      stInt.textContent = integrity + '%';
      stFill.style.width = integrity + '%';
      stFill.dataset.low = integrity < 40;
      if (!integrity || !physics) clearInterval(intIv);
    }, 110);

    let held = null, px = 0, py = 0, pvx = 0, pvy = 0;
    physics.click = (e) => { if (e.target.closest('.is-physics')) { e.preventDefault(); e.stopPropagation(); } };
    physics.down = (e) => {
      const body = bodies.find((b) => b.el === e.target.closest('.is-physics'));
      if (!body) return;
      e.preventDefault();
      held = body; body.held = true; body.el.classList.add('is-held');
      px = e.clientX; py = e.clientY;
    };
    physics.move = (e) => {
      if (!held) return;
      pvx = e.clientX - px; pvy = e.clientY - py;
      held.x += pvx; held.y += pvy;
      px = e.clientX; py = e.clientY;
    };
    physics.up = () => {
      if (!held) return;
      held.vx = pvx; held.vy = pvy; held.vr = pvx * 0.8;
      held.held = false; held.el.classList.remove('is-held'); held = null;
    };
    physics.key = (e) => {
      if (e.key === 'Escape') rebuild();
      if (e.key.toLowerCase() === 'g') { physics.g *= -1; stG.textContent = (physics.g > 0 ? '1.0' : '-1.0') + ' G'; }
      if (e.key.toLowerCase() === 'b') bodies.forEach((b) => {
        const dx = b.x0 + b.x - innerWidth / 2, dy = b.y0 + b.y - innerHeight / 2, d = Math.hypot(dx, dy) || 1;
        b.vx += (dx / d) * 28; b.vy += (dy / d) * 28 - 6; b.vr += (Math.random() - 0.5) * 40;
      });
    };
    addEventListener('click', physics.click, true);
    addEventListener('pointerdown', physics.down);
    addEventListener('pointermove', physics.move);
    addEventListener('pointerup', physics.up);
    addEventListener('keydown', physics.key);

    const toast = document.createElement('div');
    toast.className = 'rebuild-toast';
    toast.innerHTML = 'GRAVITY ON · <kbd>G</kbd> flip · <kbd>B</kbd> blast <button type="button">REBUILD (ESC)</button>';
    toast.querySelector('button').addEventListener('click', rebuild);
    document.body.appendChild(toast);
    physics.toast = toast;

    const step = () => {
      const W = innerWidth, H = innerHeight;
      bodies.forEach((b) => {
        if (b.held) { b.el.style.transform = `translate(${b.x}px, ${b.y}px) rotate(${b.rot}deg)`; return; }
        b.vy += physics.g; b.vx *= 0.995; b.vy *= 0.995;
        b.x += b.vx; b.y += b.vy; b.rot += b.vr; b.vr *= 0.98;
        const left = b.x0 + b.x, top = b.y0 + b.y;
        if (top + b.h > H) { b.y = H - b.h - b.y0; b.vy *= -0.45; b.vx *= 0.85; b.vr *= 0.7; }
        if (top < 0) { b.y = -b.y0; b.vy *= -0.45; b.vx *= 0.85; }
        if (left < 0) { b.x = -b.x0; b.vx *= -0.6; }
        if (left + b.w > W) { b.x = W - b.w - b.x0; b.vx *= -0.6; }
        b.el.style.transform = `translate(${b.x}px, ${b.y}px) rotate(${b.rot}deg)`;
      });
      physics.raf = requestAnimationFrame(step);
    };
    physics.raf = requestAnimationFrame(step);
  }

  function rebuild() {
    if (!physics) return;
    cancelAnimationFrame(physics.raf);
    removeEventListener('click', physics.click, true);
    removeEventListener('pointerdown', physics.down);
    removeEventListener('pointermove', physics.move);
    removeEventListener('pointerup', physics.up);
    removeEventListener('keydown', physics.key);
    physics.toast.remove();
    physics.bodies.forEach((b) => {
      b.el.style.transition = 'transform .85s cubic-bezier(.34,1.56,.64,1)';
      b.el.style.transform = '';
      setTimeout(() => { b.el.classList.remove('is-physics', 'is-held'); b.el.style.transition = ''; }, 900);
    });
    physics = null;
    document.body.style.overflow = '';
    stStatus.textContent = 'STABLE'; stStatus.dataset.state = 'idle';
    stG.textContent = '0.0 G'; stPieces.textContent = '0'; stInt.textContent = '100%';
    stFill.style.width = '100%'; stFill.dataset.low = false;
    cover.classList.remove('is-open'); stressBtn.disabled = true;
    cover.querySelector('span').textContent = 'LIFT COVER';
  }

  /* ------------------------------------------------- CANVAS HELPERS */
  function fitCanvas(c) {
    const dpr = Math.min(devicePixelRatio || 1, 2);
    const b = c.getBoundingClientRect();
    c.width = Math.max(1, b.width * dpr); c.height = Math.max(1, b.height * dpr);
    const ctx = c.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { ctx, w: b.width, h: b.height };
  }
  const visible = new WeakMap();
  const visIO = new IntersectionObserver((es) => es.forEach((e) => visible.set(e.target, e.isIntersecting)));

  /* ------------------------------------ 01 TWIN ILLUSTRATION CANVAS */
  const twin = $('.twin-canvas');
  visIO.observe(twin);
  let tw = fitCanvas(twin);
  const particles = Array.from({ length: 65 }, () => ({ a: Math.random() * Math.PI * 2, r: 0.18 + Math.random() * 0.25, s: 0.002 + Math.random() * 0.006, z: Math.random() }));
  (function twinLoop(t) {
    requestAnimationFrame(twinLoop);
    if (!visible.get(twin)) return;
    const { ctx, w, h } = tw;
    ctx.clearRect(0, 0, w, h);
    const time = (t || 0) / 1000;
    const curves = [
      { c: '#f472b6', amp: 0.16, f: 1, ph: 0 },
      { c: '#d8b4fe', amp: 0.12, f: 1, ph: 1.6 },
      { c: '#a7f3d0', amp: 0.07, f: 3, ph: 0.4 },
    ];
    curves.forEach((cv, i) => {
      ctx.beginPath();
      for (let x = 0; x <= w; x += 4) {
        const u = (x / w) * Math.PI * 2 * cv.f + time * 0.6 + cv.ph;
        const y = h * (0.5 + (i - 1) * 0.06) - Math.sin(u) * Math.exp(Math.cos(u * 0.5) * 0.6) * h * cv.amp;
        x ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
      }
      ctx.strokeStyle = cv.c; ctx.lineWidth = 2; ctx.globalAlpha = 0.88;
      ctx.shadowColor = cv.c; ctx.shadowBlur = 12;
      ctx.stroke();
    });
    ctx.shadowBlur = 0;
    particles.forEach((p) => {
      p.a += reduced ? 0 : p.s;
      const x = w / 2 + Math.cos(p.a) * w * p.r * 1.3;
      const y = h / 2 + Math.sin(p.a) * h * p.r * 0.5;
      ctx.globalAlpha = 0.25 + p.z * 0.6;
      ctx.fillStyle = p.z > 0.5 ? '#f472b6' : '#d8b4fe';
      ctx.beginPath(); ctx.arc(x, y, 1 + p.z * 2, 0, Math.PI * 2); ctx.fill();
    });
    ctx.globalAlpha = 1;
    ctx.font = '10px "IBM Plex Mono", monospace'; ctx.fillStyle = '#cbbad9';
    ctx.fillText('ILLUSTRATIVE RHYTHM · NOT PATIENT DATA', 16, 24);
  })();

  /* -------------------------------------------- 02 PIPELINE ORBITAL */
  const STAGES = [
    { t: 'Sense', k: 'The starting point', b: 'The ESP32-S3 wearable samples PPG, GSR, skin temperature, and motion, framing each reading as a CRC-checked $CP3 packet.', f: 'hardware/esp32s3/endo_twin_wearable' },
    { t: 'Ingest', k: 'Serial · TCP · BLE', b: 'Threaded readers parse packets, reject bad CRCs, auto-reconnect, and flag stale streams — strictly preserving hardware honesty.', f: 'src/serial_io/packet_parser.py' },
    { t: 'Clean', k: 'Signal processing', b: 'Optical PPG filtering and peak detection produce heart rate and quality-gated HRV; GSR and skin temperature are calibrated.', f: 'src/signal_processing/ppg.py' },
    { t: 'Fuse', k: 'Multimodal fusion', b: 'Physiological features fuse with lab panels, symptoms, and menstrual cycle logs inside one patient-scoped context.', f: 'src/fusion/multimodal_fusion.py' },
    { t: 'Predict', k: 'Five isolated branches', b: 'Disease engines run trained models with MAPIE conformal prediction to emit calibrated, uncertainty-aware risk estimates.', f: 'src/disease_branches/' },
    { t: 'Explain', k: 'XAI 2.0 + Abstain', b: 'SHAP attributions and DiCE counterfactual recourse explain each screening estimate; abstain gates trigger on weak data.', f: 'src/disease_modules/xai_explainer.py' },
    { t: 'Learn', k: 'Personal twin baseline', b: 'Each branch’s self-learning twin refines an individualized baseline longitudinally — strictly isolated per patient ID.', f: 'src/disease_branches/branch_self_learning_twin.py' },
  ];
  const tabs = $('.journey-tabs');
  STAGES.forEach((s, i) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.innerHTML = `<span>${String(i + 1).padStart(2, '0')}</span>${s.t}`;
    b.addEventListener('click', () => selectStage(i));
    tabs.appendChild(b);
  });
  let currentStage = 0;
  const story = $('.milestone-story');
  function selectStage(i) {
    currentStage = (i + STAGES.length) % STAGES.length;
    const s = STAGES[currentStage];
    $$('button', tabs).forEach((b, j) => b.setAttribute('aria-pressed', j === currentStage));
    $('#ms-kicker').textContent = s.k;
    $('#ms-title').innerHTML = `${s.t}<span>.</span>`;
    $('#ms-body').textContent = s.b;
    $('#ms-file').textContent = s.f;
    $('#ms-count').textContent = `${String(currentStage + 1).padStart(2, '0')} / ${String(STAGES.length).padStart(2, '0')}`;
    story.classList.remove('is-swapping'); void story.offsetWidth; story.classList.add('is-swapping');
    orbitTarget = -(currentStage / STAGES.length) * Math.PI * 2;
  }
  $('#ms-prev').addEventListener('click', () => selectStage(currentStage - 1));
  $('#ms-next').addEventListener('click', () => selectStage(currentStage + 1));

  const orbit = $('#orbit');
  visIO.observe(orbit);
  let ob = fitCanvas(orbit);
  let orbitAngle = 0, orbitTarget = 0, orbitTilt = 0.44, orbitPaused = reduced, orbitDrag = false, dragX = 0, dragY = 0, autoT = 0;
  $('#orbit-pause').addEventListener('click', (e) => { orbitPaused = !orbitPaused; e.currentTarget.textContent = orbitPaused ? '▶' : '❚❚'; });
  $('#orbit-reset').addEventListener('click', () => { orbitTilt = 0.44; orbitTarget = -(currentStage / STAGES.length) * Math.PI * 2; });
  orbit.addEventListener('pointerdown', (e) => { orbitDrag = true; dragX = e.clientX; dragY = e.clientY; orbit.setPointerCapture(e.pointerId); orbit._moved = 0; });
  orbit.addEventListener('pointermove', (e) => {
    if (!orbitDrag) return;
    orbitTarget += (e.clientX - dragX) * 0.01; orbitTilt = clamp(orbitTilt + (e.clientY - dragY) * 0.004, 0.14, 1.08);
    orbit._moved += Math.abs(e.clientX - dragX) + Math.abs(e.clientY - dragY);
    dragX = e.clientX; dragY = e.clientY;
  });
  orbit.addEventListener('pointerup', (e) => {
    orbitDrag = false;
    if (orbit._moved < 6) {
      const b = orbit.getBoundingClientRect();
      const hit = (orbit._nodes || []).find((n) => Math.hypot(n.x - (e.clientX - b.left), n.y - (e.clientY - b.top)) < n.r + 10);
      if (hit) selectStage(hit.i);
    }
  });
  (function orbitLoop(t) {
    requestAnimationFrame(orbitLoop);
    if (!visible.get(orbit)) return;
    const { ctx, w, h } = ob;
    const time = (t || 0) / 1000;
    if (!orbitPaused && !orbitDrag) { autoT += 1 / 60; if (autoT > 4.5) { autoT = 0; selectStage(currentStage + 1); } }
    orbitAngle = lerp(orbitAngle, orbitTarget, 0.065);
    ctx.clearRect(0, 0, w, h);
    const cx = w / 2, cy = h / 2, R = Math.min(w * 0.37, h * 0.46);
    const core = ctx.createRadialGradient(cx, cy, 0, cx, cy, R * 0.48);
    core.addColorStop(0, '#f472b658'); core.addColorStop(1, 'transparent');
    ctx.fillStyle = core; ctx.beginPath(); ctx.arc(cx, cy, R * 0.48, 0, Math.PI * 2); ctx.fill();
    ctx.font = '700 11px "IBM Plex Mono", monospace'; ctx.textAlign = 'center'; ctx.fillStyle = '#faf5ff';
    ctx.fillText('TWIN', cx, cy + 4);
    ctx.strokeStyle = '#ffffff24'; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.ellipse(cx, cy, R, R * Math.sin(orbitTilt), 0, 0, Math.PI * 2); ctx.stroke();
    const nodes = STAGES.map((s, i) => {
      const a = (i / STAGES.length) * Math.PI * 2 + orbitAngle + Math.PI / 2;
      const z = Math.sin(a);
      return { i, s, x: cx + Math.cos(a) * R, y: cy + z * R * Math.sin(orbitTilt), z };
    });
    const pa = (time * 0.85) % (Math.PI * 2);
    ctx.fillStyle = '#a7f3d0'; ctx.shadowColor = '#a7f3d0'; ctx.shadowBlur = 14;
    ctx.beginPath(); ctx.arc(cx + Math.cos(pa + orbitAngle) * R, cy + Math.sin(pa + orbitAngle) * R * Math.sin(orbitTilt), 3.4, 0, Math.PI * 2); ctx.fill();
    ctx.shadowBlur = 0;
    nodes.forEach((n) => { ctx.strokeStyle = n.i === currentStage ? '#f472b699' : '#ffffff12'; ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(n.x, n.y); ctx.stroke(); });
    nodes.sort((a, b) => a.z - b.z).forEach((n) => {
      const scale = 0.72 + (n.z + 1) * 0.24;
      n.r = 9 * scale + (n.i === currentStage ? 6 : 0);
      ctx.globalAlpha = 0.48 + (n.z + 1) * 0.26;
      ctx.fillStyle = n.i === currentStage ? '#f472b6' : '#292040';
      ctx.strokeStyle = n.i === currentStage ? '#f472b6' : '#d8b4fe';
      ctx.lineWidth = 1.6;
      ctx.beginPath(); ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      if (n.i === currentStage) {
        ctx.strokeStyle = '#f472b658';
        ctx.beginPath(); ctx.arc(n.x, n.y, n.r + 6 + Math.sin(time * 4) * 3, 0, Math.PI * 2); ctx.stroke();
      }
      ctx.fillStyle = '#faf5ff';
      ctx.font = `${n.i === currentStage ? 700 : 500} ${Math.round(12 * scale)}px Manrope, sans-serif`;
      ctx.fillText(n.s.t, n.x, n.y - n.r - 8);
    });
    ctx.globalAlpha = 1;
    orbit._nodes = nodes;
  })();
  selectStage(0);

  /* -------------------------------------------- 03 DISEASE BRANCHES */
  const branchImg = $('#branch-img');
  const branchCap = $('#branch-caption');
  $$('.capability').forEach((d) => {
    d.addEventListener('toggle', () => {
      if (!d.open) return;
      $$('.capability').forEach((o) => { if (o !== d) o.open = false; });
      branchImg.classList.add('is-swapping');
      setTimeout(() => {
        branchImg.src = 'assets/' + d.dataset.img;
        branchCap.textContent = d.dataset.caption || '';
        branchImg.classList.remove('is-swapping');
      }, 240);
    });
  });

  /* ------------------------------------ 04 INTERACTIVE TWIN LAB */
  function switchLab(mode) {
    $$('.lab-tabs button').forEach((b) => b.setAttribute('aria-selected', b.dataset.lab === mode));
    $('#pane-sim').hidden = mode !== 'sim';
    $('#pane-us').hidden = mode !== 'us';
  }
  $$('.lab-tabs button').forEach((b) => b.addEventListener('click', () => switchLab(b.dataset.lab)));

  const simInputs = {
    age: $('#simAge'), bmi: $('#simBmi'), glucose: $('#simGlucose'), bp: $('#simBp'),
    hr: $('#simHr'), hrv: $('#simHrv'), temp: $('#simTemp'), cycle: $('#simCycle'),
  };
  let simIrreg = 1;
  const PRESETS = {
    default: { age: 24, bmi: 27.2, glucose: 104, bp: 124, hr: 78, hrv: 32, temp: 34.2, cycle: 42, irreg: 1 },
    healthy: { age: 25, bmi: 21.6, glucose: 86, bp: 112, hr: 64, hrv: 64, temp: 33.8, cycle: 28, irreg: 0 },
    phenoA:  { age: 27, bmi: 32.4, glucose: 126, bp: 138, hr: 88, hrv: 21, temp: 34.7, cycle: 58, irreg: 1 },
    pots:    { age: 22, bmi: 22.8, glucose: 91, bp: 106, hr: 104, hrv: 18, temp: 33.5, cycle: 31, irreg: 0 },
  };
  function applyPreset(key) {
    const p = PRESETS[key]; if (!p) return;
    Object.keys(simInputs).forEach((k) => { simInputs[k].value = p[k]; });
    simIrreg = p.irreg;
    $('#btnIrreg').classList.toggle('is-on', simIrreg === 1);
    $('#btnReg').classList.toggle('is-on', simIrreg === 0);
    $$('.preset-btn').forEach((b) => b.classList.toggle('is-active', b.dataset.preset === key));
    updateSim();
  }
  $$('.preset-btn').forEach((b) => b.addEventListener('click', () => applyPreset(b.dataset.preset)));
  $('#btnIrreg').addEventListener('click', () => { simIrreg = 1; $('#btnIrreg').classList.add('is-on'); $('#btnReg').classList.remove('is-on'); updateSim(); });
  $('#btnReg').addEventListener('click', () => { simIrreg = 0; $('#btnReg').classList.add('is-on'); $('#btnIrreg').classList.remove('is-on'); updateSim(); });
  Object.values(simInputs).forEach((inp) => inp.addEventListener('input', () => {
    $$('.preset-btn').forEach((b) => b.classList.remove('is-active'));
    updateSim();
  }));

  function updateSim() {
    const age = +simInputs.age.value, bmi = +simInputs.bmi.value, glu = +simInputs.glucose.value;
    const bp = +simInputs.bp.value, hr = +simInputs.hr.value, hrv = +simInputs.hrv.value;
    const temp = +simInputs.temp.value, cyc = +simInputs.cycle.value;
    $('#valAge').textContent = `${age} yrs`;
    $('#valBmi').textContent = `${bmi.toFixed(1)} kg/m²`;
    $('#valGlucose').textContent = `${glu} mg/dL`;
    $('#valBp').textContent = `${bp} mmHg`;
    $('#valHr').textContent = `${hr} bpm`;
    $('#valHrv').textContent = `${hrv} ms`;
    $('#valTemp').textContent = `${temp.toFixed(1)} °C`;
    $('#valCycle').textContent = `${cyc} days`;

    // Illustrative client-side research screening scores
    const gly = clamp(Math.round(((glu - 72) / 68) * 72 + Math.max(0, bmi - 23) * 2.5), 6, 98);
    const cardio = clamp(Math.round(((bp - 96) / 56) * 64 + Math.max(0, hr - 70) * 1.1 + Math.max(0, 44 - hrv) * 0.55), 8, 96);
    const meta = clamp(Math.round(((bmi - 18.5) / 18) * 82 + Math.max(0, glu - 92) * 0.55), 6, 98);
    const endo = clamp(Math.round((simIrreg ? 44 : 6) + Math.max(0, cyc - 31) * 1.35), 6, 98);
    const auto = clamp(Math.round(Math.max(0, 68 - hrv) * 1.2 + Math.max(0, hr - 68) * 0.95), 8, 98);
    const overall = clamp(Math.round(gly * 0.22 + meta * 0.22 + endo * 0.32 + auto * 0.14 + cardio * 0.10), 5, 97);

    $('#simPct').textContent = overall + '%';
    const circ = 414.7;
    const fill = $('#simGaugeFill');
    fill.style.strokeDashoffset = circ * (1 - overall / 100);
    const col = overall >= 68 ? '#f472b6' : overall >= 40 ? '#fed7aa' : '#a7f3d0';
    fill.style.stroke = col;

    const badge = $('#simBadge'), vTitle = $('#simVerdictTitle'), vDesc = $('#simVerdictDesc');
    if (overall >= 68) {
      badge.textContent = 'ELEVATED SCREENING SIGNAL · PHENOTYPE A/B PATTERN';
      vTitle.textContent = 'High Oligomenorrheic & Metabolic Strain';
      vDesc.textContent = 'Strong multi-axis elevation across cycle regularity, glycemic load, and autonomic recovery. Research screening signal only — refer to a clinician.';
    } else if (overall >= 40) {
      badge.textContent = 'MODERATE SCREENING SIGNAL';
      vTitle.textContent = 'Borderline Infradian Regulatory Strain';
      vDesc.textContent = 'Moderate shifts in metabolic or autonomic balance detected in this playground. Real desktop models apply MAPIE conformal bands & longitudinal tracking.';
    } else {
      badge.textContent = 'LOW SCREENING SIGNAL · NORMATIVE RANGE';
      vTitle.textContent = 'Balanced Homeostatic & Autonomic Profile';
      vDesc.textContent = 'Entered inputs sit near normative baseline intervals across metabolic, cycle, and autonomic axes.';
    }
    const lo = clamp(overall - 8, 1, 95), hi = clamp(overall + 8, 5, 99);
    $('#simCI').textContent = `Demo uncertainty band: ${lo}% – ${hi}% · Illustrative heuristic (not medical advice)`;

    const bars = [
      ['#cGly', '#bGly', gly], ['#cCardio', '#bCardio', cardio], ['#cMeta', '#bMeta', meta],
      ['#cEndo', '#bEndo', endo], ['#cAuto', '#bAuto', auto],
    ];
    bars.forEach(([lbl, bar, val]) => {
      $(lbl).textContent = val + '%';
      const el = $(bar);
      el.style.width = val + '%';
      el.style.background = val >= 68 ? '#f472b6' : val >= 42 ? '#d8b4fe' : '#a7f3d0';
    });

    const drivers = [
      { k: `Cycle (${cyc}d · ${simIrreg ? 'Irreg' : 'Reg'})`, v: endo },
      { k: `Fasting Glucose (${glu})`, v: gly },
      { k: `BMI (${bmi.toFixed(1)})`, v: meta },
      { k: `HRV RMSSD (${hrv} ms)`, v: auto },
      { k: `Resting HR (${hr} bpm)`, v: cardio },
    ].sort((a, b) => b.v - a.v).slice(0, 4);
    $('#simDrivers').innerHTML = drivers.map((d) => `<span>${d.k} · ${d.v}%</span>`).join('');
  }
  updateSim();

  // Ultrasound AI demo controls
  $('#usToggle').addEventListener('click', (e) => {
    const on = e.currentTarget.classList.toggle('is-on');
    e.currentTarget.textContent = on ? 'AI Contours: ON' : 'AI Contours: OFF';
    $('#usOverlay').classList.toggle('is-hidden', !on);
  });
  $('#usZoom').addEventListener('click', (e) => {
    const z = $('#usSvg').classList.toggle('is-zoomed');
    e.currentTarget.classList.toggle('is-on', z);
    e.currentTarget.textContent = z ? 'Zoom: 1.4×' : 'Zoom: 1.0×';
  });

  /* ------------------------------------ 05 PLATFORM HORIZONTAL RAIL */
  const pin = $('.project-pin');
  const viewport = $('.project-viewport');
  const track = $('.project-track');
  const railMQ = matchMedia('(min-width: 1000px) and (min-height: 650px) and (prefers-reduced-motion: no-preference)');
  function sizeRail() {
    if (!railMQ.matches) { pin.style.removeProperty('--pin-h'); track.style.removeProperty('--rail-x'); return; }
    const dist = Math.max(0, track.scrollWidth - viewport.clientWidth + 80);
    pin.style.setProperty('--pin-h', viewport.offsetHeight + dist + 'px');
    pin._dist = dist;
    updateRail();
  }
  function updateRail() {
    if (!railMQ.matches) return;
    const b = pin.getBoundingClientRect();
    const total = b.height - viewport.offsetHeight;
    const headerH = parseFloat(getComputedStyle(doc).getPropertyValue('--header')) || 72;
    const p = clamp(-(b.top - (headerH + 34)) / (total || 1), 0, 1);
    track.style.setProperty('--rail-x', -p * (pin._dist || 0) + 'px');
  }
  addEventListener('scroll', updateRail, { passive: true });
  addEventListener('resize', sizeRail);
  railMQ.addEventListener('change', sizeRail);
  addEventListener('load', sizeRail);
  sizeRail();

  /* ------------------------------------ 06 SYNTHETIC PPG SCOPE */
  const scope = $('#scope');
  visIO.observe(scope);
  let sc = fitCanvas(scope);
  const buf = [];
  let phase = 0, hr = 72, gsr = 2.4, temp = 33.1, lastRead = 0;
  function ppgWave(p) {
    const x = p % 1;
    return Math.exp(-Math.pow((x - 0.18) / 0.07, 2)) + 0.36 * Math.exp(-Math.pow((x - 0.45) / 0.09, 2));
  }
  // Pre-seed waveform so it's immediately rich on first frame
  for (let i = 0; i < 220; i++) { phase += hr / 60 / 120; buf.push(ppgWave(phase) + (Math.random() - 0.5) * 0.03); }
  $('#r-hr').textContent = hr; $('#r-gsr').textContent = gsr.toFixed(1); $('#r-temp').textContent = temp.toFixed(1);

  (function scopeLoop(t) {
    requestAnimationFrame(scopeLoop);
    if (!visible.get(scope)) return;
    const { ctx, w, h } = sc;
    const steps = reduced ? 0 : 2;
    for (let i = 0; i < steps; i++) { phase += hr / 60 / 120; buf.push(ppgWave(phase) + (Math.random() - 0.5) * 0.035); }
    while (buf.length > w / 2) buf.shift();
    ctx.clearRect(0, 0, w, h);
    ctx.beginPath();
    buf.forEach((v, i) => { const x = i * 2, y = h * 0.78 - v * h * 0.55; i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); });
    ctx.strokeStyle = '#a7f3d0'; ctx.lineWidth = 2; ctx.shadowColor = '#a7f3d0'; ctx.shadowBlur = 10; ctx.stroke(); ctx.shadowBlur = 0;
    if (buf.length) {
      const x = (buf.length - 1) * 2, y = h * 0.78 - buf[buf.length - 1] * h * 0.55;
      ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(x, y, 3, 0, Math.PI * 2); ctx.fill();
    }
    if ((t || 0) - lastRead > 950) {
      lastRead = t || 0;
      hr = clamp(hr + (Math.random() - 0.5) * 3, 62, 86);
      gsr = clamp(gsr + (Math.random() - 0.5) * 0.18, 1.5, 4.0);
      temp = clamp(temp + (Math.random() - 0.5) * 0.07, 32.5, 34.0);
      $('#r-hr').textContent = Math.round(hr);
      $('#r-gsr').textContent = gsr.toFixed(1);
      $('#r-temp').textContent = temp.toFixed(1);
    }
  })();

  /* -------------------------------- 07 INTERACTIVE 3D CONTACT CUBE */
  const cubeStage = $('#cube-stage');
  const cubeEl = $('#cube3d');
  let cRx = -20, cRy = 30, cVx = 0, cVy = 0.25, cDrag = false, cMoved = 0, cX = 0, cY = 0;
  cubeStage.addEventListener('pointerdown', (e) => {
    cDrag = true; cMoved = 0; cX = e.clientX; cY = e.clientY;
    cubeStage.setPointerCapture(e.pointerId);
  });
  cubeStage.addEventListener('pointermove', (e) => {
    if (!cDrag) return;
    const dx = e.clientX - cX, dy = e.clientY - cY;
    cRy += dx * 0.55; cRx -= dy * 0.55;
    cVy = dx * 0.15; cVx = -dy * 0.15;
    cMoved += Math.abs(dx) + Math.abs(dy);
    cX = e.clientX; cY = e.clientY;
  });
  cubeStage.addEventListener('pointerup', () => { cDrag = false; });
  $$('.cube-face', cubeEl).forEach((f) => {
    f.addEventListener('click', (e) => {
      if (cMoved > 8) { e.preventDefault(); return; }
      const href = f.dataset.href;
      if (f.dataset.external) window.open(href, '_blank', 'noopener,noreferrer');
      else if (href.startsWith('#')) document.querySelector(href)?.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth' });
      else location.href = href;
    });
  });
  if (!reduced) {
    (function cubeLoop() {
      if (!cDrag) {
        cRy += cVy; cRx += cVx;
        cVy = lerp(cVy, 0.28, 0.03);
        cVx = lerp(cVx, 0, 0.05);
      }
      cubeEl.style.transform = `rotateX(${cRx}deg) rotateY(${cRy}deg)`;
      requestAnimationFrame(cubeLoop);
    })();
  }

  // Contact form & Copy URL
  $('#contact-form').addEventListener('submit', (e) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    const note = `From: ${fd.get('name')} <${fd.get('email')}>\n\n${fd.get('message')}`;
    const status = $('#form-status');
    if (navigator.clipboard?.writeText) {
      navigator.clipboard.writeText(note).then(() => {
        status.textContent = '✓ Message copied to clipboard (local-first static site — zero third-party servers).';
      }).catch(() => {
        status.textContent = '✓ Message prepared locally. Connect via GitHub Issues or Discussions.';
      });
    } else {
      status.textContent = '✓ Message prepared locally. Connect via GitHub.';
    }
    e.currentTarget.reset();
  });
  $('#copy-repo').addEventListener('click', (e) => {
    const btn = e.currentTarget;
    navigator.clipboard?.writeText('https://github.com/aviralsingh839/endo-twin-nexus-v8.3').catch(() => {});
    btn.textContent = '✓';
    setTimeout(() => { btn.textContent = '⧉'; }, 1400);
  });

  /* ------------------------------------ ORANGE FOOTER FALLING LETTERS */
  const fallWrap = $('#fall-name');
  if (fallWrap) {
    const lines = (fallWrap.dataset.lines || 'Endo-Twin|Nexus.').split('|');
    fallWrap.innerHTML = lines.map((line) =>
      `<span class="fall-line">${[...line].map((ch) => `<span class="fall-letter">${ch}</span>`).join('')}</span>`
    ).join('');
    if (finePointer && !reduced) {
      $$('.fall-letter', fallWrap).forEach((l) => {
        l.addEventListener('pointerenter', () => {
          const rot = (Math.random() - 0.5) * 26;
          l.style.transform = `translateY(16px) rotate(${rot}deg)`;
          setTimeout(() => { l.style.transform = ''; }, 550);
        });
      });
    }
  }


  /* --------------------------------------- PASTEL LIGHT / VELVET LAVENDER TOGGLE */
  const themeToggle = $("#theme-toggle");
  if (themeToggle) {
    const applyTheme = (light) => {
      doc.classList.toggle("pastel-light", light);
      themeToggle.setAttribute("aria-pressed", String(light));
      themeToggle.textContent = light ? "🌙 Velvet" : "☀️ Pastel";
    };
    try {
      if (localStorage.getItem("et-showcase-pastel") === "light") applyTheme(true);
    } catch (e) {}
    themeToggle.addEventListener("click", () => {
      const next = !doc.classList.contains("pastel-light");
      applyTheme(next);
      try { localStorage.setItem("et-showcase-pastel", next ? "light" : "velvet"); } catch (e) {}
    });
  }

  /* --------------------------------------- 03B TRUST CHALLENGE MINI-GAME */
  const trustCard = $("#trustCard");
  if (trustCard) {
    const TRUST_CASES = [
      {
        title: "Ananya (22) — The \"Normal\" Day-14 Clinic Lab",
        story: "Ananya visits a clinic once a year for fatigue and 41-day cycles. Her single fasting blood test on Day 14 looks borderline normal, so she is told to just drink more water.",
        metrics: [
          { k: "Cycle Length", v: "41 days" },
          { k: "Single-Day Glucose", v: "94 mg/dL (Normal)" },
          { k: "Clinic Visit", v: "6 minutes" },
          { k: "Ovulation Confirmed?", v: "Unknown" }
        ],
        insight: "Across 28 days, her wearable shows a flat basal skin temperature (no luteal rise), elevated LH/FSH rhythm signal, and declining overnight HRV — classic anovulatory PCOS screening markers.",
        factors: [
          { name: "No Post-Ovulation Temp Shift", pct: 86, col: "#f472b6" },
          { name: "Cycle Irregularity (>35d)", pct: 82, col: "#d8b4fe" },
          { name: "Model Certainty", pct: 91, col: "#a7f3d0" }
        ],
        choices: [
          { text: "Trust the 1-day test — tell her everything is totally fine.", ok: false },
          { text: "Flag elevated PCOS screening risk & export a 28-day summary for her OB-GYN.", ok: true },
          { text: "Prescribe hormone medication directly from the app.", ok: false }
        ],
        good: "Spot on! Single-day labs easily miss ovulatory rhythm. Sharing a clear 28-day Rotterdam summary helps her doctor run the right targeted labs — while staying strictly a screening assistant.",
        bad: "Not quite — dismissing 41-day cycles misses early PCOS signs, while prescribing directly is unsafe. The trustworthy path is flagging the 28-day pattern for a clinician.",
        takeaway: "Trust Proof #1 · Continuous 28-day rhythm tracking spots hidden patterns without pretending to be a doctor."
      },
      {
        title: "Meera (26) — Finals Week & Loose Wearable Band",
        story: "During final exams, Meera sleeps 4 hours, drinks 3 coffees, and wears her band loosely. Overnight HRV drops sharply for 2 nights.",
        metrics: [
          { k: "Sleep Duration", v: "4.1 hrs" },
          { k: "Overnight HRV", v: "24 ms (Drop)" },
          { k: "Sensor Contact", v: "44% (Loose)" },
          { k: "Cycle History", v: "Regular 28d" }
        ],
        insight: "ENDO-TWIN detects poor sensor contact (44%) + an acute 2-day stress spike. Its Uncertainty Gate ABSTAINS from raising an endocrine alarm and suggests a calm re-check after rest.",
        factors: [
          { name: "Signal Quality (Below Gate)", pct: 44, col: "#fed7aa" },
          { name: "Acute Stress Confounder", pct: 88, col: "#f472b6" },
          { name: "Endocrine Alarm", pct: 12, col: "#a7f3d0" }
        ],
        choices: [
          { text: "Fire an urgent \"High PCOS / Heart Risk!\" alert right away.", ok: false },
          { text: "Abstain honestly (\"Low signal confidence\") & re-check after normal rest.", ok: true },
          { text: "Silently fabricate smooth sensor numbers so the graph looks clean.", ok: false }
        ],
        good: "Exactly right! Most health apps panic users during stressful weeks or fake smooth charts. Our Uncertainty Gate protects women from anxiety-inducing false alarms.",
        bad: "Real clinical trust comes from honesty: firing a scary false alarm during finals week (or faking data) breaks trust. Honest abstention is what separates safe AI from hype.",
        takeaway: "Trust Proof #2 · Our Uncertainty Gate says \"I need a cleaner reading\" instead of guessing or fabricating data."
      },
      {
        title: "Priya (31) — Subtle Lean PCOS Drift Over 3 Cycles",
        story: "Priya feels sluggish after meals with mild acne, though her BMI is 22.4. A routine checkup only glances at BMI and orders no hormone or metabolic labs.",
        metrics: [
          { k: "BMI", v: "22.4 (Lean)" },
          { k: "Post-Meal Energy", v: "Sluggish" },
          { k: "3-Cycle Trend", v: "29d → 34d → 37d" },
          { k: "Standard Checkup", v: "No labs ordered" }
        ],
        insight: "Comparing Priya against her OWN personal baseline locally, her Twin spots +8 days of cycle lengthening and rising nocturnal autonomic variance — flagging Lean PCOS screening early.",
        factors: [
          { name: "3-Cycle Drift vs Personal Baseline", pct: 79, col: "#d8b4fe" },
          { name: "Autonomic / HRV Shift", pct: 74, col: "#f472b6" },
          { name: "On-Device Privacy (Local SQLite)", pct: 100, col: "#a7f3d0" }
        ],
        choices: [
          { text: "Assume lean women cannot have PCOS or insulin resistance.", ok: false },
          { text: "Upload her private cycle logs to an ad-funded cloud server.", ok: false },
          { text: "Compare against her personal baseline locally & suggest a gentle OB-GYN check.", ok: true }
        ],
        good: "Brilliant! Lean PCOS is frequently missed by population BMI cutoffs. Self-learning personal baselines — stored 100% locally — catch subtle shifts months earlier.",
        bad: "Lean PCOS is very real and often overlooked! Personal on-device baselines catch gradual shifts privately without judging women by a one-size-fits-all BMI cutoff.",
        takeaway: "Trust Proof #3 · Self-learning personal baselines + 100% local privacy spot subtle shifts without BMI bias."
      }
    ];

    let tIdx = 0, tScore = 0, tDone = false;
    const rPill = $("#trustRoundPill"), cTitle = $("#trustCaseTitle"), sPill = $("#trustScorePill");
    const sStory = $("#trustSnapStory"), sMetrics = $("#trustSnapMetrics");
    const tLocked = $("#trustLocked"), tUnlocked = $("#trustUnlocked"), tReveal = $("#trustRevealBtn");
    const tInsight = $("#trustTwinInsight"), tFactors = $("#trustTwinFactors");
    const tChoices = $("#trustChoices"), tFb = $("#trustFeedback");
    const tFbHead = $("#trustFeedbackHead"), tFbBody = $("#trustFeedbackBody"), tTake = $("#trustTakeaway"), tNext = $("#trustNextBtn");

    function renderTrustCase() {
      tDone = false;
      const c = TRUST_CASES[tIdx];
      rPill.textContent = `Case ${tIdx + 1} of ${TRUST_CASES.length}`;
      cTitle.textContent = c.title;
      sStory.textContent = c.story;
      sMetrics.innerHTML = c.metrics.map(m => `<div class="trust-metric-box"><span>${m.k}</span><strong>${m.v}</strong></div>`).join("");
      tLocked.hidden = false;
      tUnlocked.hidden = true;
      tReveal.disabled = false;
      tReveal.textContent = "Turn On Twin Lens";
      tInsight.textContent = c.insight;
      tFactors.innerHTML = c.factors.map(f => `
        <div class="trust-factor-row">
          <div class="trust-factor-head"><span>${f.name}</span><strong>${f.pct}%</strong></div>
          <div class="trust-bar-track"><div class="trust-bar-fill" style="width:${f.pct}%;background:${f.col}"></div></div>
        </div>
      `).join("");
      tChoices.innerHTML = c.choices.map((ch, i) => `<button type="button" class="trust-choice-btn" data-i="${i}">${ch.text}</button>`).join("");
      tFb.hidden = true;
      $$(".trust-choice-btn", tChoices).forEach(btn => {
        btn.addEventListener("click", () => pickTrustChoice(Number(btn.dataset.i)));
      });
    }

    tReveal.addEventListener("click", () => {
      tLocked.hidden = true;
      tUnlocked.hidden = false;
      tReveal.disabled = true;
      tReveal.textContent = "✓ Twin Lens Active";
    });

    function pickTrustChoice(idx) {
      if (tDone) return;
      tDone = true;
      tLocked.hidden = true;
      tUnlocked.hidden = false;
      tReveal.disabled = true;
      tReveal.textContent = "✓ Twin Lens Active";
      const c = TRUST_CASES[tIdx];
      const ok = c.choices[idx].ok;
      if (ok) tScore++;
      sPill.textContent = `Trust Score: ${tScore} / ${TRUST_CASES.length}`;
      $$(".trust-choice-btn", tChoices).forEach((b, i) => {
        if (c.choices[i].ok) b.classList.add("is-right");
        else if (i === idx && !ok) b.classList.add("is-wrong");
      });
      tFbHead.textContent = ok ? "✨ Correct! You spotted what builds real clinical trust." : "💡 Good try — here is why the Twin handled it differently:";
      tFbBody.textContent = ok ? c.good : c.bad;
      tTake.textContent = c.takeaway;
      tNext.textContent = tIdx < TRUST_CASES.length - 1 ? "Next Case →" : "Play Again ↻";
      tFb.hidden = false;
    }

    tNext.addEventListener("click", () => {
      if (tIdx < TRUST_CASES.length - 1) tIdx++;
      else { tIdx = 0; tScore = 0; sPill.textContent = `Trust Score: 0 / ${TRUST_CASES.length}`; }
      renderTrustCase();
    });
    renderTrustCase();
  }


  /* --------------------------------------- 03C MYTH-BUSTER FLASHMENU */
  const flashGrid = $("#flashGrid");
  if (flashGrid) {
    const MYTH_CARDS = [
      {
        id: "m1", cat: "pcos", tag: "MYTH #01 · PCOS & CYCLES",
        q: "“If my single blood test came back normal, my hormones must be completely fine.”",
        fact: "Hormones fluctuate daily across a 28-day infradian cycle. A single 5-minute snapshot often misses anovulation, luteal defects, or subtle LH/FSH rhythm shifts.",
        help: "Our 28-day Personal Hormone Twin tracks continuous overnight PPG/HRV, skin temp, and cycle rhythm to surface multi-week trends for your OB-GYN."
      },
      {
        id: "m2", cat: "body", tag: "MYTH #02 · LEAN & WEIGHT",
        q: "“Only overweight women get PCOS or insulin resistance.”",
        fact: "Up to 20–30% of women with PCOS have a normal or lean BMI (Lean PCOS) and can still experience insulin resistance, irregular ovulation, and elevated androgens.",
        help: "ENDO-TWIN compares you against YOUR OWN self-learning baseline instead of relying on population BMI cutoffs, flagging subtle metabolic drift early."
      },
      {
        id: "m3", cat: "pcos", tag: "MYTH #03 · ROTTERDAM 2023",
        q: "“You must have ovarian cysts on an ultrasound to have PCOS.”",
        fact: "False! Under the Rotterdam 2023 consensus, PCOS requires any 2 of 3 criteria: irregular ovulation, hyperandrogenism, or polycystic ovarian morphology — cysts are not mandatory.",
        help: "Our Rotterdam 2023 phenotyping engine screens all 4 phenotypes (A–D) and also includes an assistive Ultrasound Follicle CV module when scans are available."
      },
      {
        id: "m4", cat: "multi", tag: "MYTH #04 · ENDOMETRIOSIS",
        q: "“Debilitating period pain and pelvic fatigue are just normal cramps.”",
        fact: "Severe pain that disrupts school, work, or sleep is NOT normal — endometriosis takes an average of 7–10 years to be recognized because symptoms are dismissed.",
        help: "Our dedicated Endometriosis branch tracks pain patterns, autonomic HRV strain, and inflammatory flares across cycles into a clear doctor-ready timeline."
      },
      {
        id: "m5", cat: "multi", tag: "MYTH #05 · THYROID & POTS",
        q: "“PCOS, thyroid fatigue, and dizziness when standing are unrelated.”",
        fact: "Endocrine and autonomic systems overlap closely: hypothyroidism mimics PCOS cycle delays, while autonomic/POTS heart-rate spikes often co-occur with hormonal flares.",
        help: "ENDO-TWIN runs 5 coordinated screening branches (PCOS, Endometriosis, Thyroid, Glycemic/Diabetes, and Autonomic/POTS) so overlapping signals aren’t missed."
      },
      {
        id: "m6", cat: "body", tag: "MYTH #06 · STRESS & CYCLES",
        q: "“Missed periods are just stress and will always fix themselves.”",
        fact: "Acute exam or work stress can delay ovulation temporarily, but persistent cycles >35 days deserve screening for PCOS, thyroid shifts, or metabolic stress.",
        help: "Our model separates short-term cortisol/sleep dips from multi-cycle endocrine drift — so you get calm clarity instead of guesswork."
      },
      {
        id: "m7", cat: "ai", tag: "MYTH #07 · HONEST AI",
        q: "“Health AI apps always guess — even when sensor readings are messy.”",
        fact: "Black-box apps often force a prediction on noisy data, creating scary false alarms that erode trust.",
        help: "ENDO-TWIN enforces an explicit Uncertainty Gate: when wearable signal quality is low, the model honestly abstains and asks for a cleaner reading."
      },
      {
        id: "m8", cat: "ai", tag: "MYTH #08 · PRIVACY & CLINICIANS",
        q: "“AI apps replace doctors and sell my private cycle data to the cloud.”",
        fact: "No AI app should ever diagnose you or monetize intimate reproductive health logs.",
        help: "ENDO-TWIN is 100% local-first (on-device SQLite, strict patient isolation) and frames outputs strictly as research/risk-screening support to empower your clinician visit."
      }
    ];

    let activeCat = "all";
    const busted = new Set();
    const progressEl = $("#flashProgress");

    function updateProgress() {
      progressEl.textContent = `Busted: ${busted.size} / ${MYTH_CARDS.length}`;
    }

    function renderFlashCards() {
      const items = activeCat === "all" ? MYTH_CARDS : MYTH_CARDS.filter(c => c.cat === activeCat);
      flashGrid.innerHTML = items.map(c => {
        const flipped = busted.has(c.id) ? " is-flipped" : "";
        return `
          <article class="flash-card${flipped}" data-id="${c.id}" tabindex="0" role="button" aria-pressed="${busted.has(c.id)}" aria-label="Flip myth card: ${c.q}">
            <div class="flash-inner">
              <div class="flash-face flash-front">
                <div>
                  <span class="flash-tag">${c.tag}</span>
                  <h3 class="flash-q">${c.q}</h3>
                </div>
                <div class="flash-hint">
                  <span>Tap to bust this myth</span>
                  <span>↻ Flip</span>
                </div>
              </div>
              <div class="flash-face flash-back">
                <div>
                  <span class="flash-tag">✓ FACT + HOW TWIN HELPS</span>
                  <p class="flash-fact">${c.fact}</p>
                </div>
                <div class="flash-help">
                  <strong>✨ How ENDO-TWIN Helps</strong>
                  ${c.help}
                </div>
              </div>
            </div>
          </article>
        `;
      }).join("");

      $$(".flash-card", flashGrid).forEach(card => {
        const toggle = () => {
          const id = card.dataset.id;
          const nowFlipped = card.classList.toggle("is-flipped");
          card.setAttribute("aria-pressed", String(nowFlipped));
          if (nowFlipped) busted.add(id); else busted.delete(id);
          updateProgress();
        };
        card.addEventListener("click", toggle);
        card.addEventListener("keydown", (e) => {
          if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(); }
        });
      });
    }

    $$(".flash-tab", $("#flashTabs")).forEach(tab => {
      tab.addEventListener("click", () => {
        activeCat = tab.dataset.cat;
        $$(".flash-tab", $("#flashTabs")).forEach(t => {
          const on = t === tab;
          t.classList.toggle("is-active", on);
          t.setAttribute("aria-selected", String(on));
        });
        renderFlashCards();
      });
    });

    $("#flashFlipAll")?.addEventListener("click", () => {
      const items = activeCat === "all" ? MYTH_CARDS : MYTH_CARDS.filter(c => c.cat === activeCat);
      items.forEach(c => busted.add(c.id));
      updateProgress();
      renderFlashCards();
    });

    $("#flashReset")?.addEventListener("click", () => {
      busted.clear();
      updateProgress();
      renderFlashCards();
    });

    updateProgress();
    renderFlashCards();
  }

  addEventListener('resize', () => { tw = fitCanvas(twin); ob = fitCanvas(orbit); sc = fitCanvas(scope); });
})();
