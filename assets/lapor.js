// Citizen page: send a report, then look it up by ticket code. Text is set with textContent only.
const $ = (id) => document.getElementById(id);
const el = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};
const reason = async (response) => {
  const detail = (await response.json().catch(() => ({}))).detail;
  return typeof detail === "string" ? detail : "Permintaan gagal. Coba lagi.";
};

async function check(code) {
  const response = await fetch(`/api/tiket/${encodeURIComponent(code.trim())}`);
  if (!response.ok) return $("status").replaceChildren(el("p", await reason(response)));
  const ticket = await response.json();
  const list = el("ol");
  ticket.riwayat.forEach((h) => {
    const when = h.waktu.replace("T", " ");
    list.append(el("li", `${h.status} (${when}) ${h.keterangan}`));
  });
  $("status").replaceChildren(el("p", `${ticket.ruas}: ${ticket.status}`, "kode"), list);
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
};

$("cek").onsubmit = (event) => {
  event.preventDefault();
  check(event.target.kode.value);
};
