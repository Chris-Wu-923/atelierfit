/**
 * AtelierFit Editorial Studio Canvas Renderer
 *
 * Renders museum-grade COS / SSENSE minimalist studio photography plates:
 *   - Soft cyclorama daylight backdrop with subtle architectural plaster lighting
 *   - Anatomically proportioned studio figures (tall / medium / compact) OR uploaded user portrait
 *   - Tailored garments with realistic seams, lapels, plackets, collars, buttons, knit rib grain,
 *     and directional lighting/shadow integration for instant Demo Mode Before/After comparison
 *   - Clean flat-lay garment export (`renderGarmentPlateDataUrl`) so even built-in archive pieces
 *     can be uploaded seamlessly to Clothsy AI POST /images in Live Mode!
 */
(function (global) {
  "use strict";

  const MODEL_PRESETS = {
    tall: {
      label: "Frame 01 — 178 cm",
      heightCm: 178,
      chestCm: 96,
      shoulderCm: 44.5,
      waistCm: 80,
      shoulderHalfW: 0.175,
      waistHalfW: 0.125,
      hipHalfW: 0.145,
      torsoTop: 0.255,
      waistY: 0.505,
      hipY: 0.605,
      headR: 0.056,
      skinBase: "#D9C3AE",
      skinShadow: "#BE9F86",
      hairColor: "#262320",
    },
    medium: {
      label: "Frame 02 — 170 cm",
      heightCm: 170,
      chestCm: 90,
      shoulderCm: 41.5,
      waistCm: 73,
      shoulderHalfW: 0.16,
      waistHalfW: 0.114,
      hipHalfW: 0.148,
      torsoTop: 0.275,
      waistY: 0.52,
      hipY: 0.62,
      headR: 0.054,
      skinBase: "#E3CFC0",
      skinShadow: "#C8AF9B",
      hairColor: "#332820",
    },
    compact: {
      label: "Frame 03 — 162 cm",
      heightCm: 162,
      chestCm: 85,
      shoulderCm: 39.0,
      waistCm: 68,
      shoulderHalfW: 0.148,
      waistHalfW: 0.106,
      hipHalfW: 0.138,
      torsoTop: 0.295,
      waistY: 0.538,
      hipY: 0.635,
      headR: 0.052,
      skinBase: "#C7A68C",
      skinShadow: "#A9856B",
      hairColor: "#1E1C1B",
    },
  };

  function drawStudioBackdrop(ctx, w, h) {
    // Soft warm plaster cyclorama lighting (top-left key light)
    const bgGrad = ctx.createRadialGradient(w * 0.34, h * 0.24, w * 0.06, w * 0.5, h * 0.48, h * 0.92);
    bgGrad.addColorStop(0, "#F5F2EC");
    bgGrad.addColorStop(0.55, "#EAE5DC");
    bgGrad.addColorStop(1, "#DED8CC");
    ctx.fillStyle = bgGrad;
    ctx.fillRect(0, 0, w, h);

    // Subtle studio floor cove line
    const floorY = h * 0.86;
    const floorGrad = ctx.createLinearGradient(0, floorY - 36, 0, h);
    floorGrad.addColorStop(0, "rgba(22, 22, 20, 0)");
    floorGrad.addColorStop(0.45, "rgba(22, 22, 20, 0.045)");
    floorGrad.addColorStop(1, "rgba(22, 22, 20, 0.08)");
    ctx.fillStyle = floorGrad;
    ctx.fillRect(0, floorY - 36, w, h - floorY + 36);

    // Delicate architectural plinth shadow under figure
    ctx.save();
    ctx.fillStyle = "rgba(22, 22, 20, 0.09)";
    ctx.beginPath();
    ctx.ellipse(w * 0.5, h * 0.935, w * 0.19, h * 0.016, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    // Very subtle architectural studio grid ticks on margins (atelier measurement aesthetic)
    ctx.save();
    ctx.strokeStyle = "rgba(22, 22, 20, 0.08)";
    ctx.lineWidth = 1;
    for (let i = 1; i <= 5; i++) {
      const y = h * (0.18 + i * 0.13);
      ctx.beginPath();
      ctx.moveTo(w * 0.04, y);
      ctx.lineTo(w * 0.065, y);
      ctx.moveTo(w * 0.935, y);
      ctx.lineTo(w * 0.96, y);
      ctx.stroke();
    }
    ctx.restore();
  }

  function drawEditorialFigure(ctx, w, h, presetKey) {
    const p = MODEL_PRESETS[presetKey] || MODEL_PRESETS.tall;
    const cx = w * 0.5;
    const shY = h * p.torsoTop;
    const shW = w * p.shoulderHalfW;
    const waY = h * p.waistY;
    const waW = w * p.waistHalfW;
    const hipY = h * p.hipY;
    const hipW = w * p.hipHalfW;
    const headR = w * p.headR;
    const headCy = shY - headR * 2.05;

    ctx.save();

    // Soft cast shadow behind figure on cyclorama wall
    ctx.fillStyle = "rgba(22, 22, 20, 0.045)";
    ctx.beginPath();
    ctx.ellipse(cx + w * 0.035, h * 0.58, shW * 1.15, h * 0.34, 0.03, 0, Math.PI * 2);
    ctx.fill();

    // Legs in minimalist stone tailored trousers (basewear)
    const trouserGrad = ctx.createLinearGradient(cx - hipW, hipY, cx + hipW, h * 0.92);
    trouserGrad.addColorStop(0, "#D3CCC0");
    trouserGrad.addColorStop(0.55, "#C5BDB0");
    trouserGrad.addColorStop(1, "#B2A99A");
    ctx.fillStyle = trouserGrad;

    // Left & right wide-leg trouser columns
    ctx.beginPath();
    ctx.moveTo(cx - hipW * 0.96, hipY - h * 0.02);
    ctx.lineTo(cx + hipW * 0.96, hipY - h * 0.02);
    ctx.lineTo(cx + hipW * 0.92, h * 0.92);
    ctx.lineTo(cx + w * 0.015, h * 0.92);
    ctx.lineTo(cx, hipY + h * 0.08);
    ctx.lineTo(cx - w * 0.015, h * 0.92);
    ctx.lineTo(cx - hipW * 0.92, h * 0.92);
    ctx.closePath();
    ctx.fill();

    // Center trouser crease lines
    ctx.strokeStyle = "rgba(22, 22, 20, 0.11)";
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.moveTo(cx - hipW * 0.5, hipY + h * 0.02);
    ctx.lineTo(cx - hipW * 0.48, h * 0.91);
    ctx.moveTo(cx + hipW * 0.5, hipY + h * 0.02);
    ctx.lineTo(cx + hipW * 0.48, h * 0.91);
    ctx.stroke();

    // Minimal espresso leather shoes
    ctx.fillStyle = "#2A2420";
    ctx.beginPath();
    ctx.ellipse(cx - hipW * 0.52, h * 0.928, w * 0.052, h * 0.015, 0, 0, Math.PI * 2);
    ctx.ellipse(cx + hipW * 0.52, h * 0.928, w * 0.052, h * 0.015, 0, 0, Math.PI * 2);
    ctx.fill();

    // Arms (natural resting studio stance)
    const armGrad = ctx.createLinearGradient(cx - shW * 1.4, shY, cx + shW * 1.4, hipY);
    armGrad.addColorStop(0, p.skinBase);
    armGrad.addColorStop(1, p.skinShadow);
    ctx.fillStyle = armGrad;

    // Left arm
    ctx.beginPath();
    ctx.moveTo(cx - shW * 0.92, shY + h * 0.015);
    ctx.quadraticCurveTo(cx - shW * 1.22, shY + h * 0.14, cx - shW * 1.08, hipY + h * 0.03);
    ctx.lineTo(cx - shW * 0.85, hipY + h * 0.025);
    ctx.quadraticCurveTo(cx - shW * 0.92, shY + h * 0.15, cx - waW * 0.98, waY - h * 0.04);
    ctx.closePath();
    ctx.fill();

    // Right arm
    ctx.beginPath();
    ctx.moveTo(cx + shW * 0.92, shY + h * 0.015);
    ctx.quadraticCurveTo(cx + shW * 1.22, shY + h * 0.14, cx + shW * 1.08, hipY + h * 0.03);
    ctx.lineTo(cx + shW * 0.85, hipY + h * 0.025);
    ctx.quadraticCurveTo(cx + shW * 0.92, shY + h * 0.15, cx + waW * 0.98, waY - h * 0.04);
    ctx.closePath();
    ctx.fill();

    // Basewear neutral studio singlet/tee (shows clearly in "Original" view)
    const baseTeeGrad = ctx.createLinearGradient(cx - shW, shY, cx + shW, hipY);
    baseTeeGrad.addColorStop(0, "#FFFFFF");
    baseTeeGrad.addColorStop(0.6, "#F3F0EA");
    baseTeeGrad.addColorStop(1, "#DFDAD0");
    ctx.fillStyle = baseTeeGrad;
    ctx.beginPath();
    ctx.moveTo(cx - shW * 0.98, shY + h * 0.01);
    ctx.quadraticCurveTo(cx - shW * 0.55, shY - h * 0.02, cx - w * 0.052, shY - h * 0.025);
    ctx.quadraticCurveTo(cx, shY + h * 0.02, cx + w * 0.052, shY - h * 0.025);
    ctx.quadraticCurveTo(cx + shW * 0.55, shY - h * 0.02, cx + shW * 0.98, shY + h * 0.01);
    ctx.lineTo(cx + shW * 1.12, shY + h * 0.11);
    ctx.lineTo(cx + waW * 1.06, shY + h * 0.125);
    ctx.lineTo(cx + waW * 0.98, waY);
    ctx.lineTo(cx + hipW * 0.96, hipY);
    ctx.lineTo(cx - hipW * 0.96, hipY);
    ctx.lineTo(cx - waW * 0.98, waY);
    ctx.lineTo(cx - waW * 1.06, shY + h * 0.125);
    ctx.lineTo(cx - shW * 1.12, shY + h * 0.11);
    ctx.closePath();
    ctx.fill();

    ctx.strokeStyle = "rgba(22, 22, 20, 0.1)";
    ctx.lineWidth = 1.2;
    ctx.stroke();

    // Neck & clavicles
    const neckGrad = ctx.createLinearGradient(cx - w * 0.04, headCy + headR, cx + w * 0.04, shY);
    neckGrad.addColorStop(0, p.skinShadow);
    neckGrad.addColorStop(1, p.skinBase);
    ctx.fillStyle = neckGrad;
    ctx.beginPath();
    ctx.moveTo(cx - w * 0.036, headCy + headR * 0.75);
    ctx.lineTo(cx + w * 0.036, headCy + headR * 0.75);
    ctx.lineTo(cx + w * 0.048, shY + h * 0.004);
    ctx.quadraticCurveTo(cx, shY + h * 0.028, cx - w * 0.048, shY + h * 0.004);
    ctx.closePath();
    ctx.fill();

    // Head (sculpted editorial portrait silhouette — tasteful minimal lookbook style)
    const headGrad = ctx.createRadialGradient(
      cx - headR * 0.3,
      headCy - headR * 0.25,
      headR * 0.1,
      cx,
      headCy,
      headR * 1.35
    );
    headGrad.addColorStop(0, p.skinBase);
    headGrad.addColorStop(1, p.skinShadow);
    ctx.fillStyle = headGrad;
    ctx.beginPath();
    ctx.ellipse(cx, headCy, headR * 0.84, headR * 1.12, 0, 0, Math.PI * 2);
    ctx.fill();

    // Clean sculpted editorial hairstyle
    ctx.fillStyle = p.hairColor;
    ctx.beginPath();
    ctx.ellipse(cx, headCy - headR * 0.38, headR * 0.9, headR * 0.78, 0, Math.PI * 0.95, Math.PI * 2.05);
    ctx.quadraticCurveTo(cx + headR * 0.96, headCy + headR * 0.05, cx + headR * 0.78, headCy - headR * 0.18);
    ctx.quadraticCurveTo(cx, headCy - headR * 0.62, cx - headR * 0.78, headCy - headR * 0.18);
    ctx.quadraticCurveTo(cx - headR * 0.96, headCy + headR * 0.05, cx - headR * 0.88, headCy - headR * 0.25);
    ctx.closePath();
    ctx.fill();

    // Subtle tonal facial contour suggestion (minimalist lookbook illustration)
    ctx.strokeStyle = "rgba(42, 34, 28, 0.22)";
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.moveTo(cx - headR * 0.34, headCy - headR * 0.06);
    ctx.lineTo(cx - headR * 0.12, headCy - headR * 0.08);
    ctx.moveTo(cx + headR * 0.12, headCy - headR * 0.08);
    ctx.lineTo(cx + headR * 0.34, headCy - headR * 0.06);
    ctx.stroke();

    ctx.restore();
  }

  function addFabricTexture(ctx, x, y, width, height, mode) {
    ctx.save();
    if (mode === "rib") {
      ctx.strokeStyle = "rgba(255, 255, 255, 0.07)";
      ctx.lineWidth = 1;
      for (let rx = x; rx < x + width; rx += 5) {
        ctx.beginPath();
        ctx.moveTo(rx, y);
        ctx.lineTo(rx, y + height);
        ctx.stroke();
      }
    } else if (mode === "wool") {
      ctx.fillStyle = "rgba(255, 255, 255, 0.035)";
      for (let ry = y; ry < y + height; ry += 7) {
        for (let rx = x + ((ry % 14) / 2); rx < x + width; rx += 9) {
          ctx.fillRect(rx, ry, 2, 2);
        }
      }
    } else if (mode === "selvedge") {
      ctx.strokeStyle = "rgba(22, 22, 20, 0.055)";
      ctx.lineWidth = 1;
      for (let d = -height; d < width; d += 8) {
        ctx.beginPath();
        ctx.moveTo(x + d, y);
        ctx.lineTo(x + d + height * 0.5, y + height);
        ctx.stroke();
      }
    }
    ctx.restore();
  }

  function drawTailoredGarmentOverlay(ctx, w, h, garment, presetKey, fitScale) {
    const p = MODEL_PRESETS[presetKey] || MODEL_PRESETS.tall;
    const style = garment.demo_garment_style || "overcoat";
    const scale = fitScale || 1.0;

    const cx = w * 0.5;
    const shY = h * p.torsoTop;
    const shW = w * p.shoulderHalfW * scale;
    const waY = h * p.waistY;
    const waW = w * p.waistHalfW * scale;
    const hipY = h * p.hipY;
    const hipW = w * p.hipHalfW * scale;

    ctx.save();

    // Soft ambient occlusion shadow beneath garment on body
    ctx.shadowColor = "rgba(22, 22, 20, 0.16)";
    ctx.shadowBlur = 18;
    ctx.shadowOffsetX = 4;
    ctx.shadowOffsetY = 8;

    if (style === "overcoat") {
      const hemY = h * 0.815;
      const coatGrad = ctx.createLinearGradient(cx - shW * 1.2, shY, cx + shW * 1.2, hemY);
      coatGrad.addColorStop(0, "#2E2E2B");
      coatGrad.addColorStop(0.5, "#21211F");
      coatGrad.addColorStop(1, "#151513");

      // Sleeves + main coat silhouette
      ctx.fillStyle = coatGrad;
      ctx.beginPath();
      ctx.moveTo(cx - shW * 1.08, shY - h * 0.008);
      ctx.lineTo(cx - w * 0.052, shY - h * 0.032);
      ctx.lineTo(cx + w * 0.052, shY - h * 0.032);
      ctx.lineTo(cx + shW * 1.08, shY - h * 0.008);
      // Right sleeve outer
      ctx.quadraticCurveTo(cx + shW * 1.42, shY + h * 0.13, cx + shW * 1.26, hipY + h * 0.015);
      ctx.lineTo(cx + shW * 0.94, hipY + h * 0.015);
      ctx.lineTo(cx + waW * 1.2, shY + h * 0.14);
      // Right coat skirt
      ctx.lineTo(cx + hipW * 1.26, hemY);
      ctx.lineTo(cx - hipW * 1.26, hemY);
      // Left coat skirt
      ctx.lineTo(cx - waW * 1.2, shY + h * 0.14);
      ctx.lineTo(cx - shW * 0.94, hipY + h * 0.015);
      ctx.lineTo(cx - shW * 1.26, hipY + h * 0.015);
      ctx.quadraticCurveTo(cx - shW * 1.42, shY + h * 0.13, cx - shW * 1.08, shY - h * 0.008);
      ctx.closePath();
      ctx.fill();

      ctx.shadowColor = "transparent";
      ctx.save();
      ctx.clip();
      addFabricTexture(ctx, cx - shW * 1.5, shY - 30, shW * 3, hemY - shY + 40, "wool");
      applyGarmentSheen(ctx, cx, shY, shW, hipY, h);
      ctx.restore();
      ctx.beginPath();

      // Inner V-opening showing crisp white base collar
      ctx.fillStyle = "#F4F1EA";
      ctx.beginPath();
      ctx.moveTo(cx - w * 0.044, shY - h * 0.025);
      ctx.lineTo(cx + w * 0.044, shY - h * 0.025);
      ctx.lineTo(cx, shY + h * 0.14);
      ctx.closePath();
      ctx.fill();

      // Sculpted notched lapels
      ctx.fillStyle = "#2A2A27";
      ctx.strokeStyle = "rgba(255, 255, 255, 0.12)";
      ctx.lineWidth = 1.2;
      // Left lapel
      ctx.beginPath();
      ctx.moveTo(cx - w * 0.046, shY - h * 0.03);
      ctx.lineTo(cx - shW * 0.56, shY + h * 0.055);
      ctx.lineTo(cx - shW * 0.36, shY + h * 0.075);
      ctx.lineTo(cx - shW * 0.5, shY + h * 0.105);
      ctx.lineTo(cx + w * 0.015, shY + h * 0.175);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      // Right lapel
      ctx.beginPath();
      ctx.moveTo(cx + w * 0.046, shY - h * 0.03);
      ctx.lineTo(cx + shW * 0.56, shY + h * 0.055);
      ctx.lineTo(cx + shW * 0.36, shY + h * 0.075);
      ctx.lineTo(cx + shW * 0.5, shY + h * 0.105);
      ctx.lineTo(cx - w * 0.015, shY + h * 0.175);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      // Double-breasted horn buttons
      const btnY1 = shY + h * 0.19;
      const btnY2 = shY + h * 0.27;
      const btnX = w * 0.042;
      ctx.fillStyle = "#3E3B35";
      ctx.strokeStyle = "rgba(255, 255, 255, 0.2)";
      [[cx - btnX, btnY1], [cx + btnX, btnY1], [cx - btnX, btnY2], [cx + btnX, btnY2]].forEach(([bx, by]) => {
        ctx.beginPath();
        ctx.arc(bx, by, w * 0.011, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
      });

      // Front overlap line & welt pocket flaps
      ctx.strokeStyle = "rgba(255, 255, 255, 0.11)";
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.moveTo(cx + w * 0.014, shY + h * 0.175);
      ctx.lineTo(cx + w * 0.014, hemY);
      ctx.moveTo(cx - hipW * 0.92, hipY - h * 0.01);
      ctx.lineTo(cx - hipW * 0.32, hipY - h * 0.01);
      ctx.moveTo(cx + hipW * 0.32, hipY - h * 0.01);
      ctx.lineTo(cx + hipW * 0.92, hipY - h * 0.01);
      ctx.stroke();
    } else if (style === "cropped_jacket") {
      const hemY = waY + h * 0.045;
      const jGrad = ctx.createLinearGradient(cx - shW * 1.25, shY, cx + shW * 1.25, hemY);
      jGrad.addColorStop(0, "#E7E1D5");
      jGrad.addColorStop(0.55, "#DDD6C8");
      jGrad.addColorStop(1, "#CBC2B1");

      ctx.fillStyle = jGrad;
      ctx.beginPath();
      ctx.moveTo(cx - shW * 1.18, shY - h * 0.006);
      ctx.lineTo(cx - w * 0.056, shY - h * 0.032);
      ctx.lineTo(cx + w * 0.056, shY - h * 0.032);
      ctx.lineTo(cx + shW * 1.18, shY - h * 0.006);
      ctx.quadraticCurveTo(cx + shW * 1.48, shY + h * 0.14, cx + shW * 1.28, hipY - h * 0.01);
      ctx.lineTo(cx + shW * 0.96, hipY - h * 0.01);
      ctx.lineTo(cx + waW * 1.32, shY + h * 0.14);
      ctx.lineTo(cx + waW * 1.38, hemY);
      ctx.lineTo(cx - waW * 1.38, hemY);
      ctx.lineTo(cx - waW * 1.32, shY + h * 0.14);
      ctx.lineTo(cx - shW * 0.96, hipY - h * 0.01);
      ctx.lineTo(cx - shW * 1.28, hipY - h * 0.01);
      ctx.quadraticCurveTo(cx - shW * 1.48, shY + h * 0.14, cx - shW * 1.18, shY - h * 0.006);
      ctx.closePath();
      ctx.fill();

      ctx.shadowColor = "transparent";
      ctx.save();
      ctx.clip();
      addFabricTexture(ctx, cx - shW * 1.6, shY - 30, shW * 3.2, hemY - shY + 60, "selvedge");
      applyGarmentSheen(ctx, cx, shY, shW, hipY, h);
      ctx.restore();
      ctx.beginPath();

      // Selvedge jacket collar, placket, twin chest pockets & architectural topstitching
      ctx.strokeStyle = "rgba(94, 84, 70, 0.38)";
      ctx.lineWidth = 1.4;

      // Shirt-style spread collar
      ctx.fillStyle = "#EAE4D8";
      ctx.beginPath();
      ctx.moveTo(cx - w * 0.056, shY - h * 0.032);
      ctx.lineTo(cx - w * 0.088, shY + h * 0.032);
      ctx.lineTo(cx, shY + h * 0.012);
      ctx.lineTo(cx + w * 0.088, shY + h * 0.032);
      ctx.lineTo(cx + w * 0.056, shY - h * 0.032);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      // Placket + brass/matte tack buttons
      ctx.beginPath();
      ctx.moveTo(cx - w * 0.014, shY + h * 0.012);
      ctx.lineTo(cx - w * 0.014, hemY);
      ctx.moveTo(cx + w * 0.014, shY + h * 0.012);
      ctx.lineTo(cx + w * 0.014, hemY);
      // Hem waistband seam
      ctx.moveTo(cx - waW * 1.38, hemY - h * 0.025);
      ctx.lineTo(cx + waW * 1.38, hemY - h * 0.025);
      // Two architectural utility chest pockets
      ctx.rect(cx - shW * 0.72, shY + h * 0.075, shW * 0.5, h * 0.085);
      ctx.rect(cx + shW * 0.22, shY + h * 0.075, shW * 0.5, h * 0.085);
      ctx.stroke();

      ctx.fillStyle = "#5B5347";
      for (let i = 0; i < 4; i++) {
        ctx.beginPath();
        ctx.arc(cx, shY + h * (0.055 + i * 0.055), w * 0.008, 0, Math.PI * 2);
        ctx.fill();
      }
    } else if (style === "poplin_shirt") {
      const hemY = hipY + h * 0.045;
      const sGrad = ctx.createLinearGradient(cx - shW, shY, cx + shW, hemY);
      sGrad.addColorStop(0, "#FFFFFF");
      sGrad.addColorStop(0.55, "#F5F3EE");
      sGrad.addColorStop(1, "#E5E1D8");

      ctx.fillStyle = sGrad;
      ctx.beginPath();
      ctx.moveTo(cx - shW * 1.04, shY - h * 0.004);
      ctx.lineTo(cx - w * 0.048, shY - h * 0.032);
      ctx.lineTo(cx + w * 0.048, shY - h * 0.032);
      ctx.lineTo(cx + shW * 1.04, shY - h * 0.004);
      ctx.quadraticCurveTo(cx + shW * 1.34, shY + h * 0.13, cx + shW * 1.18, hipY + h * 0.01);
      ctx.lineTo(cx + shW * 0.9, hipY + h * 0.01);
      ctx.lineTo(cx + waW * 1.12, shY + h * 0.13);
      ctx.lineTo(cx + hipW * 1.08, hemY - h * 0.015);
      ctx.quadraticCurveTo(cx, hemY + h * 0.03, cx - hipW * 1.08, hemY - h * 0.015);
      ctx.lineTo(cx - waW * 1.12, shY + h * 0.13);
      ctx.lineTo(cx - shW * 0.9, hipY + h * 0.01);
      ctx.lineTo(cx - shW * 1.18, hipY + h * 0.01);
      ctx.quadraticCurveTo(cx - shW * 1.34, shY + h * 0.13, cx - shW * 1.04, shY - h * 0.004);
      ctx.closePath();
      ctx.fill();

      ctx.shadowColor = "transparent";
      ctx.save();
      ctx.clip();
      applyGarmentSheen(ctx, cx, shY, shW, hipY, h);
      ctx.restore();
      ctx.strokeStyle = "rgba(22, 22, 20, 0.18)";
      ctx.lineWidth = 1.2;
      ctx.stroke();

      // Crisp point collar & concealed placket
      ctx.fillStyle = "#FFFFFF";
      ctx.beginPath();
      ctx.moveTo(cx - w * 0.048, shY - h * 0.032);
      ctx.lineTo(cx - w * 0.072, shY + h * 0.038);
      ctx.lineTo(cx, shY + h * 0.008);
      ctx.lineTo(cx + w * 0.072, shY + h * 0.038);
      ctx.lineTo(cx + w * 0.048, shY - h * 0.032);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      ctx.beginPath();
      ctx.moveTo(cx - w * 0.012, shY + h * 0.008);
      ctx.lineTo(cx - w * 0.012, hemY + h * 0.01);
      ctx.moveTo(cx + w * 0.012, shY + h * 0.008);
      ctx.lineTo(cx + w * 0.012, hemY + h * 0.01);
      ctx.stroke();

      ctx.fillStyle = "#CFCAC0";
      for (let i = 0; i < 6; i++) {
        ctx.beginPath();
        ctx.arc(cx, shY + h * (0.045 + i * 0.055), w * 0.0055, 0, Math.PI * 2);
        ctx.fill();
      }
    } else {
      // Sculpted Fine-Gauge Merino Mockneck (Olive Slate)
      const hemY = hipY - h * 0.015;
      const kGrad = ctx.createLinearGradient(cx - shW, shY, cx + shW, hemY);
      kGrad.addColorStop(0, "#546153");
      kGrad.addColorStop(0.55, "#445043");
      kGrad.addColorStop(1, "#333D32");

      ctx.fillStyle = kGrad;
      ctx.beginPath();
      // Mockneck collar stand
      ctx.moveTo(cx - w * 0.046, shY - h * 0.052);
      ctx.lineTo(cx + w * 0.046, shY - h * 0.052);
      ctx.lineTo(cx + w * 0.054, shY - h * 0.015);
      ctx.lineTo(cx + shW * 0.96, shY + h * 0.005);
      // Slim sleeves
      ctx.quadraticCurveTo(cx + shW * 1.24, shY + h * 0.14, cx + shW * 1.1, hipY + h * 0.015);
      ctx.lineTo(cx + shW * 0.88, hipY + h * 0.015);
      ctx.lineTo(cx + waW * 0.98, shY + h * 0.125);
      // Sculpted torso
      ctx.lineTo(cx + waW * 0.94, waY);
      ctx.lineTo(cx + hipW * 0.92, hemY);
      ctx.lineTo(cx - hipW * 0.92, hemY);
      ctx.lineTo(cx - waW * 0.94, waY);
      ctx.lineTo(cx - waW * 0.98, shY + h * 0.125);
      ctx.lineTo(cx - shW * 0.88, hipY + h * 0.015);
      ctx.lineTo(cx - shW * 1.1, hipY + h * 0.015);
      ctx.quadraticCurveTo(cx - shW * 1.24, shY + h * 0.14, cx - shW * 0.96, shY + h * 0.005);
      ctx.lineTo(cx - w * 0.054, shY - h * 0.015);
      ctx.closePath();
      ctx.fill();

      ctx.shadowColor = "transparent";
      ctx.save();
      ctx.clip();
      addFabricTexture(ctx, cx - shW * 1.4, shY - 50, shW * 2.8, hemY - shY + 70, "rib");
      applyGarmentSheen(ctx, cx, shY, shW, hipY, h);
      ctx.restore();
      ctx.beginPath();

      // Ribbed cuffs & hem band
      ctx.strokeStyle = "rgba(255, 255, 255, 0.14)";
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.moveTo(cx - hipW * 0.92, hemY - h * 0.025);
      ctx.lineTo(cx + hipW * 0.92, hemY - h * 0.025);
      ctx.moveTo(cx - w * 0.048, shY - h * 0.018);
      ctx.lineTo(cx + w * 0.048, shY - h * 0.018);
      ctx.stroke();
    }

    ctx.restore();
  }

  function applyGarmentSheen(ctx, cx, shY, shW, hipY, h) {
    const sheenGrad = ctx.createLinearGradient(cx - shW, shY, cx + shW * 0.6, hipY);
    sheenGrad.addColorStop(0, "rgba(255, 255, 255, 0.11)");
    sheenGrad.addColorStop(0.5, "rgba(255, 255, 255, 0.0)");
    sheenGrad.addColorStop(1, "rgba(0, 0, 0, 0.09)");
    ctx.fillStyle = sheenGrad;
    ctx.fillRect(cx - shW * 1.8, shY - h * 0.08, shW * 3.6, h * 0.72);
  }

  function drawCoverImage(ctx, img, w, h) {
    const imgRatio = img.naturalWidth / img.naturalHeight;
    const canvasRatio = w / h;
    let drawW = w;
    let drawH = h;
    let offsetX = 0;
    let offsetY = 0;
    if (imgRatio > canvasRatio) {
      drawW = h * imgRatio;
      offsetX = (w - drawW) / 2;
    } else {
      drawH = w / imgRatio;
      offsetY = (h - drawH) / 2;
    }
    ctx.drawImage(img, offsetX, offsetY, drawW, drawH);
  }

  function renderBeforeCanvas(canvas, options) {
    const ctx = canvas.getContext("2d");
    const w = canvas.width;
    const h = canvas.height;
    ctx.clearRect(0, 0, w, h);

    if (options.customPersonImg) {
      drawStudioBackdrop(ctx, w, h);
      drawCoverImage(ctx, options.customPersonImg, w, h);
    } else {
      drawStudioBackdrop(ctx, w, h);
      drawEditorialFigure(ctx, w, h, options.modelKey || "tall");
    }
  }

  function renderAfterCanvas(canvas, options) {
    const ctx = canvas.getContext("2d");
    const w = canvas.width;
    const h = canvas.height;
    ctx.clearRect(0, 0, w, h);

    // Draw base person first
    renderBeforeCanvas(canvas, options);

    // Subtle fit-scale modulation based on silhouette
    const sil = (options.garment && options.garment.silhouette) || "Regular";
    const fitScale = sil === "Oversized" ? 1.07 : sil === "Slim" ? 0.96 : 1.01;

    if (options.customGarmentImg) {
      // Composite uploaded garment onto torso region with soft feathered multiply/normal blend
      ctx.save();
      const targetW = w * 0.56 * fitScale;
      const targetH = h * 0.48;
      const gx = (w - targetW) / 2;
      const gy = h * 0.255;
      ctx.shadowColor = "rgba(22, 22, 20, 0.22)";
      ctx.shadowBlur = 18;
      ctx.shadowOffsetY = 6;
      ctx.globalAlpha = 0.94;
      ctx.drawImage(options.customGarmentImg, gx, gy, targetW, targetH);
      ctx.restore();
    } else if (options.garment) {
      drawTailoredGarmentOverlay(ctx, w, h, options.garment, options.modelKey || "tall", fitScale);
    }
  }

  function renderHeroPreview(canvas, garment, modelKey) {
    renderAfterCanvas(canvas, {
      garment: garment,
      modelKey: modelKey || "tall",
      customPersonImg: null,
      customGarmentImg: null,
    });
  }

  /**
   * Export a crisp studio garment flat-lay PNG data URL so local Live Mode
   * can upload any built-in archive piece to Clothsy POST /images automatically.
   */
  function renderGarmentPlateDataUrl(garment) {
    const c = document.createElement("canvas");
    c.width = 768;
    c.height = 960;
    const ctx = c.getContext("2d");
    ctx.fillStyle = "#F7F5F0";
    ctx.fillRect(0, 0, c.width, c.height);
    drawTailoredGarmentOverlay(ctx, c.width, c.height, garment, "tall", 1.12);
    return c.toDataURL("image/png");
  }

  global.AtelierStudioRender = {
    MODEL_PRESETS: MODEL_PRESETS,
    renderBeforeCanvas: renderBeforeCanvas,
    renderAfterCanvas: renderAfterCanvas,
    renderHeroPreview: renderHeroPreview,
    renderGarmentPlateDataUrl: renderGarmentPlateDataUrl,
  };
})(window);
