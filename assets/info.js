signedIn().then(async (user) => {
  if (!user) return;
  $("info").hidden = false;
  $("model").textContent = (await api("sehat")).model;
});
