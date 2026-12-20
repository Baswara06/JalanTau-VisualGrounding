signedIn().then((user) => {
  if (!user) return;
  $("info").hidden = false;
  api("sehat").then((data) => ($("model").textContent = data.model)).catch(() => {});
  // The table of contents marks the section being read.
  const links = [...document.querySelectorAll(".daftar-isi a")];
  const seen = new IntersectionObserver((entries) => {
    entries.filter((e) => e.isIntersecting).forEach((e) => {
      links.forEach((a) => (a.hash === `#${e.target.id}` ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current")));
    });
  }, { rootMargin: "-20% 0px -70% 0px" });
  document.querySelectorAll(".bab").forEach((section) => seen.observe(section));
});
