// Motion for the landing page. Without JavaScript the page is simply static.
const $$ = (sel) => [...document.querySelectorAll(sel)];
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;

// Split headings into words so each can rise from its own clipped line.
const splitWords = (heading) => {
  let index = 0;
  const walk = (node) => {
    for (const child of [...node.childNodes]) {
      if (child.nodeType !== Node.TEXT_NODE) { walk(child); continue; }
      const parts = child.textContent.split(/(\s+)/).map((part) => {
        if (!part.trim()) return part && " ";
        const word = document.createElement("span");
        const inner = document.createElement("span");
        word.className = "w";
        inner.style.setProperty("--i", index++);
        inner.textContent = part;
        word.append(inner);
        return word;
      });
      child.replaceWith(...parts);
    }
  };
  walk(heading);
};
if (!calm) $$("h1, h2").forEach((h) => {
  // Section headings are flex rows, so their words stay inside one item.
  if (h.tagName === "H2") {
    const text = document.createElement("span");
    text.append(...h.childNodes);
    h.append(text);
  }
  splitWords(h);
});

$$(".card svg *, .why li svg *").forEach((shape) => shape.setAttribute("pathLength", "1"));

// Siblings enter one after another.
$$(".grid, .why ul, .cta .wrap, .hero > .wrap").forEach((group) =>
  [...group.children].filter((el) => !/^H[12]$/.test(el.tagName)).forEach((el, i) => {
    el.classList.add("up");
    el.style.setProperty("--i", group.matches(".hero > .wrap") ? i + 4 : i);
  }));

// Enter when scrolled into view; reset below the fold so scrolling back replays it.
const entrance = new IntersectionObserver((entries) => {
  for (const { target, isIntersecting, boundingClientRect: r } of entries) {
    if (isIntersecting) target.classList.add("in");
    else if (r.top > innerHeight) target.classList.remove("in");
  }
}, { threshold: 0.15 });
// Two frames let the starting state paint first.
requestAnimationFrame(() => requestAnimationFrame(() =>
  $$("h1, h2, .up, .photo").forEach((el) => entrance.observe(el))));

// Hero: mark both potholes once the headline is in.
setTimeout(() => $$(".hero .box").forEach((b) => b.classList.add("on")), calm ? 0 : 1100);

// Solid navbar after the top, and a slower-moving hero photo.
const nav = document.querySelector(".nav");
const hero = document.querySelector(".hero");
const pic = document.querySelector(".hero__pic");
const copy = document.querySelector(".hero > .wrap");
let queued = false;
const onScroll = () => {
  queued = false;
  nav.classList.toggle("solid", scrollY > 40);
  if (calm || scrollY > hero.offsetHeight) return;
  pic.style.transform = `translateY(${scrollY * 0.25}px)`;
  copy.style.opacity = Math.max(0, 1 - scrollY / (hero.offsetHeight * 0.75));
};
addEventListener("scroll", () => {
  if (!queued) { queued = true; requestAnimationFrame(onScroll); }
}, { passive: true });
onScroll();

// Underline the section being read.
const links = $$(".nav nav a");
const reading = new IntersectionObserver((entries) => {
  for (const e of entries) {
    const link = links.find((a) => a.hash === "#" + e.target.id);
    if (link) link.classList.toggle("here", e.isIntersecting);
  }
}, { rootMargin: "-45% 0px -50% 0px" });
$$("section[id]").forEach((s) => reading.observe(s));
