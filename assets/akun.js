signedIn().then(() => {
  $("nama-profil").textContent = me.nama;
  $("profil").hidden = false;
});
submit("form-sandi", "pesan-sandi", async (data) => {
  await api("sandi", "POST", data);
  location.href = "/masuk";
});
