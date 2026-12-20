// Review page: check the model's boxes photo by photo before they count as verified.
const project = Number(new URLSearchParams(location.search).get("proyek"));
const WAITING = "Belum ditinjau";
const LEVELS = ["Tinggi", "Sedang", "Rendah"];
let reports = [];
let current = null;
let zoom = 1;
let map = null;
let pin = null;

const shown = () => reports.filter((r) => !$("belum-saja").checked || r.status === WAITING || r === current);

async function load() {
  if (!(await signedIn())) return;
  const found = (await api("proyek")).find((p) => p.id === project);
  if (!found) return (location.href = "/dashboard");
  $("nama").textContent = found.nama;
  $("balik").href = $("selesai").href = `/dashboard#/proyek/${project}`;
  $("laporan").href = `/laporan?proyek=${project}`;
  for (let halaman = 1; ; halaman += 1) {
    const { total, data } = await api(`laporan?${new URLSearchParams({ proyek: project, per: 100, halaman })}`);
    reports.push(...data);
    if (reports.length >= total || !data.length) break;
  }
  if (!reports.length) return (location.href = `/dashboard#/proyek/${project}`);
  $("review").hidden = false;
  const asked = Number(new URLSearchParams(location.search).get("foto"));
  select(reports.find((r) => r.id === asked) || reports.find((r) => r.status === WAITING) || reports[0]);
}

function progress() {
  const done = reports.filter((r) => r.status !== WAITING).length;
  $("posisi").textContent = `Foto ${reports.indexOf(current) + 1} dari ${reports.length}`;
  $("maju").max = reports.length;
  $("maju").value = done;
  $("sudah").textContent = `${done} direview`;
  $("selesai").hidden = done < reports.length;
}

function thumbs() {
  $("daftar").replaceChildren(...shown().map((r) => {
    const item = button("", () => select(r), "petik-review");
    item.setAttribute("aria-current", String(r === current));
    const image = el("img");
    image.src = `/api/foto/${r.id}`;
    image.alt = "";
    image.loading = "lazy";
    const line = el("span");
    const mark = r.status === WAITING ? el("i", undefined, `titik ${r.tingkat}`) : el("i", "✓", "centang");
    mark.title = r.status === WAITING ? r.tingkat : r.status;
    line.append(mark, el("em", `${reports.indexOf(r) + 1}. ${r.ruas}`), el("small", String(r.prioritas)));
    item.append(image, line);
    return item;
  }));
}

function select(report) {
  current = report;
  zoom = 1;
  unpoint();
  const image = $("foto");
  $("kotak").replaceChildren();
  image.onload = () => {
    resize();
    $("ukuran").textContent = `${report.ruas} · ${image.naturalWidth} × ${image.naturalHeight} px`;
    $("kotak").append(...report.temuan.map((f, i) => {
      const mark = el("div", undefined, "kotak");
      mark.dataset.i = i;
      mark.append(el("b", `${i + 1}`));
      Object.assign(mark.style, {
        left: `${(100 * f.x1) / image.naturalWidth}%`,
        top: `${(100 * f.y1) / image.naturalHeight}%`,
        width: `${(100 * (f.x2 - f.x1)) / image.naturalWidth}%`,
        height: `${(100 * (f.y2 - f.y1)) / image.naturalHeight}%`,
      });
      return mark;
    }));
  };
  image.src = `/api/foto/${report.id}`;
  resize();
  $("skor").textContent = report.prioritas;
  $("tingkat").textContent = report.tingkat;
  $("tingkat").className = `lencana ${report.tingkat}`;
  $("penanda").style.left = `${report.prioritas}%`;
  $("ambang").value = report.ambang ?? 0.2;
  showThreshold();
  $("info-model").textContent = `Model ${report.model}${report.ambang ? `, ambang ${report.ambang.toFixed(2)}` : ""}, ${(report.latensi_ms / 1000).toFixed(1)} dtk.`;
  $("pesan-ulang").textContent = "";
  $("temuan").replaceChildren(...(report.temuan.length ? report.temuan.map((f, i) => {
    const item = el("li");
    item.append(el("span", `${i + 1}. ${f.nama}${f.keparahan ? `, ${f.keparahan.toLowerCase()}` : ""}`), el("span", `${Math.round(100 * f.skor)}%`, "redup"));
    item.onmouseenter = () => $("kotak").querySelector(`[data-i="${i}"]`)?.classList.add("sorot");
    item.onmouseleave = () => $("kotak").querySelector(`[data-i="${i}"]`)?.classList.remove("sorot");
    return item;
  }) : [el("li", "Model tidak menemukan kerusakan.")]));
  $("catatan").value = report.riwayat.at(-1)?.keterangan || "";
  $("pesan").textContent = report.status === WAITING ? "" : `Status: ${report.status}`;
  progress();
  thumbs();
  $("daftar").querySelector("[aria-current=true]")?.scrollIntoView({ block: "nearest" });
  location_(report);
  const list = shown();
  $("mundur").disabled = list.indexOf(report) <= 0;
  $("lanjut").disabled = list.indexOf(report) >= list.length - 1;
}

function location_(report) {
  const has = report.lintang !== null;
  $("koordinat").textContent = `${has ? `${report.lintang.toFixed(6)}, ${report.bujur.toFixed(6)}` : "Foto ini belum punya lokasi."} · ${report.wilayah}`;
  if (has) $("koordinat").append(el("br"), mapsLink(report.lintang, report.bujur));
  $("peta-foto").hidden = !has || !window.L;
  if ($("peta-foto").hidden) return;
  map ??= makeMap("peta-foto");
  map.invalidateSize();
  pin?.remove();
  pin = L.circleMarker([report.lintang, report.bujur], { radius: 8, weight: 2, color: "#fff", fillColor: "#b42318", fillOpacity: 1 }).addTo(map);
  map.setView([report.lintang, report.bujur], 16);
}

// At zoom 1 the whole photo fits the stage. offset sizes ignore scrollbars, so this cannot oscillate;
// 25 is the padding plus 1 px for rounding, without which a scrollbar appeared.
function resize() {
  const stage = $("bingkai").parentElement;
  const { naturalWidth: w, naturalHeight: h } = $("foto");
  $("zoom-teks").textContent = `${Math.round(100 * zoom)}%`;
  if (!w) return;
  const fit = Math.min(stage.offsetWidth - 25, ((stage.offsetHeight - 25) * w) / h);
  $("bingkai").style.width = `${Math.max(fit, 0) * zoom}px`;
}
new ResizeObserver(resize).observe($("bingkai").parentElement);
const zoomBy = (by) => {
  zoom = Math.min(4, Math.max(1, zoom + by));
  resize();
};
$("perbesar").onclick = () => zoomBy(0.25);
$("perkecil").onclick = () => zoomBy(-0.25);
$("penuh").onclick = () => (document.fullscreenElement ? document.exitFullscreen() : $("tengah").requestFullscreen());

/* ---------- How the boxes are drawn ---------- */
const press = (group, chosen) => group.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b === chosen)));
function setMode(mode) {
  press($("mode"), $("mode").querySelector(`[data-mode="${mode}"]`));
  $("kotak").hidden = mode === "asli";
  $("kotak").classList.toggle("isi", mode === "isi");
  $("pekat").disabled = mode !== "isi";
}
$("mode").querySelectorAll("button").forEach((b) => (b.onclick = () => setMode(b.dataset.mode)));
$("pekat").oninput = () => {
  $("pekat-teks").textContent = `${$("pekat").value}%`;
  $("bingkai").style.setProperty("--pekat", `${$("pekat").value}%`);
};
$("warna").replaceChildren(...[["Kuning", "#f4b400"], ["Jingga", "#ff5a1f"], ["Merah muda", "#ff2d92"], ["Biru muda", "#00d8ff"]].map(([name, colour], i) => {
  const swatch = button("", () => {
    press($("warna"), swatch);
    $("bingkai").style.setProperty("--kotak-warna", colour);
  }, "");
  swatch.style.background = colour;
  swatch.title = name;
  swatch.setAttribute("aria-label", name);
  swatch.setAttribute("aria-pressed", String(!i));
  return swatch;
}));

/* ---------- Analyse the photo again ---------- */
function showThreshold() {
  $("ambang-teks").textContent = Number($("ambang").value).toFixed(2);
}
$("ambang").oninput = showThreshold;
$("ulang").onclick = async () => {
  const report = current;
  $("ulang").disabled = true;
  $("pesan-ulang").textContent = "Menganalisis…";
  try {
    const fresh = await api(`laporan/${report.id}/analisis`, "POST", { ambang: $("ambang").value });
    Object.assign(report, fresh);
    if (report === current) {
      select(report);
      $("pesan-ulang").textContent = `Selesai: ${report.temuan.length} temuan.`;
    }
  } catch (error) {
    if (report === current) $("pesan-ulang").textContent = error.message;
  }
  $("ulang").disabled = false;
};

function step(by) {
  const list = shown();
  const next = list[list.indexOf(current) + by];
  if (next) select(next);
}
$("mundur").onclick = () => step(-1);
$("lanjut").onclick = () => step(1);
$("belum-saja").onchange = () => select(current);
$("buka-pintasan").onclick = () => $("pintasan").showModal();
addEventListener("keydown", (event) => {
  if (event.ctrlKey || event.metaKey || event.altKey || $("pintasan").open) return;
  if (event.target.closest("textarea,input")) return;
  const action = {
    ArrowLeft: () => step(-1),
    ArrowRight: () => step(1),
    v: () => $("verifikasi").click(),
    Escape: unpoint,
    k: () => setMode($("kotak").hidden ? "garis" : "asli"),
    "+": () => zoomBy(0.25),
    "=": () => zoomBy(0.25),
    "-": () => zoomBy(-0.25),
    f: () => $("penuh").click(),
  }[event.key.length === 1 ? event.key.toLowerCase() : event.key];
  if (action) {
    event.preventDefault();
    action();
  }
});

/* ---------- Visual grounding: one sentence, one box ---------- */
const ADVICE = {
  Berat: "Tambal segera, dan pasang rambu peringatan selama menunggu perbaikan.",
  Sedang: "Jadwalkan penambalan dalam waktu dekat sebelum lubang melebar.",
  Ringan: "Tambal saat pemeliharaan rutin, dan pantau pelebarannya.",
  "alligator crack": "Periksa lapis pondasi. Biasanya seluruh bidang perlu ditambal, bukan hanya retaknya diisi.",
  "transverse crack": "Tutup retak agar air tidak masuk ke pondasi, lalu pantau.",
  "longitudinal crack": "Tutup retak agar air tidak masuk ke pondasi, lalu pantau.",
};
const percent = (value) => `${value.toLocaleString("id-ID", { maximumFractionDigits: 1 })}%`;

// Where the box sits in the picture, as the camera sees it.
function placeOf(box, w, h) {
  const x = (box.x1 + box.x2) / 2 / w;
  const side = x < 1 / 3 ? "kiri" : x > 2 / 3 ? "kanan" : "tengah";
  const bottom = box.y2 / h;
  return `${side} foto, ${bottom > 2 / 3 ? "dekat kamera" : bottom > 1 / 2 ? "jarak sedang" : "jauh dari kamera"}`;
}

// Fills the panel and returns the note built from the same facts (the note field holds 300).
function describe(box, matches, sentence) {
  const { naturalWidth: w, naturalHeight: h } = $("foto");
  const name = `${box.nama || "Kerusakan"}${box.keparahan ? ` ${box.keparahan.toLowerCase()}` : ""}`;
  const where = placeOf(box, w, h);
  const area = percent((100 * (box.x2 - box.x1) * (box.y2 - box.y1)) / (w * h));
  const sure = `${Math.round(100 * box.skor)}%`;
  const advice = ADVICE[box.keparahan] || ADVICE[box.jenis] || "Periksa di lapangan.";
  const weak = box.skor < 0.2;
  $("hasil-kalimat").textContent = `"${sentence}"${matches > 1 ? ` · dipilih dari ${matches} yang cocok` : ""}`;
  $("hasil-nama").textContent = name;
  $("hasil-tingkat").textContent = box.tingkat || "";
  $("hasil-tingkat").className = `lencana ${box.tingkat}`;
  $("hasil-tingkat").hidden = !box.tingkat;
  const rows = [
    ["Posisi", where],
    ["Luas", `${area} dari foto`],
    ["Keyakinan", weak ? `${sure}, lemah, periksa dulu` : sure],
    ...(box.prioritas === undefined ? [] : [["Skor prioritas", `${box.prioritas} dari 100`]]),
    ["Ruas", `${current.ruas}, ${current.wilayah}`],
  ];
  $("hasil-rincian").replaceChildren(...rows.flatMap(([term, value]) => [el("dt", term), el("dd", value)]));
  $("hasil-saran").textContent = advice;
  const score = box.prioritas === undefined ? "" : `, skor ${box.prioritas} (${box.tingkat})`;
  return `${name} di ${where}. Luas ${area} foto, keyakinan ${sure}${weak ? " (lemah)" : ""}${score}. Saran: ${advice}`.slice(0, 300);
}

function unpoint() {
  $("kotak").classList.remove("fokus");
  $("kotak").querySelector(".tunjukan")?.remove();
  $("jawaban").textContent = "";
  $("hasil").hidden = true;
}

$("form-tunjuk").onsubmit = async (event) => {
  event.preventDefault();
  const report = current;
  const sentence = $("kalimat").value.trim();
  unpoint();
  $("jawaban").textContent = "Mencari…";
  try {
    const { kotak, cocok } = await api(`laporan/${report.id}/tunjuk`, "POST", { kalimat: sentence });
    if (report !== current) return; // another photo was opened meanwhile
    if (!kotak) return ($("jawaban").textContent = "Tidak ada yang cocok di foto ini.");
    $("jawaban").textContent = "";
    const { naturalWidth: w, naturalHeight: h } = $("foto");
    const mark = el("div", undefined, "kotak tunjukan");
    Object.assign(mark.style, {
      left: `${(100 * kotak.x1) / w}%`,
      top: `${(100 * kotak.y1) / h}%`,
      width: `${(100 * (kotak.x2 - kotak.x1)) / w}%`,
      height: `${(100 * (kotak.y2 - kotak.y1)) / h}%`,
    });
    if ($("kotak").hidden) setMode("garis");
    $("kotak").append(mark);
    $("kotak").classList.add("fokus");
    const note = describe(kotak, cocok, sentence);
    $("hasil").hidden = false;
    // Added after what is already typed when both fit, so nothing typed is lost unnoticed.
    $("jadi-catatan").onclick = () => {
      const typed = $("catatan").value.trim();
      const joined = typed && !typed.includes(note) ? `${typed}\n${note}` : note;
      $("catatan").value = joined.length <= 300 ? joined : note;
      $("catatan").focus();
    };
  } catch (error) {
    if (report === current) $("jawaban").textContent = error.message;
  }
};
$("bayangan").onchange = () => $("bingkai").classList.toggle("tanpa-bayang", !$("bayangan").checked);
$("hapus-sorot").onclick = unpoint;
$("chip").replaceChildren(...["lubang paling kiri", "lubang terbesar", "lubang terdekat", "retak paling kanan"].map((text) =>
  button(text, () => {
    $("kalimat").value = text;
    $("form-tunjuk").requestSubmit();
  }, "chip")));

async function mark(status) {
  const report = current;
  const note = $("catatan").value.trim();
  $("verifikasi").disabled = $("tolak").disabled = true;
  try {
    await api(`laporan/${report.id}/status`, "POST", { status, keterangan: note });
    report.status = status;
    report.riwayat.push({ status, keterangan: note });
    const after = [...reports.slice(reports.indexOf(report) + 1), ...reports];
    const next = $("otomatis").checked && after.find((r) => r.status === WAITING);
    select(next || report);
  } catch (error) {
    $("pesan").textContent = error.message;
  }
  $("verifikasi").disabled = $("tolak").disabled = false;
}
$("verifikasi").onclick = () => mark("Diverifikasi");
$("tolak").onclick = () => mark("Ditolak");

load();
