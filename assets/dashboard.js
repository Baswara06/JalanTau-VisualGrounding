// Dashboard page: projects, maps, and photos.
const STATUSES = ["Belum ditinjau", "Diverifikasi", "Dijadwalkan", "Dikerjakan", "Selesai", "Ditolak"];
const COLOURS = { Tinggi: "#b42318", Sedang: "#f4b400" };
const PER_PAGE = 12;
let page = 1;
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
const figures = (id, rows) => $(id).replaceChildren(...rows.map(([name, value]) => {
  const item = el("div");
  item.append(el("dt", name), el("dd", String(value)));
  return item;
}));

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
async function refresh() {
  const region = $("pilih-wilayah").value;
  const s = await api(`rekap?${new URLSearchParams({ proyek: project.id, wilayah: region })}`);
  options($("pilih-wilayah"), s.daftar_wilayah, "Semua wilayah");
  $("daftar-wilayah").replaceChildren(...s.daftar_wilayah.map((w) => new Option(w)));
  figures("angka", [
    ["Foto", s.total_foto],
    ["Temuan kerusakan", s.total_temuan],
    ["Belum selesai", s.total_foto - s.per_status.Selesai - s.per_status.Ditolak],
    ["Lewat tenggat", s.terlambat],
    ["Rata-rata hari sampai selesai", s.rata_hari_selesai ?? "–"],
    ["Foto per detik", s.fps || "–"],
  ]);
  $("tanpa-lokasi").textContent = s.tanpa_lokasi ? `${s.tanpa_lokasi} foto belum punya lokasi, jadi tidak tampil di peta.` : "";
  table($("wilayah"), ["Wilayah", "Skor", "Foto", "Lubang", "Berat", "Sedang", "Ringan"],
    s.wilayah.length
      ? s.wilayah.map((w) => [w.wilayah, w.rata_skor, w.foto, w.lubang, w.berat, w.sedang, w.ringan])
      : [["Belum ada foto. Mulai dari bagian Unggah."]]);
  table($("ruas"), ["No.", "Ruas", "Wilayah", "Prioritas", "Skor", "Foto", "Lubang", "Berat"],
    s.ruas.length
      ? s.ruas.map((r) => [r.urutan, r.ruas, r.wilayah, el("span", r.tingkat, `lencana ${r.tingkat}`), r.prioritas, r.foto, r.lubang, r.berat])
      : [["Belum ada kerusakan yang perlu diperiksa."]]);
  await Promise.all([drawMap("peta", `?proyek=${project.id}`, region), refreshPhotos(), workflow()]);
}

// Upload, analysis, review, report. Photos are analysed on upload, so steps 1 and 2 finish together.
async function workflow() {
  const id = project.id;
  const count = async (status) => (await api(`laporan?${new URLSearchParams({ proyek: id, status, per: 1 })}`)).total;
  const [total, waiting] = await Promise.all([count(""), count("Belum ditinjau")]);
  const at = !total ? 0 : waiting ? 2 : 3;
  [...$("alur").children].forEach((li, i) => (li.className = i < at ? "lewat" : i === at ? "aktif" : ""));
  const [text, action, href] = [
    ["Langkah 1: Unggah foto. Proyek ini belum punya foto.", "Unggah foto", ""],
    [], ["Langkah 3: Review hasil. " + `${waiting} dari ${total} foto belum direview.`, "Mulai review", `/review?proyek=${id}`],
    ["Langkah 4: Laporan. Semua foto sudah direview.", "Unduh laporan (CSV)", `/api/rekap.csv?proyek=${id}`],
  ][at];
  $("alur-teks").textContent = text;
  $("alur-aksi").textContent = action;
  if (href) $("alur-aksi").href = href;
  else $("alur-aksi").removeAttribute("href");
  $("alur-aksi").onclick = href ? null : () => $("unggah").scrollIntoView({ behavior: "smooth" });
}

/* ---------- Photos ---------- */
async function refreshPhotos() {
  const query = new URLSearchParams(new FormData($("saring")));
  query.set("proyek", project.id);
  query.set("wilayah", $("pilih-wilayah").value);
  query.set("halaman", page);
  query.set("per", PER_PAGE);
  const { total, data } = await api(`laporan?${query}`);
  const pages = Math.max(1, Math.ceil(total / PER_PAGE));
  if (page > pages) {
    page = pages;
    return refreshPhotos();
  }
  $("posisi").textContent = `Halaman ${page} dari ${pages} · ${total} foto`;
  $("mundur").disabled = page === 1;
  $("lanjut").disabled = page === pages;
  $("daftar").replaceChildren(...data.map(card));
}

function card(report) {
  const box = el("article", undefined, "lembar");
  const picture = el("div", undefined, "gambar");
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
  const info = el("div", undefined, "lembar__isi");
  const tags = el("div");
  const level = report.temuan.length ? `${report.tingkat} · ${report.prioritas}` : report.tingkat;
  tags.append(el("span", level, `lencana ${report.tingkat}`), el("span", report.status, `lencana ${report.status}`));
  if (report.terlambat) tags.append(el("span", "Lewat tenggat", "lencana Terlambat"));
  info.append(tags, el("strong", report.ruas), el("div", `${report.wilayah} · ${report.sumber}`, "ket"));
  report.temuan.forEach((f) => {
    const size = f.keparahan ? `, ${f.keparahan.toLowerCase()}` : "";
    info.append(el("div", `${f.nama}${size} (keyakinan ${Math.round(100 * f.skor)}%)`));
  });
  if (report.catatan) info.append(el("div", report.catatan, "ket"));
  if (report.petugas) info.append(el("div", `${report.petugas}, tenggat ${report.tenggat}`, "ket"));
  info.append(button("Kelola", () => manage(report)));
  box.append(picture, info);
  return box;
}

function manage(report) {
  const done = async (message) => {
    await refresh();
    const steps = (await api(`laporan?${new URLSearchParams({ proyek: project.id, per: 100, cari: report.ruas })}`)).data;
    showHistory(steps.find((r) => r.id === report.id) || report);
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
const reload = () => {
  page = 1;
  refreshPhotos();
};
let typing;
$("saring").oninput = () => {
  clearTimeout(typing);
  typing = setTimeout(reload, 300);
};
$("saring").onsubmit = (event) => event.preventDefault();
$("pilih-wilayah").onchange = () => {
  page = 1;
  refresh();
};
$("mundur").onclick = () => { page -= 1; refreshPhotos(); };
$("lanjut").onclick = () => { page += 1; refreshPhotos(); };
$("tutup").onclick = () => $("dialog").close();
options($("form").sumber, SOURCES);
options($("saring").sumber, SOURCES, "Semua");
options($("saring").status, STATUSES, "Semua");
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
  page = 1;
  $("pilih-wilayah").value = "";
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
  await refresh();
}
addEventListener("hashchange", route);
addEventListener("beforeunload", (event) => uploading && event.preventDefault());
document.querySelectorAll(".loncat button").forEach((b) => {
  b.onclick = () => $(b.dataset.ke).scrollIntoView({ behavior: "smooth" });
});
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
