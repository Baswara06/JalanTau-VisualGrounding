// A short tour for a new account: it highlights the parts of the dashboard that matter most.
const STEPS = [
  { target: ".nav .baru", title: "Mulai dari Proyek baru",
    text: "Buat proyek, lalu unggah foto jalan atau satu folder sekaligus. Lokasi dibaca dari GPS di foto, dan yang tanpa GPS bisa ditandai di peta." },
  { target: '.tab-nav a[href="/app/"]', title: "Uji cepat",
    text: "Mau mencoba dulu? Unggah satu foto, tulis kalimat seperti “lubang paling kiri”, dan lihat kotaknya. Hasilnya tidak disimpan." },
  { target: ".angka-baris", title: "Ringkasan proyekmu",
    text: "Di sini terlihat berapa foto yang belum ditinjau dan berapa lubang berat. Proyek yang paling perlu perhatian tampil lebih dulu di bawahnya." },
  { target: "#menu-akun summary", title: "Akun dan Info aplikasi",
    text: "Buka Info aplikasi untuk melihat cara skor dihitung, model yang dipakai, hasil evaluasi, dan batasannya. Panduan ini juga bisa dibuka lagi dari menu ini." },
  { title: "Alurnya",
    text: "Proyek baru, lalu Review: tulis kalimat di kolom “Tunjuk kerusakan” untuk menyorot satu kerusakan, beri catatan, dan tandai hasilnya. Terakhir buka Laporan: halaman A4 berisi peta, urutan prioritas, dan link Google Maps untuk tim perbaikan." },
];

function startTour() {
  const steps = STEPS.filter((s) => !s.target || document.querySelector(s.target)?.getClientRects().length);
  if (!steps.length || document.getElementById("tur")) return;
  let index = 0;
  const spot = el("div", undefined, "tur-sorot");
  const card = el("div", undefined, "tur-kartu");
  card.id = "tur";
  card.setAttribute("role", "dialog");
  card.setAttribute("aria-live", "polite");
  card.setAttribute("aria-labelledby", "tur-judul");
  const title = el("h2");
  title.id = "tur-judul";
  const text = el("p");
  const count = el("span", undefined, "ket");
  const skip = button("Lewati", () => end(), "btn btn--garis btn--sm");
  const back = button("Kembali", () => go(index - 1), "btn btn--garis btn--sm");
  const next = button("Lanjut", () => (index === steps.length - 1 ? end() : go(index + 1)), "btn btn--sm");
  const row = el("div", undefined, "tur-baris");
  row.append(count, skip, back, next);
  card.append(title, text, row);
  document.body.append(spot, card);

  function place() {
    const target = steps[index].target && document.querySelector(steps[index].target);
    const pad = 6;
    if (target) {
      const r = target.getBoundingClientRect();
      Object.assign(spot.style, { display: "block", left: `${r.left - pad}px`, top: `${r.top - pad}px`, width: `${r.width + 2 * pad}px`, height: `${r.height + 2 * pad}px` });
      const room = innerHeight - r.bottom;
      const top = room > card.offsetHeight + 24 ? r.bottom + 14 : Math.max(12, r.top - card.offsetHeight - 14);
      card.style.top = `${top}px`;
      card.style.left = `${Math.min(Math.max(12, r.left), innerWidth - card.offsetWidth - 12)}px`;
    } else {
      // no target: the dim layer covers everything and the card sits in the middle
      Object.assign(spot.style, { display: "block", left: "50%", top: "50%", width: "0", height: "0" });
      card.style.top = `${Math.max(12, (innerHeight - card.offsetHeight) / 2)}px`;
      card.style.left = `${Math.max(12, (innerWidth - card.offsetWidth) / 2)}px`;
    }
  }
  function go(to) {
    index = to;
    const step = steps[index];
    title.textContent = step.title;
    text.textContent = step.text;
    count.textContent = `${index + 1} dari ${steps.length}`;
    back.hidden = index === 0;
    next.textContent = index === steps.length - 1 ? "Selesai" : "Lanjut";
    skip.hidden = index === steps.length - 1;
    const target = step.target && document.querySelector(step.target);
    target?.scrollIntoView({ block: "center", behavior: "instant" });
    place();
    next.focus();
  }
  function end() {
    removeEventListener("resize", place);
    removeEventListener("keydown", keys);
    spot.remove();
    card.remove();
  }
  const keys = (event) => {
    if (event.key === "Escape") end();
    if (event.key === "ArrowRight" && index < steps.length - 1) go(index + 1);
    if (event.key === "ArrowLeft" && index > 0) go(index - 1);
  };
  addEventListener("resize", place);
  addEventListener("keydown", keys);
  go(0);
}

// Shown once, right after the account was made; the account menu opens it again.
function offerTour() {
  const menu = document.querySelector(".akun-menu__isi");
  if (menu && !document.getElementById("buka-tur")) {
    const again = button("Panduan singkat", () => {
      $("menu-akun").open = false;
      startTour();
    }, "");
    again.id = "buka-tur";
    menu.querySelector("#keluar").before(again);
  }
  if (localStorage.getItem("jalantau_tur") === "baru") {
    localStorage.removeItem("jalantau_tur");
    startTour();
  }
}
