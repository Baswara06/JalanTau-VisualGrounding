// New project in three steps: data, photos, location. Nothing is saved until the last button.
// With ?proyek=ID the project exists already, so the wizard starts at the photos.
const steps = [...document.querySelectorAll("#form-baru fieldset")];
const form = $("form-baru");
const existing = Number(new URLSearchParams(location.search).get("proyek")) || null;
const first = existing ? 1 : 0;
let step = first;
let photos = []; // { file, url, gps: from EXIF, manual: chosen on the map }
let chosen = null; // the untagged photo being placed; null means all of them
let reading = Promise.resolve();
let map = null;
let markers = null;
let busy = false;

const where = (p) => p.gps || p.manual;
const untagged = () => photos.filter((p) => !p.gps);

function show(next) {
  step = next;
  steps.forEach((set, i) => (set.hidden = i !== step));
  document.querySelectorAll(".langkah li").forEach((li, i) => {
    li.classList.toggle("aktif", i === step);
    li.classList.toggle("lewat", i < step);
  });
  $("kembali").hidden = step <= first;
  label();
  if (step !== 2) return;
  form.wilayah.value ||= form.daerah.value;
  if (window.L) {
    if (!map) {
      map = makeMap("peta-baru");
      map.on("click", ({ latlng }) => place(latlng.lat, latlng.lng));
    }
    map.invalidateSize();
  } else $("peta-baru").textContent = "Peta butuh koneksi internet. Isi lintang dan bujur secara manual.";
  review(true);
}

function label() {
  $("lanjut").textContent = step < 2 ? "Lanjut"
    : existing ? `Unggah ${photos.length} foto`
    : photos.length ? `Buat proyek dan unggah ${photos.length} foto` : "Buat proyek tanpa foto";
}

/* ---------- Step 2: photos ---------- */
// The file name over the photo, with a pin when it has a location: white from the geotag, yellow by hand.
function thumbnail(p) {
  const box = el("figure", undefined, "petik");
  const image = el("img");
  image.src = p.url;
  image.alt = "";
  image.loading = "lazy";
  box.append(image, el("figcaption", p.file.name));
  const at = where(p);
  const text = !at ? "Belum ada lokasi"
    : `${p.gps ? "Geotag GPS" : "Diisi manual"}: ${at.lat.toFixed(6)}, ${at.lon.toFixed(6)}`;
  box.title = `${p.file.name}\n${text}`;
  if (at) {
    const pin = el("span", undefined, p.gps ? "pin" : "pin pin--manual");
    pin.setAttribute("role", "img");
    pin.setAttribute("aria-label", text);
    box.append(pin);
  }
  return box;
}

function listPhotos(skipped = 0) {
  const size = photos.reduce((total, p) => total + p.file.size, 0) / 1024 / 1024;
  const tagged = photos.length - untagged().length;
  $("jumlah").textContent = photos.length
    ? `${photos.length} foto (${size.toFixed(1)} MB), ${tagged === photos.length ? "semua" : tagged} punya geotag GPS.${skipped ? ` ${skipped} berkas bukan foto dilewati.` : ""}`
    : "Belum ada foto dipilih.";
  $("petik").replaceChildren(...photos.map((p) => thumbnail(p)));
  $("kosongkan").hidden = !photos.length;
  label();
}

function add(files) {
  if (busy) return;
  reading = reading.then(async () => {
    const known = new Set(photos.map((p) => `${p.file.name}:${p.file.size}`));
    const images = imagesFrom(files);
    $("jumlah").textContent = "Membaca geotag…";
    for (const file of images.filter((f) => !known.has(`${f.name}:${f.size}`))) {
      photos.push({ file, url: URL.createObjectURL(file), gps: await gpsOf(file), manual: null });
    }
    listPhotos(files.length - images.length);
  });
}
["pilih-foto", "pilih-folder"].forEach((id) => {
  $(id).onchange = () => {
    add([...$(id).files]);
    $(id).value = "";
  };
});
$("kosongkan").onclick = () => {
  photos.forEach((p) => URL.revokeObjectURL(p.url));
  photos = [];
  chosen = null;
  listPhotos();
};

// A dropped folder arrives as a directory entry, which has to be walked.
async function walk(entry) {
  if (entry.isFile) return [await new Promise((done, fail) => entry.file(done, fail))];
  const reader = entry.createReader();
  const found = [];
  for (;;) {
    const batch = await new Promise((done, fail) => reader.readEntries(done, fail));
    if (!batch.length) return found;
    for (const child of batch) found.push(...(await walk(child)));
  }
}
const zone = $("jatuh");
zone.ondragover = (event) => {
  event.preventDefault();
  zone.classList.add("atas");
};
zone.ondragleave = () => zone.classList.remove("atas");
zone.ondrop = async (event) => {
  event.preventDefault();
  zone.classList.remove("atas");
  const entries = [...event.dataTransfer.items].map((item) => item.webkitGetAsEntry()).filter(Boolean);
  add((await Promise.all(entries.map(walk))).flat());
};
// A file dropped beside the box must not replace the page.
["dragover", "drop"].forEach((type) => addEventListener(type, (event) => event.preventDefault()));

/* ---------- Step 3: location ---------- */
// Redraws the points and the list of photos that still need one by hand.
function review(fit) {
  const located = photos.filter(where);
  const manual = untagged();
  $("manual").hidden = !manual.length;
  $("tanpa-gps").replaceChildren(...manual.map((p) => {
    const pick = button("", () => {
      chosen = chosen === p ? null : p;
      review();
    }, "pilih");
    pick.setAttribute("aria-pressed", String(chosen === p));
    pick.append(thumbnail(p));
    return pick;
  }));
  $("sasaran").textContent = chosen ? `Titik berikutnya dipakai untuk ${chosen.file.name}.`
    : "Titik berikutnya dipakai untuk semua foto tanpa geotag. Klik satu foto untuk mengatur sendiri.";
  if (!map) return;
  markers?.remove();
  markers = L.featureGroup(located.map((p) => L.circleMarker([where(p).lat, where(p).lon], {
    radius: 9, weight: 2, color: "#fff", fillOpacity: 0.95, fillColor: p.gps ? "#1f4fa3" : "#f4b400",
  }).bindPopup(el("div", p.file.name)))).addTo(map);
  if (fit && located.length) map.fitBounds(markers.getBounds(), { padding: [40, 40], maxZoom: 16 });
}

function place(lat, lon) {
  if (busy) return;
  (chosen ? [chosen] : untagged()).forEach((p) => (p.manual = { lat, lon }));
  form.lintang.value = lat.toFixed(6);
  form.bujur.value = lon.toFixed(6);
  review();
}

$("pakai").onclick = () => {
  const { lintang, bujur } = form;
  if (!lintang.value || !bujur.value || !lintang.checkValidity() || !bujur.checkValidity()) {
    return ($("sasaran").textContent = "Isi lintang (-11.5 sampai 6.5) dan bujur (94.5 sampai 141.5).");
  }
  place(Number(lintang.value), Number(bujur.value));
  map?.setView([Number(lintang.value), Number(bujur.value)], 16);
};
$("gps").onclick = () => {
  $("sasaran").textContent = "Membaca GPS…";
  navigator.geolocation.getCurrentPosition(({ coords }) => {
    place(coords.latitude, coords.longitude);
    map?.setView([coords.latitude, coords.longitude], 16);
  }, () => ($("sasaran").textContent = "GPS tidak bisa dibaca. Izinkan akses lokasi atau ketuk peta."), { enableHighAccuracy: true, timeout: 10000 });
};

/* ---------- Save ---------- */
async function create() {
  const fields = Object.fromEntries(new FormData(form));
  const project = existing ? { id: existing } : await api("proyek", "POST", { nama: fields.nama, daerah: fields.daerah });
  const open = photos.length ? `/review?proyek=${project.id}` : `/dashboard#/proyek/${project.id}`;
  const failed = [];
  $("maju").hidden = !photos.length;
  $("maju").max = photos.length;
  for (const [index, p] of photos.entries()) {
    $("maju").value = index;
    $("status").textContent = `Menganalisis foto ${index + 1} dari ${photos.length}…`;
    const data = new FormData();
    // The photo is named after its file, which is how the field crew knows it.
    const road = p.file.name.replace(/\.[^.]+$/, "").slice(0, 100) || "Foto";
    Object.entries({ proyek: project.id, wilayah: fields.wilayah, ruas: road, sumber: fields.sumber }).forEach(([k, v]) => data.set(k, v));
    data.set("foto", p.file);
    try {
      // The server reads the geotag itself; a point is sent only for photos it found none in.
      const result = await api("laporan", "POST", data);
      const point = where(p);
      if (!result.berlokasi && point) {
        await api(`laporan/${result.id}/data`, "POST", { wilayah: fields.wilayah, ruas: road, lintang: point.lat.toFixed(6), bujur: point.lon.toFixed(6) });
      }
    } catch (error) {
      failed.push(`${p.file.name}: ${error.message}`);
    }
  }
  busy = false;
  if (!failed.length) return (location.href = open);
  $("maju").hidden = true;
  $("status").textContent = `${photos.length - failed.length} dari ${photos.length} foto tersimpan.`;
  $("gagal").replaceChildren(...failed.map((text) => el("li", text)));
  const link = el("a", "Lanjut ke review", "btn");
  link.href = open;
  document.querySelector(".wizard__kaki").replaceChildren(link);
}

form.onsubmit = async (event) => {
  event.preventDefault();
  // Latitude and longitude are checked by their own button.
  const invalid = [...steps[step].querySelectorAll("input[required]")].find((input) => !input.checkValidity());
  if (invalid) return invalid.reportValidity();
  $("status").textContent = "";
  if (step < 2) {
    await reading;
    if (existing && !photos.length) return ($("status").textContent = "Pilih minimal satu foto dulu.");
    return show(step + 1);
  }
  busy = true;
  $("lanjut").disabled = $("kembali").disabled = true;
  try {
    await create();
  } catch (error) {
    // Only creating the project can fail here, for example a name already in use.
    busy = false;
    $("lanjut").disabled = $("kembali").disabled = false;
    $("status").textContent = error.message;
  }
};
$("kembali").onclick = () => show(step - 1);
addEventListener("beforeunload", (event) => busy && event.preventDefault());

options(form.sumber, SOURCES);
signedIn().then(async () => {
  if (existing) {
    const project = (await api("proyek")).find((p) => p.id === existing);
    if (!project) return (location.href = "/dashboard");
    form.nama.value = project.nama;
    form.daerah.value = project.daerah;
    document.title = `JalanTau — Tambah foto ke ${project.nama}`;
    document.querySelector(".judul h1").textContent = "Tambah foto";
    const back = document.querySelector(".judul .balik");
    back.textContent = `← ${project.nama}`;
    back.href = `/dashboard#/proyek/${existing}`;
    document.querySelector(".langkah li small").textContent = project.nama;
  }
  $("wizard").hidden = false;
  show(first);
});
