// reenvo — Smart Hygiene: isometric cutaway of the cup washer / steriliser
import { writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
const SK = "/root/.claude/skills/synced/cebf7620-5860-4b0e-8a40-37d58cd49c84_c2aa37f1-1cbe-41f8-be55-a097dd23d180/anatomy";
const k = await import(SK + "/kit/iso-kit.mjs");
const G = await import(SK + "/kit/lathe.mjs");
const { kitScript } = await import(SK + "/scripts/inline-kit.mjs");

const HERE = dirname(fileURLToPath(import.meta.url));
const theme = process.argv.includes("--light") ? "light" : "dark";
const W = 1100, H = 640;

// ───────────── world (1 unit ≈ 1 px of the real thing, z up) ─────────────
const LX = 430, LY = 150;
const Z_DECK = 52, Z_RAIL = 100, Z_LID = 224;
const YC = 75;
const XS = [88, 140, 192, 244, 296, 348];     // load · wash · rinse · UV-C · dry · unload
const PITCH = 52;
const CUP_H = 46, R_BASE = 15, R_RIM = 21.5;
const WHEEL_Z = 160, POCKET = [14, 60];
const STACK_Z = 240, NEST = 12, STACK_MAX = 6;
const TIP_UP = 136, TIP_DN = 94, ROD_FROM = 80;
const rWall = (z) => R_BASE + (R_RIM - R_BASE) * (Z_RAIL + CUP_H - z) / CUP_H;   // outer radius of an inverted cup at height z

const P = k.fitProjection(
  [...k.boxCorners({ x: 0, y: 0, w: LX, d: LY }, 0, Z_LID + 12), [XS[5], YC, STACK_Z + NEST * STACK_MAX + CUP_H + 10], [XS[0], YC, 312]],
  W, H, { pad: 22, azimuth: 72, elevation: 26 });
const at = (p) => k.iso(p, P);
const S = (paths, style) => k.solidSvg(paths, style);
const L = (d, style) => k.lineSvg(d, style);
const D = (pts, style) => k.dotsSvg(pts, style);
const seg = (a, b) => k.segment ? k.segment(a, b, P) : `M${at(a).map((v) => v.toFixed(1)).join(" ")}L${at(b).map((v) => v.toFixed(1)).join(" ")}`;
const box = (x, y, z, w, d, h, tone = "mid", r = 1.5, steps = 3, bevel = 0.4, extra = {}) =>
  S(k.slabOf({ x, y, w, d, r }, z, h, P, steps, bevel), { tone, ...extra });
const cyl = (x, y, r, z, h, tone = "mid", steps = 20, extra = {}) => S(k.cylinder(x, y, r, z, h, P, steps), { tone, ...extra });
const FY = (x, z, y0 = 0) => G.frameOf([x, y0, z], [0, 1, 0], [1, 0, 0], [0, 0, 1]);   // axis along y
const FZ = (x, y, z = 0) => G.frameOf([x, y, z], [0, 0, 1], [1, 0, 0], [0, 1, 0]);     // axis along z
const f1 = (v) => v.toFixed(1);

// ───────────── glass cup (a real glass: shaded but see-through) ─────────────
const cupMeridian = [[0, R_BASE], [CUP_H, R_RIM]];
function glass(base, axis) {
  const F = G.frameAlong(base, axis);
  const paths = G.solidOf(cupMeridian, F, P, { steps: 40 });
  const shades = paths.shades.map((d, i) => (d ? `<path class="iso-shade" data-shade="${i}" d="${d}"/>` : "")).join("");
  return `<g class="rv-glass">${shades}<path class="iso-top" d="${paths.top}"/>` +
    L(G.circleOf(F, CUP_H, R_RIM, P, 40), { tone: "mid" }) + L(G.circleOf(F, CUP_H, R_RIM - 1.2, P, 40), { tone: "faint" }) +
    L(G.circleOf(F, 0, R_BASE - 2.4, P, 28), { tone: "faint" }) +
    `<path class="iso-line iso-edge" data-tone="hi" d="${paths.outline}"/></g>`;
}
const CUP_UP = glass([0, 0, 0], [0, 0, 1]);
const CUP_DN = glass([0, 0, CUP_H], [0, 0, -1]);
const FRAMES = 13;
const wheelCup = (cx, f, dirOf) => {
  const d = dirOf((f / (FRAMES - 1)) * Math.PI);
  return glass([cx + POCKET[0] * d[0], YC, WHEEL_Z + POCKET[0] * d[2]], d);
};
const IN_FRAMES = Array.from({ length: FRAMES }, (_, f) => wheelCup(XS[0], f, (t) => [-Math.sin(t), 0, Math.cos(t)]));
const OUT_FRAMES = Array.from({ length: FRAMES }, (_, f) => wheelCup(XS[5], f, (t) => [Math.sin(t), 0, -Math.cos(t)]));

// ───────────── turning wheel: face pattern in the plane y = const ─────────────
function planeY(cx, cz, y) {
  const o = at([cx, y, cz]), ex = at([cx + 1, y, cz]), ez = at([cx, y, cz + 1]);
  return [ex[0] - o[0], ex[1] - o[1], ez[0] - o[0], ez[1] - o[1], o[0], o[1]].map((v) => +v.toFixed(4));
}
const poly = (pts, cls = "rv-part") => `<path class="${cls}" d="M${pts.map((p) => p.join(" ")).join("L")}Z"/>`;
const circ = (r, cls = "rv-ring", cx = 0, cy = 0) => `<circle class="${cls}" cx="${cx}" cy="${cy}" r="${r}"/>`;
function wheelFace() {
  const out = [];
  for (const sg of [1, -1]) {
    out.push(poly([[-4.5, sg * 10], [4.5, sg * 10], [4.5, sg * 63], [-4.5, sg * 63]].map(([u, v]) => [u, v])));       // radial slat
    out.push(poly([[-26, sg * 20], [26, sg * 20], [26, sg * 24.5], [-26, sg * 24.5]]));                                // base clip
    out.push(poly([[-26, sg * 50], [26, sg * 50], [26, sg * 54.5], [-26, sg * 54.5]]));                                // rim clip
    out.push(`<path class="rv-rule" d="M0 ${sg * 14}V${sg * 59}"/>`);
  }
  out.push(circ(12, "rv-part"), circ(7.5), circ(2, "rv-ring"));
  for (let i = 0; i < 3; i++) out.push(circ(0.7, "rv-dot", 9.4 * Math.cos(i * 2.094), 9.4 * Math.sin(i * 2.094)));
  return out.join("");
}

// ───────────── shell ─────────────
const PLAN = { x: 0, y: 0, w: LX, d: LY, r: 12 };
function shell() {
  const out = [`<path class="iso-halo" d="${k.haloOf(PLAN, 0, 6, P)}"/>`];
  const feet = k.corners(PLAN, 24).sort((a, b) => k.depthOf([a[0], a[1], 0], P) - k.depthOf([b[0], b[1], 0], P));
  for (const [x, y] of feet) out.push(cyl(x, y, 7, 0, 6, "lo", 20));
  out.push(S(k.slabOf(PLAN, 6, Z_DECK - 6, P, 8, 1.2), { tone: "hi" }));
  out.push(L(k.planOutline(k.insetPlan(PLAN, 4), Z_DECK, P, 8), { tone: "faint" }));
  // drain grill in the deck beneath the stations
  const deck = { x: 112, y: 34, w: 258, d: 82, r: 5 };
  out.push(S(k.slabOf(deck, Z_DECK, 0.5, P, 4), { tone: "lo", flat: true, crease: "none" }));
  for (let i = 0; i < 18; i++) out.push(L(k.lineOnTop([deck.x + 7 + i * 14.2, deck.y + 6], [deck.x + 7 + i * 14.2, deck.y + deck.d - 6], Z_DECK + 0.5, P), { tone: "lo" }));
  out.push(L(k.planOutline(k.insetPlan(deck, 3), Z_DECK + 0.5, P, 4), { tone: "faint" }));
  // engraving on the front face
  out.push(k.faceTextSvg(k.sideMatrix([26, LY], Z_DECK - 13, P, "left"), "reenvo", { size: 14, tone: "hi" }));
  out.push(k.faceTextSvg(k.sideMatrix([26, LY], Z_DECK - 24, P, "left"), "Smart Hygiene", { size: 5.2, tone: "mid" }));
  out.push(k.faceTextSvg(k.sideMatrix([150, LY], Z_DECK - 20, P, "left"), "LEFT · USED", { size: 5, tone: "mid" }));
  out.push(k.faceTextSvg(k.sideMatrix([258, LY], Z_DECK - 20, P, "left"), "INTERNAL WASH CYCLE", { size: 5, tone: "mid", anchor: "middle" }));
  out.push(k.faceTextSvg(k.sideMatrix([404, LY], Z_DECK - 20, P, "left"), "RIGHT · FRESH", { size: 5, tone: "mid", anchor: "end" }));
  out.push(L(seg([200, LY, Z_DECK - 28], [214, LY, Z_DECK - 28]), { tone: "lo" }));
  // back wall and left wall: cut away, only their inner faces matter
  out.push(box(0, 0, Z_DECK, LX, 8, Z_LID - Z_DECK, "hi", 2, 3, 0.6));
  out.push(box(0, 8, Z_DECK, 8, LY - 8, Z_LID - Z_DECK, "hi", 2, 3, 0.6));
  for (const x of [58, 214, 322]) out.push(L(seg([x, 8, Z_DECK + 3], [x, 8, Z_LID - 3]), { tone: "faint" }));
  for (const y of [54, 100]) out.push(L(seg([8, y, Z_DECK + 3], [8, y, Z_LID - 3]), { tone: "faint" }));
  const screws = [];
  for (const x of [14, 100, 196, 292, 388, 418]) for (const z of [Z_DECK + 8, Z_LID - 8]) screws.push(at([x, 8, z]));
  for (const y of [18, 140]) for (const z of [Z_DECK + 8, Z_LID - 8]) screws.push(at([8, y, z]));
  out.push(D(screws, { size: 0.5 }));
  // top beam on the back wall
  out.push(box(0, 0, Z_LID, LX, 18, 12, "hi", 3, 3, 0.6));
  out.push(L(k.lineOnTop([6, 9], [LX - 6, 9], Z_LID + 12, P), { tone: "faint" }));
  out.push(D([14, 130, 258, 380, 418].map((x) => at([x, 4.5, Z_LID + 12])), { size: 0.45 }));
  return out.join("");
}

// control display on the left wall
function display() {
  const out = [];
  const pts = [[8.2, 22, 150], [8.2, 80, 150], [8.2, 80, 202], [8.2, 22, 202]].map(at);
  out.push(`<path class="rv-screen" d="M${pts.map((p) => f1(p[0]) + " " + f1(p[1])).join("L")}Z"/>`);
  out.push(L(`M${pts.map((p) => f1(p[0]) + " " + f1(p[1])).join("L")}Z`, { tone: "mid" }));
  for (const [i, w] of [[0, 40], [1, 24], [2, 32], [3, 14]]) out.push(`<path class="rv-bar" data-bar="${i}" d="${seg([8.2, 28, 192 - i * 9], [8.2, 28 + w, 192 - i * 9])}"/>`);
  out.push(D([at([8.2, 74, 156])], { size: 0.9, tone: "lit" }));
  return out.join("");
}

// back-wall equipment: nozzle risers, UV bar, fan + HEPA
function backEquipment() {
  const out = [];
  for (const i of [1, 2]) {
    const x = XS[i];
    out.push(cyl(x, 16, 3, Z_DECK, 98, "mid", 16));
    out.push(box(x - 8, 11, Z_DECK, 16, 10, 5, "mid", 2));
    for (const z of [112, 124, 136]) out.push(box(x - 2.2, 18, z - 2.2, 4.4, 4.5, 4.4, "hi", 1, 2, 0));
    out.push(D([at([x, 16, 150])], { size: 0.5 }));
  }
  // S4: UV-C LED bar on the wall
  const x4 = XS[3];
  out.push(box(x4 - 12, 8, 104, 24, 6, 42, "mid", 3, 3, 0.5));
  out.push(`<g data-fx-static="uv">` + [112, 122, 132, 142].map((z) => L(seg([x4 - 8, 14.2, z - 2], [x4 + 8, 14.2, z - 2]), { tone: "lit", className: "rv-uvline" })).join("") + `</g>`);
  // S5: dry — HEPA box and fan
  const x5 = XS[4];
  out.push(box(x5 - 22, 8, 164, 44, 12, 46, "mid", 3, 3, 0.5));
  for (let i = 0; i < 9; i++) out.push(L(seg([x5 - 18 + i * 4.5, 20.1, 168], [x5 - 18 + i * 4.5, 20.1, 206]), { tone: "faint" }));
  out.push(D([at([x5 - 19, 20.1, 168]), at([x5 + 19, 20.1, 168]), at([x5 - 19, 20.1, 206]), at([x5 + 19, 20.1, 206])], { size: 0.45 }));
  const FZy = FY(x5, 122);
  out.push(S(G.disc(8, 17, 21, FZy, P), { tone: "mid" }));
  out.push(L(G.circleOf(FZy, 17, 17, P, 40), { tone: "lo" }));
  out.push(`<g data-fan transform="matrix(${planeY(x5, 122, 17.3).join(" ")})">` +
    [0, 1, 2, 3, 4].map((i) => `<path class="rv-blade" transform="rotate(${i * 72})" d="M0 0C4 -4 12 -5 15 -11C9 -13 2 -9 0 0Z"/>`).join("") + circ(3.2, "rv-part") + `</g>`);
  out.push(box(x5 + 24, 8, 112, 8, 7, 22, "mid", 1.5));      // heater element duct
  return out.join("");
}

// the two flip wheels
function wheelBack(cx, tag) {
  const out = [];
  out.push(`<path class="iso-halo" d="${k.haloOf({ x: cx - 30, y: 44, w: 60, d: 8, r: 3 }, WHEEL_Z - 30, 1, P)}" style="opacity:.25"/>`);
  out.push(S(G.disc(8, 40, 8, FY(cx, WHEEL_Z), P), { tone: "mid" }));                       // shaft boss
  out.push(S(G.disc(40, 44, 12, FY(cx, WHEEL_Z), P), { tone: "mid" }));
  out.push(S(G.disc(44, 52, 32, FY(cx, WHEEL_Z), P), { tone: "hi" }));                      // back plate
  out.push(L(G.circleOf(FY(cx, WHEEL_Z), 52, 28, P, 56), { tone: "faint" }));
  out.push(D(G.dotsOf(FY(cx, WHEEL_Z), 52, 24.5, 8, P, { all: true }), { size: 0.45 }));
  out.push(`<g data-wheel="${tag}" transform="matrix(${planeY(cx, WHEEL_Z, 52.3).join(" ")})"><g data-spin>${wheelFace()}</g></g>`);
  out.push(S(G.disc(52.3, 60, 6, FY(cx, WHEEL_Z), P), { tone: "mid" }));                    // hub cap
  out.push(L(G.circleOf(FY(cx, WHEEL_Z), 60, 3.4, P, 16), { tone: "lo" }));
  return out.join("");
}
function collar(cx, tall) {
  const out = [];
  const F = FZ(cx, YC);
  // struts back to the beam
  out.push(box(cx - 8, 18, Z_LID, 16, YC - 30 - 18, 8, "hi", 2));
  out.push(S(G.ringBand(Z_LID, Z_LID + 8, 26, 39, F, P), { tone: "hi" }));
  out.push(L(G.circleOf(F, Z_LID + 8, 31, P, 48), { tone: "faint" }));
  return out.join("");
}
function chute() {
  const out = [], F = FZ(XS[0], YC), z0 = Z_LID + 8, z1 = 296;
  out.push(`<g class="rv-glass">` + L(G.silhouetteOf([[z0, 27], [z1, 27]], F, P), { tone: "mid" }) +
    L(G.circleOf(F, z0, 27, P, 48), { tone: "mid" }) + L(G.circleOf(F, z1, 27, P, 48), { tone: "mid" }) + `</g>`);
  out.push(S(G.ringBand(z1, z1 + 5, 22, 31, F, P), { tone: "mid" }));                     // soft-catch iris ring
  out.push(L(G.spokesOf ? G.spokesOf(F, z1 + 5, 22, 29, 10, P) : "", { tone: "faint" }));
  out.push(`<g data-ir>` + L(seg([XS[0] - 27, YC, 252], [XS[0] + 27, YC, 252]), { tone: "red", dotted: true }) + `</g>`);
  out.push(box(XS[0] + 33, YC - 6, Z_LID + 8, 8, 12, 24, "mid", 1.5), box(XS[0] - 41, YC - 6, Z_LID + 8, 8, 12, 24, "mid", 1.5));
  out.push(D([at([XS[0] + 37, YC, 246]), at([XS[0] - 37, YC, 246])], { size: 1, tone: "lit" }));
  return out.join("");
}
function stackColumn() {
  const out = [], cx = XS[5];
  for (const [dx, dy] of [[-27, 0], [14, -23], [14, 23]]) out.push(cyl(cx + dx, YC + dy, 1.6, Z_LID + 8, STACK_Z + NEST * STACK_MAX + CUP_H + 8 - Z_LID - 8, "mid", 10));
  out.push(S(G.ringBand(STACK_Z + NEST * STACK_MAX + CUP_H + 8, STACK_Z + NEST * STACK_MAX + CUP_H + 12, 24, 32, FZ(cx, YC), P), { tone: "mid" }));
  for (const [dx, dy] of [[-27, 0], [14, -23]]) out.push(box(cx + dx - 3, YC + dy - 3, STACK_Z - 6, 6, 6, 5, "hi", 1, 2, 0));   // retention pawls
  return out.join("");
}

// conveyor
function conveyor() {
  const x0 = 56, x1 = 382, out = [];
  out.push(box(40, 56, Z_DECK, 16, 38, 48, "mid", 2));
  out.push(box(x1, 56, Z_DECK, 16, 38, 48, "mid", 2));
  out.push(D([at([48, 94, 96]), at([48, 94, 60]), at([x1 + 8, 94, 96]), at([x1 + 8, 94, 60])], { size: 0.5 }));
  out.push(box(x0, 59, 94, x1 - x0, 7, 6, "mid", 1.2, 2, 0.4));
  out.push(box(x0, 48, Z_RAIL, x1 - x0, 3, 28, "lo", 1, 2, 0.3));                          // back cup guide
  return out.join("");
}
function conveyorFront() {
  const x0 = 56, x1 = 382, out = [];
  out.push(box(x0, 84, 94, x1 - x0, 7, 6, "mid", 1.2, 2, 0.4));
  out.push(box(x0, 99, Z_RAIL, x1 - x0, 3, 7, "lo", 1, 2, 0.3));                           // front guide (low)
  return out.join("");
}
const CHAIN = (() => {
  const x0 = 56, x1 = 382;
  const body = box(x0, 71, 88, x1 - x0, 8, 5, "lo", 1, 2, 0);
  let ticks = "";
  for (let x = x0 + 3.25 - 52; x < x1 + 52; x += 6.5) ticks += L(k.lineOnTop([x, 71.4], [x, 78.6], 93, P), { tone: "faint", free: true }).replace(/class="/, 'class="rv-chainlink ');
  const lugs = [-1, 0, 1, 2, 3, 4, 5].map((i) => box(XS[0] - 26 + PITCH * i, 70.5, 93, 4.5, 9, 15, "hi", 1, 2, 0.3)).join("");
  const hull = (() => {
    const pts = [];
    for (const x of [x0, x1]) for (const y of [56, 94]) for (const z of [80, 118]) pts.push(at([x, y, z]));
    pts.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
    const lo = [], up = [];
    for (const p of pts) { while (lo.length >= 2 && cross(lo[lo.length - 2], lo[lo.length - 1], p) <= 0) lo.pop(); lo.push(p); }
    for (const p of [...pts].reverse()) { while (up.length >= 2 && cross(up[up.length - 2], up[up.length - 1], p) <= 0) up.pop(); up.push(p); }
    return [...lo.slice(0, -1), ...up.slice(0, -1)].map((p) => f1(p[0]) + " " + f1(p[1])).join("L");
  })();
  return { body, ticks, lugs, hull };
})();

// spindle lift bodies (static) — rods are drawn live
function lifts() {
  const out = [];
  for (const i of [1, 2, 3, 4]) {
    const x = XS[i];
    out.push(cyl(x, YC, 11, Z_DECK, 6, "lo", 24), cyl(x, YC, 9, Z_DECK + 6, 22, "mid", 24));
    out.push(L(k.sideArc(x, YC, 9, Z_DECK + 17, P, 18), { tone: "faint" }));
    out.push(cyl(x, YC, 6.5, Z_DECK + 28, 3, "lo", 20));
    // feed pipe from the wall riser
    out.push(box(x - 2, 17, Z_DECK + 6, 4, YC - 17 - 9, 4, "lo", 1, 2, 0));
  }
  return out.join("");
}

// overhead rail with the four heads
function overhead() {
  const out = [];
  const x0 = XS[1] - 22, x1 = XS[4] + 24;
  out.push(box(x0, 14, 204, x1 - x0, 12, 10, "mid", 2, 3, 0.5));
  for (const x of [x0 + 5, x1 - 13]) out.push(box(x, 16, 214, 8, 8, Z_LID - 214, "mid", 1.5));
  out.push(D([at([x0 + 4, 26, 209]), at([x1 - 4, 26, 209])], { size: 0.5 }));
  const heads = [
    { i: 1, tone: "blue", label: "wash" }, { i: 2, tone: "blue", label: "rinse" },
    { i: 3, tone: "lit", label: "uv" }, { i: 4, tone: "red", label: "dry" },
  ];
  for (const h of heads) {
    const x = XS[h.i];
    out.push(box(x - 5, 26, 196, 10, YC - 26 + 4, 7, "mid", 1.5));                                       // arm
    out.push(cyl(x, YC, 3.4, 186, 10, "mid", 14));                                                      // stem
    out.push(box(x - 18, 59, 160, 36, 32, 26, "hi", 3, 3, 0.6));
    out.push(L(k.planOutline(k.insetPlan({ x: x - 18, y: 59, w: 36, d: 32, r: 3 }, 3), 186, P, 3), { tone: "faint" }));
    if (h.label === "uv") {
      for (const dx of [-10, 0, 10]) out.push(L(seg([x + dx, 91, 164], [x + dx, 91, 182]), { tone: "lit", className: "rv-uvline", free: false }));
      out.push(`<rect/>`.replace("<rect/>", ""));
    } else if (h.label === "dry") {
      const c = k.coil(x - 13, x + 13, [96, 173], 3.4, 4, "x", P);
      out.push(L(c.back, { tone: "red" }), L(c.front, { tone: "red" }));
      out.push(D([at([x - 13, 96, 173]), at([x + 13, 96, 173])], { size: 0.8, tone: "red" }));
      out.push(box(x - 16, 90, 164, 4, 8, 3, "lo", 0.8, 2, 0), box(x + 12, 90, 164, 4, 8, 3, "lo", 0.8, 2, 0));
    } else {
      out.push(L(seg([x - 14, 91, 165], [x + 14, 91, 165]), { tone: "blue" }));
      out.push(L(seg([x - 14, 91, 170], [x + 14, 91, 170]), { tone: "blue" }));
      out.push(D([at([x - 14, 91, 165]), at([x + 14, 91, 165])], { size: 0.55, tone: "hi" }));
    }
  }
  return out.join("");
}

// front nozzle posts for the two water stations
function frontPosts() {
  const out = [];
  for (const i of [1, 2]) {
    const x = XS[i];
    out.push(cyl(x, 121, 2.6, Z_DECK, 88, "mid", 14));
    for (const z of [112, 124, 136]) out.push(box(x - 2, 114.6, z - 2, 4, 4.4, 4, "hi", 1, 2, 0));
    out.push(box(x - 7, 116, Z_DECK, 14, 10, 4, "mid", 1.5));
  }
  return out.join("");
}

// ───────────── fx paths (flows are animated dashes; opacity driven by the live script) ─────────────
function fxStation(i, tone) {
  const x = XS[i], out = [];
  // inside: from the spindle head to the wall of the cup
  for (let a = 0; a < 8; a++) {
    const t = a * Math.PI / 4;
    out.push(L(seg([x + 4.5 * Math.cos(t), YC + 4.5 * Math.sin(t), TIP_UP + 2], [x + 16.8 * Math.cos(t), YC + 16.8 * Math.sin(t), 122]), { tone, flow: true }));
  }
  for (const a of [0, 2, 4, 6]) {
    const t = a * Math.PI / 4;
    out.push(L(seg([x + 3 * Math.cos(t), YC + 3 * Math.sin(t), TIP_UP + 5], [x + 8 * Math.cos(t), YC + 8 * Math.sin(t), 143]), { tone, flow: true }));
  }
  return out.join("");
}
function fxOuter(i, tone) {
  const x = XS[i], out = [];
  for (const z of [112, 124, 136]) for (const dx of [-4, 0, 4]) {
    out.push(L(seg([x + dx, 22, z], [x + dx * 0.8, YC - rWall(z) + 0.4, z - 1]), { tone, flow: true }));
    out.push(L(seg([x + dx, 114, z], [x + dx * 0.8, YC + rWall(z) - 0.4, z - 1]), { tone, flow: true }));
  }
  for (const [dx, dy] of [[-9, -9], [9, -9], [-9, 9], [9, 9], [0, 0]]) out.push(L(seg([x + dx, YC + dy, 160], [x + dx, YC + dy, 147.5]), { tone, flow: true }));
  return out.join("");
}
function fxDry(i) {
  const x = XS[i], out = [];
  out.push(fxStation(i, "red"));
  for (const z of [112, 124, 136]) for (const dx of [-6, 0, 6]) out.push(L(seg([x + dx, 20.4, z], [x + dx * 0.8, YC - rWall(z) + 0.4, z - 1]), { tone: "red", flow: true }));
  for (const [dx, dy] of [[-9, -9], [9, -9], [-9, 9], [9, 9], [0, 0]]) out.push(L(seg([x + dx, YC + dy, 160], [x + dx, YC + dy, 147.5]), { tone: "red", flow: true }));
  return out.join("");
}
function fxUV(i) {
  const x = XS[i], out = [];
  for (let a = 0; a < 12; a++) {
    const t = a * Math.PI / 6;
    out.push(L(seg([x + 4.2 * Math.cos(t), YC + 4.2 * Math.sin(t), 124], [x + 17.2 * Math.cos(t), YC + 17.2 * Math.sin(t), 118]), { tone: "lit", className: "rv-uvline" }));
  }
  out.push(L(G.circleOf(FZ(x, YC), 141, 16, P, 28), { tone: "lit", className: "rv-uvline" }));
  out.push(L(G.circleOf(FZ(x, YC), 131, 18, P, 28), { tone: "lit", className: "rv-uvline" }));
  for (const [a, b] of [[-9, -9], [9, -9], [-9, 9], [9, 9]]) out.push(L(seg([x + a, YC + b, 160], [x + a * 1.9, YC + b * 1.9, 120]), { tone: "lit", className: "rv-uvline", dotted: true }));
  return out.join("");
}

// station floor pads (hover highlight)
const pads = XS.map((x, i) => `<path class="rv-pad" data-pad="${i}" d="${k.planOutline({ x: x - 25, y: 42, w: 50, d: 66, r: 8 }, Z_DECK + 0.6, P, 6)}"/>`).join("");

// ───────────── assemble ─────────────
const label =
  "Cutaway of the reenvo Smart Hygiene cup washer. A used cup is dropped into the left chute, flipped mouth down by a turning wheel, carried along a rail by a pusher chain through wash, hot rinse, UV-C and hot-air dry stations where spindles rise into the cup, then flipped upright by a second wheel and pushed up into the stack of fresh cups on the right.";
const L0 = shell() + display() + backEquipment() + wheelBack(XS[0], "in") + wheelBack(XS[5], "out") + conveyor() + pads;
const svg = k.figureSvg({
  width: W, height: H, label,
  body: [
    L0,
    `<g data-layer="deck">${lifts()}<g data-chain><g data-chainlinks>${CHAIN.ticks}</g>${CHAIN.body}</g></g>`,
    `<defs><clipPath id="rv-chain-clip"><path d="M${CHAIN.hull}Z"/></clipPath></defs>`,
    `<g clip-path="url(#rv-chain-clip)"><g data-lugs>${CHAIN.lugs}</g></g>`,
    conveyorFront(),
    `<g data-layer="spindles"></g>`,
    `<g data-layer="cups"><g data-pool></g><g data-wheelcups="in">${IN_FRAMES.map((f) => `<g style="display:none">${f}</g>`).join("")}</g><g data-wheelcups="out">${OUT_FRAMES.map((f) => `<g style="display:none">${f}</g>`).join("")}</g><g data-stack></g><g data-stackold></g></g>`,
    `<g data-layer="rod"></g>`,
    `<g data-fx="1" style="opacity:0">${fxStation(1, "blue")}${fxOuter(1, "blue")}</g>`,
    `<g data-fx="2" style="opacity:0">${fxStation(2, "blue")}${fxOuter(2, "blue")}</g>`,
    `<g data-fx="3" style="opacity:0">${fxUV(3)}</g>`,
    `<g data-fx="4" style="opacity:0">${fxDry(4)}</g>`,
    frontPosts(),
    overhead(),
    stackColumn(),
    collar(XS[0]), collar(XS[5]),
    chute(),
  ],
});

const STATIONS = [
  { name: "Load + flip", note: "IR gate sees the cup, soft-catch iris slows the drop, a turning wheel flips it mouth-down onto the rails." },
  { name: "Wash", note: "A spindle rises inside the cup while fixed jets wash the outside: 60 °C water with dosed food-safe detergent." },
  { name: "Hot rinse", note: "Detergent is rinsed off with 85 °C fresh water, inside and out; the cup drains through the rail gap into the sump." },
  { name: "UV-C", note: "A UV-C LED rod inside and LED bars outside deliver a 40 mJ/cm² dose, the design target for a 4-log kill." },
  { name: "Dry", note: "A HEPA-filtered, resistance-heated 70 °C air knife dries the cup inside and out; the fan feeds it from the back wall." },
  { name: "Flip + lift", note: "A second wheel turns the cup upright, a push rod lifts it into the dispenser column and the pawls hold the stack." },
];
const live = `
const P = ${JSON.stringify(P)};
const XS = ${JSON.stringify(XS)}, YC = ${YC}, PITCH = ${PITCH};
const CUP_UP = ${JSON.stringify(CUP_UP)}, CUP_DN = ${JSON.stringify(CUP_DN)};
const STATIONS = ${JSON.stringify(STATIONS)};
const ROD_FROM = ${ROD_FROM}, TIP_UP = ${TIP_UP}, TIP_DN = ${TIP_DN}, Z_RAIL = ${Z_RAIL};
const STACK_Z = ${STACK_Z}, NEST = ${NEST}, STACK_MAX = ${STACK_MAX};
const T = 5, ADV = 0.26;
const stage = document.querySelector(".iso-stage");
const svg = stage.querySelector("svg");
const $ = (s) => svg.querySelector(s);
const readout = document.querySelector("[data-readout]");
const still = matchMedia("(prefers-reduced-motion: reduce)");
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const ease = (x) => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
const smooth = (x, a, b) => ease((x - a) / (b - a));

// cup pool
const pool = $("[data-pool]");
const slots = [];
for (let i = 0; i < 9; i++) {
  const g = document.createElementNS("http://www.w3.org/2000/svg", "g");
  g.innerHTML = '<g data-up style="display:none">' + CUP_UP + '</g><g data-dn style="display:none">' + CUP_DN + '</g>';
  g.style.display = "none"; pool.appendChild(g);
  slots.push({ g, up: g.children[0], dn: g.children[1], last: "" });
}
const inFrames = [...svg.querySelectorAll('[data-wheelcups="in"]>g')], outFrames = [...svg.querySelectorAll('[data-wheelcups="out"]>g')];
const spinIn = $('[data-wheel="in"] [data-spin]'), spinOut = $('[data-wheel="out"] [data-spin]');
const lugs = $("[data-lugs]"), links = $("[data-chainlinks]");
const fan = $("[data-fan]"), ir = $("[data-ir]");
const fx = [1, 2, 3, 4].map((i) => $('[data-fx="' + i + '"]'));
const spLayer = $('[data-layer="spindles"]'), rodLayer = $('[data-layer="rod"]');
const stackG = $("[data-stack]"), oldG = $("[data-stackold]");
const pads = [...svg.querySelectorAll("[data-pad]")];
const uvStatic = svg.querySelectorAll(".rv-uvline");

// the stack: STACK_MAX upright cups pre-built, shown by count
const stackCups = [];
for (let j = 0; j < STACK_MAX; j++) { const g = document.createElementNS("http://www.w3.org/2000/svg", "g"); g.innerHTML = CUP_UP; stackG.appendChild(g); stackCups.push(g); }
const oldCups = [];
for (let j = 0; j < STACK_MAX; j++) { const g = document.createElementNS("http://www.w3.org/2000/svg", "g"); g.innerHTML = CUP_UP; oldG.appendChild(g); oldCups.push(g); }
const place = (g, x, y, z) => g.setAttribute("transform", translateAlong(P, [x, y, z]));

function cupAt(a, cycleT) {
  // returns { kind, x, z, f }
  if (a < 0) return null;
  if (a < 0.16) { const u = a / 0.16; return { kind: "up", x: XS[0], z: 174 + (320 - 174) * (1 - u * u) }; }
  if (a < 0.5) return { kind: "in", f: Math.round(ease((a - 0.16) / 0.34) * 12) };
  if (a < 1) return { kind: "dn", x: XS[0], z: Z_RAIL };
  const i = Math.min(5, Math.floor(a)), ph = a - i;
  if (a >= 6) return null;
  const x = ph < ADV ? XS[i - 1] + PITCH * ease(ph / ADV) : XS[i];
  if (i < 5) return { kind: "dn", x, z: Z_RAIL };
  if (ph < 0.3) return { kind: "dn", x, z: Z_RAIL };
  if (ph < 0.65) return { kind: "out", f: Math.round(ease((ph - 0.3) / 0.35) * 12) };
  const zn = 174 + 66 * ease((ph - 0.65) / 0.3);
  if (ph < 0.95) return { kind: "up", x: XS[5], z: zn };
  return null;
}
const stackShift = (ph) => NEST * smooth(174 + 66 * ease((ph - 0.65) / 0.3), 228, 240);

let t = ${7.6 * 5}, running = true, visible = false, frame = 0, last = 0, hot = -1;
function draw() {
  const cyc = t / T, n = Math.floor(cyc), ph = cyc - n;
  // chain advance
  const adv = PITCH * ease(ph / ADV);
  lugs.setAttribute("transform", translateAlong(P, [adv, 0, 0]));
  links.setAttribute("transform", translateAlong(P, [adv, 0, 0]));
  // wheels
  const thIn = 180 * (n + ease((ph - 0.16) / 0.34)), thOut = 180 * (n + ease((ph - 0.3) / 0.35));
  spinIn.setAttribute("transform", "rotate(" + thIn.toFixed(2) + ")");
  spinOut.setAttribute("transform", "rotate(" + thOut.toFixed(2) + ")");
  // spindles & fx
  const up = ph < ADV ? 0 : smooth(ph, ADV + 0.02, ADV + 0.14) * (1 - smooth(ph, 0.86, 0.97));
  let sp = "";
  for (const i of [1, 2, 3, 4]) {
    const x = XS[i], tip = TIP_DN + (TIP_UP - TIP_DN) * up;
    sp += solidSvg(cylinder(x, YC, 5.2, ROD_FROM, 8 + (tip - ROD_FROM) * 0.45, P, 18), { tone: "lo", crease: "none" });
    sp += solidSvg(cylinder(x, YC, 3, ROD_FROM + 4, tip - ROD_FROM - 4, P, 16), { tone: "mid", crease: "none" });
    if (i === 3) { sp += solidSvg(cylinder(x, YC, 4.4, tip - 24, 24, P, 16), { tone: "lit", lit: true, crease: "none" }); }
    else if (i === 4) sp += solidSvg(cylinder(x, YC, 6.4, tip, 3.2, P, 18), { tone: "hi" });
    else sp += solidSvg(cylinder(x, YC, 5.4, tip, 4.2, P, 18), { tone: "hi" });
  }
  spLayer.innerHTML = sp;
  const on = smooth(up, 0.8, 1);
  fx.forEach((g, i) => { g.style.opacity = on.toFixed(2); });
  uvStatic.forEach((l) => { l.style.opacity = (0.15 + 0.85 * on).toFixed(2); });
  fan.firstElementChild;
  fan.setAttribute("data-r", "");
  // cups
  slots.forEach((s) => (s.g.style.display = "none"));
  inFrames.forEach((g) => (g.style.display = "none")); outFrames.forEach((g) => (g.style.display = "none"));
  let irOn = 0, rod = "", served = 0, ejecting = null, counts = [0, 0, 0, 0, 0, 0];
  for (let kk = n - 6; kk <= n; kk++) {
    const a = cyc - kk, st = cupAt(a);
    if (a >= 5.95) served++;
    if (!st) continue;
    if (st.kind === "in") { inFrames[st.f].style.display = ""; counts[0]++; continue; }
    if (st.kind === "out") { outFrames[st.f].style.display = ""; counts[5]++; continue; }
    const s = slots[((kk % 9) + 9) % 9];
    s.g.style.display = ""; s.up.style.display = st.kind === "up" ? "" : "none"; s.dn.style.display = st.kind === "dn" ? "" : "none";
    place(s.g, st.x, YC, st.kind === "dn" ? st.z : st.z);
    if (st.kind === "up" && st.x === XS[0]) irOn = st.z < 290 && st.z > 232 ? 1 : 0;
    if (st.kind === "up" && st.x === XS[5]) { ejecting = st; counts[5]++; }
    if (st.kind === "dn") counts[Math.round((st.x - XS[0]) / PITCH)]++;
    if (st.kind === "up" && st.x === XS[0]) counts[0]++;
  }
  ir.style.opacity = irOn ? 1 : 0.35;
  // pusher rod under the cup being lifted
  if (ejecting) rod = solidSvg(cylinder(XS[5], YC, 3.2, 164, Math.max(2, ejecting.z - 164), P, 16), { tone: "lit", lit: true, crease: "none" });
  rodLayer.innerHTML = rod;
  // stack of fresh cups
  const lastKk = Math.floor(cyc - 5.95), m = lastKk >= 0 ? ((lastKk) % STACK_MAX) + 1 : 0;
  const shift = ejecting ? NEST * smooth(ejecting.z, 228, 240) : 0;
  stackCups.forEach((g, j) => { const show = j < m; g.style.display = show ? "" : "none"; if (show) place(g, XS[5], YC, STACK_Z + NEST * j + shift); });
  // a full stack is taken by the user
  const since = cyc - (lastKk + 5.95);
  const taken = lastKk >= STACK_MAX && lastKk % STACK_MAX === 0 && since < 0.5;
  oldCups.forEach((g, j) => { const show = taken; g.style.display = show ? "" : "none"; if (show) place(g, XS[5] + 40 * ease(since / 0.5), YC, STACK_Z + NEST * j + 30 * ease(since / 0.5)); });
  oldG.style.opacity = taken ? (1 - ease(since / 0.5)).toFixed(2) : 1;
  // readout + pads
  pads.forEach((p, i) => { const v = hot === i ? 1 : counts[i] ? 0.28 : 0; p.style.opacity = v; });
  const txt = hot >= 0 ? (hot + 1) + " · " + STATIONS[hot].name + " — " + STATIONS[hot].note : "served " + Math.max(0, lastKk + 1) + " · " + counts.reduce((a, b) => a + b, 0) + " cups inside · " + ["load", "wash 60°C", "rinse 85°C", "UV-C 40 mJ/cm²", "dry 70°C", "flip + lift"].filter((_, i) => counts[i]).join(" · ");
  if (readout.textContent !== txt) readout.textContent = txt;
  document.querySelectorAll("[data-chip]").forEach((c, i) => c.toggleAttribute("data-on", counts[i] > 0 || hot === i));
  fan.parentNode; document.querySelector("[data-fan]").style.transform = "";
  const fanEl = document.querySelector("[data-fan]");
  fanEl.setAttribute("transform", fanEl.getAttribute("transform").replace(/ rotate\\([^)]*\\)/, "") + " rotate(" + ((t * 540) % 360).toFixed(1) + ")");
}
function tick(now) {
  const dt = last ? Math.min((now - last) / 1000, 1 / 20) : 1 / 60; last = now;
  if (running) t += dt;
  draw();
  frame = visible ? requestAnimationFrame(tick) : 0;
}
const run = () => { if (!frame && visible && !still.matches) { last = 0; frame = requestAnimationFrame(tick); } };
new IntersectionObserver((e) => { visible = e[e.length - 1].isIntersecting; if (visible) run(); }, { rootMargin: "120px 0px" }).observe(stage);
const stationAt = (ev) => {
  const box = svg.getBoundingClientRect(), sx = ((ev.clientX - box.left) / box.width) * ${W};
  let best = -1, d = 40;
  XS.forEach((x, i) => { const v = Math.abs(iso([x, YC, Z_RAIL + 20], P)[0] - sx); if (v < d) { d = v; best = i; } });
  return best;
};
stage.addEventListener("pointermove", (e) => { hot = stationAt(e); if (still.matches) draw(); });
stage.addEventListener("pointerleave", () => { hot = -1; if (still.matches) draw(); });
stage.addEventListener("click", () => { running = !running; stage.dataset.paused = running ? "" : "1"; });
stage.addEventListener("keydown", (e) => {
  if (e.key === " " || e.key === "Enter") { e.preventDefault(); running = !running; }
  if (e.key === "ArrowRight") { e.preventDefault(); hot = Math.min(5, hot + 1); if (still.matches) draw(); }
  if (e.key === "ArrowLeft") { e.preventDefault(); hot = Math.max(0, hot < 0 ? 0 : hot - 1); if (still.matches) draw(); }
  if (e.key === "Escape") hot = -1;
});
document.querySelectorAll("[data-chip]").forEach((c, i) => { c.addEventListener("pointerenter", () => { hot = i; }); c.addEventListener("pointerleave", () => { hot = -1; }); });
window.__rv = { seek(v) { t = v; running = false; draw(); }, get t() { return t; } };
draw();
`;

const chips = STATIONS.map((s, i) => `<li data-chip><b>${i + 1}</b><span><strong>${s.name}</strong>${s.note}</span></li>`).join("");
const css = `
.rv-glass .iso-shade{opacity:.34}.rv-glass .iso-top{opacity:.45}
.rv-part{fill:var(--anatomy-face);stroke:var(--anatomy-mid);stroke-width:.6}
.rv-ring{fill:none;stroke:var(--anatomy-mid);stroke-width:.6}
.rv-rule{fill:none;stroke:var(--anatomy-lo);stroke-width:.5}
.rv-dot{fill:var(--anatomy-dot);stroke:none;opacity:.6}
.rv-blade{fill:var(--anatomy-shade-1);stroke:var(--anatomy-mid);stroke-width:.5}
.rv-screen{fill:#101216;stroke:none}.rv-bar{fill:none;stroke:var(--anatomy-green);stroke-width:1.6;stroke-linecap:round}
.rv-pad{fill:none;stroke:var(--anatomy-lit);stroke-width:1.1;opacity:0;transition:opacity .25s}
.rv-uvline{stroke:#9b6bff!important;stroke-width:.9}
.iso[data-theme="light"] .rv-uvline{stroke:#6d3be0!important}
.rv-chainlink{stroke-width:.5}
.rv-steps{list-style:none;margin:14px 0 0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:10px}
.rv-steps li{display:flex;gap:10px;font-size:12.5px;line-height:1.5;color:var(--anatomy-muted);padding:10px 12px;box-shadow:0 0 0 1px var(--anatomy-faint);transition:box-shadow .25s,color .25s}
.rv-steps li b{flex:none;width:22px;height:22px;display:grid;place-items:center;font:600 11px var(--anatomy-mono);color:var(--anatomy-muted);box-shadow:0 0 0 1px var(--anatomy-mid)}
.rv-steps li strong{display:block;color:var(--anatomy-strong);font-weight:600;margin-bottom:2px}
.rv-steps li[data-on]{box-shadow:0 0 0 1px var(--anatomy-hi);color:var(--anatomy-text)}
.rv-steps li[data-on] b{color:var(--anatomy-strong);box-shadow:0 0 0 1px var(--anatomy-hi)}
.iso-stage{cursor:pointer;outline:none}
@media (max-width:560px){.iso-plate-corner[data-corner="hint"]{display:none}.iso-plate-corner[data-corner="readout"]{max-width:100%;left:0;text-align:left;font-size:10px}.iso-plate{padding-bottom:84px}}
.iso-plate-corner[data-corner="readout"]{max-width:60%;text-align:right;white-space:normal;line-height:1.35}
`;
const body = `<style>${css}</style>` + k.plateHtml({
  fig: "Fig 1",
  title: "reenvo · smart hygiene",
  hint: "Hover a station · click to pause",
  readout: "served 2 · 6 cups inside",
  keys: [
    { mark: "lit", label: "Moving core: spindles, push rod and UV-C light" },
    { mark: "blue", label: "Wash and rinse water" },
    { mark: "red", label: "Hot drying air" },
    { mark: "raised", label: "Glass cup (see-through, shaded)" },
  ],
  caption: "Left: used cups are dropped in. Right: fresh, washed, sterilised and dry cups come out. The front wall and lid are cut away; a pusher chain moves the cups mouth-down one station every beat.",
  body: `<div class="iso-stage" tabindex="0" role="img" aria-label="reenvo cup washer, animated cutaway. Space pauses, arrow keys pick a station.">${svg}</div>`,
}) + `<ol class="rv-steps">${chips}</ol>`;

const out = theme === "light" ? "reenvo-light.html" : "reenvo.html";
writeFileSync(join(HERE, out), k.pageHtml({ title: "reenvo — Smart Hygiene", theme, body, script: kitScript() + live, width: 1180 }));
console.log("wrote", out, (JSON.stringify(svg).length / 1024).toFixed(0) + " kB svg");
