// Replays site/data.json, which record.py makes by updating two real folders on disk.
const $ = (id) => document.getElementById(id);
const { runs, contents } = await (await fetch(new URL("data.json", import.meta.url))).json();
const DAYS = { normal: "A normal day", stop: "The connection drops", link: "A dead link", key: "A key left in the code", colleague: "A colleague got there first", price: "A wrong price went live" };
const still = matchMedia("(prefers-reduced-motion:reduce)");
const WIDTH = 460, HEIGHT = 330, STEP = 720;

let run = runs[0], at = 0, timer = 0;

// Draws the site exactly as the visitor's files would: old page, new styles, missing pictures and all.
function draw(box, files) {
  const root = box.shadowRoot ?? box.attachShadow({ mode: "open" });
  const page = new DOMParser().parseFromString(contents[files["index.html"]], "text/html");
  page.querySelectorAll("img").forEach((img) => {
    const file = files[img.getAttribute("src")];
    img.src = file ? `data:image/svg+xml,${encodeURIComponent(contents[file])}` : "data:,";
  });
  page.querySelectorAll("a").forEach((a) => a.removeAttribute("href"));
  const css = (contents[files["style.css"]] ?? "").replace(/(^|\n)body\{/, "$1.body{").replace(/\n\*\{/, "\n.body *{");
  root.innerHTML = `<style>:host{all:initial}.body{width:${WIDTH}px;height:${HEIGHT}px!important;overflow:hidden;transform-origin:0 0;background:#fff;font:16px/1.3 "Times New Roman",serif}</style><style>${css}</style><div class="body">${page.body.innerHTML}</div>`;
  const fit = () => (root.querySelector(".body").style.transform = `scale(${box.clientWidth / WIDTH})`);
  fit();
  box.sizes?.disconnect();
  box.sizes = new ResizeObserver(fit);
  box.sizes.observe(box);
}

function side(id, steps) {
  const el = $(id);
  const step = steps[at];
  const before = steps[at - 1];
  const glass = el.querySelector(".glass");
  const key = JSON.stringify(step.files);
  const frame = el.querySelector(".frame");
  frame.querySelectorAll(".next").forEach((n) => n.remove());
  if (glass.dataset.key !== key) {
    // One switch: the new site slides in as a single pane. Copying over: files change where they stand.
    if (step.release && before?.release && before.release !== step.release && glass.dataset.key === JSON.stringify(before.files) && !still.matches) {
      const next = document.createElement("div");
      next.className = "next";
      frame.append(next);
      draw(next, step.files);
      next.onanimationend = () => { draw(glass, step.files); glass.dataset.key = key; next.remove(); };
    } else {
      draw(glass, step.files);
      glass.dataset.key = key;
    }
  }
  frame.classList.toggle("hurt", Boolean(step.trouble));
  frame.setAttribute("role", "img");
  frame.setAttribute("aria-label", step.trouble ? `The shop, broken: ${step.trouble}` : "The shop, whole");
  el.querySelector(".say").textContent = step.trouble && !step.say.includes(step.trouble) ? `${step.say}. ${step.trouble}.`.replace("..", ".") : `${step.say}${/[.!?]$/.test(step.say) ? "" : "."}`;
  const seen = steps.slice(0, at + 1);
  const hurt = seen.filter((s) => s.trouble).length;
  el.querySelector(".count").textContent = `${hurt} of ${seen.length} visitor${seen.length > 1 ? "s" : ""} had a problem`;
  el.querySelector(".visitors").innerHTML = steps.map((s, i) => `<li class="${i > at ? "" : s.trouble ? "no" : "ok"}${i === at ? " now" : ""}"></li>`).join("");
  const bench = el.querySelector(".bench");
  if (bench) {
    bench.classList.toggle("on", step.built.length > 0);
    bench.classList.toggle("sealed", step.say.startsWith("Checked and sealed"));
    bench.innerHTML = Array.from({ length: 9 }, (_, i) => `<i${i < step.built.length ? ' class="in"' : ""}></i>`).join("");
  }
}

function show() {
  side("plain", run.plain);
  side("safe", run.safe);
  $("time").max = run.plain.length - 1;
  $("time").value = at;
  $("clock").textContent = `Step ${at + 1} of ${run.plain.length}`;
  $("days").querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.id === run.id));
}

const last = () => at >= run.plain.length - 1;
function play(on = true) {
  clearInterval(timer);
  timer = 0;
  if (on) {
    if (last()) { at = 0; show(); }
    timer = setInterval(() => { at++; show(); if (last()) play(false); }, STEP);
  }
  $("play").textContent = on ? "Pause" : last() ? "Play again" : "Play";
}
$("play").onclick = () => play(!timer);
$("time").oninput = () => { play(false); at = +$("time").value; show(); $("play").textContent = last() ? "Play again" : "Play"; };
$("days").append(...runs.map((r) => {
  const b = document.createElement("button");
  b.type = "button";
  b.dataset.id = r.id;
  b.textContent = DAYS[r.id];
  b.onclick = () => { run = r; at = 0; show(); play(); };
  return b;
}));
show();
// Start when the shops can be seen, and hold still for people who asked for less motion.
if (still.matches) play(false);
else new IntersectionObserver(([e], watch) => { if (e.isIntersecting) { watch.disconnect(); play(); } }, { threshold: 0.3 }).observe($("plain"));
