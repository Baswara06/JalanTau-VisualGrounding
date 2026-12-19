// Citizen page: report, track by ticket code, complain, citizen account. textContent only.
const $ = (id) => document.getElementById(id);
const el = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};
const FLOW = ["Diterima", "Diverifikasi", "Dijadwalkan", "Dikerjakan", "Selesai"];
const badge = (status) => el("span", status, `lencana ${status}`);
let signedIn = false;
const reason = async (response) => {
  const detail = (await response.json().catch(() => ({}))).detail;
  return typeof detail === "string" ? detail : "Permintaan gagal. Coba lagi.";
};

let shown = "";

async function check(code) {
  const response = await fetch(`/api/tiket/${encodeURIComponent(code.trim())}`);
  if (!response.ok) {
    $("pengaduan").hidden = true;
    return $("status").replaceChildren(el("p", await reason(response)));
  }
  const ticket = await response.json();
  const head = el("div", undefined, "kepala");
  head.append(el("strong", ticket.ruas), badge(ticket.status));
  const steps = el("ol", undefined, "tahap");
  const reached = FLOW.indexOf(ticket.status);
  FLOW.forEach((name, index) => steps.append(el("li", name, index <= reached ? "lewat" : "")));
  steps.hidden = ticket.status === "Ditolak";
  const list = el("ul", undefined, "riwayat");
  ticket.riwayat.forEach((h) => {
    const item = el("li");
    item.append(el("b", h.status), el("small", h.waktu.replace("T", " ")), el("span", h.keterangan));
    list.append(item);
  });
  const talk = ticket.pesan.map((m) =>
    el("p", `${m.dari === "dinas" ? "Dinas PU" : "Pelapor"}: ${m.isi}`, `pesan ${m.dari}`));
  $("status").replaceChildren(head, steps, list, ...talk);
  shown = ticket.kode;
  $("pengaduan").hidden = !signedIn;
}

async function mine() {
  const response = await fetch("/api/saya");
  const me = response.ok ? await response.json() : null;
  signedIn = Boolean(me);
  $("pengaduan").hidden = !signedIn || !shown;
  $("akun").hidden = Boolean(me);
  $("buat").hidden = !me;
  $("milik").hidden = !me;
  $("keluar").hidden = !me;
  if (!me) return $("daftar").replaceChildren();
  $("keluar").textContent = `Keluar (${me.nama})`;
  const reports = await (await fetch("/api/laporan-saya")).json();
  if (!reports.length) return $("daftar").replaceChildren(el("p", "Belum ada laporan dari akun ini."));
  $("daftar").replaceChildren(...reports.map((r) => {
    const row = el("button", undefined, "baris");
    const text = el("span", r.ruas);
    text.append(el("small", r.kode));
    row.append(text, badge(r.status));
    row.onclick = () => {
      $("cek").kode.value = r.kode;
      check(r.kode);
      $("cek").scrollIntoView({ behavior: "smooth" });
    };
    return row;
  }));
}

$("lapor").onsubmit = async (event) => {
  event.preventDefault();
  const form = event.target;
  const button = form.querySelector("button");
  button.disabled = true;
  $("hasil").textContent = "Mengirim…";
  const response = await fetch("/api/lapor", { method: "POST", body: new FormData(form) });
  button.disabled = false;
  if (!response.ok) return ($("hasil").textContent = await reason(response));
  const { kode } = await response.json();
  $("hasil").replaceChildren(el("span", "Laporan diterima. Simpan kode tiket ini:"), el("div", kode, "kode"));
  form.reset();
  $("cek").kode.value = kode;
  check(kode);
  mine();
};

$("cek").onsubmit = (event) => {
  event.preventDefault();
  check(event.target.kode.value);
};

$("form-akun").onsubmit = async (event) => {
  event.preventDefault();
  const form = event.target;
  const body = new FormData(form);
  if (mode === "daftar") {
    const created = await fetch("/api/daftar", { method: "POST", body });
    if (!created.ok) return ($("pesan-akun").textContent = await reason(created));
  }
  const response = await fetch("/api/masuk", { method: "POST", body });
  $("pesan-akun").textContent = response.ok ? "" : await reason(response);
  if (response.ok) form.reset();
  mine();
};

let mode = "masuk";
document.querySelectorAll(".tab button").forEach((tab) => {
  tab.onclick = () => {
    mode = tab.dataset.mode;
    document.querySelectorAll(".tab button").forEach((t) => t.setAttribute("aria-pressed", t === tab));
    $("kirim-akun").textContent = mode === "daftar" ? "Buat akun" : "Masuk";
    $("form-akun").sandi.autocomplete = mode === "daftar" ? "new-password" : "current-password";
    $("bantuan").hidden = mode !== "daftar";
    $("pesan-akun").textContent = "";
  };
});

$("keluar").onclick = async () => {
  await fetch("/api/keluar", { method: "POST" });
  shown = "";
  $("status").replaceChildren();
  $("pengaduan").hidden = true;
  mine();
};

$("pengaduan").onsubmit = async (event) => {
  event.preventDefault();
  const form = event.target;
  const url = `/api/tiket/${encodeURIComponent(shown)}/pesan`;
  const response = await fetch(url, { method: "POST", body: new FormData(form) });
  $("pesan-pengaduan").textContent = response.ok ? "Pengaduan terkirim." : await reason(response);
  if (!response.ok) return;
  form.reset();
  check(shown);
};

mine();
