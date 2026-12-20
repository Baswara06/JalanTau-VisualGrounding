// Project report: a printable document for the people who will fix the roads.
const project = Number(new URLSearchParams(location.search).get("proyek"));
const WAITING = "Belum ditinjau";
const LEVELS = ["Tinggi", "Sedang", "Rendah", "Tanpa temuan"];
const percent = (value) => `${value.toLocaleString("id-ID", { maximumFractionDigits: 1 })}%`;
const date = (text, long = true) => new Date(text).toLocaleDateString("id-ID", { day: "numeric", month: long ? "long" : "short", year: "numeric" });
const point = (r) => `${r.lintang.toFixed(6)}, ${r.bujur.toFixed(6)}`;
const kinds = (r) => {
  const counts = {};
  r.temuan.forEach((f) => (counts[f.nama] = (counts[f.nama] || 0) + 1));
  return Object.entries(counts).map(([name, n]) => `${n} ${name.toLowerCase()}`).join(", ") || "Tidak ada";
};
// The newest note a reviewer wrote, which is the one that belongs in the report.
const noteOf = (r) => [...r.riwayat].reverse().find((h) => h.keterangan)?.keterangan || "";

// A rule of thumb per damage, shown as a first suggestion and never as a measurement.
const ADVICE = {
  Berat: "Tambal segera, dan pasang rambu peringatan selama menunggu perbaikan.",
  Sedang: "Jadwalkan penambalan dalam waktu dekat sebelum lubang melebar.",
  Ringan: "Tambal saat pemeliharaan rutin, dan pantau pelebarannya.",
  "Retak kulit buaya": "Periksa lapis pondasi. Biasanya seluruh bidang perlu ditambal, bukan hanya retaknya diisi.",
  "Retak melintang": "Tutup retak agar air tidak masuk ke pondasi, lalu pantau.",
  "Retak memanjang": "Tutup retak agar air tidak masuk ke pondasi, lalu pantau.",
};
function adviceOf(r) {
  const worst = r.temuan[0]; // the server sorts findings by priority
  return !worst ? "Tidak perlu tindakan." : ADVICE[worst.keparahan] || ADVICE[worst.nama] || "Periksa di lapangan.";
}

const sheets = [];
function sheet(...content) {
  const page = el("section", undefined, "halaman");
  page.append(...content);
  sheets.push(page);
  return page;
}
const field = (label, value) => [el("dt", label), el("dd", value)];
function head(info) {
  const row = el("div", undefined, "halaman__kepala");
  row.append(el("span", info.nama), el("span", "JalanTau"));
  return row;
}
function link(text, r) {
  return r.lintang === null ? el("span", "Belum ada lokasi", "redup") : mapsLink(r.lintang, r.bujur, text);
}
function table(headers, rows, numeric = []) {
  const grid = el("table");
  const top = el("tr");
  headers.forEach((h, i) => top.append(el("th", h, numeric.includes(i) ? "n" : undefined)));
  const header = el("thead");
  header.append(top);
  grid.append(header);
  const body = el("tbody");
  rows.forEach((cells) => {
    const tr = el("tr");
    cells.forEach((cell, i) => {
      const td = el("td", undefined, numeric.includes(i) ? "n" : undefined);
      td.append(cell instanceof Node ? cell : String(cell));
      tr.append(td);
    });
    body.append(tr);
  });
  grid.append(body);
  return grid;
}

/* ---------- Sheets ---------- */
function cover(info, all, used) {
  const done = all.filter((r) => r.status !== WAITING).length;
  const withFindings = used.filter((r) => r.temuan.length);
  const dates = all.map((r) => r.dibuat).sort();
  const waiting = all.length - done;
  const meta = el("dl", undefined, "meta");
  meta.append(
    ...field("Proyek", info.nama),
    ...field("Daerah", info.daerah),
    ...field("Foto diunggah", dates.length ? (date(dates[0]) === date(dates.at(-1)) ? date(dates[0]) : `${date(dates[0])} sampai ${date(dates.at(-1))}`) : "Belum ada"),
    ...field("Status review", waiting ? `${done} dari ${all.length} foto sudah direview. ${waiting} foto masih menunggu.` : `Semua ${all.length} foto sudah direview.`),
    ...field("Disusun oleh", `${me.nama}, ${date(new Date())}`),
  );
  const average = used.length ? used.reduce((sum, r) => sum + r.prioritas, 0) / used.length : 0;
  const potholes = { Berat: 0, Sedang: 0, Ringan: 0 };
  used.forEach((r) => r.temuan.forEach((f) => f.keparahan && potholes[f.keparahan]++));
  const levels = table(["Prioritas", "Foto", "Porsi"], LEVELS.map((name) => {
    const n = used.filter((r) => r.tingkat === name).length;
    const dot = el("span");
    dot.append(el("i", undefined, `titik ${name.split(" ")[0]}`), name);
    return [dot, n, used.length ? percent((100 * n) / used.length) : "0%"];
  }), [1, 2]);
  const summary = el("div", undefined, "ringkas");
  const left = el("div");
  left.append(el("span", "Rata-rata skor prioritas", "redup"), el("strong", used.length ? average.toFixed(1) : "–", "besar"),
    el("span", `${withFindings.length} dari ${used.length} foto punya temuan.`, "redup"));
  const right = el("div");
  right.append(levels, el("p", `Lubang: ${potholes.Berat} berat, ${potholes.Sedang} sedang, ${potholes.Ringan} ringan. Prioritas 0–100 dihitung dari jenis kerusakan (40%), luas kotak di foto (35%), dan keyakinan model (25%). Tinggi mulai 70, Sedang mulai 45.`, "catatan-kaki"));
  summary.append(left, right);
  const map = el("div", undefined, "peta-bungkus");
  map.append(el("h2", "Peta temuan"), el("div"), el("p", undefined, "legenda"));
  map.children[1].id = "peta";
  map.children[2].append(...[["Tinggi", "Tinggi"], ["Sedang", "Sedang"], ["Rendah", "Rendah atau tanpa temuan"]].map(([n, text]) => { const s = el("span"); s.append(el("i", undefined, `titik ${n}`), text); return s; }));
  const brand = el("div", undefined, "halaman__kepala");
  brand.append(el("span", "JALANTAU", "merek"));
  return sheet(brand, el("p", "Laporan inspeksi kerusakan jalan", "jenis"), el("h1", info.nama), meta, summary, map);
}

function priorityList(info, used, rejected) {
  const found = used.filter((r) => r.temuan.length);
  const rows = found.map((r, i) => [
    i + 1,
    Object.assign(el("div"), {}),
    kinds(r),
    el("span", `${r.tingkat} · ${r.prioritas}`, `lencana ${r.tingkat}`),
    r.lintang === null ? "–" : link(point(r), r),
    r.status === WAITING ? "Belum direview" : r.status + (r.petugas ? `, ${r.petugas}` : ""),
  ]);
  found.forEach((r, i) => {
    rows[i][1].append(el("strong", r.ruas), el("div", r.wilayah, "redup"));
    const note = noteOf(r);
    if (note) rows[i][1].append(el("div", note.length > 90 ? `${note.slice(0, 90)}…` : note, "redup"));
  });
  const page = sheet(head(info), el("h2", "Daftar temuan dan prioritas perbaikan"));
  page.lastChild.style.marginTop = "0";
  page.append(rows.length ? table(["No.", "Ruas", "Temuan", "Prioritas", "Koordinat (buka di Maps)", "Status"], rows, [0]) : el("p", "Tidak ada kerusakan yang ditemukan.", "redup"));
  if (rejected) page.append(el("p", `${rejected} foto ditolak petugas sebagai salah deteksi dan tidak dimasukkan.`, "catatan-kaki"));
  page.append(el("p", "Tingkat keparahan lubang diperkirakan dari luas lubang di foto, jadi kedalaman tidak terukur. Hasil model perlu dicek petugas di lapangan sebelum perbaikan.", "catatan-kaki"));
  page.append(el("h2", "Pengesahan"));
  const sign = el("div", undefined, "tanda");
  ["Dilaporkan oleh", "Diperiksa oleh", "Disetujui oleh"].forEach((role, i) => {
    const box = el("div");
    box.append(el("span", role, "redup"), el("div", undefined, "garis"), el("b", i ? "Nama dan tanggal" : me.nama));
    sign.append(box);
  });
  page.append(sign);
}

function finding(r, number) {
  const box = el("article", undefined, "temuan");
  const top = el("div", undefined, "temuan__kepala");
  top.append(el("h3", `${number}. ${r.ruas}`), el("span", r.temuan.length ? `${r.tingkat} · skor ${r.prioritas}` : "Tanpa temuan", `lencana ${r.tingkat}`));
  const figure = el("figure");
  const image = el("img");
  image.alt = `Foto ${r.ruas} dengan kotak hasil deteksi`;
  image.onload = () => r.temuan.forEach((f, i) => {
    const mark = el("div", undefined, `kotak ${f.prioritas >= 70 ? "Tinggi" : f.prioritas >= 45 ? "Sedang" : "Rendah"}`);
    mark.append(el("b", String(i + 1)));
    Object.assign(mark.style, {
      left: `${(100 * f.x1) / image.naturalWidth}%`, top: `${(100 * f.y1) / image.naturalHeight}%`,
      width: `${(100 * (f.x2 - f.x1)) / image.naturalWidth}%`, height: `${(100 * (f.y2 - f.y1)) / image.naturalHeight}%`,
    });
    figure.append(mark);
  });
  image.src = `/api/foto/${r.id}`;
  figure.prepend(image);
  const photo = el("div", undefined, "foto");
  photo.append(figure);
  const list = el("dl", undefined, "rinci");
  const note = noteOf(r);
  list.append(
    ...field("Temuan", r.temuan.length ? r.temuan.map((f, i) => `${i + 1}. ${f.nama}${f.keparahan ? ` ${f.keparahan.toLowerCase()}` : ""}, ${percent(100 * f.luas)} foto, keyakinan ${Math.round(100 * f.skor)}%`).join("; ") : "Tidak ada kerusakan terdeteksi"),
    ...field("Lokasi", r.lintang === null ? `${r.wilayah} (belum ada koordinat)` : `${r.wilayah}. ${point(r)}`),
    ...field("Status", r.status === WAITING ? "Belum direview" : r.status),
    ...field("Penanggung jawab", r.petugas ? `${r.petugas}, tenggat ${date(r.tenggat, false)}` : "Belum ditugaskan"),
    ...field("Catatan", note || "Tidak ada catatan."),
    ...field("Dianalisis", `${r.model}${r.ambang ? `, ambang ${r.ambang.toFixed(2)}` : ""}, ${date(r.dibuat, false)}`),
  );
  if (r.lintang !== null) list.children[3].append(" ", mapsLink(r.lintang, r.bujur, "Buka di Google Maps"));
  box.append(top, photo, list);
  if (r.temuan.length) box.append(el("p", `Saran awal: ${adviceOf(r)}`, "saran"));
  return box;
}

function findingSheets(info, shown) {
  for (let i = 0; i < shown.length; i += 2) {
    const page = sheet(head(info));
    page.classList.add("halaman--temuan");
    shown.slice(i, i + 2).forEach((r, k) => page.append(finding(r, i + k + 1)));
  }
}

// Moves what does not fit on an A4 sheet, the notes and signatures first and then table rows, to a new one.
function splitList(page) {
  const table = page.querySelector("table");
  const fits = () => page.offsetHeight <= (page.offsetWidth * 297) / 210 + 1;
  if (!table || fits() || matchMedia("(max-width:230mm)").matches) return;
  const next = el("section", undefined, "halaman");
  const rest = [...page.children].slice([...page.children].indexOf(table) + 1);
  next.append(head(info), ...rest);
  page.after(next);
  sheets.splice(sheets.indexOf(page) + 1, 0, next);
  if (!fits()) {
    const more = el("table");
    more.append(table.tHead.cloneNode(true), el("tbody"));
    rest[0].before(more);
    const rows = table.tBodies[0];
    while (!fits() && rows.rows.length > 1) more.tBodies[0].prepend(rows.lastChild);
  }
  splitList(next);
}

/* ---------- Map ---------- */
function drawMap(used) {
  const located = used.filter((r) => r.lintang !== null);
  if (!window.L || !located.length) return $("peta").replaceWith(el("p", located.length ? "Peta butuh koneksi internet." : "Belum ada foto yang punya lokasi.", "redup"));
  const map = makeMap("peta");
  map.scrollWheelZoom.disable();
  const group = L.featureGroup(located.map((r) => L.circleMarker([r.lintang, r.bujur], {
    radius: 8, weight: 2, color: "#fff", fillOpacity: 1,
    fillColor: { Tinggi: "#b42318", Sedang: "#f4b400" }[r.tingkat] || "#1f4fa3",
  }))).addTo(map);
  map.fitBounds(group.getBounds(), { padding: [30, 30], maxZoom: 16 });
}

/* ---------- Page ---------- */
let info = null;
let all = [];
function build() {
  sheets.length = 0;
  const rejected = all.filter((r) => r.status === "Ditolak").length;
  const used = all.filter((r) => r.status !== "Ditolak");
  const shown = used.filter((r) => r.temuan.length || $("bersih").checked);
  cover(info, all, used);
  priorityList(info, used, rejected);
  findingSheets(info, shown);
  $("kertas").replaceChildren(...sheets);
  splitList(sheets[1]);
  sheets.forEach((page, i) => {
    const foot = el("div", undefined, "halaman__kaki");
    foot.append(el("span", "Hasil deteksi otomatis, bukan pengukuran lapangan."), el("span", `Halaman ${i + 1} dari ${sheets.length}`));
    page.append(foot);
  });
  drawMap(used);
}

async function load() {
  if (!(await signedIn())) return;
  info = (await api("proyek")).find((p) => p.id === project);
  if (!info) return (location.href = "/dashboard");
  for (let halaman = 1; ; halaman += 1) {
    const { total, data } = await api(`laporan?${new URLSearchParams({ proyek: project, per: 100, halaman })}`);
    all.push(...data);
    if (all.length >= total || !data.length) break;
  }
  document.title = `Laporan ${info.nama} — JalanTau`;
  $("balik").href = `/dashboard#/proyek/${project}`;
  $("csv").href = `/api/rekap.csv?proyek=${project}`;
  $("alat").hidden = false;
  // Sheets are measured, so the font has to be there first.
  await Promise.allSettled([400, 600].map((weight) => document.fonts.load(`${weight} 13px "Plus Jakarta Sans"`)));
  build();
}
$("bersih").onchange = build;
$("isi").oninput = () => {
  $("isi-teks").textContent = `${$("isi").value}%`;
  document.documentElement.style.setProperty("--isi", `${$("isi").value}%`);
};
$("cetak").onclick = () => print();
load();
