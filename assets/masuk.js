const show = () => {
  const register = location.hash === "#daftar";
  $("form-daftar").hidden = !register;
  $("form-masuk").hidden = register;
};
const enter = () => (location.href = "/dashboard");

submit("form-masuk", "pesan-masuk", async (data) => {
  await api("masuk", "POST", data);
  enter();
});
submit("form-daftar", "pesan-daftar", async (data) => {
  if (data.get("sandi") !== data.get("ulang")) return "Kata sandi tidak sama.";
  data.delete("ulang");
  await api("daftar", "POST", data);
  localStorage.setItem("jalantau_tur", "baru");
  enter();
});
addEventListener("hashchange", show);
show();
fetch("/api/saya").then((r) => r.ok && enter());
setTimeout(() => document.querySelectorAll(".box").forEach((b) => b.classList.add("on")), 400);
