const { gunler, iller } = VERI;
const SINIR = 15; // Dünya Sağlık Örgütü'nün günlük PM2.5 sınırı
const ARALIK = [[5, "5 ve altı"], [10, "5 – 10"], [15, "10 – 15"], [25, "15 – 25, sınırın üstü"], [50, "25 – 50"], [Infinity, "50 üstü"]];
const $ = (id) => document.getElementById(id);
const sayi = (v) => v.toLocaleString("tr-TR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const gunAdi = (g, yil) => new Date(g + "T12:00").toLocaleDateString("tr-TR", { day: "numeric", month: "long", ...(yil && { year: "numeric" }) });
const renkNo = (v) => ARALIK.findIndex(([ust]) => v <= ust);
let gun = gunler.length - 1, secili = iller.find((i) => i.plaka === 23), sayac = null;

function svg(ad, ozellik = {}, ata) {
  const e = document.createElementNS("http://www.w3.org/2000/svg", ad);
  for (const [k, v] of Object.entries(ozellik)) e.setAttribute(k, v);
  return ata ? ata.appendChild(e) : e;
}
function yaz(ad, metin, ata) { const e = document.createElement(ad); e.textContent = metin; return ata.appendChild(e); }

function kutuGoster(olay, deger, aciklama) {
  $("kutu").replaceChildren(); yaz("b", deger, $("kutu")); yaz("span", "  " + aciklama, $("kutu"));
  $("kutu").hidden = false;
  const k = $("kutu").getBoundingClientRect();
  $("kutu").style.left = Math.max(8, Math.min(innerWidth - k.width - 8, olay.clientX - k.width / 2)) + "px";
  $("kutu").style.top = Math.max(8, olay.clientY - k.height - 14) + "px";
}
const kutuGizle = () => { $("kutu").hidden = true; };

// --- Bir kez kurulan parçalar ---
const en = Math.max(...iller.map((i) => i.x)) + 30, boy = Math.max(...iller.map((i) => i.y)) + 25;
$("harita").setAttribute("viewBox", `0 0 ${en} ${boy}`);
for (const il of iller) {
  il.g = svg("g", { transform: `translate(${il.x} ${il.y})` }, $("harita"));
  il.daire = svg("circle", { r: 14.5 }, il.g);
  il.yazi = svg("text", { dy: 4.2 }, il.g); il.yazi.textContent = il.plaka;
  il.g.addEventListener("click", () => sec(il));
  il.g.addEventListener("pointermove", (o) => kutuGoster(o, il.pm25[gun] === null ? "veri yok" : sayi(il.pm25[gun]), il.il));
  il.g.addEventListener("pointerleave", kutuGizle);
}
yaz("li", "İnce toz (PM2.5), µg/m³", $("aciklama"));
ARALIK.forEach(([, ad], n) => { const li = yaz("li", "", $("aciklama")); yaz("i", "", li).style.background = `var(--b${n})`; li.append(ad); });
for (const il of [...iller].sort((a, b) => a.il.localeCompare(b.il, "tr"))) yaz("option", il.il, $("secim")).value = il.plaka;
$("gun").max = gunler.length - 1;

// --- Gün değişince ---
function gunGoster(yeni) {
  gun = yeni; $("gun").value = gun;
  $("tarih").textContent = gunAdi(gunler[gun], true); $("gun").setAttribute("aria-valuetext", gunAdi(gunler[gun]));
  const dolu = iller.filter((i) => i.pm25[gun] !== null), asan = dolu.filter((i) => i.pm25[gun] > SINIR).length;
  $("baslik").textContent = asan ? `${gunAdi(gunler[gun])}: ${asan} ilde hava kirliliği sınırı aştı` : `${gunAdi(gunler[gun])}: hiçbir ilde hava kirliliği sınırı aşmadı`;
  for (const il of iller) {
    const n = il.pm25[gun] === null ? null : renkNo(il.pm25[gun]);
    il.daire.style.fill = n === null ? "var(--cizgi)" : `var(--b${n})`; il.yazi.style.fill = n === null ? "var(--soluk)" : `var(--y${n})`;
  }
  $("satirlar").replaceChildren();
  dolu.sort((a, b) => b.pm25[gun] - a.pm25[gun]).forEach((il, n) => {
    const tr = yaz("tr", "", $("satirlar")); tr.classList.toggle("secili", il === secili); tr.addEventListener("click", () => sec(il));
    yaz("td", n + 1, tr); const td = yaz("td", "", tr); yaz("i", "", td).style.background = `var(--b${renkNo(il.pm25[gun])})`; td.append(il.il);
    yaz("td", sayi(il.pm25[gun]), tr);
  });
  cizgiCiz();
}

// --- İl değişince ---
function sec(il) {
  secili = il; $("secim").value = il.plaka;
  for (const i of iller) i.g.classList.toggle("secili", i === il);
  $("harita").append(il.g); // seçili daire üstte kalsın
  [...$("satirlar").children].forEach((tr) => tr.classList.toggle("secili", tr.children[1].textContent === il.il));
  $("ozet").textContent = `${il.toplam} günün ${il.asilan} tanesinde sınır aşıldı. Art arda en uzun kirli dönem: ${il.seri} gün. Ortalama: ${sayi(il.ortalama)} µg/m³.`;
  cizgiCiz();
}

function cizgiCiz() {
  const s = $("cizgi"), w = s.clientWidth, h = 240, sol = 34, alt = 24, ust = 10;
  s.replaceChildren(); s.setAttribute("viewBox", `0 0 ${w} ${h}`); s.setAttribute("aria-label", `${secili.il}: günlük PM2.5 değerleri`);
  const tepe = Math.max(30, Math.ceil(Math.max(...secili.pm25) / 10) * 10), adim = tepe > 60 ? 20 : 10;
  const X = (i) => sol + (i / (gunler.length - 1)) * (w - sol - 8), Y = (v) => ust + (1 - v / tepe) * (h - ust - alt);
  for (let v = 0; v <= tepe; v += adim) {
    svg("line", { x1: sol, x2: w - 8, y1: Y(v), y2: Y(v), stroke: "var(--cizgi)" }, s);
    svg("text", { x: sol - 8, y: Y(v) + 4, "text-anchor": "end" }, s).textContent = v;
  }
  gunler.forEach((g, i) => { if (g.endsWith("-01")) svg("text", { x: X(i), y: h - 4 }, s).textContent = new Date(g + "T12:00").toLocaleDateString("tr-TR", { month: "long" }); });
  svg("line", { x1: sol, x2: w - 8, y1: Y(SINIR), y2: Y(SINIR), stroke: "var(--b5)", "stroke-width": 1.5, "stroke-dasharray": "5 4" }, s);
  let yol = "", kalem = "M";
  secili.pm25.forEach((v, i) => { if (v === null) { kalem = "M"; return; } yol += `${kalem}${X(i).toFixed(1)} ${Y(v).toFixed(1)}`; kalem = "L"; });
  svg("path", { d: yol, fill: "none", stroke: "var(--vurgu)", "stroke-width": 2, "stroke-linejoin": "round" }, s);
  const etiket = svg("text", { x: sol + 4, y: Y(SINIR) - 6, style: "fill:var(--yazi);paint-order:stroke;stroke:var(--zemin);stroke-width:4px" }, s);
  etiket.textContent = "sınır 15";
  const imlec = svg("line", { y1: ust, y2: h - alt, stroke: "var(--soluk)" }, s), nokta = svg("circle", { r: 5, fill: "var(--vurgu)", stroke: "var(--zemin)", "stroke-width": 2 }, s);
  const isaretle = (i) => { const v = secili.pm25[i]; imlec.setAttribute("x1", X(i)); imlec.setAttribute("x2", X(i)); nokta.setAttribute("cx", X(i)); nokta.setAttribute("cy", Y(v ?? 0)); };
  isaretle(gun);
  s.onpointermove = (o) => {
    const k = s.getBoundingClientRect(), i = Math.max(0, Math.min(gunler.length - 1, Math.round(((o.clientX - k.left - sol) / (w - sol - 8)) * (gunler.length - 1))));
    isaretle(i); if (secili.pm25[i] !== null) kutuGoster(o, sayi(secili.pm25[i]), gunAdi(gunler[i]));
  };
  s.onpointerleave = () => { isaretle(gun); kutuGizle(); };
}

function durdur() { clearInterval(sayac); sayac = null; $("oynat").textContent = "Oynat"; }
$("oynat").addEventListener("click", () => {
  if (sayac) return durdur();
  if (gun === gunler.length - 1) gunGoster(0);
  $("oynat").textContent = "Durdur";
  sayac = setInterval(() => (gun < gunler.length - 1 ? gunGoster(gun + 1) : durdur()), 180);
});
$("gun").addEventListener("input", () => { durdur(); gunGoster(Number($("gun").value)); });
$("secim").addEventListener("change", () => sec(iller.find((i) => i.plaka === Number($("secim").value))));
addEventListener("resize", cizgiCiz);
gunGoster(gun); sec(secili);
