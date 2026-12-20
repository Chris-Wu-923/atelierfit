/**
 * AtelierFit Frontend Application Controller
 *
 * Connects the Virtual Try-On Studio, Smart Size & Fit Risk Analyzer,
 * Capsule Wardrobe Compatibility Matrix, Return-Cost Impact Calculator,
 * and the Clothsy AI API v1 Live Mode Settings Drawer.
 */
(function () {
  "use strict";

  const CM_PER_INCH = 2.54;
  const POLL_INTERVAL_MS = 2500;
  const POLL_TIMEOUT_MS = 180000;

  const state = {
    mode: "demo",
    hasApiKey: false,
    maskedKey: "",
    baseUrl: "https://api.clothsyai.fabricvton.com/api/v1",
    credits: null,
    catalog: [],
    wardrobeBase: [],

    selectedGarmentId: "atelier-wool-coat",
    selectedModelKey: "tall",
    customPersonImg: null,
    customPersonDataUrl: null,
    customGarmentImg: null,
    customGarmentDataUrl: null,
    dispatchMode: "async",
    tryonCompleted: false,
    liveResultUrl: null,
    isRunningTryon: false,

    unit: "cm",
    measurementsCm: {
      height: 178,
      chest: 96,
      shoulder: 44.5,
      waist: 80,
    },
    silhouetteOverride: "Regular",
    stretchOverride: 1.5,
    fitPreference: "Balanced",

    selectedWardrobeIds: [
      "pleated-wool-trouser",
      "straight-raw-denim",
      "leather-derby-boot",
      "silk-twill-tee",
    ],
  };

  const els = {
    modePill: document.getElementById("openSettingsBtn"),
    modePillLabel: document.getElementById("modePillLabel"),
    heroSettingsBtn: document.getElementById("heroSettingsBtn"),
    heroApiModeText: document.getElementById("heroApiModeText"),
    heroPreviewCanvas: document.getElementById("heroPreviewCanvas"),
    heroSku: document.getElementById("heroSku"),
    heroGarmentName: document.getElementById("heroGarmentName"),
    heroFitPill: document.getElementById("heroFitPill"),

    catalogGrid: document.getElementById("catalogGrid"),
    garmentFileInput: document.getElementById("garmentFileInput"),
    customGarmentChip: document.getElementById("customGarmentChip"),
    customGarmentName: document.getElementById("customGarmentName"),
    clearGarmentBtn: document.getElementById("clearGarmentBtn"),

    modelSelector: document.getElementById("modelSelector"),
    personFileInput: document.getElementById("personFileInput"),
    customPersonChip: document.getElementById("customPersonChip"),
    customPersonName: document.getElementById("customPersonName"),
    clearPersonBtn: document.getElementById("clearPersonBtn"),

    consentCheckbox: document.getElementById("consentCheckbox"),
    liveEndpointRow: document.getElementById("liveEndpointRow"),
    runTryonBtn: document.getElementById("runTryonBtn"),
    resetTryonBtn: document.getElementById("resetTryonBtn"),
    pipelineStatus: document.getElementById("pipelineStatus"),
    pipelineStatusText: document.getElementById("pipelineStatusText"),

    beforeCanvas: document.getElementById("beforeCanvas"),
    afterCanvas: document.getElementById("afterCanvas"),
    liveResultImg: document.getElementById("liveResultImg"),
    afterLayer: document.getElementById("afterLayer"),
    compareDivider: document.getElementById("compareDivider"),
    compareSlider: document.getElementById("compareSlider"),
    afterCornerLabel: document.getElementById("afterCornerLabel"),

    specTitle: document.getElementById("specTitle"),
    specCut: document.getElementById("specCut"),
    specStretch: document.getElementById("specStretch"),
    specWeight: document.getElementById("specWeight"),

    unitToggle: document.getElementById("unitToggle"),
    inputHeight: document.getElementById("inputHeight"),
    inputChest: document.getElementById("inputChest"),
    inputShoulder: document.getElementById("inputShoulder"),
    inputWaist: document.getElementById("inputWaist"),
    outHeight: document.getElementById("outHeight"),
    outChest: document.getElementById("outChest"),
    outShoulder: document.getElementById("outShoulder"),
    outWaist: document.getElementById("outWaist"),

    syncGarmentDefaultsBtn: document.getElementById("syncGarmentDefaultsBtn"),
    cutToggle: document.getElementById("cutToggle"),
    inputStretch: document.getElementById("inputStretch"),
    outStretch: document.getElementById("outStretch"),
    prefToggle: document.getElementById("prefToggle"),

    recSize: document.getElementById("recSize"),
    recConfidence: document.getElementById("recConfidence"),
    recRunnerUp: document.getElementById("recRunnerUp"),
    riskBandTag: document.getElementById("riskBandTag"),
    returnRiskPct: document.getElementById("returnRiskPct"),
    bracketingAdvice: document.getElementById("bracketingAdvice"),
    zonesList: document.getElementById("zonesList"),
    riskFitVal: document.getElementById("riskFitVal"),
    riskFitBar: document.getElementById("riskFitBar"),
    riskDrapeVal: document.getElementById("riskDrapeVal"),
    riskDrapeBar: document.getElementById("riskDrapeBar"),
    riskBracketVal: document.getElementById("riskBracketVal"),
    riskBracketBar: document.getElementById("riskBracketBar"),
    tryonLinkNote: document.getElementById("tryonLinkNote"),
    tailoringNotesList: document.getElementById("tailoringNotesList"),
    sizeMatrixBody: document.getElementById("sizeMatrixBody"),

    capsuleTargetName: document.getElementById("capsuleTargetName"),
    capsuleScore: document.getElementById("capsuleScore"),
    capsuleOutfits: document.getElementById("capsuleOutfits"),
    capsuleWears: document.getElementById("capsuleWears"),
    capsuleCpw: document.getElementById("capsuleCpw"),
    capsuleVerdict: document.getElementById("capsuleVerdict"),
    wardrobeToggles: document.getElementById("wardrobeToggles"),
    pairingsList: document.getElementById("pairingsList"),

    impactOrders: document.getElementById("impactOrders"),
    impactAov: document.getElementById("impactAov"),
    impactReturnRate: document.getElementById("impactReturnRate"),
    impactProcCost: document.getElementById("impactProcCost"),
    outOrders: document.getElementById("outOrders"),
    outAov: document.getElementById("outAov"),
    outReturnRate: document.getElementById("outReturnRate"),
    outProcCost: document.getElementById("outProcCost"),
    resAnnualSavings: document.getElementById("resAnnualSavings"),
    resQuarterlySavings: document.getElementById("resQuarterlySavings"),
    resAvoidedReturns: document.getElementById("resAvoidedReturns"),
    resNewReturnRate: document.getElementById("resNewReturnRate"),
    resCo2Tonnes: document.getElementById("resCo2Tonnes"),
    resCo2Kg: document.getElementById("resCo2Kg"),
    impactMethodology: document.getElementById("impactMethodology"),

    drawerBackdrop: document.getElementById("drawerBackdrop"),
    settingsDrawer: document.getElementById("settingsDrawer"),
    closeSettingsBtn: document.getElementById("closeSettingsBtn"),
    drawerModeBadge: document.getElementById("drawerModeBadge"),
    drawerMaskedKey: document.getElementById("drawerMaskedKey"),
    drawerCredits: document.getElementById("drawerCredits"),
    apiKeyForm: document.getElementById("apiKeyForm"),
    apiKeyInput: document.getElementById("apiKeyInput"),
    baseUrlInput: document.getElementById("baseUrlInput"),
    saveKeyBtn: document.getElementById("saveKeyBtn"),
    refreshCreditsBtn: document.getElementById("refreshCreditsBtn"),
    disconnectKeyBtn: document.getElementById("disconnectKeyBtn"),
    drawerFeedback: document.getElementById("drawerFeedback"),
  };

  function getSelectedGarment() {
    return (
      state.catalog.find((g) => g.id === state.selectedGarmentId) ||
      state.catalog[0] ||
      null
    );
  }

  function formatLen(cmVal, decimals) {
    const d = decimals === undefined ? 0 : decimals;
    if (state.unit === "in") {
      return (cmVal / CM_PER_INCH).toFixed(1) + " in";
    }
    return Number(cmVal).toFixed(d) + " cm";
  }

  function formatCurrency(num) {
    return "$" + Number(num).toLocaleString("en-US", { maximumFractionDigits: 0 });
  }

  function setStatus(text, tone) {
    els.pipelineStatusText.textContent = text;
    els.pipelineStatus.classList.remove("is-error", "is-success");
    if (tone === "error") els.pipelineStatus.classList.add("is-error");
    if (tone === "success") els.pipelineStatus.classList.add("is-success");
  }

  function updateComparisonSplit(pct) {
    const clamped = Math.max(0, Math.min(100, Number(pct)));
    const splitLeft = 100 - clamped;
    els.afterLayer.style.clipPath = `inset(0 0 0 ${splitLeft}%)`;
    els.compareDivider.style.left = `${splitLeft}%`;
  }

  function updateModeIndicators() {
    const live = state.mode === "live" && state.hasApiKey;
    els.modePill.classList.toggle("is-live", live);
    if (live) {
      const creditText = state.credits !== null ? ` · ${state.credits} credits` : "";
      els.modePillLabel.textContent = `Clothsy Live${creditText}`;
      els.heroApiModeText.textContent = `Live (${state.credits ?? "ready"} cr)`;
      els.drawerModeBadge.textContent = "Clothsy Live";
      els.drawerModeBadge.classList.add("is-live");
      els.drawerMaskedKey.textContent = state.maskedKey || "Configured";
      els.drawerCredits.textContent = state.credits !== null ? `${state.credits} credits` : "Verified";
      els.refreshCreditsBtn.classList.remove("hidden");
      els.disconnectKeyBtn.classList.remove("hidden");
      els.liveEndpointRow.classList.remove("hidden");
      els.runTryonBtn.textContent = "Run Clothsy Live Try-On";
      if (!state.isRunningTryon && !state.tryonCompleted) {
        setStatus("Ready — Connected to Clothsy AI API v1 (1 credit per completed try-on)", "success");
      }
    } else {
      els.modePillLabel.textContent = "Demo · Settings";
      els.heroApiModeText.textContent = "Demo ready";
      els.drawerModeBadge.textContent = "Demo Mode";
      els.drawerModeBadge.classList.remove("is-live");
      els.drawerMaskedKey.textContent = "Not configured";
      els.drawerCredits.textContent = "—";
      els.refreshCreditsBtn.classList.add("hidden");
      els.disconnectKeyBtn.classList.add("hidden");
      els.liveEndpointRow.classList.add("hidden");
      els.runTryonBtn.textContent = "Generate virtual try-on";
      if (!state.isRunningTryon && !state.tryonCompleted) {
        setStatus("Ready — Demo synthesis active (0 credits required)");
      }
    }
    els.baseUrlInput.value = state.baseUrl;
  }

  function renderCatalogList() {
    els.catalogGrid.innerHTML = "";
    state.catalog.forEach((item) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "catalog-item" + (item.id === state.selectedGarmentId ? " is-selected" : "");
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-checked", String(item.id === state.selectedGarmentId));
      btn.innerHTML = `
        <span class="cat-left">
          <span class="swatch" style="background:${item.color_hex}"></span>
          <span>
            <span class="cat-title">${item.title}</span>
            <span class="cat-meta">${item.silhouette} · ${item.stretch_pct}% stretch · ${item.fabric_weight_gsm} gsm</span>
          </span>
        </span>
        <span class="cat-price tabular">$${item.price_usd}</span>
      `;
      btn.addEventListener("click", () => selectGarment(item.id));
      els.catalogGrid.appendChild(btn);
    });
  }

  function renderStudioCanvases() {
    const garment = getSelectedGarment();
    if (!garment) return;

    const renderOpts = {
      garment: garment,
      modelKey: state.selectedModelKey,
      customPersonImg: state.customPersonImg,
      customGarmentImg: state.customGarmentImg,
    };

    window.AtelierStudioRender.renderBeforeCanvas(els.beforeCanvas, renderOpts);
    window.AtelierStudioRender.renderAfterCanvas(els.afterCanvas, renderOpts);
    window.AtelierStudioRender.renderHeroPreview(els.heroPreviewCanvas, garment, state.selectedModelKey);

    els.heroSku.textContent = garment.sku;
    els.heroGarmentName.textContent = garment.title;
    els.specTitle.textContent = garment.title;
    els.specCut.textContent = state.silhouetteOverride;
    els.specStretch.textContent = `${Number(state.stretchOverride).toFixed(1)}%`;
    els.specWeight.textContent = `${garment.fabric_weight_gsm} gsm`;

    if (state.liveResultUrl) {
      els.liveResultImg.src = state.liveResultUrl;
      els.liveResultImg.classList.remove("hidden");
      els.afterCanvas.classList.add("hidden");
      els.afterCornerLabel.textContent = "AI-generated preview · Clothsy Live";
    } else {
      els.liveResultImg.classList.add("hidden");
      els.afterCanvas.classList.remove("hidden");
      els.afterCornerLabel.textContent = state.tryonCompleted
        ? "Local illustration · Demo"
        : "Local illustration";
    }
  }

  function invalidatePreview() {
    state.liveResultUrl = null;
    state.tryonCompleted = false;
    els.liveResultImg.removeAttribute("src");
    els.consentCheckbox.checked = false;
    els.resetTryonBtn.classList.add("hidden");
    updateModeIndicators();
    refreshFitAnalysis();
  }

  function selectGarment(garmentId) {
    state.customGarmentImg = state.customGarmentDataUrl = null;
    els.customGarmentChip.classList.add("hidden");
    invalidatePreview();
    state.selectedGarmentId = garmentId;
    const garment = getSelectedGarment();
    if (garment) {
      state.silhouetteOverride = garment.silhouette;
      state.stretchOverride = garment.stretch_pct;
      syncCutAndStretchControls();
    }
    renderCatalogList();
    renderStudioCanvases();
    refreshFitAnalysis();
    refreshCapsuleAnalysis();
  }

  function syncCutAndStretchControls() {
    els.cutToggle.querySelectorAll(".seg-btn").forEach((btn) => {
      btn.classList.toggle("is-active", btn.dataset.cut === state.silhouetteOverride);
    });
    els.inputStretch.value = String(state.stretchOverride);
    els.outStretch.textContent = `${Number(state.stretchOverride).toFixed(1)}%`;
  }

  function updateMeasurementOutputs() {
    els.outHeight.textContent = formatLen(state.measurementsCm.height, 0);
    els.outChest.textContent = formatLen(state.measurementsCm.chest, 0);
    els.outShoulder.textContent = formatLen(state.measurementsCm.shoulder, 1);
    els.outWaist.textContent = formatLen(state.measurementsCm.waist, 0);
  }

  async function postJson(url, payload) {
    const resp = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      const msg = data.error || `Request failed (${resp.status})`;
      const err = new Error(msg);
      err.code = data.code || "REQUEST_ERROR";
      throw err;
    }
    return data;
  }

  let seqFitAnalysis = 0;
  async function refreshFitAnalysis() {
    const seq = ++seqFitAnalysis;
    const garment = getSelectedGarment();
    if (!garment) return;
    try {
      const data = await postJson("/api/fit-analyze", {
        garment_id: garment.id,
        height_cm: state.measurementsCm.height,
        chest_cm: state.measurementsCm.chest,
        shoulder_cm: state.measurementsCm.shoulder,
        waist_cm: state.measurementsCm.waist,
        silhouette: state.silhouetteOverride,
        stretch_pct: state.stretchOverride,
        fit_preference: state.fitPreference,
        tryon_completed: state.tryonCompleted,
      });
      if (seq !== seqFitAnalysis) return;
      renderFitResult(data);
    } catch (err) {
      console.error("Fit analysis error:", err);
    }
  }

  function renderFitResult(data) {
    els.recSize.textContent = data.recommended_size;
    els.recConfidence.textContent = `${Math.round(data.confidence_score)} / 100 match`;
    els.heroFitPill.textContent = `Size ${data.recommended_size} · ${Math.round(data.confidence_score)}% match`;
    els.specCut.textContent = data.silhouette;
    els.specStretch.textContent = `${Number(data.stretch_pct).toFixed(1)}%`;

    if (data.runner_up_size) {
      els.recRunnerUp.textContent = `Alternative: ${data.runner_up_size} (${Math.round(data.runner_up_score)} / 100)`;
    } else {
      els.recRunnerUp.textContent = "";
    }

    els.returnRiskPct.textContent = `${data.return_risk_pct.toFixed(1)}%`;
    els.riskBandTag.textContent = data.risk_band;
    els.riskBandTag.classList.remove("is-moderate", "is-high");
    if (data.risk_band.includes("High")) els.riskBandTag.classList.add("is-high");
    else if (data.risk_band.includes("Moderate")) els.riskBandTag.classList.add("is-moderate");

    els.bracketingAdvice.textContent = data.bracketing_advice;

    // Render 4 anatomical ease gauges
    els.zonesList.innerHTML = "";
    data.zones.forEach((zone) => {
      const row = document.createElement("div");
      row.className = "zone-row";
      const isLength = zone.zone === "length";
      const diffNum = isLength ? zone.delta_cm : zone.ease_cm;
      const signed = (diffNum >= 0 ? "+" : "") + (state.unit === "in" ? (diffNum / CM_PER_INCH).toFixed(1) + " in" : diffNum.toFixed(1) + " cm");
      const subSpec = isLength
        ? `Garment ${formatLen(zone.garment_cm, 0)} vs ${formatLen(zone.target_cm, 0)} ideal`
        : `Garment ${formatLen(zone.garment_cm, 1)} / Body ${formatLen(zone.body_cm, 1)}`;

      let pinClass = "";
      let statusClass = "";
      if (zone.status === "Ideal") pinClass = "is-ideal";
      if (zone.status === "Tight" || zone.status === "Short") {
        pinClass = "is-tight";
        statusClass = "is-tight";
      } else if (zone.status === "Oversized" || zone.status === "Relaxed" || zone.status === "Long") {
        statusClass = "is-relaxed";
      }

      row.innerHTML = `
        <div>
          <span class="zone-name">${zone.label}</span>
          <span class="zone-spec tabular">${subSpec}</span>
        </div>
        <div class="gauge-track" aria-label="${zone.label} ease gauge: ${zone.status}">
          <div class="gauge-ideal-band"></div>
          <div class="gauge-center-tick"></div>
          <div class="gauge-pin ${pinClass}" style="left:${zone.gauge}%"></div>
        </div>
        <div class="zone-right">
          <span class="zone-ease tabular">${signed}</span>
          <span class="zone-status ${statusClass}">${zone.status}</span>
        </div>
      `;
      els.zonesList.appendChild(row);
    });

    // Return risk breakdown bars
    const rb = data.risk_breakdown;
    els.riskFitVal.textContent = `${rb.fit_mismatch.toFixed(1)}%`;
    els.riskFitBar.style.width = `${Math.min(100, rb.fit_mismatch * 1.4)}%`;
    els.riskDrapeVal.textContent = `${rb.drape_uncertainty.toFixed(1)}%`;
    els.riskDrapeBar.style.width = `${Math.min(100, rb.drape_uncertainty * 3.0)}%`;
    els.riskBracketVal.textContent = `${rb.bracketing_propensity.toFixed(1)}%`;
    els.riskBracketBar.style.width = `${Math.min(100, rb.bracketing_propensity * 5.0)}%`;

    if (data.tryon_completed) {
      els.tryonLinkNote.textContent =
        "Preview complete. This scenario assumes 66% less visual uncertainty.";
      els.tryonLinkNote.classList.add("is-verified");
    } else {
      els.tryonLinkNote.textContent =
        "The scenario assumes 66% less visual uncertainty after a preview.";
      els.tryonLinkNote.classList.remove("is-verified");
    }

    // Tailoring notes
    els.tailoringNotesList.innerHTML = "";
    data.tailoring_notes.forEach((note) => {
      const li = document.createElement("li");
      li.textContent = note;
      els.tailoringNotesList.appendChild(li);
    });

    // All-sizes comparison matrix
    els.sizeMatrixBody.innerHTML = "";
    data.all_sizes.forEach((sz) => {
      const shZone = sz.zones.find((z) => z.zone === "shoulder");
      const chZone = sz.zones.find((z) => z.zone === "chest");
      const tr = document.createElement("tr");
      if (sz.size === data.recommended_size) tr.className = "is-recommended";
      tr.innerHTML = `
        <td>${sz.size}${sz.size === data.recommended_size ? " (Best)" : ""}</td>
        <td class="tabular">${Math.round(sz.fit_score)} / 100</td>
        <td>${shZone ? shZone.status : "—"}</td>
        <td>${chZone ? chZone.status : "—"}</td>
      `;
      els.sizeMatrixBody.appendChild(tr);
    });
  }

  function renderWardrobeToggles() {
    els.wardrobeToggles.innerHTML = "";
    state.wardrobeBase.forEach((piece) => {
      const active = state.selectedWardrobeIds.includes(piece.id);
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "wardrobe-pill" + (active ? " is-active" : "");
      btn.setAttribute("aria-pressed", String(active));
      btn.innerHTML = `<span class="swatch" style="background:${piece.color_hex}"></span><span>${piece.title}</span>`;
      btn.addEventListener("click", () => {
        if (state.selectedWardrobeIds.includes(piece.id)) {
          state.selectedWardrobeIds = state.selectedWardrobeIds.filter((id) => id !== piece.id);
        } else {
          state.selectedWardrobeIds.push(piece.id);
        }
        renderWardrobeToggles();
        refreshCapsuleAnalysis();
      });
      els.wardrobeToggles.appendChild(btn);
    });
  }

  let seqCapsuleAnalysis = 0;
  async function refreshCapsuleAnalysis() {
    const seq = ++seqCapsuleAnalysis;
    const garment = getSelectedGarment();
    if (!garment) return;
    els.capsuleTargetName.textContent = garment.title;
    try {
      const data = await postJson("/api/capsule-analyze", {
        garment_id: garment.id,
        selected_wardrobe_ids: state.selectedWardrobeIds,
        projected_wears_per_year: 36,
      });
      if (seq !== seqCapsuleAnalysis) return;
      els.capsuleScore.textContent = Math.round(data.overall_score);
      els.capsuleOutfits.textContent = String(data.outfits_unlocked);
      els.capsuleWears.textContent = String(data.estimated_annual_wears || 0);
      els.capsuleCpw.textContent = `$${Number(data.cost_per_wear_usd).toFixed(2)}`;
      els.capsuleVerdict.textContent = data.verdict;

      els.pairingsList.innerHTML = "";
      data.pairings.forEach((p) => {
        const row = document.createElement("div");
        row.className = "pairing-row";
        row.innerHTML = `
          <div class="pairing-info">
            <span class="swatch" style="background:${p.color_hex}"></span>
            <div>
              <div class="pairing-title">${p.title}</div>
              <div class="pairing-sub">Color harmony ${Math.round(p.color_harmony)} · Proportion ${Math.round(p.proportion_balance)}</div>
            </div>
          </div>
          <span class="pairing-score tabular">${Math.round(p.score)}%</span>
        `;
        els.pairingsList.appendChild(row);
      });
    } catch (err) {
      console.error("Capsule analysis error:", err);
    }
  }

  let seqImpactCalculation = 0;
  async function refreshImpactCalculation() {
    const seq = ++seqImpactCalculation;
    const monthlyOrders = Number(els.impactOrders.value);
    const aov = Number(els.impactAov.value);
    const returnRate = Number(els.impactReturnRate.value);
    const procCost = Number(els.impactProcCost.value);

    els.outOrders.textContent = monthlyOrders.toLocaleString("en-US");
    els.outAov.textContent = formatCurrency(aov);
    els.outReturnRate.textContent = `${returnRate.toFixed(1)}%`;
    els.outProcCost.textContent = `$${procCost.toFixed(2)}`;

    try {
      const data = await postJson("/api/impact-calculate", {
        monthly_orders: monthlyOrders,
        avg_order_value_usd: aov,
        baseline_return_rate_pct: returnRate,
        processing_cost_per_return_usd: procCost,
      });
      if (seq !== seqImpactCalculation) return;
      els.resAnnualSavings.textContent = formatCurrency(data.annual_savings_usd);
      els.resQuarterlySavings.textContent = `${formatCurrency(data.quarterly_savings_usd)} / quarter`;
      els.resAvoidedReturns.textContent = Number(data.avoided_annual_returns).toLocaleString("en-US");
      els.resNewReturnRate.textContent = `Rate: ${returnRate.toFixed(1)}% to ${data.projected_return_rate_pct.toFixed(1)}%`;
      els.resCo2Tonnes.textContent = `${data.avoided_co2e_tonnes.toFixed(2)} t`;
      els.resCo2Kg.textContent = `${Math.round(data.avoided_co2e_kg).toLocaleString("en-US")} kg CO₂e / year`;
      els.impactMethodology.textContent = data.methodology_note;
    } catch (err) {
      console.error("Impact calculation error:", err);
    }
  }

  // Try-On Execution (Demo Mode OR Live Clothsy API v1) ---------------------
  async function runTryOn() {
    if (!els.consentCheckbox.checked) {
      setStatus("Consent required: confirm the 18+ shopper consent box before generating a try-on.", "error");
      return;
    }
    const garment = getSelectedGarment();
    if (!garment || state.isRunningTryon) return;

    state.isRunningTryon = true;
    els.modePill.disabled = els.heroSettingsBtn.disabled = true;
    document.querySelector(".studio-controls").inert = true;
    els.runTryonBtn.disabled = true;

    try {
      if (state.mode === "live" && state.hasApiKey) {
        await runLiveClothsyTryOn(garment);
      } else {
        await runDemoTryOn(garment);
      }
      state.tryonCompleted = true;
      els.resetTryonBtn.classList.remove("hidden");
      renderStudioCanvases();
      await refreshFitAnalysis();
    } catch (err) {
      setStatus(err.message || "Try-on failed. Please retry.", "error");
    } finally {
      state.isRunningTryon = false;
      els.modePill.disabled = els.heroSettingsBtn.disabled = false;
      document.querySelector(".studio-controls").inert = false;
      els.runTryonBtn.disabled = false;
    }
  }

  async function runDemoTryOn(garment) {
    setStatus("Demo synthesis: mapping shoulder & torso drape envelope...");
    await new Promise((r) => setTimeout(r, 320));
    state.liveResultUrl = null;
    els.compareSlider.value = "78";
    updateComparisonSplit(78);
    setStatus(
      `Local preview ready. Drag the divider to compare.`,
      "success"
    );
  }

  async function runLiveClothsyTryOn(garment) {
    setStatus("Uploading shopper & garment photos via local proxy to Clothsy POST /images...");
    const personB64 = state.customPersonDataUrl;
    if (!personB64) throw new Error("Upload a consenting adult’s photo for Live Mode.");
    const garmentB64 =
      state.customGarmentDataUrl ||
      window.AtelierStudioRender.renderGarmentPlateDataUrl(garment);

    const idempotencyKey =
      typeof crypto !== "undefined" && crypto.randomUUID
        ? crypto.randomUUID()
        : `af_${Date.now()}_${Math.random().toString(36).slice(2, 10)}`;

    const started = await postJson("/api/clothsy/tryon", {
      personImageBase64: personB64,
      garmentImageBase64: garmentB64,
      title: state.customGarmentDataUrl ? undefined : garment.title,
      consent: true,
      mode: state.dispatchMode,
      idempotencyKey: idempotencyKey,
    });

    if (started.status === "success" && started.resultUrl) {
      state.liveResultUrl = started.resultUrl;
      els.compareSlider.value = "88";
      updateComparisonSplit(88);
      setStatus("Clothsy Live try-on completed (sync). AI-generated preview displayed.", "success");
      await refreshLiveCreditsQuietly();
      return;
    }

    if (started.status === "failed") throw new Error("Clothsy could not render this pair.");
    const tryonId = started.id;
    if (!tryonId) {
      throw new Error("Clothsy API did not return a try-on job id.");
    }

    setStatus(`Clothsy job ${tryonId} queued — polling GET /tryons/${tryonId} every 2.5s...`);
    const deadline = Date.now() + POLL_TIMEOUT_MS;
    while (Date.now() < deadline) {
      await new Promise((r) => setTimeout(r, POLL_INTERVAL_MS));
      const resp = await fetch(`/api/clothsy/tryon/${encodeURIComponent(tryonId)}`, { cache: "no-store" });
      const polled = await resp.json().catch(() => ({}));
      if (!resp.ok) {
        throw new Error(polled.error || `Status check failed (${resp.status})`);
      }
      if (polled.status === "success" && polled.resultUrl) {
        state.liveResultUrl = polled.resultUrl;
        els.compareSlider.value = "88";
        updateComparisonSplit(88);
        setStatus(`Clothsy Live try-on complete (${tryonId}). Slide to inspect drape.`, "success");
        await refreshLiveCreditsQuietly();
        return;
      }
      if (polled.status === "failed") {
        throw new Error(polled.message || "Clothsy try-on failed (credit automatically refunded).");
      }
      setStatus(`Rendering garment drape via Clothsy AI (${tryonId})...`);
    }
    throw new Error("Clothsy try-on polling timed out after 3 minutes.");
  }

  async function refreshLiveCreditsQuietly() {
    try {
      const resp = await fetch("/api/clothsy/account", { cache: "no-store" });
      if (resp.ok) {
        const data = await resp.json();
        state.credits = data.credits;
        updateModeIndicators();
      }
    } catch (_) {
      // ignore background refresh error
    }
  }

  // File Upload Preparation (resizes to <= 1600px JPEG, <= 4 MB per Clothsy spec)
  function loadUploadedImage(file, onLoaded) {
    if (!file) return;
    if (!["image/jpeg", "image/png"].includes(file.type)) {
      setStatus("Only JPEG and PNG photos are supported by Clothsy AI.", "error");
      return;
    }
    if (file.size > 4 * 1024 * 1024) {
      setStatus("Photo exceeds the 4 MB Clothsy upload limit.", "error");
      return;
    }
    const reader = new FileReader();
    reader.onerror = () => setStatus("Unable to read this file.", "error");
    reader.onload = () => {
      const img = new Image();
      img.onerror = () => setStatus("Invalid image. Choose a JPEG or PNG.", "error");
      img.onload = () => {
        const maxEdge = 1600;
        const scale = Math.min(1, maxEdge / Math.max(img.naturalWidth, img.naturalHeight));
        const c = document.createElement("canvas");
        c.width = Math.max(1, Math.round(img.naturalWidth * scale));
        c.height = Math.max(1, Math.round(img.naturalHeight * scale));
        const ctx = c.getContext("2d");
        ctx.fillStyle = "#FFFFFF";
        ctx.fillRect(0, 0, c.width, c.height);
        ctx.drawImage(img, 0, 0, c.width, c.height);
        const cleanDataUrl = c.toDataURL("image/jpeg", 0.9);
        onLoaded(img, cleanDataUrl, file.name);
      };
      img.src = reader.result;
    };
    reader.readAsDataURL(file);
  }

  // Settings Drawer Helpers -------------------------------------------------
  function openSettingsDrawer() {
    els.drawerBackdrop.classList.remove("hidden");
    els.settingsDrawer.classList.remove("hidden");
    els.drawerFeedback.classList.add("hidden");
    els.apiKeyInput.focus();
  }

  function closeSettingsDrawer() {
    els.apiKeyInput.value = "";
    els.drawerBackdrop.classList.add("hidden");
    els.settingsDrawer.classList.add("hidden");
  }

  function showDrawerFeedback(msg, tone) {
    els.drawerFeedback.textContent = msg;
    els.drawerFeedback.classList.remove("hidden", "is-error", "is-success");
    if (tone === "error") els.drawerFeedback.classList.add("is-error");
    if (tone === "success") els.drawerFeedback.classList.add("is-success");
  }

  // Event Wiring ------------------------------------------------------------
  function bindEvents() {
    els.compareSlider.addEventListener("input", (e) => updateComparisonSplit(e.target.value));

    els.modelSelector.querySelectorAll(".model-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        invalidatePreview();
        state.selectedModelKey = btn.dataset.model;
        state.customPersonImg = null;
        state.customPersonDataUrl = null;
        state.liveResultUrl = null;
        els.customPersonChip.classList.add("hidden");

        els.modelSelector.querySelectorAll(".model-tab").forEach((b) => {
          const active = b === btn;
          b.classList.toggle("is-active", active);
          b.setAttribute("aria-checked", String(active));
        });

        // Sync preset body proportions into Fit Analyzer for cohesive demo
        const preset = window.AtelierStudioRender.MODEL_PRESETS[state.selectedModelKey];
        if (preset) {
          state.measurementsCm.height = preset.heightCm;
          state.measurementsCm.chest = preset.chestCm;
          state.measurementsCm.shoulder = preset.shoulderCm;
          state.measurementsCm.waist = preset.waistCm;
          els.inputHeight.value = String(preset.heightCm);
          els.inputChest.value = String(preset.chestCm);
          els.inputShoulder.value = String(preset.shoulderCm);
          els.inputWaist.value = String(preset.waistCm);
          updateMeasurementOutputs();
          refreshFitAnalysis();
        }
        renderStudioCanvases();
      });
    });

    els.personFileInput.addEventListener("change", (e) => {
      const file = e.target.files && e.target.files[0];
      loadUploadedImage(file, (img, dataUrl, name) => {
        invalidatePreview();
        state.customPersonImg = img;
        state.customPersonDataUrl = dataUrl;
        state.liveResultUrl = null;
        els.customPersonName.textContent = `Portrait: ${name}`;
        els.customPersonChip.classList.remove("hidden");
        renderStudioCanvases();
        setStatus(`Loaded custom shopper photo (${name}). Ready to generate try-on.`);
      });
      e.target.value = "";
    });

    els.clearPersonBtn.addEventListener("click", () => {
      invalidatePreview();
      state.customPersonImg = null;
      state.customPersonDataUrl = null;
      state.liveResultUrl = null;
      els.customPersonChip.classList.add("hidden");
      renderStudioCanvases();
    });

    els.garmentFileInput.addEventListener("change", (e) => {
      const file = e.target.files && e.target.files[0];
      loadUploadedImage(file, (img, dataUrl, name) => {
        invalidatePreview();
        state.customGarmentImg = img;
        state.customGarmentDataUrl = dataUrl;
        state.liveResultUrl = null;
        els.customGarmentName.textContent = `Garment: ${name}`;
        els.customGarmentChip.classList.remove("hidden");
        renderStudioCanvases();
        setStatus(`Loaded custom garment photo (${name}). Ready to generate try-on.`);
      });
      e.target.value = "";
    });

    els.clearGarmentBtn.addEventListener("click", () => {
      invalidatePreview();
      state.customGarmentImg = null;
      state.customGarmentDataUrl = null;
      state.liveResultUrl = null;
      els.customGarmentChip.classList.add("hidden");
      renderStudioCanvases();
    });

    els.liveEndpointRow.querySelectorAll(".seg-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.dispatchMode = btn.dataset.dispatch;
        els.liveEndpointRow.querySelectorAll(".seg-btn").forEach((b) => {
          b.classList.toggle("is-active", b === btn);
        });
      });
    });

    els.runTryonBtn.addEventListener("click", runTryOn);
    els.resetTryonBtn.addEventListener("click", () => {
      state.tryonCompleted = false;
      state.liveResultUrl = null;
      els.resetTryonBtn.classList.add("hidden");
      els.compareSlider.value = "50";
      updateComparisonSplit(50);
      renderStudioCanvases();
      updateModeIndicators();
      refreshFitAnalysis();
    });

    // Fit Analyzer controls
    els.unitToggle.querySelectorAll(".seg-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.unit = btn.dataset.unit;
        els.unitToggle.querySelectorAll(".seg-btn").forEach((b) => {
          b.classList.toggle("is-active", b === btn);
        });
        updateMeasurementOutputs();
        refreshFitAnalysis();
      });
    });

    const onBodyInput = () => {
      state.measurementsCm.height = Number(els.inputHeight.value);
      state.measurementsCm.chest = Number(els.inputChest.value);
      state.measurementsCm.shoulder = Number(els.inputShoulder.value);
      state.measurementsCm.waist = Number(els.inputWaist.value);
      updateMeasurementOutputs();
      refreshFitAnalysis();
    };
    [els.inputHeight, els.inputChest, els.inputShoulder, els.inputWaist].forEach((input) => {
      input.addEventListener("input", onBodyInput);
    });

    els.cutToggle.querySelectorAll(".seg-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.silhouetteOverride = btn.dataset.cut;
        syncCutAndStretchControls();
        refreshFitAnalysis();
      });
    });

    els.inputStretch.addEventListener("input", () => {
      state.stretchOverride = Number(els.inputStretch.value);
      els.outStretch.textContent = `${state.stretchOverride.toFixed(1)}%`;
      refreshFitAnalysis();
    });

    els.syncGarmentDefaultsBtn.addEventListener("click", () => {
      const g = getSelectedGarment();
      if (!g) return;
      state.silhouetteOverride = g.silhouette;
      state.stretchOverride = g.stretch_pct;
      syncCutAndStretchControls();
      refreshFitAnalysis();
    });

    els.prefToggle.querySelectorAll(".seg-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.fitPreference = btn.dataset.pref;
        els.prefToggle.querySelectorAll(".seg-btn").forEach((b) => {
          b.classList.toggle("is-active", b === btn);
        });
        refreshFitAnalysis();
      });
    });

    // Impact sliders
    [els.impactOrders, els.impactAov, els.impactReturnRate, els.impactProcCost].forEach((input) => {
      input.addEventListener("input", refreshImpactCalculation);
    });

    // Settings drawer
    els.modePill.addEventListener("click", openSettingsDrawer);
    els.heroSettingsBtn.addEventListener("click", openSettingsDrawer);
    els.closeSettingsBtn.addEventListener("click", closeSettingsDrawer);
    els.drawerBackdrop.addEventListener("click", closeSettingsDrawer);
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !els.settingsDrawer.classList.contains("hidden")) {
        closeSettingsDrawer();
      }
    });

    els.apiKeyForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const rawKey = els.apiKeyInput.value.trim();
      els.apiKeyInput.value = "";
      if (!rawKey) {
        showDrawerFeedback("Paste your developer key before verifying.", "error");
        return;
      }
      els.saveKeyBtn.disabled = true;
      els.saveKeyBtn.textContent = "Verifying with GET /account...";
      try {
        const res = await postJson("/api/config/key", {
          apiKey: rawKey,
        });
        state.mode = res.mode;
        state.hasApiKey = res.has_api_key;
        state.maskedKey = res.masked_key;
        state.baseUrl = res.base_url;
        state.credits = res.credits;
        invalidatePreview();
        renderStudioCanvases();
        updateModeIndicators();
        showDrawerFeedback(
          `Connected to Clothsy AI Live Mode (${res.credits} credits available).`,
          "success"
        );
      } catch (err) {
        showDrawerFeedback(err.message || "Could not verify Clothsy API key.", "error");
      } finally {
        els.saveKeyBtn.disabled = false;
        els.saveKeyBtn.textContent = "Verify & enable Live Mode";
      }
    });

    els.refreshCreditsBtn.addEventListener("click", async () => {
      try {
        const resp = await fetch("/api/clothsy/account", { cache: "no-store" });
        const data = await resp.json();
        if (!resp.ok) throw new Error(data.error || "Failed to query credits.");
        state.credits = data.credits;
        updateModeIndicators();
        showDrawerFeedback(`Live balance refreshed: ${data.credits} credits remaining.`, "success");
      } catch (err) {
        showDrawerFeedback(err.message, "error");
      }
    });

    els.disconnectKeyBtn.addEventListener("click", async () => {
      try {
        const res = await postJson("/api/config/key", { apiKey: "", verify: false });
        state.mode = res.mode;
        state.hasApiKey = false;
        state.maskedKey = "";
        state.credits = null;
        invalidatePreview();
        updateModeIndicators();
        renderStudioCanvases();
        showDrawerFeedback("Returned to local Demo Mode. Server key cleared from memory.", "success");
      } catch (err) {
        showDrawerFeedback(err.message, "error");
      }
    });
  }

  async function bootstrap() {
    try {
      const resp = await fetch("/api/config", { cache: "no-store" });
      const cfg = await resp.json();
      state.mode = cfg.mode || "demo";
      state.hasApiKey = Boolean(cfg.has_api_key);
      state.maskedKey = cfg.masked_key || "";
      state.baseUrl = cfg.base_url || state.baseUrl;
      state.credits = cfg.credits !== undefined ? cfg.credits : null;
      state.catalog = cfg.catalog || [];
      state.wardrobeBase = cfg.wardrobe_base || [];
      if (state.catalog.length > 0) {
        state.selectedGarmentId = state.catalog[0].id;
        state.silhouetteOverride = state.catalog[0].silhouette;
        state.stretchOverride = state.catalog[0].stretch_pct;
      }
    } catch (err) {
      console.error("Bootstrap error:", err);
    }

    bindEvents();
    updateModeIndicators();
    renderCatalogList();
    syncCutAndStretchControls();
    updateMeasurementOutputs();
    updateComparisonSplit(els.compareSlider.value);
    renderStudioCanvases();
    renderWardrobeToggles();
    await Promise.all([
      refreshFitAnalysis(),
      refreshCapsuleAnalysis(),
      refreshImpactCalculation(),
    ]);
  }

  bootstrap();
})();
