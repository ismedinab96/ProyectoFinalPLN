/* ==========================================================================
   dashboard/assets/app.js
   Controlador offline del tablero tipo slides (17 diapositivas)
   Consume exclusivamente window.IDIO_DATA (generado desde resultados/metricas.json).
   ========================================================================== */

(function () {
  "use strict";

  const DATA = window.IDIO_DATA;
  if (!DATA) {
    document.body.innerHTML =
      '<div style="padding:40px;color:#F4E9E1;font-family:sans-serif">No se encontró <code>data/data.js</code>. Ejecuta primero <code>scripts/exportar_dashboard.py</code>.</div>';
    return;
  }

  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const slides = Array.from(document.querySelectorAll(".slide"));
  const TOTAL = slides.length;
  let current = 0;
  let theme = "dark";

  // Colores fijos T1 / T2 coherentes en todo el dashboard
  function getColors() {
    if (theme === "light") {
      return {
        bg: "rgba(0,0,0,0)",
        text: "#1B1411",
        muted: "#5C4940",
        grid: "rgba(27,20,17,0.12)",
        t1: "#A53816",
        t2: "#C85A00",
        neon: "#D96B00",
        neutral: "#7E675C",
      };
    }
    return {
      bg: "rgba(0,0,0,0)",
      text: "#F4E9E1",
      muted: "#BFA79A",
      grid: "rgba(244,233,225,0.10)",
      t1: "#B8431F",
      t2: "#FF8A1F",
      neon: "#FF9F1C",
      neutral: "#7A6358",
    };
  }

  function basePlotlyLayout(extra) {
    const c = getColors();
    return Object.assign(
      {
        paper_bgcolor: c.bg,
        plot_bgcolor: c.bg,
        font: { color: c.text, family: "'Segoe UI', system-ui, sans-serif", size: 12 },
        margin: { t: 28, r: 18, b: 44, l: 56 },
        legend: { orientation: "h", y: 1.12, x: 0, font: { color: c.text } },
        xaxis: { gridcolor: c.grid, zerolinecolor: c.grid, tickfont: { color: c.muted } },
        yaxis: { gridcolor: c.grid, zerolinecolor: c.grid, tickfont: { color: c.muted } },
      },
      extra || {}
    );
  }

  const PLOTLY_CFG = { responsive: true, displayModeBar: false };

  // =========================================================================
  // 1. NAVEGACIÓN, ATAJOS, NOTAS, VISTA GENERAL Y TEMPORIZADOR
  // =========================================================================
  const progressFill = document.getElementById("progressFill");
  const slideCounter = document.getElementById("slideCounter");
  const notesDrawer = document.getElementById("notesDrawer");
  const notesText = document.getElementById("notesText");
  const overviewModal = document.getElementById("overviewModal");
  const overviewGrid = document.getElementById("overviewGrid");
  const timerBadge = document.getElementById("timerBadge");

  const renderedSlides = new Set();

  function showSlide(index) {
    current = Math.max(0, Math.min(TOTAL - 1, index));
    slides.forEach((s, i) => s.classList.toggle("active", i === current));
    slideCounter.textContent = `${current + 1} / ${TOTAL}`;
    progressFill.style.width = `${((current + 1) / TOTAL) * 100}%`;
    notesText.textContent = slides[current].dataset.note || "";
    updateOverviewActive();
    renderSlideOnDemand(current);
    // Redimensionar gráficos Plotly visibles tras cambiar de diapositiva
    setTimeout(() => {
      slides[current].querySelectorAll(".js-plotly-plot").forEach((el) => {
        if (window.Plotly) Plotly.Plots.resize(el);
      });
    }, 60);
  }

  function buildOverview() {
    overviewGrid.innerHTML = "";
    slides.forEach((s, i) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "overview-card";
      btn.innerHTML = `<small>Slide ${i + 1}</small><div>${s.dataset.title || "Diapositiva"}</div>`;
      btn.addEventListener("click", () => {
        overviewModal.classList.remove("visible");
        showSlide(i);
      });
      overviewGrid.appendChild(btn);
    });
  }

  function updateOverviewActive() {
    Array.from(overviewGrid.children).forEach((card, i) => {
      card.classList.toggle("current", i === current);
    });
  }

  // Temporizador de defensa (14 minutos)
  let timerSeconds = (DATA.meta.proyecto ? 14 : 14) * 60;
  let timerHandle = null;
  function formatClock(sec) {
    const m = String(Math.floor(Math.max(0, sec) / 60)).padStart(2, "0");
    const s = String(Math.floor(Math.max(0, sec) % 60)).padStart(2, "0");
    return `${m}:${s}`;
  }
  function toggleTimer() {
    const btn = document.getElementById("btnTimer");
    if (timerHandle) {
      clearInterval(timerHandle);
      timerHandle = null;
      btn.classList.remove("active");
      return;
    }
    timerBadge.classList.add("visible");
    btn.classList.add("active");
    timerBadge.textContent = formatClock(timerSeconds);
    timerHandle = setInterval(() => {
      if (timerSeconds > 0) timerSeconds -= 1;
      timerBadge.textContent = formatClock(timerSeconds);
    }, 1000);
  }

  function toggleTheme() {
    theme = theme === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", theme);
    renderedSlides.clear();
    renderSlideOnDemand(current);
  }

  function toggleFullscreen() {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen && document.documentElement.requestFullscreen();
    } else {
      document.exitFullscreen && document.exitFullscreen();
    }
  }

  document.getElementById("btnPrev").addEventListener("click", () => showSlide(current - 1));
  document.getElementById("btnNext").addEventListener("click", () => showSlide(current + 1));
  document.getElementById("btnOverview").addEventListener("click", () => overviewModal.classList.toggle("visible"));
  document.getElementById("btnCloseOverview").addEventListener("click", () => overviewModal.classList.remove("visible"));
  document.getElementById("btnNotes").addEventListener("click", () => {
    notesDrawer.classList.toggle("visible");
    document.getElementById("btnNotes").classList.toggle("active");
  });
  document.getElementById("btnTimer").addEventListener("click", toggleTimer);
  document.getElementById("btnTheme").addEventListener("click", toggleTheme);
  document.getElementById("btnFullscreen").addEventListener("click", toggleFullscreen);

  document.addEventListener("keydown", (e) => {
    if (e.target && (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA")) return;
    if (e.key === "ArrowRight" || e.key === "PageDown") { e.preventDefault(); showSlide(current + 1); }
    else if (e.key === "ArrowLeft" || e.key === "PageUp") { e.preventDefault(); showSlide(current - 1); }
    else if (e.key === "o" || e.key === "O") { overviewModal.classList.toggle("visible"); }
    else if (e.key === "Escape") { overviewModal.classList.remove("visible"); notesDrawer.classList.remove("visible"); }
    else if (e.key === "n" || e.key === "N") { notesDrawer.classList.toggle("visible"); }
    else if (e.key === "t" || e.key === "T") { toggleTimer(); }
    else if (e.key === "m" || e.key === "M") { toggleTheme(); }
    else if (e.key === "f" || e.key === "F") { toggleFullscreen(); }
    else if (e.key === " " && current === 4) { e.preventDefault(); toggleAudioPlay(); }
  });

  // Navegación táctil
  let touchStartX = null;
  document.getElementById("deck").addEventListener("touchstart", (e) => { touchStartX = e.touches[0].clientX; }, { passive: true });
  document.getElementById("deck").addEventListener("touchend", (e) => {
    if (touchStartX === null) return;
    const dx = e.changedTouches[0].clientX - touchStartX;
    if (Math.abs(dx) > 55) showSlide(current + (dx < 0 ? 1 : -1));
    touchStartX = null;
  }, { passive: true });

  // =========================================================================
  // 2. POBLADO DE KPIs Y TEXTOS DESDE window.IDIO_DATA (0 NÚMEROS A MANO)
  // =========================================================================
  function populateStaticContent() {
    const c1 = DATA.corpus.resumen[0];
    const c2 = DATA.corpus.resumen[1];
    const beto = DATA.longitudinal.transformers.BETO;
    const mbert = DATA.longitudinal.transformers.mBERT;
    const estN = DATA.perfil.n_estables;
    const totN = DATA.perfil.total_indicadores;

    // Portada
    document.getElementById("coverTitle").textContent =
      `El idiolecto de ${DATA.meta.participante.codigo} conserva ${estN} de ${totN} indicadores estables entre T1 y T2`;
    document.getElementById("coverPills").innerHTML = `
      <span class="pill t1">T1 (M0): ${c1["Palabras HAB"]} palabras HAB</span>
      <span class="pill t2">T2 (M4): ${c2["Palabras HAB"]} palabras HAB</span>
      <span class="pill">Coseno rasgos: ${DATA.longitudinal.coseno_tradicional_T1_T2.toFixed(3)}</span>
      <span class="pill">Coseno BETO: ${beto.coseno_T1_T2.toFixed(3)}</span>
    `;

    // Slide 3
    document.getElementById("titleSlide3").textContent =
      `Dos colectas equilibradas (Δ ${DATA.corpus.diferencia_extension_pct.toFixed(2)} %) alimentan seis fases reproducibles`;
    document.getElementById("corpusKpis").innerHTML = `
      <div class="kpi-box"><div class="kpi-val">${c1["Palabras HAB"]}</div><div class="kpi-lbl">Palabras HAB en T1 (M0)</div></div>
      <div class="kpi-box t2"><div class="kpi-val">${c2["Palabras HAB"]}</div><div class="kpi-lbl">Palabras HAB en T2 (M4)</div></div>
      <div class="kpi-box neon"><div class="kpi-val">${DATA.corpus.diferencia_extension_pct.toFixed(2)} %</div><div class="kpi-lbl">Diferencia de extensión (&lt; 30 %)</div></div>
      <div class="kpi-box"><div class="kpi-val">${DATA.corpus.solapamiento_lexico.jaccard.toFixed(3)}</div><div class="kpi-lbl">Jaccard léxico (${DATA.corpus.solapamiento_lexico.compartidos} tipos)</div></div>
    `;

    // Slide 6 (Léxica)
    const r1 = DATA.dimensiones.L_lexica.riqueza[0];
    const r2 = DATA.dimensiones.L_lexica.riqueza[1];
    document.getElementById("titleSlide6").textContent =
      `MATTR-100 estable (${r1.mattr_100.toFixed(3)} → ${r2.mattr_100.toFixed(3)}) y vocabulario paceño distintivo`;
    document.getElementById("lexKpis").innerHTML = `
      <div class="kpi-box"><div class="kpi-val">${r1.mattr_100.toFixed(3)} / ${r2.mattr_100.toFixed(3)}</div><div class="kpi-lbl">MATTR-100 (T1 / T2)</div></div>
      <div class="kpi-box t2"><div class="kpi-val">${r1.guiraud.toFixed(2)} / ${r2.guiraud.toFixed(2)}</div><div class="kpi-lbl">Índice de Guiraud (T1 / T2)</div></div>
      <div class="kpi-box"><div class="kpi-val">${r1.herdan_c.toFixed(3)} / ${r2.herdan_c.toFixed(3)}</div><div class="kpi-lbl">Herdan C (T1 / T2)</div></div>
      <div class="kpi-box neon"><div class="kpi-val">${DATA.corpus.solapamiento_lexico.conservacion_T1_a_T2_pct.toFixed(1)} %</div><div class="kpi-lbl">Vocabulario T1 conservado</div></div>
    `;

    // Slide 7 (Morfológica)
    const m1 = DATA.dimensiones.M_morfologica.T1;
    const m2 = DATA.dimensiones.M_morfologica.T2;
    document.getElementById("titleSlide7").textContent =
      `Impersonal «uno» constante (${m1.impersonal_uno_x1000.toFixed(1)} → ${m2.impersonal_uno_x1000.toFixed(1)} ‰) y giro hacia el presente en T2`;
    document.getElementById("morfKpis").innerHTML = `
      <div class="kpi-box"><div class="kpi-val">${m1.ratio_pasado_presente.toFixed(2)}</div><div class="kpi-lbl">Razón Pasado/Presente T1</div></div>
      <div class="kpi-box t2"><div class="kpi-val">${m2.ratio_pasado_presente.toFixed(2)}</div><div class="kpi-lbl">Razón Pasado/Presente T2</div></div>
      <div class="kpi-box neon"><div class="kpi-val">${m1.impersonal_uno_abs} / ${m2.impersonal_uno_abs}</div><div class="kpi-lbl">Usos de «uno» (T1 / T2)</div></div>
      <div class="kpi-box"><div class="kpi-val">${m1.pos_pct.VERB_TOTAL.toFixed(1)}% / ${m2.pos_pct.VERB_TOTAL.toFixed(1)}%</div><div class="kpi-lbl">Verbos totales (T1 / T2)</div></div>
    `;

    // Slide 8 (Sintáctica)
    const s1 = DATA.dimensiones.S_sintactica.resumen[0];
    const s2 = DATA.dimensiones.S_sintactica.resumen[1];
    document.getElementById("titleSlide8").textContent =
      `Predominio estable de oraciones compuestas (${s1["Compuestas (%)"]}% y ${s2["Compuestas (%)"]}%)`;
    document.getElementById("sintKpis").innerHTML = `
      <div class="kpi-box"><div class="kpi-val">${s1["Long. media (pal)"]} / ${s2["Long. media (pal)"]}</div><div class="kpi-lbl">Long. media de oración (pal.)</div></div>
      <div class="kpi-box t2"><div class="kpi-val">${s1["Compuestas (%)"]}% / ${s2["Compuestas (%)"]}%</div><div class="kpi-lbl">Oraciones compuestas</div></div>
      <div class="kpi-box"><div class="kpi-val">${s1["Subord. (x1000)"]} / ${s2["Subord. (x1000)"]}</div><div class="kpi-lbl">Subordinación (x1000)</div></div>
      <div class="kpi-box neon"><div class="kpi-val">${s1["Coord. (x1000)"]} / ${s2["Coord. (x1000)"]}</div><div class="kpi-lbl">Coordinación (x1000)</div></div>
    `;

    // Slide 9 (Semántica)
    const se = DATA.dimensiones.Se_semantica;
    document.getElementById("titleSlide9").textContent =
      `Similitud semántica de ${se.sim_coseno_T1_T2.toFixed(3)} separando temas inducidos [ENT] de preferencias propias`;
    document.getElementById("semKpis").innerHTML = `
      <div class="kpi-box neon"><div class="kpi-val">${se.sim_coseno_T1_T2.toFixed(3)}</div><div class="kpi-lbl">Coseno semántico T1–T2</div></div>
      <div class="kpi-box t2"><div class="kpi-val">k = ${se.k_optimo}</div><div class="kpi-lbl">Campos (silhouette ${se.silhouette.toFixed(3)})</div></div>
    `;
    const rowsSem = se.campos.map((c) => `
      <tr>
        <td>${c.etiqueta}</td>
        <td>${c.eco_ent_pct}%</td>
        <td><span class="badge-estado ${c.clasificacion.startsWith("Preferencia") ? "estable" : "variable"}">${c.clasificacion.startsWith("Preferencia") ? "Espontáneo" : "Inducido ENT"}</span></td>
      </tr>
    `).join("");
    document.getElementById("semCamposList").innerHTML =
      `<table class="data-table"><thead><tr><th>Campo temático</th><th>Eco ENT</th><th>Control</th></tr></thead><tbody>${rowsSem}</tbody></table>`;

    // Slide 11 (Estilística)
    const e1 = DATA.dimensiones.E_estilistica.T1;
    const e2 = DATA.dimensiones.E_estilistica.T2;
    document.getElementById("titleSlide11").textContent =
      `Turnos estables (${e1.long_media_turno_hab.toFixed(1)} → ${e2.long_media_turno_hab.toFixed(1)} pal.) con mayor densidad oral en T2`;
    document.getElementById("estKpis").innerHTML = `
      <div class="kpi-box"><div class="kpi-val">${e1.long_media_turno_hab.toFixed(1)} / ${e2.long_media_turno_hab.toFixed(1)}</div><div class="kpi-lbl">Palabras por turno HAB</div></div>
      <div class="kpi-box t2"><div class="kpi-val">${e1.long_media_palabra.toFixed(2)} / ${e2.long_media_palabra.toFixed(2)}</div><div class="kpi-lbl">Caracteres por palabra</div></div>
      <div class="kpi-box neon"><div class="kpi-val">${e1.muletillas_x1000.toFixed(1)} → ${e2.muletillas_x1000.toFixed(1)}</div><div class="kpi-lbl">Muletillas por mil tokens</div></div>
      <div class="kpi-box"><div class="kpi-val">${e1.pausas_abs} → ${e2.pausas_abs}</div><div class="kpi-lbl">Pausas largas (abs.)</div></div>
    `;

    // Slide 12 (N-gramas)
    const din = DATA.ngramas.resumen_dinamica_bigramas;
    const nExpr = DATA.ngramas.expresiones_caracteristicas.length;
    document.getElementById("titleSlide12").textContent =
      `${nExpr} expresiones características (n ≥ 2) se sostienen en ambas entrevistas`;
    document.getElementById("ngKpis").innerHTML = `
      <div class="kpi-box neon"><div class="kpi-val">${nExpr}</div><div class="kpi-lbl">Expresiones características</div></div>
      <div class="kpi-box"><div class="kpi-val">${DATA.longitudinal.spearman_unigramas_rho.toFixed(3)}</div><div class="kpi-lbl">Spearman unigramas T1–T2</div></div>
      <div class="kpi-box t2"><div class="kpi-val">${din["Estable (compartido)"] || 0}</div><div class="kpi-lbl">Bigramas estables</div></div>
      <div class="kpi-box"><div class="kpi-val">${din["Nuevo en T2"] || 0} / ${din["Desaparece en T2"] || 0}</div><div class="kpi-lbl">Nuevos / Desaparecen</div></div>
    `;
    const topStr = DATA.ngramas.expresiones_caracteristicas.slice(0, 8).map((x) => `<strong>${x["Expresión"]}</strong>`).join(" · ");
    document.getElementById("ngListaResumen").innerHTML = `Huella fraseológica compartida: ${topStr}`;

    // Slide 14 (Estabilidad)
    document.getElementById("titleSlide14").textContent =
      `${estN} de ${totN} indicadores se mantienen estables bajo intervalos bootstrap 95 %`;
    document.getElementById("stabKpis").innerHTML = `
      <div class="kpi-box"><div class="kpi-val">${estN} / ${totN}</div><div class="kpi-lbl">Indicadores estables</div></div>
      <div class="kpi-box t2"><div class="kpi-val">${DATA.perfil.n_variables} / ${totN}</div><div class="kpi-lbl">Sensibles al contexto</div></div>
    `;

    // Slide 15 (Transformers)
    document.getElementById("titleSlide15").textContent =
      `BETO (${beto.coseno_T1_T2.toFixed(3)}) y mBERT (${mbert.coseno_T1_T2.toFixed(3)}) coinciden con rasgos tradicionales (${DATA.longitudinal.coseno_tradicional_T1_T2.toFixed(3)})`;

    // Slide 16 (Respuesta central <= 60 palabras)
    document.getElementById("respuestaCentralTexto").textContent =
      `El idiolecto de ${DATA.meta.participante.codigo} se caracteriza por diversidad léxica estable (MATTR ${r1.mattr_100.toFixed(2)}–${r2.mattr_100.toFixed(2)}), sintaxis compuesta regular, uso frecuente del impersonal «uno» y fórmulas paceñas de cortesía («claro pues», «nomás», «gracias a dios»). Entre T1 y T2 conserva ${estN}/${totN} indicadores y alta similitud contextual (BETO ${beto.coseno_T1_T2.toFixed(3)}), variando por anclaje temporal, temas inducidos y oralidad explícita.`;

    // Slide 17 (Anexo versiones)
    const vRows = Object.entries(DATA.meta.versiones)
      .map(([k, v]) => `<tr><td><code>${k}</code></td><td>${v}</td></tr>`)
      .join("");
    document.getElementById("anexoVersiones").innerHTML =
      `<table class="data-table"><thead><tr><th>Componente</th><th>Versión</th></tr></thead><tbody>${vRows}</tbody></table>`;
  }

  // =========================================================================
  // 3. CONSTELACIÓN 3D THREE.JS (SLIDE 1 Y SLIDE 9) + FALLBACK 2D
  // =========================================================================
  let cover3dInit = false;
  function initCover3D() {
    if (cover3dInit) return;
    cover3dInit = true;
    const container = document.getElementById("cover3d");
    if (!window.THREE) return;
    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch (e) {
      return;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(container.clientWidth, container.clientHeight);
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(50, container.clientWidth / Math.max(container.clientHeight, 1), 0.1, 100);
    camera.position.set(0, 0.4, 5.2);

    const group = new THREE.Group();
    scene.add(group);

    // Usar los puntos reales de turnos BETO + lemas 3D (limitados a <= 110 nodos para 60 fps)
    const pts = (DATA.dimensiones.Se_semantica.lemas_3d || []).slice(0, 95);
    const posArray = [];
    const nodeMeshes = [];
    const geo = new THREE.SphereGeometry(0.052, 12, 12);

    pts.forEach((p, idx) => {
      const col = p.dominante === "T1" ? 0xB8431F : (p.dominante === "T2" ? 0xFF8A1F : 0xFF9F1C);
      const mat = new THREE.MeshBasicMaterial({ color: col });
      const mesh = new THREE.Mesh(geo, mat);
      const sx = (p.x || 0) * 3.2 + 1.55;
      const sy = (p.y || 0) * 2.6;
      const sz = (p.z || 0) * 2.6;
      mesh.position.set(sx, sy, sz);
      group.add(mesh);
      nodeMeshes.push(mesh);
      if (idx > 0 && idx % 2 === 0) {
        posArray.push(sx, sy, sz, nodeMeshes[idx - 1].position.x, nodeMeshes[idx - 1].position.y, nodeMeshes[idx - 1].position.z);
      }
    });

    const lineGeo = new THREE.BufferGeometry();
    lineGeo.setAttribute("position", new THREE.Float32BufferAttribute(posArray, 3));
    const lineMat = new THREE.LineBasicMaterial({ color: 0xFF9F1C, transparent: true, opacity: 0.24 });
    group.add(new THREE.LineSegments(lineGeo, lineMat));

    function animate() {
      requestAnimationFrame(animate);
      if (current === 0) {
        if (!prefersReducedMotion) group.rotation.y += 0.0022;
        renderer.render(scene, camera);
      }
    }
    animate();

    window.addEventListener("resize", () => {
      if (!container.clientWidth) return;
      camera.aspect = container.clientWidth / Math.max(container.clientHeight, 1);
      camera.updateProjectionMatrix();
      renderer.setSize(container.clientWidth, container.clientHeight);
    });
  }

  let sem3dReady = false;
  function initSem3D() {
    const box3d = document.getElementById("sem3dBox");
    const box2d = document.getElementById("sem2dBox");
    if (sem3dReady) return;
    if (!window.THREE) {
      box3d.style.display = "none";
      box2d.style.display = "block";
      renderSem2D();
      return;
    }
    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch (e) {
      box3d.style.display = "none";
      box2d.style.display = "block";
      renderSem2D();
      return;
    }
    sem3dReady = true;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(box3d.clientWidth || 640, box3d.clientHeight || 340);
    box3d.innerHTML = "";
    box3d.appendChild(renderer.domElement);

    const tooltip = document.createElement("div");
    tooltip.style.cssText =
      "position:absolute;top:10px;left:10px;background:rgba(20,16,14,0.85);color:#F4E9E1;padding:6px 10px;border-radius:6px;font-size:12px;border:1px solid #FF8A1F;pointer-events:none;";
    tooltip.textContent = "Arrastra para rotar la constelación 3D de lemas (300d → PCA)";
    box3d.appendChild(tooltip);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(48, (box3d.clientWidth || 640) / Math.max(box3d.clientHeight || 340, 1), 0.1, 100);
    camera.position.set(0, 0.2, 4.4);
    const group = new THREE.Group();
    scene.add(group);

    const lemas = DATA.dimensiones.Se_semantica.lemas_3d || [];
    const meshes = [];
    const raycaster = new THREE.Raycaster();
    const mouse = new THREE.Vector2();

    lemas.forEach((d) => {
      const r = 0.045 + Math.min((d.freq_T1 + d.freq_T2) * 0.004, 0.07);
      const col = d.eco_ent ? 0xFF9F1C : (d.dominante === "T1" ? 0xB8431F : 0xFF8A1F);
      const m = new THREE.Mesh(
        new THREE.SphereGeometry(r, 14, 14),
        new THREE.MeshBasicMaterial({ color: col })
      );
      m.position.set(d.x * 2.5, d.y * 2.5, d.z * 2.5);
      m.userData = d;
      group.add(m);
      meshes.push(m);
    });

    // Rotación orbital simple con mouse/touch (sin dependencias externas ESM)
    let dragging = false, px = 0, py = 0;
    renderer.domElement.addEventListener("pointerdown", (e) => { dragging = true; px = e.clientX; py = e.clientY; });
    window.addEventListener("pointerup", () => { dragging = false; });
    renderer.domElement.addEventListener("pointermove", (e) => {
      const rect = renderer.domElement.getBoundingClientRect();
      mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      if (dragging) {
        group.rotation.y += (e.clientX - px) * 0.008;
        group.rotation.x += (e.clientY - py) * 0.008;
        px = e.clientX; py = e.clientY;
      } else {
        raycaster.setFromCamera(mouse, camera);
        const hits = raycaster.intersectObjects(meshes);
        if (hits.length) {
          const d = hits[0].object.userData;
          tooltip.textContent = `${d.lema} · T1: ${d.freq_T1} · T2: ${d.freq_T2} · ${d.eco_ent ? "Eco ENT (inducido)" : "Preferencia del hablante"}`;
        }
      }
    });

    function animate() {
      requestAnimationFrame(animate);
      if (current === 8 && box3d.style.display !== "none") {
        if (!dragging && !prefersReducedMotion) group.rotation.y += 0.0025;
        renderer.render(scene, camera);
      }
    }
    animate();
  }

  function renderSem2D() {
    const c = getColors();
    const lemas = DATA.dimensiones.Se_semantica.lemas_3d || [];
    const traces = ["T1", "T2", "Igual"].map((dom) => {
      const sub = lemas.filter((d) => d.dominante === dom);
      return {
        x: sub.map((d) => d.x),
        y: sub.map((d) => d.y),
        text: sub.map((d) => `${d.lema}${d.eco_ent ? " [ENT]" : ""}`),
        mode: "markers+text",
        textposition: "top center",
        textfont: { size: 10, color: c.text },
        name: dom === "Igual" ? "Equilibrado" : `Predominio ${dom}`,
        marker: {
          size: sub.map((d) => 8 + Math.min(d.freq_T1 + d.freq_T2, 22)),
          color: dom === "T1" ? c.t1 : (dom === "T2" ? c.t2 : c.neutral),
          line: { width: sub.map((d) => (d.eco_ent ? 2.2 : 0.6)), color: c.neon },
        },
      };
    });
    Plotly.newPlot("sem2dBox", traces, basePlotlyLayout({ xaxis: { title: "PC1" }, yaxis: { title: "PC2" } }), PLOTLY_CFG);
  }

  document.getElementById("btnToggleSem2D").addEventListener("click", (e) => {
    const b3 = document.getElementById("sem3dBox");
    const b2 = document.getElementById("sem2dBox");
    const to2d = b3.style.display !== "none";
    b3.style.display = to2d ? "none" : "block";
    b2.style.display = to2d ? "block" : "none";
    e.target.textContent = to2d ? "Volver a 3D Three.js" : "Cambiar a 2D Plotly";
    if (to2d) renderSem2D();
  });

  // =========================================================================
  // 4. SLIDE 5: AUDIO WAVESURFER + TRANSCRIPCIÓN SINCRONIZADA + FALLBACK
  // =========================================================================
  const frag = DATA.fragmento_audio;
  let audioMode = "sim"; // "wavesurfer" cuando hay audio real cargado, "sim" en degradación elegante
  let wavesurfer = null;
  let simPlaying = false;
  let simTime = 0;
  let simSpeed = 1.0;
  let simLoop = false;
  let simInterval = null;
  const durTotal = frag ? frag.duracion_seg : 32;

  function initAudioStudio() {
    if (!frag) return;
    const tBox = document.getElementById("transcriptSync");
    const chipsBox = document.getElementById("audioChips");
    const waveFallback = document.getElementById("waveFallback");
    const status = document.getElementById("audioStatus");

    // Generar barras visuales determinísticas de la forma de onda (fallback elegante)
    waveFallback.innerHTML = "";
    const nBars = 64;
    for (let i = 0; i < nBars; i++) {
      const h = 18 + Math.round(Math.abs(Math.sin(i * 0.45) * 32 + Math.cos(i * 1.1) * 14));
      const bar = document.createElement("div");
      bar.className = "wave-bar";
      bar.style.height = `${Math.min(h, 60)}px`;
      bar.addEventListener("click", () => seekAudio((i / nBars) * durTotal));
      waveFallback.appendChild(bar);
    }

    // Construir palabras sincronizadas
    const textoLower = frag.texto.toLowerCase();
    tBox.innerHTML = frag.palabras
      .map((p, idx) => {
        const isHit = frag.expresiones_detectadas.some((e) => e.split(" ").includes(p.palabra.replace(/[.,]/g, "").toLowerCase()));
        return `<span class="sync-word ${isHit ? "chip-hit" : ""}" data-idx="${idx}" data-t="${p.inicio}">${p.palabra}</span>`;
      })
      .join(" ");

    tBox.querySelectorAll(".sync-word").forEach((sp) => {
      sp.addEventListener("click", () => seekAudio(parseFloat(sp.dataset.t)));
    });

    // Chips de expresiones características detectadas
    chipsBox.innerHTML = frag.expresiones_detectadas
      .map((expr) => `<button type="button" class="expr-chip" data-expr="${expr}">${expr}</button>`)
      .join("");

    chipsBox.querySelectorAll(".expr-chip").forEach((btn) => {
      btn.addEventListener("click", () => {
        const needle = btn.dataset.expr.split(" ")[0];
        const found = frag.palabras.find((p) => p.palabra.replace(/[.,]/g, "").toLowerCase() === needle);
        if (found) seekAudio(found.inicio);
      });
    });

    status.textContent = frag.audio_disponible
      ? `Audio local listo (${frag.colecta}, turno HAB #${frag.turno_hab}).`
      : `Modo transcripción sincronizada activo (${frag.colecta}, turno HAB #${frag.turno_hab}). Para escuchar pista real, extrae dashboard/audio/fragmento.mp3 con scripts/extraer_fragmento.py o usa «Cargar audio local».`;

    if (frag.audio_disponible && window.WaveSurfer) {
      loadWaveSurferUrl(frag.audio_base64 || frag.ruta_mp3);
    }
    updateAudioUI(0);
  }

  function loadWaveSurferUrl(url) {
    if (!window.WaveSurfer) return;
    if (wavesurfer) wavesurfer.destroy();
    const waveContainer = document.getElementById("waveContainer");
    document.getElementById("waveFallback").style.display = "none";
    const wsDiv = document.createElement("div");
    wsDiv.style.width = "100%";
    waveContainer.appendChild(wsDiv);
    wavesurfer = WaveSurfer.create({
      container: wsDiv,
      waveColor: "#7A2A14",
      progressColor: "#FF9F1C",
      cursorColor: "#FF8A1F",
      height: 68,
      url: url,
    });
    audioMode = "wavesurfer";
    wavesurfer.on("timeupdate", (t) => updateAudioUI(t));
    wavesurfer.on("finish", () => {
      if (simLoop) { wavesurfer.seekTo(0); wavesurfer.play(); }
      else document.getElementById("btnPlayAudio").textContent = "Reproducir";
    });
    document.getElementById("audioStatus").textContent = "Pista de audio local cargada con forma de onda wavesurfer.js.";
  }

  function updateAudioUI(t) {
    simTime = Math.max(0, Math.min(durTotal, t));
    document.getElementById("audioClock").textContent = `${formatClock(simTime)} / ${formatClock(durTotal)}`;
    const bars = document.querySelectorAll("#waveFallback .wave-bar");
    const ratio = simTime / Math.max(durTotal, 1);
    bars.forEach((b, i) => b.classList.toggle("played", i / bars.length <= ratio));
    const words = document.querySelectorAll("#transcriptSync .sync-word");
    if (!frag) return;
    frag.palabras.forEach((p, idx) => {
      if (words[idx]) words[idx].classList.toggle("active", simTime >= p.inicio && simTime <= p.fin);
    });
  }

  function seekAudio(t) {
    const nt = Math.max(0, Math.min(durTotal, t));
    if (audioMode === "wavesurfer" && wavesurfer) {
      wavesurfer.setTime(nt);
    }
    updateAudioUI(nt);
  }

  function toggleAudioPlay() {
    const btn = document.getElementById("btnPlayAudio");
    if (audioMode === "wavesurfer" && wavesurfer) {
      wavesurfer.playPause();
      btn.textContent = wavesurfer.isPlaying() ? "Pausar" : "Reproducir";
      return;
    }
    simPlaying = !simPlaying;
    btn.textContent = simPlaying ? "Pausar" : "Reproducir";
    if (simPlaying) {
      if (simTime >= durTotal - 0.1) simTime = 0;
      simInterval = setInterval(() => {
        simTime += 0.1 * simSpeed;
        if (simTime >= durTotal) {
          if (simLoop) simTime = 0;
          else { clearInterval(simInterval); simPlaying = false; btn.textContent = "Reproducir"; }
        }
        updateAudioUI(simTime);
      }, 100);
    } else {
      clearInterval(simInterval);
    }
  }

  document.getElementById("btnPlayAudio").addEventListener("click", toggleAudioPlay);
  document.getElementById("btnBack5").addEventListener("click", () => seekAudio(simTime - 5));
  document.getElementById("btnFwd5").addEventListener("click", () => seekAudio(simTime + 5));
  document.getElementById("btnSpeed").addEventListener("click", (e) => {
    simSpeed = simSpeed === 1.0 ? 0.75 : 1.0;
    e.target.textContent = `${simSpeed.toFixed(2)}×`;
    if (audioMode === "wavesurfer" && wavesurfer) wavesurfer.setPlaybackRate(simSpeed);
  });
  document.getElementById("btnLoop").addEventListener("click", (e) => {
    simLoop = !simLoop;
    e.target.textContent = `Bucle: ${simLoop ? "On" : "Off"}`;
    e.target.classList.toggle("active", simLoop);
  });
  document.getElementById("inputLocalAudio").addEventListener("change", (e) => {
    const file = e.target.files && e.target.files[0];
    if (file) loadWaveSurferUrl(URL.createObjectURL(file));
  });

  // =========================================================================
  // 5. GRÁFICOS INTERACTIVOS POR DIAPOSITIVA (PLOTLY + D3)
  // =========================================================================
  let lexMode = "sin";
  function renderLexica() {
    const c = getColors();
    if (lexMode === "keyness") {
      const rows = DATA.dimensiones.L_lexica.keyness_ref_top20.slice(0, 14).reverse();
      Plotly.newPlot(
        "chartLexica",
        [{
          type: "bar", orientation: "h",
          y: rows.map((r) => r.Palabra),
          x: rows.map((r) => r.G2),
          marker: { color: rows.map((r) => (r.En_ambas ? c.t2 : c.neutral)) },
          hovertemplate: "<b>%{y}</b><br>G²: %{x:.1f}<extra></extra>",
        }],
        basePlotlyLayout({ margin: { l: 110, r: 20, t: 18, b: 42 }, xaxis: { title: "Log-likelihood G² frente a wordfreq (es)" } }),
        PLOTLY_CFG
      );
      return;
    }
    const src = lexMode === "sin" ? DATA.dimensiones.L_lexica.top20_sin_funcionales : DATA.dimensiones.L_lexica.top20_con_funcionales;
    const rows = src.slice(0, 14).reverse();
    Plotly.newPlot(
      "chartLexica",
      [
        { type: "bar", orientation: "h", name: "T1 (M0)", y: rows.map((r) => r.Palabra), x: rows.map((r) => r.PorMil_T1), marker: { color: c.t1 } },
        { type: "bar", orientation: "h", name: "T2 (M4)", y: rows.map((r) => r.Palabra), x: rows.map((r) => r.PorMil_T2), marker: { color: c.t2 } },
      ],
      basePlotlyLayout({ barmode: "group", margin: { l: 110, r: 20, t: 30, b: 42 }, xaxis: { title: "Frecuencia por mil tokens HAB" } }),
      PLOTLY_CFG
    );
  }

  let morfMode = "pos";
  function renderMorfologica() {
    const c = getColors();
    if (morfMode === "tiempos") {
      const rows = DATA.dimensiones.M_morfologica.tiempos_pct;
      Plotly.newPlot(
        "chartMorfologica",
        [
          { type: "bar", name: "T1 (M0)", x: rows.map((r) => r.Tiempo.replace("_", " ")), y: rows.map((r) => r["T1 (%)"]), marker: { color: c.t1 } },
          { type: "bar", name: "T2 (M4)", x: rows.map((r) => r.Tiempo.replace("_", " ")), y: rows.map((r) => r["T2 (%)"]), marker: { color: c.t2 } },
        ],
        basePlotlyLayout({ barmode: "group", yaxis: { title: "Porcentaje de formas verbales (%)" } }),
        PLOTLY_CFG
      );
      return;
    }
    const rows = DATA.dimensiones.M_morfologica.pos_pct;
    Plotly.newPlot(
      "chartMorfologica",
      [
        { type: "bar", name: "T1 (M0)", x: rows.map((r) => r["Categoría"]), y: rows.map((r) => r["T1 (%)"]), marker: { color: c.t1 } },
        { type: "bar", name: "T2 (M4)", x: rows.map((r) => r["Categoría"]), y: rows.map((r) => r["T2 (%)"]), marker: { color: c.t2 } },
      ],
      basePlotlyLayout({ barmode: "group", yaxis: { title: "Porcentaje de tokens HAB (%)" } }),
      PLOTLY_CFG
    );
  }

  function renderPragmatica() {
    const c = getColors();
    const rows = DATA.dimensiones.P_pragmatica.resumen.slice().reverse();
    Plotly.newPlot(
      "chartPragmatica",
      [
        { type: "bar", orientation: "h", name: "T1 (M0)", y: rows.map((r) => r["Categoría pragmática"]), x: rows.map((r) => r["T1 (x1000)"]), marker: { color: c.t1 } },
        { type: "bar", orientation: "h", name: "T2 (M4)", y: rows.map((r) => r["Categoría pragmática"]), x: rows.map((r) => r["T2 (x1000)"]), marker: { color: c.t2 } },
      ],
      basePlotlyLayout({ barmode: "group", margin: { l: 170, r: 20, t: 30, b: 42 }, xaxis: { title: "Frecuencia por mil tokens HAB" } }),
      PLOTLY_CFG
    );

    const kwic = DATA.dimensiones.P_pragmatica.kwic;
    const cats = ["Todas", ...Array.from(new Set(kwic.map((k) => k.categoria)))];
    const fBox = document.getElementById("kwicFilters");
    fBox.innerHTML = cats
      .slice(0, 5)
      .map((cat, idx) => `<button type="button" class="btn-subtle ${idx === 0 ? "active" : ""}" data-kcat="${cat}">${cat.split(" ")[0]}</button>`)
      .join("");

    function fillKwic(catSel) {
      const sub = catSel === "Todas" ? kwic : kwic.filter((k) => k.categoria === catSel);
      document.getElementById("kwicBody").innerHTML = sub
        .slice(0, 12)
        .map((k) => `<tr><td><span class="badge-estado ${k.colecta === "T1" ? "estable" : "variable"}">${k.colecta}</span></td><td><strong>${k.expresion}</strong></td><td>${k.cita}</td></tr>`)
        .join("");
    }
    fillKwic("Todas");
    fBox.querySelectorAll("button").forEach((b) => {
      b.addEventListener("click", () => {
        fBox.querySelectorAll("button").forEach((x) => x.classList.remove("active"));
        b.classList.add("active");
        fillKwic(b.dataset.kcat);
      });
    });
  }

  function renderD3BigramNetwork() {
    const container = document.getElementById("d3Network");
    if (!window.d3) return;
    container.innerHTML = "";
    const w = container.clientWidth || 620;
    const h = container.clientHeight || 330;
    const c = getColors();

    const edgesRaw = DATA.ngramas.expresiones_caracteristicas.filter((e) => e.n === 2).slice(0, 18);
    const nodeMap = new Map();
    const links = edgesRaw.map((e) => {
      const [s, t] = e["Expresión"].split(" ");
      if (!nodeMap.has(s)) nodeMap.set(s, { id: s, freq: 0 });
      if (!nodeMap.has(t)) nodeMap.set(t, { id: t, freq: 0 });
      nodeMap.get(s).freq += e.Total;
      nodeMap.get(t).freq += e.Total;
      return { source: s, target: t, value: e.Total };
    });
    const nodes = Array.from(nodeMap.values());

    const svg = d3.select(container).append("svg").attr("width", w).attr("height", h);
    const sim = d3
      .forceSimulation(nodes)
      .force("link", d3.forceLink(links).id((d) => d.id).distance(72))
      .force("charge", d3.forceManyBody().strength(-210))
      .force("center", d3.forceCenter(w / 2, h / 2));

    const link = svg.append("g").selectAll("line").data(links).enter().append("line")
      .attr("stroke", c.neon).attr("stroke-opacity", 0.55).attr("stroke-width", (d) => Math.max(1.5, d.value * 0.35));

    const node = svg.append("g").selectAll("circle").data(nodes).enter().append("circle")
      .attr("r", (d) => 8 + Math.min(d.freq * 0.5, 12))
      .attr("fill", (d, i) => (i % 2 === 0 ? c.t1 : c.t2))
      .attr("stroke", c.text).attr("stroke-width", 1.2)
      .call(d3.drag()
        .on("start", (ev, d) => { if (!ev.active) sim.alphaTarget(0.3).restart(); d.fx = d.x; d.fy = d.y; })
        .on("drag", (ev, d) => { d.fx = ev.x; d.fy = ev.y; })
        .on("end", (ev, d) => { if (!ev.active) sim.alphaTarget(0); d.fx = null; d.fy = null; })
      );

    const label = svg.append("g").selectAll("text").data(nodes).enter().append("text")
      .text((d) => d.id).attr("font-size", 11).attr("fill", c.text).attr("dx", 12).attr("dy", 4);

    sim.on("tick", () => {
      link.attr("x1", (d) => d.source.x).attr("y1", (d) => d.source.y).attr("x2", (d) => d.target.x).attr("y2", (d) => d.target.y);
      node.attr("cx", (d) => Math.max(16, Math.min(w - 16, d.x))).attr("cy", (d) => Math.max(16, Math.min(h - 16, d.y)));
      label.attr("x", (d) => Math.max(16, Math.min(w - 40, d.x))).attr("y", (d) => Math.max(16, Math.min(h - 16, d.y)));
    });
  }

  function renderNgramasBar() {
    const c = getColors();
    const rows = DATA.ngramas.expresiones_caracteristicas.slice(0, 12).reverse();
    Plotly.newPlot(
      "chartNgramas",
      [
        { type: "bar", orientation: "h", name: "T1 (M0)", y: rows.map((r) => r["Expresión"]), x: rows.map((r) => r.PorMil_T1), marker: { color: c.t1 } },
        { type: "bar", orientation: "h", name: "T2 (M4)", y: rows.map((r) => r["Expresión"]), x: rows.map((r) => r.PorMil_T2), marker: { color: c.t2 } },
      ],
      basePlotlyLayout({ barmode: "group", margin: { l: 135, r: 20, t: 30, b: 42 }, xaxis: { title: "Frecuencia por mil n-gramas" } }),
      PLOTLY_CFG
    );
  }

  function renderTrigramasBar() {
    const c = getColors();
    const rows = DATA.ngramas.top_trigramas.slice(0, 10).reverse();
    Plotly.newPlot(
      "chartTrigramas",
      [
        { type: "bar", orientation: "h", name: "T1 (M0)", y: rows.map((r) => r["N-grama"]), x: rows.map((r) => r.PorMil_T1), marker: { color: c.t1 } },
        { type: "bar", orientation: "h", name: "T2 (M4)", y: rows.map((r) => r["N-grama"]), x: rows.map((r) => r.PorMil_T2), marker: { color: c.t2 } },
      ],
      basePlotlyLayout({ barmode: "group", margin: { l: 135, r: 20, t: 30, b: 42 }, xaxis: { title: "Frecuencia por mil n-gramas" } }),
      PLOTLY_CFG
    );
  }

  function renderD3Sankey() {
    const container = document.getElementById("sankeyNgramas");
    if (!window.d3) return;
    container.innerHTML = "";
    const w = container.clientWidth || 620;
    const h = container.clientHeight || 330;
    const c = getColors();
    const sk = DATA.ngramas.sankey || {};
    const links = sk.enlaces || [];
    if (!links.length) {
      container.innerHTML = '<p class="muted-copy">Sin datos de flujo Sankey en metricas.json.</p>';
      return;
    }
    const palette = {
      Compartidos: "#FF9F1C",
      Aumentan: "#FF8A1F",
      Disminuyen: "#B8431F",
      Desaparecen: "#8C5A4B",
      Nuevos: "#FFB703",
    };
    const colOf = (id) => {
      if (id.includes("Entrada")) return palette.Nuevos;
      if (id.includes("Salida")) return palette.Desaparecen;
      return palette[id.split(": ").pop()] || c.neon;
    };
    const sumOf = (pred) => links.filter(pred).reduce((s, l) => s + l.valor, 0);
    const left = [...new Set(links.map((l) => l.origen))].map((id) => ({ id, value: sumOf((l) => l.origen === id) }));
    const right = [...new Set(links.map((l) => l.destino))].map((id) => ({ id, value: sumOf((l) => l.destino === id) }));
    const maxV = Math.max(...left.map((n) => n.value), ...right.map((n) => n.value));

    const svg = d3.select(container).append("svg").attr("width", w).attr("height", h);
    const x1 = 122, x2 = w - 122, bw = 24, top = 42, areaH = h - 70;
    const stack = (nodes) => {
      let y = top + 2;
      nodes.forEach((n) => {
        n.h = Math.max(9, (n.value / maxV) * areaH * 0.9);
        n.y = y;
        y += n.h + 10;
      });
    };
    stack(left);
    stack(right);

    svg.append("g").selectAll("path").data(links).enter().append("path")
      .attr("d", (l) => {
        const a = left.find((n) => n.id === l.origen);
        const b = right.find((n) => n.id === l.destino);
        return `M ${x1 + bw},${a.y} C ${(x1 + x2) / 2},${a.y} ${(x1 + x2) / 2},${b.y} ${x2},${b.y} L ${x2},${b.y + b.h} C ${(x1 + x2) / 2},${b.y + b.h} ${(x1 + x2) / 2},${a.y + a.h} ${x1 + bw},${a.y + a.h} Z`;
      })
      .attr("fill", (l) => colOf(l.origen))
      .attr("fill-opacity", 0.55)
      .append("title").text((l) => `${l.origen} → ${l.destino}: ${l.valor.toFixed(1)} ‰`);

    const drawCol = (nodes, x, anchor) => {
      const g = svg.append("g").selectAll("g").data(nodes).enter().append("g");
      g.append("rect")
        .attr("x", anchor === "L" ? x - bw : x)
        .attr("y", (n) => n.y)
        .attr("width", bw)
        .attr("height", (n) => n.h)
        .attr("fill", (n) => colOf(n.id))
        .attr("stroke", (n) => (n.id.startsWith("T") ? c.text : colOf(n.id)))
        .attr("stroke-dasharray", (n) => (n.id.startsWith("T") ? null : "4 3"))
        .attr("stroke-width", 1.1);
      g.append("text")
        .attr("x", anchor === "L" ? x - bw - 8 : x + bw + 8)
        .attr("y", (n) => n.y + Math.max(11, n.h / 2 + 3))
        .attr("text-anchor", anchor === "L" ? "end" : "start")
        .attr("font-size", 10.5)
        .attr("fill", c.text)
        .text((n) => `${n.id} · ${n.value.toFixed(1)} ‰`);
      g.append("title").text((n) => `${n.id}: ${n.value.toFixed(1)} ‰ (frecuencia ≥ 2)`);
    };
    drawCol(left, x1, "L");
    drawCol(right, x2, "R");

    svg.append("text").attr("x", x1 - bw - 8).attr("y", 18).attr("text-anchor", "end")
      .attr("font-size", 12).attr("font-weight", 700).attr("fill", c.t1).text("T1 (M0)");
    svg.append("text").attr("x", x2 + bw + 8).attr("y", 18).attr("text-anchor", "start")
      .attr("font-size", 12).attr("font-weight", 700).attr("fill", c.t2).text("T2 (M4)");
    svg.append("text").attr("x", w / 2).attr("y", h - 6).attr("text-anchor", "middle")
      .attr("font-size", 9).attr("fill", c.muted)
      .text("Anchos ∝ frecuencia por mil n-gramas (freq ≥ 2) · bandas rectas = núcleo conservado · bandas truncadas = rotación temática");
  }

  function renderMatriz(filtro) {
    const rows = filtro === "ALL" ? DATA.perfil.matriz : DATA.perfil.matriz.filter((r) => r.Estado === filtro);
    document.getElementById("matrizBody").innerHTML = rows
      .map((r) => `
        <tr>
          <td><strong>${r["Dimensión"]}</strong></td>
          <td>${r.Indicador}</td>
          <td>${r.T1}</td>
          <td>${r.T2}</td>
          <td>${r.Delta_pct > 0 ? "+" : ""}${r.Delta_pct}%</td>
          <td><span class="badge-estado ${r.Estado === "Estable" ? "estable" : "variable"}">${r.Estado}</span></td>
        </tr>
      `)
      .join("");
  }

  function renderSlideOnDemand(idx) {
    if (renderedSlides.has(idx)) return;
    renderedSlides.add(idx);
    const c = getColors();

    if (idx === 0) {
      initCover3D();
    } else if (idx === 2) {
      const r1 = DATA.corpus.resumen[0], r2 = DATA.corpus.resumen[1];
      Plotly.newPlot(
        "chartCorpus",
        [
          { type: "bar", name: "T1 (M0)", x: ["Palabras HAB", "Tipos léxicos", "Oraciones HAB", "Turnos HAB ×10"], y: [r1["Palabras HAB"], r1["Tipos léxicos HAB"], r1["Oraciones HAB"], r1["Turnos HAB"] * 10], marker: { color: c.t1 } },
          { type: "bar", name: "T2 (M4)", x: ["Palabras HAB", "Tipos léxicos", "Oraciones HAB", "Turnos HAB ×10"], y: [r2["Palabras HAB"], r2["Tipos léxicos HAB"], r2["Oraciones HAB"], r2["Turnos HAB"] * 10], marker: { color: c.t2 } },
        ],
        basePlotlyLayout({ barmode: "group", margin: { t: 24, b: 32, l: 54, r: 16 } }),
        PLOTLY_CFG
      );
    } else if (idx === 3) {
      const rq = DATA.dimensiones.L_lexica.riqueza;
      Plotly.newPlot(
        "chartSensibilidad",
        [
          { type: "bar", name: "T1 (M0)", x: ["Completo", "Long. igualada", "Sin funcionales"], y: [rq[0].mattr_100, rq[2].mattr_100, rq[4].mattr_100], marker: { color: c.t1 } },
          { type: "bar", name: "T2 (M4)", x: ["Completo", "Long. igualada", "Sin funcionales"], y: [rq[1].mattr_100, rq[3].mattr_100, rq[5].mattr_100], marker: { color: c.t2 } },
        ],
        basePlotlyLayout({ barmode: "group", yaxis: { title: "MATTR-100", range: [0.5, 1.0] } }),
        PLOTLY_CFG
      );
    } else if (idx === 5) {
      renderLexica();
    } else if (idx === 6) {
      renderMorfologica();
    } else if (idx === 7) {
      const sec = DATA.dimensiones.S_sintactica.secuencias_pos;
      Plotly.newPlot(
        "chartSintactica",
        [
          { type: "bar", name: "T1 (M0)", x: sec.map((s) => s["Secuencia POS"]), y: sec.map((s) => s["T1 (x1000)"]), marker: { color: c.t1 } },
          { type: "bar", name: "T2 (M4)", x: sec.map((s) => s["Secuencia POS"]), y: sec.map((s) => s["T2 (x1000)"]), marker: { color: c.t2 } },
        ],
        basePlotlyLayout({ barmode: "group", yaxis: { title: "Frecuencia por mil tokens HAB" } }),
        PLOTLY_CFG
      );
    } else if (idx === 8) {
      initSem3D();
    } else if (idx === 9) {
      renderPragmatica();
    } else if (idx === 10) {
      const e1 = DATA.dimensiones.E_estilistica.T1, e2 = DATA.dimensiones.E_estilistica.T2;
      Plotly.newPlot(
        "chartEstilistica",
        [
          { type: "bar", name: "T1 (M0)", x: ["Muletillas (x1000)", "Pausas largas (x1000)", "Falsos com. (x1000)", "Long. pal. (car.)"], y: [e1.muletillas_x1000, e1.pausas_x1000, e1.falsos_comienzos_x1000, e1.long_media_palabra], marker: { color: c.t1 } },
          { type: "bar", name: "T2 (M4)", x: ["Muletillas (x1000)", "Pausas largas (x1000)", "Falsos com. (x1000)", "Long. pal. (car.)"], y: [e2.muletillas_x1000, e2.pausas_x1000, e2.falsos_comienzos_x1000, e2.long_media_palabra], marker: { color: c.t2 } },
        ],
        basePlotlyLayout({ barmode: "group", yaxis: { title: "Valor del indicador" } }),
        PLOTLY_CFG
      );
    } else if (idx === 11) {
      renderD3BigramNetwork();
      renderNgramasBar();
      renderD3Sankey();
      renderTrigramasBar();
    } else if (idx === 12) {
      const dims = ["L", "M", "S", "Se", "P", "E"];
      const labels = ["Léxica (L)", "Morfológica (M)", "Sintáctica (S)", "Semántica (Se)", "Pragmática (P)", "Estilística (E)"];
      const v1 = dims.map((d) => DATA.perfil.vector_Ip_T1[d]);
      const v2 = dims.map((d) => DATA.perfil.vector_Ip_T2[d]);
      Plotly.newPlot(
        "chartRadar",
        [
          { type: "scatterpolar", r: [...v1, v1[0]], theta: [...labels, labels[0]], fill: "toself", name: "T1 (M0)", line: { color: c.t1, width: 2.5 }, fillcolor: "rgba(184,67,31,0.22)" },
          { type: "scatterpolar", r: [...v2, v2[0]], theta: [...labels, labels[0]], fill: "toself", name: "T2 (M4)", line: { color: c.t2, width: 2.5 }, fillcolor: "rgba(255,138,31,0.20)" },
        ],
        basePlotlyLayout({
          polar: {
            bgcolor: "rgba(0,0,0,0)",
            radialaxis: { visible: true, range: [0, 1], gridcolor: c.grid, tickfont: { color: c.muted, size: 10 } },
            angularaxis: { gridcolor: c.grid, tickfont: { color: c.text, size: 11 } },
          },
          legend: { orientation: "h", y: -0.14, x: 0.5, xanchor: "center", font: { color: c.text } },
          margin: { t: 28, b: 54, l: 88, r: 88 },
        }),
        PLOTLY_CFG
      );
      renderMatriz("ALL");
    } else if (idx === 13) {
      const m = DATA.perfil.matriz.slice().sort((a, b) => a.Delta_pct - b.Delta_pct);
      Plotly.newPlot(
        "chartEstabilidad",
        [{
          type: "bar", orientation: "h",
          y: m.map((r) => r.Indicador),
          x: m.map((r) => Math.max(-100, Math.min(150, r.Delta_pct))),
          marker: { color: m.map((r) => (r.Estado === "Estable" ? c.t1 : c.t2)) },
          hovertemplate: "<b>%{y}</b><br>Δ%: %{x:.1f}%<extra></extra>",
        }],
        basePlotlyLayout({
          margin: { l: 215, r: 20, t: 20, b: 42 },
          xaxis: { title: "Variación relativa T1 → T2 (%) [acotada a 150 %]" },
          shapes: [
            { type: "line", x0: -15, x1: -15, y0: -0.5, y1: m.length - 0.5, line: { dash: "dot", color: c.neon, width: 1.2 } },
            { type: "line", x0: 15, x1: 15, y0: -0.5, y1: m.length - 0.5, line: { dash: "dot", color: c.neon, width: 1.2 } },
          ],
        }),
        PLOTLY_CFG
      );
    } else if (idx === 14) {
      const lon = DATA.longitudinal;
      Plotly.newPlot(
        "chartTransformersBar",
        [
          { type: "bar", name: "Similitud T1–T2", x: ["Rasgos 6 dim.", "BETO", "mBERT"], y: [lon.coseno_tradicional_T1_T2, lon.transformers.BETO.coseno_T1_T2, lon.transformers.mBERT.coseno_T1_T2], marker: { color: c.t2 } },
          { type: "bar", name: "Línea base split-half", x: ["Rasgos 6 dim.", "BETO", "mBERT"], y: [lon.split_half_tradicional_media, lon.transformers.BETO.split_half_media, lon.transformers.mBERT.split_half_media], marker: { color: c.t1 } },
        ],
        basePlotlyLayout({
          barmode: "group",
          margin: { t: 44, r: 18, b: 74, l: 56 },
          legend: { orientation: "h", y: -0.22, x: 0.5, xanchor: "center", font: { color: c.text } },
          yaxis: { title: "Similitud coseno", range: [0.75, 1.01] },
          title: { text: "T1–T2 vs. línea base intra-entrevista", y: 0.96, x: 0.5, xanchor: "center", font: { size: 13 } },
        }),
        PLOTLY_CFG
      );
      const pts = lon.turnos_pca_3d || [];
      const p1 = pts.filter((p) => p.colecta === "T1");
      const p2 = pts.filter((p) => p.colecta === "T2");
      Plotly.newPlot(
        "chartTransformersPca",
        [
          { type: "scatter", mode: "markers", name: "T1 (turnos HAB)", x: p1.map((p) => p.x), y: p1.map((p) => p.y), text: p1.map((p) => `T1 #${p.turno_hab}: ${p.extracto}`), marker: { color: c.t1, size: 10 } },
          { type: "scatter", mode: "markers", name: "T2 (turnos HAB)", x: p2.map((p) => p.x), y: p2.map((p) => p.y), text: p2.map((p) => `T2 #${p.turno_hab}: ${p.extracto}`), marker: { color: c.t2, size: 10 } },
        ],
        basePlotlyLayout({
          margin: { t: 44, r: 18, b: 74, l: 56 },
          legend: { orientation: "h", y: -0.22, x: 0.5, xanchor: "center", font: { color: c.text } },
          xaxis: { title: "PC1 (BETO)" },
          yaxis: { title: "PC2 (BETO)" },
          title: { text: "Solapamiento PCA de turnos HAB (BETO)", y: 0.96, x: 0.5, xanchor: "center", font: { size: 13 } },
        }),
        PLOTLY_CFG
      );
    }
  }

  // Botones de filtros interactivos en slides 6, 7, 12 y 13
  document.querySelectorAll("[data-lex-mode]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-lex-mode]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      lexMode = btn.dataset.lexMode;
      renderLexica();
    });
  });

  document.querySelectorAll("[data-morf-mode]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-morf-mode]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      morfMode = btn.dataset.morfMode;
      renderMorfologica();
    });
  });

  document.querySelectorAll("[data-ng-mode]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-ng-mode]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const mode = btn.dataset.ngMode;
      document.getElementById("d3Network").style.display = mode === "red" ? "block" : "none";
      document.getElementById("chartNgramas").style.display = mode === "expr" ? "block" : "none";
      document.getElementById("sankeyNgramas").style.display = mode === "sankey" ? "block" : "none";
      document.getElementById("chartTrigramas").style.display = mode === "trig" ? "block" : "none";
      document.getElementById("bokehIframe").style.display = mode === "bokeh" ? "block" : "none";
      if (mode === "expr" && window.Plotly) Plotly.Plots.resize("chartNgramas");
      if (mode === "trig" && window.Plotly) Plotly.Plots.resize("chartTrigramas");
      if (mode === "sankey") renderD3Sankey();
    });
  });

  document.querySelectorAll("[data-mat-filter]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-mat-filter]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderMatriz(btn.dataset.matFilter);
    });
  });

  // Inicialización general + única secuencia de entrada en portada
  populateStaticContent();
  buildOverview();
  initAudioStudio();
  const hashMatch = window.location.hash.match(/slide=(\d+)/i);
  const startIdx = hashMatch ? Math.max(0, Math.min(TOTAL - 1, parseInt(hashMatch[1], 10) - 1)) : 0;
  showSlide(startIdx);

  if (window.gsap && !prefersReducedMotion && startIdx === 0) {
    gsap.from("#coverHero > *", { y: 10, duration: 0.45, stagger: 0.06, ease: "power2.out" });
  }
})();
