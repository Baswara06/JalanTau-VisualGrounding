// Result viewer for the Gradio workspace: view modes, zoom, pan, compare, and PNG export.
// Gradio replaces the picture after every search, so listeners are delegated and all
// per-picture state lives on the <svg> itself.
(() => {
  const MAX_ZOOM = 8;
  const LABEL_PX = 12;
  const panel = () => document.querySelector("#hasil");
  const picture = () => document.querySelector("#hasil .v-svg");
  const mode = () => panel().dataset.mode || "kotak";
  const views = new WeakMap();
  const view = (svg) => {
    if (!views.has(svg)) views.set(svg, { k: 1, x: 0, y: 0 });
    return views.get(svg);
  };

  const apply = (svg) => {
    const v = view(svg);
    const limitX = (svg.clientWidth * (v.k - 1)) / 2;
    const limitY = (svg.clientHeight * (v.k - 1)) / 2;
    v.x = Math.min(limitX, Math.max(-limitX, v.x));
    v.y = Math.min(limitY, Math.max(-limitY, v.y));
    svg.style.transform = `translate(${v.x}px, ${v.y}px) scale(${v.k})`;
    // Labels are drawn in image units; rescale them so their text is LABEL_PX on screen,
    // whatever the photo's resolution, its fitted size, or the zoom.
    const text = svg.querySelector(".v-label text");
    if (text && svg.clientWidth) {
      const { width, height } = svg.viewBox.baseVal;
      const fit = Math.min(svg.clientWidth / width, svg.clientHeight / height);
      const font = Number(text.getAttribute("font-size"));
      svg.style.setProperty("--ls", LABEL_PX / (font * fit * v.k));
    }
    svg.style.touchAction = v.k > 1 ? "none" : "pan-y";
    const label = document.querySelector("#hasil .v-zoom");
    if (label) label.textContent = Math.round(v.k * 100) + "%";
  };

  // Zoom around a point given in pixels from the centre of the stage.
  const zoom = (svg, factor, px = 0, py = 0) => {
    const v = view(svg);
    const k = Math.min(MAX_ZOOM, Math.max(1, v.k * factor));
    v.x = px - ((px - v.x) * k) / v.k;
    v.y = py - ((py - v.y) * k) / v.k;
    v.k = k;
    apply(svg);
  };

  const setCut = (svg, x) => {
    const width = svg.viewBox.baseVal.width;
    const cut = Math.min(width, Math.max(0, x));
    svg.querySelector(".v-clip").setAttribute("x", cut);
    svg.querySelector(".v-divider").setAttribute("transform", `translate(${cut} 0)`);
  };

  const refresh = () => {
    const svg = picture();
    const hasBoxes = Boolean(svg && svg.querySelector(".v-box"));
    document.querySelectorAll("#hasil [data-mode]").forEach((b) => {
      b.setAttribute("aria-pressed", String(b.dataset.mode === mode()));
      b.disabled = !hasBoxes;
    });
    document.querySelectorAll("#hasil [data-do]").forEach((b) => {
      b.disabled = b.dataset.do === "label" ? !hasBoxes : !svg;
    });
    if (!svg) {
      const label = document.querySelector("#hasil .v-zoom");
      if (label && label.textContent !== "100%") label.textContent = "100%";
      return;
    }
    if (!svg.dataset.ready) { svg.dataset.ready = "1"; apply(svg); }
    const cutting = hasBoxes && mode() === "banding";
    svg.querySelector(".v-over").toggleAttribute("clip-path", cutting);
    if (cutting) svg.querySelector(".v-over").setAttribute("clip-path", "url(#v-clip)");
  };

  const download = (svg) => {
    const { width, height } = svg.viewBox.baseVal;
    const photo = new Image();
    photo.onload = () => {
      const canvas = document.createElement("canvas");
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext("2d");
      ctx.drawImage(photo, 0, 0, width, height);
      const boxes = mode() === "asli" ? [] : [...svg.querySelectorAll(".v-box")];
      const rectOf = (r) => ["x", "y", "width", "height"].map((a) => Number(r.getAttribute(a)));
      if (mode() === "sorot" && boxes.length) {
        ctx.fillStyle = "rgba(8, 14, 28, .68)";
        ctx.fillRect(0, 0, width, height);
        boxes.forEach((b) => {
          const r = rectOf(b.querySelector(".v-rect"));
          ctx.drawImage(photo, ...scaled(photo, r, width, height), ...r);
        });
      }
      boxes.forEach((b) => {
        ctx.strokeStyle = "#f4b400";
        ctx.lineWidth = Math.max(2, width / 400);
        ctx.strokeRect(...rectOf(b.querySelector(".v-rect")));
        if (panel().classList.contains("no-labels")) return;
        ctx.fillStyle = "#f4b400";
        ctx.fillRect(...rectOf(b.querySelector(".v-tag")));
        const t = b.querySelector("text");
        ctx.fillStyle = "#0f1a30";
        ctx.font = `700 ${t.getAttribute("font-size")}px "Plus Jakarta Sans", sans-serif`;
        ctx.fillText(t.textContent, Number(t.getAttribute("x")), Number(t.getAttribute("y")));
      });
      canvas.toBlob((blob) => {
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = "jalantau.png";
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 1000);
      });
    };
    photo.src = svg.querySelector("image").getAttribute("href");
  };
  const scaled = (photo, [x, y, w, h], width, height) => {
    const sx = photo.naturalWidth / width;
    const sy = photo.naturalHeight / height;
    return [x * sx, y * sy, w * sx, h * sy];
  };

  const focusFinding = (svg, index) => {
    const box = svg.querySelector(`.v-box[data-i="${index}"]`);
    if (!box) return;
    if (mode() === "asli") panel().dataset.mode = "kotak";
    svg.querySelectorAll(".v-box").forEach((b) => b.classList.toggle("is-focus", b === box));
    const v = view(svg);
    Object.assign(v, { k: 1, x: 0, y: 0 });
    const r = box.querySelector(".v-rect");
    const [x, y, w, h] = ["x", "y", "width", "height"].map((a) => Number(r.getAttribute(a)));
    const { width, height } = svg.viewBox.baseVal;
    const unit = Math.min(svg.clientWidth / width, svg.clientHeight / height);
    v.k = Math.min(4, Math.max(1, 0.5 / Math.max((w * unit) / svg.clientWidth, (h * unit) / svg.clientHeight)));
    v.x = -(x + w / 2 - width / 2) * unit * v.k;
    v.y = -(y + h / 2 - height / 2) * unit * v.k;
    apply(svg);
    if (innerWidth < 900) panel().scrollIntoView({ behavior: "smooth" });
  };

  document.addEventListener("click", (e) => {
    const button = e.target.closest("#hasil button[data-mode], #hasil button[data-do], [data-find]");
    if (!button) return;
    const svg = picture();
    if (button.dataset.mode) panel().dataset.mode = button.dataset.mode;
    else if (button.dataset.do === "label") {
      button.setAttribute("aria-pressed", String(!panel().classList.toggle("no-labels")));
    } else if (svg) {
      if (button.dataset.find) focusFinding(svg, button.dataset.find);
      if (button.dataset.do === "in") zoom(svg, 1.4);
      if (button.dataset.do === "out") zoom(svg, 1 / 1.4);
      if (button.dataset.do === "fit") zoom(svg, 0);
      if (button.dataset.do === "png") download(svg);
    }
    refresh();
  });

  document.addEventListener("wheel", (e) => {
    const svg = e.target.closest && e.target.closest("#hasil .v-svg");
    // Plain scrolling always moves the page; zooming needs Ctrl or ⌘ (a trackpad pinch sends
    // the same), so passing over the photo never zooms it by accident.
    if (!svg || !(e.ctrlKey || e.metaKey)) return;
    e.preventDefault();
    const r = svg.parentElement.getBoundingClientRect();
    zoom(svg, Math.exp(-e.deltaY / 400), e.clientX - r.left - r.width / 2, e.clientY - r.top - r.height / 2);
  }, { passive: false });

  let drag = null;
  document.addEventListener("pointerdown", (e) => {
    const svg = e.target.closest && e.target.closest("#hasil .v-svg");
    if (!svg || e.button) return;
    drag = { svg, cut: Boolean(e.target.closest(".v-divider")), x: e.clientX, y: e.clientY };
    svg.classList.add("is-moving");
  });
  document.addEventListener("pointermove", (e) => {
    if (!drag) return;
    if (drag.cut) {
      setCut(drag.svg, new DOMPoint(e.clientX, e.clientY).matrixTransform(drag.svg.getScreenCTM().inverse()).x);
      return;
    }
    const v = view(drag.svg);
    v.x += e.clientX - drag.x;
    v.y += e.clientY - drag.y;
    drag.x = e.clientX;
    drag.y = e.clientY;
    apply(drag.svg);
  });
  ["pointerup", "pointercancel"].forEach((type) => document.addEventListener(type, () => {
    if (drag) drag.svg.classList.remove("is-moving");
    drag = null;
  }));

  // Keyboard control for the compare divider.
  document.addEventListener("keydown", (e) => {
    const svg = e.target.closest && e.target.closest("#hasil .v-svg");
    if (!svg || mode() !== "banding" || !["ArrowLeft", "ArrowRight"].includes(e.key)) return;
    e.preventDefault();
    const step = svg.viewBox.baseVal.width / 25;
    const now = Number(svg.querySelector(".v-clip").getAttribute("x"));
    setCut(svg, now + (e.key === "ArrowLeft" ? -step : step));
  });

  addEventListener("resize", () => { const svg = picture(); if (svg) apply(svg); });

  // Gradio may replace or patch the picture, so re-check after any change to the page.
  // childList only: refresh() mostly sets attributes, which must not trigger it again.
  let queued = false;
  new MutationObserver(() => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => { queued = false; if (panel()) refresh(); });
  }).observe(document.documentElement, { subtree: true, childList: true });
})();

// Gradio's upload and slider components carry English-only texts that locale settings do not
// reach. Translate the ones visible in the workspace, as text and as accessible names.
(() => {
  const TEXT = {
    "Drop Image Here": "Letakkan foto di sini",
    "Click to Upload": "Klik untuk mengunggah",
    "- or -": "atau",
    or: "atau",
  };
  const NAMES = [
    [/^Drop an image file here to upload$/, "Letakkan foto di sini untuk mengunggah"],
    [/^Upload file$/, "Unggah berkas"],
    [/^Paste from clipboard$/, "Tempel dari papan klip"],
    [/^Reset to default value$/, "Kembalikan ke nilai awal"],
    [/^number input for (.*)$/, "Isian angka untuk $1"],
    [/^range slider for (.*)$/, "Penggeser untuk $1"],
    [/^Clear$/, "Hapus foto"],
    [/^Fullscreen$/, "Layar penuh"],
    [/^Exit fullscreen$/, "Keluar dari layar penuh"],
    [/^Remove Image$/, "Hapus foto"],
  ];
  const translate = () => {
    const root = document.querySelector("#demo");
    if (!root) return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const text = TEXT[node.nodeValue.trim()];
      if (text) node.nodeValue = text;
    }
    // Gallery thumbnails are buttons holding an image with empty alt text, so they have no name.
    const photos = [...root.querySelectorAll("button.gallery-item")].filter((el) => el.querySelector("img"));
    photos.forEach((el, i) => {
      if (el.hasAttribute("aria-label")) return;
      el.setAttribute("aria-label", `Contoh foto ${i + 1} dari ${photos.length}`);
    });
    root.querySelectorAll("[aria-label], [title]").forEach((el) => {
      for (const attr of ["aria-label", "title"]) {
        const value = el.getAttribute(attr);
        if (!value) continue;
        for (const [pattern, replacement] of NAMES) {
          if (pattern.test(value)) el.setAttribute(attr, value.replace(pattern, replacement));
        }
      }
    });
  };
  let queued = false;
  new MutationObserver(() => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => { queued = false; translate(); });
  }).observe(document.documentElement, { subtree: true, childList: true });
})();
