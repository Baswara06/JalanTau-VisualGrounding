// Shared by the sign-in, dashboard, and account pages. All data goes in through textContent.
const $ = (id) => document.getElementById(id);
let me = null;
const SOURCES = ["Survei", "Dokumentasi internal", "Laporan warga"];
// Keeps the photos out of a file or folder selection.
const imagesFrom = (files) => [...files].filter((f) => /\.(jpe?g|png|webp)$/i.test(f.name));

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
async function api(path, method = "GET", data) {
  const body = data instanceof FormData ? data : data && new URLSearchParams(data);
  const response = await fetch(`/api/${path}`, { method, body }).catch(() => null);
  if (!response) throw new Error("Server tidak bisa dihubungi.");
  if (response.status === 401 && path !== "masuk") location.href = "/masuk";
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

function makeMap(id) {
  const made = L.map(id, { preferCanvas: true, scrollWheelZoom: false }).setView([-6.9733, 107.6303], 12);
  const street = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: "© kontributor OpenStreetMap",
  }).addTo(made);
  const satellite = L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", {
    maxZoom: 19,
    attribution: "Citra © Esri, Maxar, Earthstar Geographics",
  });
  L.control.layers({ Jalan: street, Satelit: satellite }, null, { collapsed: false }).addTo(made);
  new ResizeObserver(() => made.invalidateSize()).observe($(id));
  return made;
}

// Opens the exact point in Google Maps.
function mapsLink(lat, lon, text = "Buka di Google Maps") {
  const link = el("a", text, "tautan");
  link.href = `https://www.google.com/maps/search/?api=1&query=${lat.toFixed(6)},${lon.toFixed(6)}`;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  return link;
}

// The signed-in account, or a redirect to the sign-in page. Also fills the account menu.
async function signedIn() {
  const response = await fetch("/api/saya");
  if (!response.ok) return (location.href = "/masuk");
  me = await response.json();
  if (!$("menu-akun")) return me; // the review page has no site header
  $("menu-akun").hidden = false;
  $("nama-akun").textContent = me.nama;
  document.querySelectorAll(".avatar").forEach((a) => (a.textContent = me.nama[0].toUpperCase()));
  return me;
}

if ($("menu-akun")) {
  // Close the account menu after a click anywhere else.
  addEventListener("click", ({ target }) => {
    if (!target.closest("#menu-akun summary")) $("menu-akun").open = false;
  });
  addEventListener("keydown", ({ key }) => key === "Escape" && ($("menu-akun").open = false));
  $("keluar").onclick = async () => {
    await api("keluar", "POST");
    location.href = "/masuk";
  };
}
