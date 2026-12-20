// Dashboard page: projects, maps, and photos.
const STATUSES = ["Belum ditinjau", "Diverifikasi", "Dijadwalkan", "Dikerjakan", "Selesai", "Ditolak"];
const COLOURS = { Tinggi: "#b42318", Sedang: "#f4b400" };
let reports = [];
let level = "";
let uploading = false;
let officers = [];
let project = null;
const maps = {};
let picker = null;
let pin = null;

// Cells may be text or nodes.
const table = (node, head, rows) => {
  const line = (cells, tag) => {
    const row = el("tr");
    cells.forEach((c) => {
      const cell = el(tag);
      cell.append(c instanceof Node ? c : String(c ?? ""));
      row.append(cell);
    });
    return row;
  };
  node.replaceChildren(line(head, "th"), ...rows.map((r) => line(r, "td")));
};

/* ---------- Maps ---------- */
async function drawMap(id, query, region = "") {
  if (!window.L) return ($(id).textContent = "Peta butuh koneksi internet.");
  const view = (maps[id] ??= { map: makeMap(id) });
  view.map.invalidateSize();
  const found = (await api(`peta${query}`)).filter((p) => !region || p.wilayah === region);
  view.points?.remove();
  view.points = L.featureGroup(found.map((p) => {
    const note = el("div");
    note.append(el("b", p.ruas), el("div", p.wilayah), el("div", `Prioritas ${p.tingkat} · ${p.status}`));
    if (p.keparahan) note.append(el("div", `Lubang: ${p.keparahan}`));
    note.append(mapsLink(p.lintang, p.bujur));
    return L.circleMarker([p.lintang, p.bujur], {
      radius: 9, weight: 2, color: "#fff", fillOpacity: 0.95, fillColor: COLOURS[p.tingkat] || "#4a5670",
    }).bindPopup(note);
  })).addTo(view.map);
  if (found.length) view.map.fitBounds(view.points.getBounds(), { padding: [40, 40], maxZoom: 16 });
}

function choose(lat, lon) {
  pin?.remove();
  pin = L.circleMarker([lat, lon], { radius: 9, weight: 2, color: "#fff", fillColor: "#1f4fa3", fillOpacity: 1 });
  pin.addTo(picker);
}

/* ---------- Dashboard of projects ---------- */
const STATES = [["", "Semua"], ["kosong", "Kosong"], ["tinjau", "Perlu ditinjau"], ["ditangani", "Ditangani"], ["selesai", "Selesai"]];
let projects = [];
let state = "";

const stateOf = (p) => !p.total_foto ? "kosong" : p.belum_ditinjau ? "tinjau" : p.ditutup === p.total_foto ? "selesai" : "ditangani";
const worst = (p) => ["Tinggi", "Sedang", "Rendah"].find((level) => p.sebaran[level]) || "Tanpa temuan";
const photo = (id) => {
  const image = el("img");
  image.src = `/api/foto/${id}`;
  image.alt = "";
  image.loading = "lazy";
  return image;
};

async function dashboard() {
  projects = await api("proyek");
  const sum = (key) => projects.reduce((total, p) => total + p[key], 0);
  const count = (name) => projects.filter((p) => stateOf(p) === name).length;
  const waiting = projects.filter((p) => stateOf(p) === "tinjau");
  $("ringkas").textContent = projects.length
    ? `${projects.length} proyek dengan ${sum("total_foto")} foto. ${waiting.length} proyek menunggu ditinjau.`
    : "Belum ada proyek. Buat proyek pertama, lalu unggah kumpulan fotonya.";
  [["proyek", projects.length, `${sum("total_foto")} foto`],
    ["tinjau", sum("belum_ditinjau"), `di ${waiting.length} proyek`],
    ["berat", sum("berat"), "di foto yang belum selesai"],
    ["selesai", count("selesai"), "semua foto sudah ditutup"]].forEach(([id, value, note]) => {
    $(`a-${id}`).textContent = value;
    $(`k-${id}`).textContent = note;
  });
  $("antrean").hidden = !waiting.length;
  $("tunggu").replaceChildren(...waiting.map(waitingCard));
  options($("alat").daerah, [...new Set(projects.map((p) => p.daerah))].sort(), "Semua daerah");
  listProjects();
  await drawMap("peta-semua", "");
}

function waitingCard(p) {
  const box = el("article", undefined, "lembar");
  const cover = el("div", undefined, "sampul");
  const strip = el("div", undefined, "sampul__kecil");
  strip.append(...p.sampul.slice(1).map(photo));
  cover.append(photo(p.sampul[0]), el("span", `${worst(p)} · skor ${p.rata_skor}`, `lencana ${worst(p)}`), strip);
  const info = el("div", undefined, "lembar__isi");
  const done = p.total_foto - p.belum_ditinjau;
  const progress = el("progress");
  progress.max = p.total_foto;
  progress.value = done;
  progress.setAttribute("aria-label", "Foto yang sudah ditinjau");
  const line = el("div", undefined, "baris baris--rapat");
  line.append(el("span", "Sudah ditinjau", "ket"), el("span", `${done} dari ${p.total_foto} foto`, "ket"));
  const open = el("a", "Mulai review", "btn btn--sm");
  open.href = `/review?proyek=${p.id}`;
  info.append(el("strong", p.nama), el("div", p.daerah, "ket"), line, progress, open);
  box.append(cover, info);
  return box;
}

function listProjects() {
  const { cari, daerah, urut } = Object.fromEntries(new FormData($("alat")));
  const text = cari.trim().toLowerCase();
  const found = projects.filter((p) => (!daerah || p.daerah === daerah)
    && `${p.nama} ${p.daerah}`.toLowerCase().includes(text));
  // The server already sorts by score.
  if (urut === "nama") found.sort((a, b) => a.nama.localeCompare(b.nama));
  if (urut === "baru") found.sort((a, b) => (b.terakhir || "").localeCompare(a.terakhir || ""));
  $("tab-status").replaceChildren(...STATES.map(([key, label]) => {
    const tab = button(label, () => {
      state = key;
      listProjects();
    }, "");
    tab.append(el("small", String(found.filter((p) => !key || stateOf(p) === key).length)));
    tab.setAttribute("aria-pressed", String(state === key));
    return tab;
  }));
  const shown = found.filter((p) => !state || stateOf(p) === state);
  table($("proyek"), ["Proyek", "Foto terakhir", "Prioritas per foto", "Lubang", "Skor", "Status"],
    shown.length ? shown.map(projectRow) : [[projects.length ? "Tidak ada proyek yang cocok." : "Belum ada proyek."]]);
}

function projectRow(p) {
  const name = el("a", undefined, "nama-proyek");
  name.href = `#/proyek/${p.id}`;
  const text = el("span");
  text.append(el("strong", p.nama), el("small", p.daerah));
  name.append(p.sampul.length ? photo(p.sampul[0]) : el("span", undefined, "kosong"), text);
  const spread = el("div", undefined, "sebaran");
  const bar = el("div", undefined, "sebaran__bar");
  Object.entries(p.sebaran).forEach(([level, total]) => {
    if (!total) return;
    const part = el("i", undefined, level.split(" ")[0]);
    part.style.flexGrow = total;
    part.title = `${level}: ${total} foto`;
    bar.append(part);
  });
  spread.append(bar, el("small", `${p.total_foto} foto`));
  if (p.terlambat) spread.append(el("span", `${p.terlambat} lewat tenggat`, "lencana Terlambat"));
  const label = STATES.find(([key]) => key === stateOf(p))[1];
  return [
    name,
    p.terakhir ? new Date(p.terakhir).toLocaleDateString("id-ID", { day: "numeric", month: "short", year: "numeric" }) : "–",
    spread,
    `${p.lubang} (${p.berat} berat)`,
    p.rata_skor,
    el("span", label, `lencana ${stateOf(p)}`),
  ];
}

$("alat").oninput = listProjects;
$("alat").onsubmit = (event) => event.preventDefault();
$("cari-atas").oninput = () => {
  if (location.hash && location.hash !== "#/") location.hash = "#/";
  $("alat").cari.value = $("cari-atas").value;
  listProjects();
};
addEventListener("keydown", (event) => {
  if (!(event.ctrlKey || event.metaKey) || event.key.toLowerCase() !== "k") return;
  event.preventDefault();
  $("cari-atas").focus();
});

/* ---------- One project ---------- */
const LEVELS = ["Tinggi", "Sedang", "Rendah", "Tanpa temuan"];
const reviewed = (r) => r.status !== "Belum ditinjau";
const day = (text) => new Date(text).toLocaleDateString("id-ID", { day: "numeric", month: "long", year: "numeric" });

async function allReports(id) {
  const found = [];
  for (let halaman = 1; ; halaman += 1) {
    const { total, data } = await api(`laporan?${new URLSearchParams({ proyek: id, per: 100, halaman })}`);
    found.push(...data);
    if (found.length >= total || !data.length) return found;
  }
}

async function refresh() {
  const id = project.id;
  const [summary, found] = await Promise.all([api(`rekap?proyek=${id}`), allReports(id)]);
  if (project?.id !== id) return;
  reports = found;
  const total = reports.length;
  const done = reports.filter(reviewed).length;

  const open = reports.filter((r) => r.status !== "Selesai" && r.status !== "Ditolak").length;
  const state = !total ? "kosong" : done < total ? "tinjau" : open ? "ditangani" : "selesai";
  $("status-proyek").textContent = STATES.find(([key]) => key === state)[1];
  $("status-proyek").className = `lencana ${state}`;
  const dates = reports.map((r) => r.dibuat).sort();
  $("rentang").textContent = !total ? "Belum ada foto" : day(dates[0]) === day(dates.at(-1)) ? day(dates[0]) : `${day(dates[0])} sampai ${day(dates.at(-1))}`;
  $("ke-review").hidden = !total;
  $("ke-review").textContent = done < total ? "Lanjutkan review" : "Lihat hasil review";

  $("rata").textContent = total ? (reports.reduce((sum, r) => sum + r.prioritas, 0) / total).toFixed(1) : "–";
  const worstPhoto = reports[0]; // the server sorts by score
  $("tertinggi").replaceChildren();
  if (worstPhoto) {
    const link = el("a", worstPhoto.ruas, "tautan");
    link.href = `/review?proyek=${id}&foto=${worstPhoto.id}`;
    $("tertinggi").append(`Tertinggi ${worstPhoto.prioritas} di `, link);
  }
  $("tingkatan").replaceChildren(...LEVELS.map((name) => {
    const count = reports.filter((r) => r.tingkat === name).length;
    const row = el("div");
    const bar = el("progress", undefined, name.split(" ")[0]);
    bar.max = total || 1;
    bar.value = count;
    row.append(el("dt", name), bar, el("dd", `${count} foto`));
    return row;
  }));
  $("sudah-direview").textContent = `${done} dari ${total} foto`;
  $("maju-review").max = total || 1;
  $("maju-review").value = done;
  workflow(total, total - done);

  $("tanpa-lokasi").textContent = summary.tanpa_lokasi ? `· ${summary.tanpa_lokasi} foto belum punya lokasi` : "";
  $("daftar-wilayah").replaceChildren(...summary.daftar_wilayah.map((w) => new Option(w)));
  listDamage();
  table($("ruas"), ["No.", "Ruas", "Wilayah", "Prioritas", "Skor", "Foto", "Lubang", "Berat"],
    summary.ruas.length
      ? summary.ruas.map((r) => [r.urutan, r.ruas, r.wilayah, el("span", r.tingkat, `lencana ${r.tingkat}`), r.prioritas, r.foto, r.lubang, r.berat])
      : [["Belum ada kerusakan yang perlu diperiksa."]]);
  listPhotos();
  await drawMap("peta", `?proyek=${id}`);
}

// Upload, analysis, review, report. Photos are analysed on upload, so steps 1 and 2 finish together.
function workflow(total, waiting) {
  const at = !total ? 0 : waiting ? 2 : 3;
  [...$("alur").children].forEach((li, i) => (li.className = i < at ? "lewat" : i === at ? "aktif" : ""));
  const [text, action, href] = [
    ["Langkah 1: Unggah foto. Proyek ini belum punya foto.", "Unggah foto", ""],
    [], [`Langkah 3: Review hasil. ${waiting} dari ${total} foto belum direview.`, "Mulai review", `/review?proyek=${project.id}`],
    ["Langkah 4: Laporan. Semua foto sudah direview.", "Buka laporan", `/laporan?proyek=${project.id}`],
  ][at];
  $("alur-teks").textContent = text;
  $("alur-aksi").textContent = action;
  if (href) $("alur-aksi").href = href;
  else $("alur-aksi").removeAttribute("href");
  $("alur-aksi").onclick = href ? null : () => openUpload(true);
}

// Where the damage is: one row per damaged photo, highest score first, rejected ones left out.
function listDamage() {
  const found = reports.filter((r) => r.temuan.length && r.status !== "Ditolak");
  table($("lokasi-rusak"), ["Foto", "Ruas", "Kerusakan", "Prioritas", "Lokasi"],
    found.length ? found.map((r) => {
      const open = el("a");
      open.href = `/review?proyek=${project.id}&foto=${r.id}`;
      const image = photo(r.id);
      image.className = "mini";
      image.alt = `Buka foto ${r.ruas}`;
      open.append(image);
      const road = el("div");
      road.append(el("strong", r.ruas), el("div", r.wilayah, "ket"));
      const counts = {};
      r.temuan.forEach((f) => (counts[f.nama] = (counts[f.nama] || 0) + 1));
      const damage = el("div", Object.entries(counts).map(([name, n]) => `${n} ${name.toLowerCase()}`).join(", "));
      if (r.keparahan) damage.append(el("div", `Lubang terparah: ${r.keparahan.toLowerCase()}`, "ket"));
      const place = el("div");
      if (r.lintang === null) place.append(el("span", "Belum ada lokasi", "ket"));
      else place.append(mapsLink(r.lintang, r.bujur), el("div", `${r.lintang.toFixed(6)}, ${r.bujur.toFixed(6)}`, "ket"));
      return [open, road, damage, el("span", `${r.tingkat} · ${r.prioritas}`, `lencana ${r.tingkat}`), place];
    }) : [["Belum ada kerusakan yang ditemukan."]]);
}

/* ---------- Photos ---------- */
function listPhotos() {
  const { review, urut } = Object.fromEntries(new FormData($("saring")));
  const found = reports.filter((r) => !review || reviewed(r) === (review === "sudah"));
  if (urut === "baru") found.sort((a, b) => b.id - a.id);
  if (urut === "ruas") found.sort((a, b) => a.ruas.localeCompare(b.ruas));
  $("jumlah-foto").textContent = reports.length;
  $("tab-tingkat").replaceChildren(...["", ...LEVELS].map((name) => {
    const tab = button(name || "Semua", () => {
      level = name;
      listPhotos();
    }, "");
    tab.append(el("small", String(found.filter((r) => !name || r.tingkat === name).length)));
    tab.setAttribute("aria-pressed", String(level === name));
    return tab;
  }));
  const shown = found.filter((r) => !level || r.tingkat === level);
  $("daftar").replaceChildren(...(shown.length ? shown.map(card) : [el("p", reports.length ? "Tidak ada foto yang cocok." : "Belum ada foto.", "ket")]));
}

function card(report) {
  const box = el("article", undefined, "lembar");
  const picture = el("a", undefined, "gambar");
  picture.href = `/review?proyek=${project.id}&foto=${report.id}`;
  const image = el("img");
  image.alt = `Foto ${report.ruas}`;
  image.loading = "lazy";
  image.onload = () => report.temuan.forEach((f) => {
    const mark = el("div", undefined, "kotak");
    mark.title = `${f.nama} ${f.skor.toFixed(2)}`;
    Object.assign(mark.style, {
      left: `${(100 * f.x1) / image.naturalWidth}%`,
      top: `${(100 * f.y1) / image.naturalHeight}%`,
      width: `${(100 * (f.x2 - f.x1)) / image.naturalWidth}%`,
      height: `${(100 * (f.y2 - f.y1)) / image.naturalHeight}%`,
    });
    picture.append(mark);
  });
  image.src = `/api/foto/${report.id}`;
  picture.append(image);
  if (reviewed(report)) picture.append(el("span", "✓", "centang"));
  const info = el("div", undefined, "lembar__isi");
  const tags = el("div");
  tags.append(el("span", `${report.tingkat} · ${report.prioritas}`, `lencana ${report.tingkat}`));
  if (reviewed(report)) tags.append(el("span", report.status, `lencana ${report.status}`));
  if (report.terlambat) tags.append(el("span", "Lewat tenggat", "lencana Terlambat"));
  info.append(el("strong", report.ruas), tags, button("Kelola", () => manage(report), "btn btn--garis btn--sm"));
  box.append(picture, info);
  return box;
}

function openUpload(show) {
  $("unggah").hidden = !show;
  if (show) $("unggah").scrollIntoView({ behavior: "smooth", block: "center" });
}

function manage(report) {
  const done = async (message) => {
    await refresh();
    showHistory(reports.find((r) => r.id === report.id) || report);
    return message;
  };
  $("dialog-judul").textContent = report.ruas;
  $("dialog-pesan").textContent = "";
  ["d-status", "d-tugas", "d-data"].forEach((id) => $(id).reset());
  $("d-status").status.value = report.status;
  $("d-tugas").petugas_id.replaceChildren(...officers.map((o) => new Option(o.nama, o.id)));
  if (report.petugas_id) $("d-tugas").petugas_id.value = report.petugas_id;
  $("d-tugas").tenggat.value = report.tenggat || "";
  ["wilayah", "ruas", "lintang", "bujur"].forEach((k) => ($("d-data")[k].value = report[k] ?? ""));
  showHistory(report);
  submit("d-status", "dialog-pesan", async (data) => {
    await api(`laporan/${report.id}/status`, "POST", data);
    return done("Status tersimpan.");
  });
  submit("d-tugas", "dialog-pesan", async (data) => {
    await api(`laporan/${report.id}/tugas`, "POST", data);
    return done("Penanggung jawab ditetapkan.");
  });
  submit("d-data", "dialog-pesan", async (data) => {
    await api(`laporan/${report.id}/data`, "POST", data);
    report.ruas = data.get("ruas");
    return done("Data foto tersimpan.");
  });
  $("hapus").onclick = async () => {
    if (!confirm(`Hapus foto ${report.ruas}? Tindakan ini tidak bisa dibatalkan.`)) return;
    try {
      await api(`laporan/${report.id}`, "DELETE");
      $("dialog").close();
      refresh();
    } catch (error) {
      $("dialog-pesan").textContent = error.message;
    }
  };
  $("dialog").showModal();
  if (!window.L) return ($("peta-pilih").hidden = true);
  if (!picker) {
    picker = makeMap("peta-pilih");
    picker.on("click", ({ latlng }) => {
      choose(latlng.lat, latlng.lng);
      $("d-data").lintang.value = latlng.lat.toFixed(6);
      $("d-data").bujur.value = latlng.lng.toFixed(6);
    });
  }
  picker.invalidateSize();
  pin?.remove();
  if (report.lintang !== null) {
    choose(report.lintang, report.bujur);
    picker.setView([report.lintang, report.bujur], 16);
  }
}

function showHistory(report) {
  const steps = report.riwayat.map((h) => {
    const item = el("li");
    item.append(el("b", h.status), " ", el("small", h.waktu.replace("T", " ")));
    if (h.keterangan) item.append(el("div", h.keterangan));
    return item;
  });
  $("riwayat").replaceChildren(...(steps.length ? steps : [el("li", "Belum ada perubahan status.")]));
}

/* ---------- Batch upload ---------- */
submit("form", "status", async (fields, form) => {
  const files = imagesFrom([...fields.getAll("foto"), ...fields.getAll("folder")]);
  fields.delete("foto");
  fields.delete("folder");
  if (!files.length) return "Pilih foto atau folder berisi foto dulu.";
  const target = project.id;
  uploading = true;
  fields.set("proyek", target);
  const failed = [];
  let damaged = 0;
  let located = 0;
  $("gagal").replaceChildren();
  $("maju").hidden = false;
  $("maju").max = files.length;
  for (const [index, file] of files.entries()) {
    $("maju").value = index;
    $("status").textContent = `Menganalisis foto ${index + 1} dari ${files.length}…`;
    fields.set("foto", file);
    try {
      const result = await api("laporan", "POST", fields);
      damaged += result.jumlah_temuan > 0;
      located += result.berlokasi;
    } catch (error) {
      failed.push(`${file.name}: ${error.message}`);
      if (!me) break;
    }
  }
  uploading = false;
  $("maju").hidden = true;
  $("gagal").replaceChildren(...failed.map((text) => el("li", text)));
  form.foto.value = form.folder.value = "";
  // The user may have opened another project while the batch was running.
  if (project?.id === target) await refresh();
  else if (me && !project) await dashboard();
  const saved = files.length - failed.length;
  return `${saved} dari ${files.length} foto tersimpan: ${damaged} ada kerusakan, ${located} punya lokasi GPS.`;
});

/* ---------- Page ---------- */
$("saring").onchange = listPhotos;
$("saring").onsubmit = (event) => event.preventDefault();
$("pakai-kotak").onchange = () => $("daftar").classList.toggle("tanpa-kotak", !$("pakai-kotak").checked);
$("tambah-foto").onclick = () => openUpload($("unggah").hidden);
$("buka-atur").onclick = () => {
  $("lainnya").open = false;
  $("atur").hidden = !$("atur").hidden;
};
addEventListener("click", ({ target }) => {
  if (!target.closest("#lainnya")) $("lainnya").open = false;
});
$("tutup").onclick = () => $("dialog").close();
options($("form").sumber, SOURCES);
options($("d-status").status, STATUSES);

async function start() {
  if (!(await signedIn())) return;
  officers = await api("pengguna");
  $("dasbor").hidden = false;
  await route();
}

// #/ is the dashboard, #/proyek/3 is one project, so the back button and links work.
async function route() {
  if (!me) return;
  const id = Number(location.hash.match(/^#\/proyek\/(\d+)$/)?.[1]);
  project = id ? (await api("proyek")).find((p) => p.id === id) : null;
  if ($("dialog").open) $("dialog").close();
  $("dasbor").hidden = Boolean(project);
  $("isi").hidden = !project;
  scrollTo(0, 0);
  if (!project) return dashboard();
  level = "";
  $("unggah").hidden = $("atur").hidden = true;
  $("pakai-kotak").checked = true;
  $("daftar").classList.remove("tanpa-kotak");
  ["form", "saring", "ubah-proyek"].forEach((form) => $(form).reset());
  $("pesan-ubah").textContent = "";
  if (!uploading) {
    $("status").textContent = "";
    $("gagal").replaceChildren();
  }
  $("judul").textContent = project.nama;
  $("daerah").textContent = project.daerah;
  $("ubah-proyek").nama.value = project.nama;
  $("ubah-proyek").daerah.value = project.daerah;
  $("unduh").href = `/api/rekap.csv?proyek=${project.id}`;
  $("laporan").href = `/laporan?proyek=${project.id}`;
  $("ke-review").href = `/review?proyek=${project.id}`;
  await refresh();
}
addEventListener("hashchange", route);
addEventListener("beforeunload", (event) => uploading && event.preventDefault());
submit("ubah-proyek", "pesan-ubah", async (data) => {
  project = { ...project, ...(await api(`proyek/${project.id}`, "POST", data)) };
  $("judul").textContent = project.nama;
  $("daerah").textContent = project.daerah;
  return "Perubahan tersimpan.";
});
$("hapus-proyek").onclick = async () => {
  if (!confirm(`Hapus proyek ${project.nama}?`)) return;
  try {
    await api(`proyek/${project.id}`, "DELETE");
    location.hash = "#/";
  } catch (error) {
    $("pesan-ubah").textContent = error.message;
  }
};

start();
