// Agency register page. All user text goes through textContent, never innerHTML.
const $ = (id) => document.getElementById(id);
const el = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};
const table = (node, head, rows) => {
  const tr = (cells, tag) => {
    const row = el("tr");
    cells.forEach((c) => row.append(el(tag, c)));
    return row;
  };
  node.replaceChildren(tr(head, "th"), ...rows.map((r) => tr(r, "td")));
};
let me = null;
const showLogin = () => {
  me = null;
  $("isi").hidden = true;
  $("keluar").hidden = true;
  $("masuk").hidden = false;
};
const getJson = async (url) => {
  const response = await fetch(url);
  if (response.status === 401) showLogin();
  if (!response.ok) throw new Error(`${response.status} ${url}`);
  return response.json();
};

async function refresh() {
  const [summary, reports] = await Promise.all([getJson("/api/rekap"), getJson("/api/laporan")]);
  $("angka").replaceChildren(...[
    ["Foto", summary.total_foto],
    ["Temuan", summary.total_temuan],
    ["Waktu per foto (4 jenis)", `${summary.latensi_rata_ms} ms`],
    ["Kecepatan", `${summary.fps} foto/detik`],
    ["Model", summary.model],
  ].map(([name, value]) => {
    const card = el("div", name);
    card.append(el("b", String(value)));
    return card;
  }));
  table($("ruas"), ["Urutan", "Ruas", "Tingkat", "Skor", "Foto", "Temuan", "Lubang"],
    summary.ruas.map((r) => [r.urutan, r.ruas, r.tingkat, r.prioritas, r.foto, r.temuan, r.lubang]));
  $("daftar").replaceChildren(...reports.map(card));
}

function card(report) {
  const box = el("article", undefined, "foto");
  const picture = el("div", undefined, "gambar");
  const image = el("img");
  image.src = `/api/foto/${report.id}`;
  image.alt = `Foto ${report.ruas}`;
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
  picture.append(image);
  const info = el("div", undefined, "isi");
  info.append(el("strong", report.ruas), el("div", `${report.tingkat} · skor ${report.prioritas}`, `lencana ${report.tingkat}`));
  info.append(el("div", report.temuan.map((f) => `${f.nama} (${f.skor.toFixed(2)})`).join(", ") || "Tidak ada temuan"));
  if (report.catatan) info.append(el("div", report.catatan, "catatan"));
  if (report.kode) info.append(el("div", `Tiket ${report.kode}`, "catatan"));
  report.pesan.forEach((m) => {
    info.append(el("div", `${m.dari === "dinas" ? "Dinas PU" : "Pelapor"}: ${m.isi}`, `pesan ${m.dari}`));
  });
  if (report.kode) {
    const answer = el("button", "Balas pelapor", "kedua");
    answer.onclick = async () => {
      const text = prompt("Balasan untuk pelapor:", "");
      if (!text?.trim()) return;
      const body = new FormData();
      body.append("isi", text);
      await fetch(`/api/laporan/${report.id}/pesan`, { method: "POST", body });
      refresh();
    };
    info.append(answer);
  }
  const select = el("select");
  select.setAttribute("aria-label", "Status penanganan");
  ["Diterima", "Diverifikasi", "Dijadwalkan", "Dikerjakan", "Selesai", "Ditolak"].forEach((s) => {
    select.append(new Option(s, s, false, s === report.status));
  });
  select.onchange = async () => {
    const note = prompt("Keterangan untuk pelapor (boleh kosong):", "");
    if (note === null) return refresh();
    const body = new FormData();
    body.append("status", select.value);
    body.append("keterangan", note);
    await fetch(`/api/laporan/${report.id}/status`, { method: "POST", body });
    refresh();
  };
  info.append(select);
  const remove = el("button", "Hapus", "bahaya");
  remove.onclick = async () => {
    if (!confirm("Hapus laporan ini?")) return;
    await fetch(`/api/laporan/${report.id}`, { method: "DELETE" });
    refresh();
  };
  if (me.peran === "admin") info.append(remove);
  box.append(picture, info);
  return box;
}

$("form").onsubmit = async (event) => {
  event.preventDefault();
  const form = event.target;
  const button = form.querySelector("button");
  const files = [...form.foto.files];
  const errors = [];
  button.disabled = true;
  for (const [index, file] of files.entries()) {
    $("status").textContent = `Memproses ${index + 1} dari ${files.length}…`;
    const body = new FormData();
    ["ruas", "catatan", "ambang"].forEach((name) => body.append(name, form[name].value));
    body.append("foto", file);
    const response = await fetch("/api/laporan", { method: "POST", body });
    if (!response.ok) {
      const detail = (await response.json().catch(() => ({}))).detail;
      errors.push(`${file.name}: ${typeof detail === "string" ? detail : "gagal diproses"}`);
    }
  }
  button.disabled = false;
  $("status").textContent = errors.length ? errors.join(" · ") : `${files.length} foto tersimpan.`;
  form.foto.value = "";
  refresh();
};

getJson("/api/eksperimen").then((experiments) => {
  $("eksperimen").replaceChildren(...experiments.flatMap((e) => {
    const columns = Object.keys(e.baris[0].metrik);
    const wrap = el("div", undefined, "tabel");
    const node = el("table");
    table(node, ["Model", ...columns], e.baris.map((r) => [r.model, ...columns.map((c) => r.metrik[c])]));
    wrap.append(node);
    return [el("h3", e.judul), wrap, el("p", `Sumber: ${e.sumber}`, "catatan")];
  }));
});

async function refreshUsers() {
  const users = await getJson("/api/pengguna");
  table($("akun"), ["Nama", "Peran", "Status", "Aksi"],
    users.map((u) => [u.nama, u.peran, u.aktif ? "Aktif" : "Nonaktif", ""]));
  users.forEach((u, index) => {
    if (u.id === me.id) return;
    const button = el("button", u.aktif ? "Nonaktifkan" : "Aktifkan");
    button.onclick = async () => {
      const body = new FormData();
      body.append("aktif", u.aktif ? "false" : "true");
      await fetch(`/api/pengguna/${u.id}/aktif`, { method: "POST", body });
      refreshUsers();
    };
    $("akun").rows[index + 1].cells[3].append(button);
  });
}

async function start() {
  const response = await fetch("/api/saya");
  if (!response.ok) return showLogin();
  me = await response.json();
  if (me.peran === "warga") {
    showLogin();
    $("pesan-masuk").textContent = "Akun warga tidak bisa membuka halaman petugas.";
    return;
  }
  $("masuk").hidden = true;
  $("isi").hidden = false;
  $("keluar").hidden = false;
  $("keluar").textContent = `Keluar (${me.nama})`;
  $("kelola").hidden = me.peran !== "admin";
  refresh();
  if (me.peran === "admin") refreshUsers();
}

$("form-masuk").onsubmit = async (event) => {
  event.preventDefault();
  const response = await fetch("/api/masuk", { method: "POST", body: new FormData(event.target) });
  const result = await response.json();
  $("pesan-masuk").textContent = response.ok ? "" : result.detail;
  if (response.ok) {
    event.target.reset();
    start();
  }
};
$("keluar").onclick = async () => {
  await fetch("/api/keluar", { method: "POST" });
  showLogin();
};
$("form-akun").onsubmit = async (event) => {
  event.preventDefault();
  const response = await fetch("/api/pengguna", { method: "POST", body: new FormData(event.target) });
  const result = await response.json();
  $("pesan-akun").textContent = response.ok ? "Akun ditambahkan." : String(result.detail);
  if (response.ok) event.target.reset();
  refreshUsers();
};

start();
