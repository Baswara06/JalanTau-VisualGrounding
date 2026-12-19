// Agency page. All data goes into the page through textContent, never innerHTML.
const $ = (id) => document.getElementById(id);
const STATUSES = ["Belum ditinjau", "Diverifikasi", "Dijadwalkan", "Dikerjakan", "Selesai", "Ditolak"];
const SOURCES = ["Survei", "Dokumentasi internal", "Laporan warga"];
const COLOURS = { Tinggi: "#b42318", Sedang: "#f4b400" };
const PER_PAGE = 12;
let me = null;
let page = 1;
let uploading = false;
let officers = [];
let project = null;
const maps = {};
let picker = null;
let pin = null;

const el = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};
const button = (text, onclick, cls = "btn btn--garis") => {
  const node = el("button", text, cls);
  node.type = "button";
  node.onclick = onclick;
  return node;
};
const options = (select, values, first) => {
  const keep = select.value;
  select.replaceChildren(...(first ? [new Option(first, "")] : []), ...values.map((v) => new Option(v)));
  if ([...select.options].some((o) => o.value === keep)) select.value = keep;
};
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

async function api(path, method = "GET", data) {
  const body = data instanceof FormData ? data : data && new URLSearchParams(data);
  const response = await fetch(`/api/${path}`, { method, body }).catch(() => null);
  if (!response) throw new Error("Server tidak bisa dihubungi.");
  if (response.status === 401 && path !== "masuk") showLogin();
  const result = response.status === 204 ? null : await response.json().catch(() => null);
  if (response.ok) return result;
  const detail = result?.detail;
  throw new Error(typeof detail === "string" ? detail : "Isian tidak valid. Periksa lagi.");
}
// Run a form action, showing the outcome in a status line.
const submit = (form, message, action) => {
  $(form).onsubmit = async (event) => {
    event.preventDefault();
    const send = event.target.querySelector("button");
    send.disabled = true;
    try {
      $(message).textContent = (await action(new FormData(event.target), event.target)) || "";
    } catch (error) {
      $(message).textContent = error.message;
    }
    send.disabled = false;
  };
};

function showLogin() {
  me = null;
  project = null;
  ["isi", "dasbor", "keluar", "menu"].forEach((id) => ($(id).hidden = true));
  $("masuk").hidden = false;
  if ($("dialog").open) $("dialog").close();
  setTimeout(() => document.querySelectorAll(".box").forEach((b) => b.classList.add("on")), 400);
}

/* ---------- Maps ---------- */
function makeMap(id) {
  const made = L.map(id, { preferCanvas: true, scrollWheelZoom: false }).setView([-6.9733, 107.6303], 12);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: "© kontributor OpenStreetMap",
  }).addTo(made);
  new ResizeObserver(() => made.invalidateSize()).observe($(id));
  return made;
}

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

async function dashboard() {
  const projects = await api("proyek");
  const sum = (key) => projects.reduce((total, p) => total + p[key], 0);
  figures("angka-semua", [
    ["Proyek", projects.length],
    ["Foto", sum("total_foto")],
    ["Belum selesai", sum("foto")],
    ["Lubang", sum("lubang")],
    ["Lubang berat", sum("berat")],
    ["Lewat tenggat", sum("terlambat")],
  ]);
  $("proyek").replaceChildren(...(projects.length ? projects.map(projectCard)
    : [el("p", "Belum ada proyek. Buat proyek pertama, lalu unggah kumpulan fotonya.")]));
  await drawMap("peta-semua", "");
  if (me.peran !== "admin") return;
  table($("audit"), ["Waktu", "Pelaku", "Aktivitas"],
    (await api("audit")).map((a) => [a.waktu.replace("T", " "), a.pelaku, a.aksi]));
}

function projectCard(p) {
  const box = el("a", undefined, "proyek");
  box.href = `#/proyek/${p.id}`;
  const title = el("div");
  title.append(el("h3", p.nama), el("div", p.daerah, "ket"));
  const score = el("div", String(p.rata_skor), "proyek__skor");
  score.append(" ", el("small", "rata-rata skor"));
  const progress = el("progress");
  progress.max = Math.max(1, p.total_foto);
  progress.value = p.ditutup;
  progress.setAttribute("aria-label", "Foto yang sudah ditangani");
  box.append(title, score, el("div", `${p.total_foto} foto · ${p.lubang} lubang, ${p.berat} berat`),
    progress, el("div", `${p.ditutup} dari ${p.total_foto} foto sudah ditutup`, "ket"));
  if (p.terlambat) box.append(el("span", `${p.terlambat} lewat tenggat`, "lencana Terlambat"));
  return box;
}

$("buka-proyek").onclick = () => {
  $("form-proyek").hidden = !$("form-proyek").hidden;
  if (!$("form-proyek").hidden) $("form-proyek").nama.focus();
};
submit("form-proyek", "pesan-proyek", async (data, form) => {
  const made = await api("proyek", "POST", data);
  form.reset();
  form.hidden = true;
  location.hash = `#/proyek/${made.id}`;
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
  await Promise.all([drawMap("peta", `?proyek=${project.id}`, region), refreshPhotos()]);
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
  $("d-tugas").hidden = me.peran !== "admin";
  $("d-tugas").petugas_id.replaceChildren(...officers.map((o) => new Option(o.nama, o.id)));
  if (report.petugas_id) $("d-tugas").petugas_id.value = report.petugas_id;
  $("d-tugas").tenggat.value = report.tenggat || "";
  ["wilayah", "ruas", "lintang", "bujur"].forEach((k) => ($("d-data")[k].value = report[k] ?? ""));
  $("hapus").hidden = me.peran !== "admin";
  showHistory(report);
  submit("d-status", "dialog-pesan", async (data) => {
    await api(`laporan/${report.id}/status`, "POST", data);
    return done("Status tersimpan.");
  });
  submit("d-tugas", "dialog-pesan", async (data) => {
    await api(`laporan/${report.id}/tugas`, "POST", data);
    return done("Petugas ditugaskan.");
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
  const files = fields.getAll("foto");
  fields.delete("foto");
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
  form.foto.value = "";
  // The user may have opened another project while the batch was running.
  if (project?.id === target) await refresh();
  else if (me && !project) await dashboard();
  const saved = files.length - failed.length;
  return `${saved} dari ${files.length} foto tersimpan: ${damaged} ada kerusakan, ${located} punya lokasi GPS.`;
});

/* ---------- Accounts ---------- */
async function refreshUsers() {
  const users = await api("pengguna");
  officers = users.filter((u) => u.aktif);
  table($("pengguna"), ["Nama", "Peran", "Status", "Aksi"], users.map((u) => {
    const actions = el("span");
    if (u.id !== me.id) actions.append(
      button(u.aktif ? "Nonaktifkan" : "Aktifkan", () =>
        change(`pengguna/${u.id}/aktif`, { aktif: !u.aktif }, "Akun diperbarui.")),
      button("Ganti sandi", () => {
        const next = prompt(`Kata sandi baru untuk ${u.nama}, minimal 10 karakter:`);
        if (next) change(`pengguna/${u.id}/sandi`, { baru: next }, "Kata sandi diganti.");
      }));
    return [u.nama, u.peran, u.aktif ? "Aktif" : "Nonaktif", actions];
  }));
}
async function change(path, data, message) {
  try {
    await api(path, "POST", data);
    $("pesan-akun").textContent = message;
  } catch (error) {
    $("pesan-akun").textContent = error.message;
  }
  refreshUsers();
}
submit("form-akun", "pesan-akun", async (data, form) => {
  await api("pengguna", "POST", data);
  form.reset();
  await refreshUsers();
  return "Akun ditambahkan.";
});
submit("form-sandi", "pesan-sandi", async (data, form) => {
  await api("sandi", "POST", data);
  form.reset();
  showLogin();
  $("pesan-masuk").textContent = "Kata sandi diganti. Silakan masuk lagi.";
});
submit("form-masuk", "pesan-masuk", async (data, form) => {
  await api("masuk", "POST", data);
  form.reset();
  await start();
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
$("keluar").onclick = async () => {
  await api("keluar", "POST");
  showLogin();
};
options($("form").sumber, SOURCES);
options($("saring").sumber, SOURCES, "Semua");
options($("saring").status, STATUSES, "Semua");
options($("d-status").status, STATUSES);

async function start() {
  const response = await fetch("/api/saya");
  if (!response.ok) return showLogin();
  me = await response.json();
  $("masuk").hidden = true;
  ["keluar", "menu"].forEach((id) => ($(id).hidden = false));
  $("keluar").textContent = `Keluar (${me.nama})`;
  $("kelola").hidden = me.peran !== "admin";
  if (me.peran === "admin") await refreshUsers();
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
  $("hapus-proyek").hidden = me.peran !== "admin";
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

fetch("/api/eksperimen").then((r) => r.json()).then((experiments) => {
  $("hasil-eksperimen").replaceChildren(...experiments.flatMap((e) => {
    const columns = Object.keys(e.baris[0].metrik);
    const wrap = el("div", undefined, "tabel");
    const node = el("table");
    table(node, ["Model", ...columns], e.baris.map((r) => [r.model, ...columns.map((c) => r.metrik[c])]));
    wrap.append(node);
    return [el("h3", e.judul), wrap, el("p", `Sumber: ${e.sumber}`, "ket")];
  }));
});
start();
