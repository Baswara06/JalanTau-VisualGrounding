// Review page: check the model's boxes photo by photo before they count as verified.
const project = Number(new URLSearchParams(location.search).get("proyek"));
const WAITING = "Belum ditinjau";
const LEVELS = ["Tinggi", "Sedang", "Rendah"];
let reports = [];
let current = null;
let zoom = 1;
let map = null;
let pin = null;

const shown = () => reports.filter((r) => !$("belum-saja").checked || r.status === WAITING || r === current);

async function load() {
  if (!(await signedIn())) return;
  const found = (await api("proyek")).find((p) => p.id === project);
  if (!found) return (location.href = "/dashboard");
  $("nama").textContent = found.nama;
  $("balik").href = $("selesai").href = `/dashboard#/proyek/${project}`;
  for (let halaman = 1; ; halaman += 1) {
    const { total, data } = await api(`laporan?${new URLSearchParams({ proyek: project, per: 100, halaman })}`);
    reports.push(...data);
    if (reports.length >= total || !data.length) break;
  }
  if (!reports.length) return (location.href = `/dashboard#/proyek/${project}`);
  $("review").hidden = false;
  select(reports.find((r) => r.status === WAITING) || reports[0]);
}

function progress() {
  const done = reports.filter((r) => r.status !== WAITING).length;
  $("posisi").textContent = `Foto ${reports.indexOf(current) + 1} dari ${reports.length}`;
  $("maju").max = reports.length;
  $("maju").value = done;
  $("sudah").textContent = `${done} direview`;
  $("selesai").hidden = done < reports.length;
}

function thumbs() {
  $("daftar").replaceChildren(...shown().map((r) => {
    const item = button("", () => select(r), "petik-review");
    item.setAttribute("aria-current", String(r === current));
    const image = el("img");
    image.src = `/api/foto/${r.id}`;
    image.alt = "";
    image.loading = "lazy";
    const line = el("span");
    line.append(el("span", r.status === WAITING ? r.tingkat : `✓ ${r.status}`, `lencana ${r.status === WAITING ? r.tingkat : "selesai"}`), el("small", String(r.prioritas)));
    item.append(image, line);
    return item;
  }));
}

function select(report) {
  current = report;
  zoom = 1;
  const image = $("foto");
  $("kotak").replaceChildren();
  image.onload = () => {
    resize();
    $("ukuran").textContent = `${report.ruas} · ${image.naturalWidth} × ${image.naturalHeight} px`;
    $("kotak").replaceChildren(...report.temuan.map((f, i) => {
      const mark = el("div", undefined, "kotak");
      mark.dataset.i = i;
      mark.append(el("b", `${i + 1}`));
      Object.assign(mark.style, {
        left: `${(100 * f.x1) / image.naturalWidth}%`,
        top: `${(100 * f.y1) / image.naturalHeight}%`,
        width: `${(100 * (f.x2 - f.x1)) / image.naturalWidth}%`,
        height: `${(100 * (f.y2 - f.y1)) / image.naturalHeight}%`,
      });
      return mark;
    }));
  };
  image.src = `/api/foto/${report.id}`;
  resize();
  $("skor").textContent = report.prioritas;
  $("tingkat").textContent = report.tingkat;
  $("tingkat").className = `lencana ${report.tingkat}`;
  $("batang").value = report.prioritas;
  $("temuan").replaceChildren(...(report.temuan.length ? report.temuan.map((f, i) => {
    const item = el("li", `${i + 1}. ${f.nama}${f.keparahan ? `, ${f.keparahan.toLowerCase()}` : ""} (keyakinan ${Math.round(100 * f.skor)}%)`);
    item.onmouseenter = () => $("kotak").querySelector(`[data-i="${i}"]`)?.classList.add("sorot");
    item.onmouseleave = () => $("kotak").querySelector(`[data-i="${i}"]`)?.classList.remove("sorot");
    return item;
  }) : [el("li", "Model tidak menemukan kerusakan.")]));
  $("catatan").value = report.riwayat.at(-1)?.keterangan || "";
  $("pesan").textContent = report.status === WAITING ? "" : `Status: ${report.status}`;
  progress();
  thumbs();
  $("daftar").querySelector("[aria-current=true]")?.scrollIntoView({ block: "nearest" });
  location_(report);
  const list = shown();
  $("mundur").disabled = list.indexOf(report) <= 0;
  $("lanjut").disabled = list.indexOf(report) >= list.length - 1;
}

function location_(report) {
  const has = report.lintang !== null;
  $("koordinat").textContent = `${has ? `${report.lintang.toFixed(6)}, ${report.bujur.toFixed(6)}` : "Foto ini belum punya lokasi."} · ${report.wilayah}`;
  $("peta-foto").hidden = !has || !window.L;
  if ($("peta-foto").hidden) return;
  map ??= makeMap("peta-foto");
  map.invalidateSize();
  pin?.remove();
  pin = L.circleMarker([report.lintang, report.bujur], { radius: 8, weight: 2, color: "#fff", fillColor: "#1f4fa3", fillOpacity: 1 }).addTo(map);
  map.setView([report.lintang, report.bujur], 16);
}

// At zoom 1 the whole photo fits the stage.
function resize() {
  const stage = $("bingkai").parentElement;
  const { naturalWidth: w, naturalHeight: h } = $("foto");
  if (!w) return;
  const tall = matchMedia("(min-width: 901px)").matches ? ((stage.clientHeight - 32) * w) / h : Infinity;
  $("bingkai").style.width = `${Math.min(stage.clientWidth - 32, tall) * zoom}px`;
}
addEventListener("resize", resize);
$("perbesar").onclick = () => { zoom = Math.min(4, zoom + 0.5); resize(); };
$("perkecil").onclick = () => { zoom = Math.max(1, zoom - 0.5); resize(); };
document.querySelectorAll("#mode button").forEach((b) => {
  b.onclick = () => {
    document.querySelectorAll("#mode button").forEach((other) => other.setAttribute("aria-pressed", String(other === b)));
    $("kotak").hidden = b.dataset.mode === "asli";
  };
});

function step(by) {
  const list = shown();
  const next = list[list.indexOf(current) + by];
  if (next) select(next);
}
$("mundur").onclick = () => step(-1);
$("lanjut").onclick = () => step(1);
$("belum-saja").onchange = () => select(current);
addEventListener("keydown", (event) => {
  if (event.target.closest("textarea,input")) return;
  if (event.key === "ArrowLeft") step(-1);
  if (event.key === "ArrowRight") step(1);
});

async function mark(status) {
  const report = current;
  const note = $("catatan").value.trim();
  $("verifikasi").disabled = $("tolak").disabled = true;
  try {
    await api(`laporan/${report.id}/status`, "POST", { status, keterangan: note });
    report.status = status;
    report.riwayat.push({ status, keterangan: note });
    const after = [...reports.slice(reports.indexOf(report) + 1), ...reports];
    const next = $("otomatis").checked && after.find((r) => r.status === WAITING);
    select(next || report);
  } catch (error) {
    $("pesan").textContent = error.message;
  }
  $("verifikasi").disabled = $("tolak").disabled = false;
}
$("verifikasi").onclick = () => mark("Diverifikasi");
$("tolak").onclick = () => mark("Ditolak");

load();
