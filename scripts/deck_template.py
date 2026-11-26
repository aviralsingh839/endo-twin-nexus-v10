#!/usr/bin/env python3
"""
ENDO-TWIN NEXUS V9.0 - Interactive HTML Presentation Deck Generator
Generates a standalone, zero-dependency, responsive 16:9 HTML slide deck
matching the exact color scheme, gradients, and in-depth content of the PowerPoint presentation.
Supports keyboard navigation (Arrow keys / Space / PageUp / PageDown / F for Fullscreen).
"""

import os

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>ENDO-TWIN NEXUS V9.0 — Master Presentation Deck</title>
<style>
  :root {
    --bg-dark: #080c16;
    --bg-card: #101a2e;
    --bg-card-alt: #0d1626;
    --border-card: #1d2c47;
    --border-hi: #2e466e;
    --grad-indigo: #4f46e5;
    --grad-blue: #3b82f6;
    --grad-cyan: #06b6d4;
    --cyan: #38bdf8;
    --emerald: #34d399;
    --amber: #fbbf24;
    --coral: #f87171;
    --purple: #a78bfa;
    --teal: #14b8a6;
    --text-title: #f8fafc;
    --text-sub: #94a3b8;
    --text-body: #cbd5e1;
    --text-muted: #64748b;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    background-color: #03060c;
    color: var(--text-body);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    overflow: hidden;
    height: 100vh;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
  }

  /* Presentation Container (16:9 Widescreen Fixed Aspect Ratio) */
  #deck-container {
    position: relative;
    width: 95vw;
    height: 53.4375vw; /* 16:9 */
    max-height: 92vh;
    max-width: 163.55vh;
    background: var(--bg-dark);
    border-radius: 12px;
    box-shadow: 0 25px 60px rgba(0, 0, 0, 0.8), 0 0 0 1px var(--border-card);
    overflow: hidden;
  }

  .slide {
    position: absolute;
    inset: 0;
    padding: 2.2% 4.5% 3.2% 4.5%;
    display: none;
    flex-direction: column;
    background: radial-gradient(circle at 80% 20%, rgba(20, 32, 65, 0.35) 0%, rgba(8, 12, 22, 1) 70%);
  }
  .slide.active { display: flex; }

  /* Header System */
  .slide-header { margin-bottom: 1.2%; position: relative; }
  .eyebrow-pill {
    display: inline-block;
    padding: 3px 10px;
    background: rgba(16, 28, 54, 0.9);
    border: 1px solid rgba(56, 189, 248, 0.4);
    border-radius: 999px;
    color: var(--cyan);
    font-size: 0.68rem;
    font-weight: 700;
    letter-spacing: 0.8px;
    text-transform: uppercase;
    margin-bottom: 4px;
  }
  .slide-title {
    color: var(--text-title);
    font-size: 1.55rem;
    font-weight: 800;
    line-height: 1.2;
    letter-spacing: -0.3px;
  }
  .slide-subtitle {
    color: var(--text-sub);
    font-size: 0.82rem;
    margin-top: 3px;
    font-weight: 500;
  }
  .gradient-ribbon {
    height: 3px;
    width: 100%;
    background: linear-gradient(90deg, var(--grad-indigo), var(--grad-blue), var(--grad-cyan));
    border-radius: 2px;
    margin-top: 8px;
  }

  /* Body Content Layouts */
  .slide-body {
    flex: 1;
    display: flex;
    gap: 1.2rem;
    min-height: 0;
  }
  .col-2 { display: grid; grid-template-columns: 1fr 1.35fr; gap: 1.2rem; flex: 1; min-height: 0; }
  .col-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.1rem; flex: 1; min-height: 0; }
  .col-4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; flex: 1; min-height: 0; }
  .col-5 { display: grid; grid-template-columns: repeat(5, 1fr); gap: 0.8rem; flex: 1; min-height: 0; }
  .grid-2x2 { display: grid; grid-template-columns: 1fr 1fr; grid-template-rows: 1fr 1fr; gap: 1rem; flex: 1; min-height: 0; }

  /* Reusable Cards */
  .card {
    background: var(--bg-card);
    border: 1px solid var(--border-card);
    border-radius: 10px;
    padding: 1rem;
    display: flex;
    flex-direction: column;
    position: relative;
    overflow: hidden;
  }
  .card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    background: linear-gradient(90deg, var(--grad-indigo), var(--grad-blue), var(--grad-cyan));
  }
  .card-title {
    font-size: 0.82rem;
    font-weight: 800;
    letter-spacing: 0.5px;
    text-transform: uppercase;
    margin-bottom: 0.65rem;
    color: var(--cyan);
  }

  /* Bullet Lists */
  .bullet-list { list-style: none; display: flex; flex-direction: column; gap: 0.55rem; font-size: 0.76rem; }
  .bullet-list li { display: flex; gap: 0.4rem; line-height: 1.35; }
  .bullet-sym { font-weight: 800; flex-shrink: 0; }
  .bullet-strong { color: var(--text-title); font-weight: 700; }

  /* KPI Box */
  .kpi-card {
    background: var(--bg-card);
    border: 1px solid var(--border-card);
    border-radius: 10px;
    padding: 0.85rem 1rem;
    position: relative;
    display: flex;
    flex-direction: column;
    justify-content: center;
  }
  .kpi-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    background: linear-gradient(90deg, var(--grad-indigo), var(--grad-blue), var(--grad-cyan));
  }
  .kpi-val { font-size: 1.8rem; font-weight: 900; line-height: 1; font-family: monospace; }
  .kpi-lbl { color: var(--text-title); font-size: 0.82rem; font-weight: 700; margin-top: 4px; }
  .kpi-sub { color: var(--text-sub); font-size: 0.68rem; margin-top: 2px; }

  /* Tables */
  .table-container { width: 100%; overflow: hidden; border-radius: 6px; border: 1px solid var(--border-card); font-size: 0.72rem; }
  table { width: 100%; border-collapse: collapse; text-align: left; }
  th { background: #162444; color: var(--cyan); font-weight: 800; padding: 6px 10px; text-transform: uppercase; font-size: 0.68rem; letter-spacing: 0.5px; }
  td { padding: 5px 10px; border-bottom: 1px solid rgba(29, 44, 71, 0.5); }
  tr:nth-child(even) td { background: var(--bg-card-alt); }
  tr:nth-child(odd) td { background: var(--bg-card); }
  tr:last-child td { border-bottom: none; }

  /* Footer */
  .slide-footer {
    height: 1.8rem;
    margin-top: 0.8rem;
    border-top: 1px solid var(--border-card);
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 0.68rem;
    color: var(--text-muted);
  }
  .slide-counter { font-family: monospace; color: var(--cyan); font-weight: 700; }

  /* Controls Overlay */
  #controls {
    margin-top: 10px;
    display: flex;
    gap: 15px;
    align-items: center;
    color: var(--text-sub);
    font-size: 0.8rem;
  }
  button {
    background: #142038;
    color: var(--text-title);
    border: 1px solid var(--border-card);
    padding: 6px 14px;
    border-radius: 6px;
    font-weight: 700;
    cursor: pointer;
    font-size: 0.78rem;
    transition: all 0.2s ease;
  }
  button:hover { background: #1d2e52; border-color: var(--cyan); }
  .progress-bar-container { width: 220px; height: 6px; background: #162035; border-radius: 3px; overflow: hidden; }
  .progress-fill { height: 100%; width: 4%; background: linear-gradient(90deg, var(--grad-indigo), var(--cyan)); transition: width 0.25s ease; }
</style>
</head>
<body>

<div id="deck-container">
  <!-- SLIDES INJECTED HERE -->
  __SLIDES_HTML__
</div>

<div id="controls">
  <button id="prev-btn" onclick="prevSlide()">◀ Prev (←)</button>
  <div class="progress-bar-container"><div id="progress" class="progress-fill"></div></div>
  <span id="counter-txt">Slide 01 / 26</span>
  <button id="next-btn" onclick="nextSlide()">Next (→) ▶</button>
  <button onclick="toggleFullScreen()">⛶ Fullscreen (F)</button>
</div>

<script>
  let currentSlide = 0;
  const slides = document.querySelectorAll('.slide');
  const totalSlides = slides.length;

  function showSlide(index) {
    if (index < 0) index = 0;
    if (index >= totalSlides) index = totalSlides - 1;
    slides.forEach((s, idx) => {
      s.classList.toggle('active', idx === index);
    });
    currentSlide = index;
    document.getElementById('counter-txt').innerText = `Slide ${String(index + 1).padStart(2, '0')} / ${String(totalSlides).padStart(2, '0')}`;
    document.getElementById('progress').style.width = `${((index + 1) / totalSlides) * 100}%`;
  }

  function nextSlide() { showSlide(currentSlide + 1); }
  function prevSlide() { showSlide(currentSlide - 1); }

  function toggleFullScreen() {
    if (!document.fullscreenElement) {
      document.getElementById('deck-container').requestFullscreen().catch(err => alert(err.message));
    } else {
      document.exitFullscreen();
    }
  }

  document.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'PageDown') { nextSlide(); }
    else if (e.key === 'ArrowLeft' || e.key === 'PageUp') { prevSlide(); }
    else if (e.key === 'f' || e.key === 'F') { toggleFullScreen(); }
  });

  showSlide(0);
</script>
</body>
</html>
"""

print("HTML presentation template configured.")
