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
const LX = 430, LY = 176, DY = 142;
const Z_DECK = 52, Z_RAIL = 100, Z_LID = 224;
const YC = 95;
const XS = [88, 140, 192, 244, 296, 348];     // load · wash · rinse · UV-C · dry · unload
const PITCH = 52;
const CUP_H = 46, R_BASE = 15, R_RIM = 21.5;
const WHEEL_Z = 160, POCKET = [14, 60];
const STACK_Z = 240, NEST = 12, STACK_MAX = 6;
const TIP_UP = 136, TIP_DN = 95, ROD_FROM = 93;
const rWall = (z) => R_BASE + (R_RIM - R_BASE) * (Z_RAIL + CUP_H - z) / CUP_H;   // outer radius of an inverted cup at height z

const P = k.fitProjection(
  [...k.boxCorners({ x: -4, y: 0, w: LX + 8, d: LY }, 0, Z_LID + 12), [XS[5], YC, STACK_Z + NEST * STACK_MAX + CUP_H + 10], [XS[0], YC, 312]],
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


// ───────────── small helpers for real hardware ─────────────
const hexRing = (x, y, r) => Array.from({ length: 6 }, (_, i) => [x + r * Math.cos(i * Math.PI / 3), y + r * Math.sin(i * Math.PI / 3)]);
const hex = (x, y, r, z, h, tone = "mid") => S(k.extrude(hexRing(x, y, r), z, h, P, {}), { tone });
const path3 = (pts) => "M" + pts.map((p) => at(p).map(f1).join(" ")).join("L");
const hose = (pts, tone = "lo", dots = true) => L(path3(pts), { tone }) + (dots ? D([at(pts[0]), at(pts[pts.length - 1])], { size: 0.8, tone: "hi" }) : "");
const FX = (x0, y, z) => G.frameOf([x0, y, z], [1, 0, 0], [0, 1, 0], [0, 0, 1]);   // axis along x
const byX = (list) => [...list].sort((a, b) => a - b);

// ───────────── cabinet: deck + open service bay ─────────────
const PLAN = { x: 0, y: 0, w: LX, d: LY, r: 12 };
const BAY_Y = 159;
function shell() {
  const out = [`<path class="iso-halo" d="${k.haloOf(PLAN, 0, 6, P)}"/>`];
  const feet = k.corners(PLAN, 24).sort((a, b) => k.depthOf([a[0], a[1], 0], P) - k.depthOf([b[0], b[1], 0], P));
  for (const [x, y] of feet) out.push(cyl(x, y, 7, 0, 6, "lo", 20));
  out.push(S(k.slabOf(PLAN, 6, 4, P, 8, 0.6), { tone: "hi" }));                                   // base pan
  out.push(L(k.planOutline(k.insetPlan(PLAN, 5), 10, P, 8), { tone: "faint" }));
  out.push(box(0, 0, 10, LX, DY, Z_DECK - 10, "hi", 6, 6, 1));                                    // process deck
  out.push(box(0, DY, 10, 100, LY - DY, Z_DECK - 10, "hi", 6, 6, 1));                             // closed left block
  const deck = { x: 112, y: 54, w: 258, d: 82, r: 5 };
  out.push(S(k.slabOf(deck, Z_DECK, 0.5, P, 4), { tone: "lo", flat: true, crease: "none" }));
  for (let i = 0; i < 18; i++) out.push(L(k.lineOnTop([deck.x + 7 + i * 14.2, deck.y + 6], [deck.x + 7 + i * 14.2, deck.y + deck.d - 6], Z_DECK + 0.5, P), { tone: "lo" }));
  out.push(L(k.planOutline(k.insetPlan(deck, 3), Z_DECK + 0.5, P, 4), { tone: "faint" }));
  out.push(D([at([116, 58, Z_DECK + 0.5]), at([366, 58, Z_DECK + 0.5]), at([116, 132, Z_DECK + 0.5]), at([366, 132, Z_DECK + 0.5])], { size: 0.5 }));
  out.push(k.faceTextSvg(k.sideMatrix([16, LY], Z_DECK - 12, P, "left"), "reenvo", { size: 15, tone: "hi" }));
  out.push(k.faceTextSvg(k.sideMatrix([16, LY], Z_DECK - 22, P, "left"), "Smart Hygiene", { size: 5.2, tone: "mid" }));
  // back wall + left wall (inner faces face the viewer), top beam
  out.push(box(0, 0, Z_DECK, LX, 8, Z_LID - Z_DECK, "hi", 2, 3, 0.6));
  out.push(box(0, 8, Z_DECK, 8, DY - 8, Z_LID - Z_DECK, "hi", 2, 3, 0.6));
  for (const x of [58, 214, 322]) out.push(L(seg([x, 8, Z_DECK + 3], [x, 8, Z_LID - 3]), { tone: "faint" }));
  for (const y of [54, 100]) out.push(L(seg([8, y, Z_DECK + 3], [8, y, Z_LID - 3]), { tone: "faint" }));
  const screws = [];
  for (const x of [14, 100, 196, 292, 388, 418]) for (const z of [Z_DECK + 8, Z_LID - 8]) screws.push(at([x, 8, z]));
  for (const y of [18, 130]) for (const z of [Z_DECK + 8, Z_LID - 8]) screws.push(at([8, y, z]));
  out.push(D(screws, { size: 0.5 }));
  out.push(box(0, 0, Z_LID, LX, 18, 12, "hi", 3, 3, 0.6));
  out.push(L(k.lineOnTop([6, 9], [LX - 6, 9], Z_LID + 12, P), { tone: "faint" }));
  out.push(D([14, 130, 258, 380, 418].map((x) => at([x, 4.5, Z_LID + 12])), { size: 0.45 }));
  return out.join("");
}

// service bay below the cut-away front: pumps, valves, heater, PLC
function bay() {
  const y0 = BAY_Y, out = [];
  // detergent bottle + level switch
  out.push(cyl(122, y0, 11, 10, 32, "mid", 24), cyl(122, y0, 5.5, 42, 5, "mid", 16), cyl(122, y0, 6.4, 47, 4, "hi", 16));
  out.push(L(k.sideArc(122, y0, 11, 22, P, 18), { tone: "faint" }), L(k.sideArc(122, y0, 11, 34, P, 18), { tone: "faint" }));
  out.push(L(k.knurl(122, y0, 6.4, 47, 51, 14, P), { tone: "lo" }));
  // peristaltic dosing pump
  out.push(box(138, y0 - 12, 10, 34, 24, 20, "mid", 3, 3, 0.5));
  out.push(cyl(158, y0, 9, 30, 5, "hi", 24), L(k.ring(158, y0, 6, 35, P, 24), { tone: "mid" }));
  out.push(D([at([158, y0, 35]), at([143, y0 - 7, 30]), at([143, y0 + 7, 30])], { size: 0.6 }));
  // inlet solenoid valves on a manifold
  out.push(box(182, y0 - 3, 12, 56, 6, 6, "lo", 2));
  for (const x of [188, 206, 224]) {
    out.push(box(x - 6, y0 - 7, 10, 12, 14, 12, "mid", 2));
    out.push(cyl(x, y0, 5.2, 22, 16, "hi", 18), L(k.ring(x, y0, 3, 38, P, 14), { tone: "lo" }));
    out.push(box(x + 1, y0 - 9, 32, 8, 3, 5, "lo", 1, 2, 0));
  }
  out.push(hex(182, y0, 3.8, 11, 4, "mid"), hex(238, y0, 3.8, 11, 4, "mid"));
  // wash pump: multistage vertical, TEFC motor on top
  out.push(box(244, y0 - 14, 10, 34, 28, 3, "lo", 2));
  out.push(cyl(261, y0, 9, 13, 16, "mid", 24), L(k.sideArc(261, y0, 9, 21, P, 18), { tone: "faint" }));
  out.push(cyl(261, y0, 12, 29, 4, "lo", 24), cyl(261, y0, 13.5, 33, 20, "hi", 28));
  out.push(L(k.knurl(261, y0, 13.5, 33, 53, 30, P, 0.3), { tone: "lo" }));
  out.push(box(272, y0 - 5, 40, 8, 10, 8, "mid", 1.5), cyl(261, y0, 5, 53, 3, "mid", 16));
  // heater tank, horizontal, on saddles
  const T0 = 292, TL = 58, TZ = 26;
  out.push(box(T0 + 6, y0 - 8, 10, 6, 16, 6, "lo", 1.5), box(T0 + TL - 12, y0 - 8, 10, 6, 16, 6, "lo", 1.5));
  const FT = FX(T0, y0, TZ);
  out.push(S(G.disc(0, TL, 16, FT, P), { tone: "hi" }));
  out.push(S(G.disc(-3, 1, 18.5, FT, P), { tone: "mid" }), S(G.disc(TL - 1, TL + 3, 18.5, FT, P), { tone: "mid" }));
  out.push(L(G.circleOf(FT, TL + 3, 13, P, 36), { tone: "faint" }));
  out.push(D(G.dotsOf(FT, TL + 3, 16, 8, P, { all: true }), { size: 0.5 }));
  out.push(L(G.arcOf(FT, 28, 16, P, {}), { tone: "faint" }));
  out.push(cyl(T0 + 36, y0, 2.6, 41, 5, "mid", 12), hex(T0 + 36, y0, 4, 40, 2.4, "mid"));      // PT100 boss
  out.push(box(T0 + 14, y0 - 4, 41, 10, 8, 7, "hi", 1.5), D([at([T0 + 16, y0 - 4.1, 46])], { size: 0.7, tone: "lit" }));   // thermal cut-out
  // drain pump
  out.push(cyl(376, y0, 8, 10, 14, "mid", 20), cyl(376, y0, 6, 24, 14, "hi", 20), L(k.knurl(376, y0, 6, 24, 38, 18, P), { tone: "lo" }));
  // control panel: PSU, PLC, contactors on DIN rail
  out.push(box(390, y0 + 8, 10, 34, 4, 36, "lo", 1, 2, 0));
  const mods = [[392, 14, 32, "mid"], [408, 12, 36, "hi"], [421, 6, 28, "mid"]];
  for (const [x, w, h, tone] of mods) { out.push(box(x, y0 - 12, 14, w, 20, h, tone, 1.5, 2, 0.4)); }
  out.push(D([at([414, y0 - 12, 44]), at([414, y0 - 12, 41]), at([396, y0 - 12, 40]), at([423, y0 - 12, 38])], { size: 0.7, tone: "lit" }));
  for (let i = 0; i < 5; i++) out.push(L(seg([409 + i * 2.2, y0 - 12, 18], [409 + i * 2.2, y0 - 12, 30]), { tone: "faint" }));
  // water lines + wiring
  out.push(hose([[238, y0, 15], [246, y0, 15], [252, y0, 20], [252, y0 + 9, 20]], "blue"));
  out.push(hose([[266, y0 + 9, 22], [276, y0 + 9, 30], [282, y0 + 9, TZ], [T0 - 3, y0 + 9, TZ]], "blue"));
  out.push(hose([[T0 + 50, y0 + 7, TZ + 12], [T0 + 50, y0 + 7, 46], [T0 + 50, DY + 0.3, 46]], "blue"));
  out.push(hose([[122, y0, 52], [122, y0 + 10, 54], [158, y0 + 10, 40], [158, y0 + 10, 34]], "lo"));
  out.push(hose([[168, y0 + 11, 22], [176, y0 + 11, 15], [182, y0 + 4, 15]], "blue"));
  out.push(hose([[376, y0 + 7, 30], [388, y0 + 10, 12], [388, DY + 0.3, 12]], "blue"));
  out.push(hose([[413, y0 - 12, 50], [413, DY + 0.3, 50]], "lo"));
  return out.join("");
}
function bayFront() {
  const out = [];
  out.push(box(100, LY - 4, 10, LX - 100, 4, 16, "hi", 1.5, 3, 0.5));
  out.push(box(LX - 4, DY, 10, 4, LY - DY - 4, 16, "hi", 1.5, 3, 0.5));
  out.push(k.faceTextSvg(k.sideMatrix([116, LY], 14.5, P, "left"), "LEFT · USED", { size: 4.4, tone: "mid" }));
  out.push(k.faceTextSvg(k.sideMatrix([262, LY], 14.5, P, "left"), "INTERNAL WASH CYCLE", { size: 4.4, tone: "mid", anchor: "middle" }));
  out.push(k.faceTextSvg(k.sideMatrix([416, LY], 14.5, P, "left"), "RIGHT · FRESH", { size: 4.4, tone: "mid", anchor: "end" }));
  return out.join("");
}

// control display on the left wall
function display() {
  const out = [];
  const pts = [[8.2, 22, 150], [8.2, 80, 150], [8.2, 80, 202], [8.2, 22, 202]].map(at);
  out.push(`<path class="rv-screen" d="M${pts.map((p) => f1(p[0]) + " " + f1(p[1])).join("L")}Z"/>`);
  out.push(L(`M${pts.map((p) => f1(p[0]) + " " + f1(p[1])).join("L")}Z`, { tone: "mid" }));
  for (const [i, w] of [[0, 40], [1, 24], [2, 32], [3, 14]]) out.push(`<path class="rv-bar" d="${seg([8.2, 28, 192 - i * 9], [8.2, 28 + w, 192 - i * 9])}"/>`);
  out.push(D([at([8.2, 74, 156])], { size: 0.9, tone: "lit" }));
  return out.join("");
}

// ───────────── rear service columns and back-wall equipment ─────────────
const VB_Z = 56;                                    // valve bank height
function backEquipment() {
  const out = [];
  // pneumatic valve bank (4 spindle lifts) on the back wall
  out.push(box(118, 9, VB_Z, 186, 20, 4, "lo", 2, 2, 0));
  for (const i of [1, 2, 3, 4]) {
    const x = XS[i];
    out.push(box(x - 10, 11, VB_Z + 4, 20, 16, 18, "mid", 2));
    out.push(cyl(x, 19, 5.5, VB_Z + 22, 9, "hi", 18), L(k.ring(x, 19, 3.4, VB_Z + 31, P, 14), { tone: "lo" }));
    out.push(D([at([x - 6, 27.1, VB_Z + 12]), at([x + 6, 27.1, VB_Z + 12])], { size: 0.7, tone: "lit" }));
    out.push(hex(x - 6, 28.6, 2.4, VB_Z + 7, 3, "hi"), hex(x + 6, 28.6, 2.4, VB_Z + 14, 3, "hi"));
  }
  out.push(box(372, 9, VB_Z, 36, 20, 4, "lo", 2, 2, 0), box(380, 11, VB_Z + 4, 20, 16, 18, "mid", 2), cyl(390, 19, 5.5, VB_Z + 22, 9, "hi", 18));
  out.push(D([at([384, 27.1, VB_Z + 12]), at([396, 27.1, VB_Z + 12])], { size: 0.7, tone: "lit" }));
  // wash and rinse risers: stainless pipe, tri-clamp ferrules, spray nozzles
  for (const i of [1, 2]) {
    const x = XS[i];
    out.push(cyl(x, 36, 6.4, Z_DECK, 2, "hi", 20), cyl(x, 36, 4.4, Z_DECK + 2, 2, "mid", 18));
    out.push(cyl(x, 36, 3, Z_DECK + 4, 94, "mid", 16));
    out.push(cyl(x, 36, 5.4, 98, 2.4, "hi", 18), cyl(x, 36, 5.4, 101, 2.4, "hi", 18), L(k.sideArc(x, 36, 5.4, 100.2, P, 14), { tone: "lo" }));
    for (const z of [112, 124, 136]) out.push(hex(x, 36 + 2.8, 2.5, z - 2, 0.01, "hi") && box(x - 2.2, 38.4, z - 2.2, 4.4, 4.1, 4.4, "hi", 1, 2, 0));
    out.push(D([at([x, 36, 150])], { size: 0.5 }));
    out.push(hose([[x, 36, 60], [x, YC - 18, 60], [x, YC - 11, 62]], "blue"));
  }
  // S4: UV-C LED column — finned aluminium heat sink and LED board
  const x4 = XS[3];
  out.push(box(x4 - 13, 38, Z_DECK, 26, 12, 94, "mid", 3, 3, 0.5));
  for (let i = 0; i < 8; i++) out.push(L(seg([x4 - 11 + i * 3.1, 50.1, 60], [x4 - 11 + i * 3.1, 50.1, 92]), { tone: "faint" }));
  out.push(box(x4 - 10, 50, 100, 20, 1.4, 42, "lo", 1, 2, 0));
  const leds = [];
  for (let r = 0; r < 4; r++) for (let c = 0; c < 3; c++) leds.push(at([x4 - 6 + c * 6, 51.6, 106 + r * 11]));
  out.push(`<g class="rv-ledglow">` + D(leds, { size: 1.15, tone: "lit" }) + `</g>`);
  out.push(`<g data-uvbar>` + [112, 123, 134, 145].map((z) => L(seg([x4 - 9, 51.8, z - 3], [x4 + 9, 51.8, z - 3]), { tone: "lit", className: "rv-uvline" })).join("") + `</g>`);
  out.push(hose([[x4, 38, 70], [x4, 30, 70], [x4, 30, 60]], "lo"));
  // S5: HEPA box, EC fan, heater duct and the air column
  const x5 = XS[4];
  out.push(box(x5 - 22, 8, 164, 44, 12, 46, "mid", 3, 3, 0.5));
  for (let i = 0; i < 9; i++) out.push(L(seg([x5 - 18 + i * 4.5, 20.1, 168], [x5 - 18 + i * 4.5, 20.1, 206]), { tone: "faint" }));
  out.push(D([at([x5 - 19, 20.1, 168]), at([x5 + 19, 20.1, 168]), at([x5 - 19, 20.1, 206]), at([x5 + 19, 20.1, 206])], { size: 0.45 }));
  out.push(box(x5 - 24, 20, 184, 3, 3, 8, "hi", 1, 2, 0), box(x5 + 21, 20, 184, 3, 3, 8, "hi", 1, 2, 0));
  const FZy = FY(x5, 122);
  out.push(S(G.disc(8, 17, 21, FZy, P), { tone: "mid" }));
  out.push(L(G.circleOf(FZy, 17, 17, P, 40), { tone: "lo" }));
  out.push(`<g data-fan transform="matrix(${planeY(x5, 122, 17.3).join(" ")})">` +
    [0, 1, 2, 3, 4].map((i) => `<path class="rv-blade" transform="rotate(${i * 72})" d="M0 0C4 -4 12 -5 15 -11C9 -13 2 -9 0 0Z"/>`).join("") + circ(3.2, "rv-part") + `</g>`);
  out.push(box(x5 - 13, 38, Z_DECK, 26, 12, 94, "mid", 3, 3, 0.5));
  for (const z of [112, 124, 136]) out.push(box(x5 - 9, 49.8, z - 1.5, 18, 1.2, 3, "lo", 0.8, 2, 0));
  out.push(hose([[x5, 17.3, 122], [x5, 30, 122], [x5, 40, 122]], "red"));
  out.push(box(x5 + 24, 8, 112, 8, 7, 22, "mid", 1.5));
  return out.join("");
}

// ───────────── wheels: geared drive from behind, plate, turning face ─────────────
const PY0 = YC - 31, PY1 = YC - 23;                 // back plate y span
function wheelBack(cx, tag) {
  const out = [], F = FY(cx, WHEEL_Z);
  out.push(box(cx - 23, 8, WHEEL_Z - 23, 46, 4, 46, "hi", 4, 4, 0.5));                           // motor flange on the wall
  out.push(D([[-19, -19], [19, -19], [-19, 19], [19, 19]].map(([a, b]) => at([cx + a, 12.1, WHEEL_Z + b])), { size: 0.55 }));
  out.push(S(G.disc(12, 40, 17, F, P), { tone: "hi" }));                                          // stepper
  out.push(L(G.circleOf(F, 26, 17, P, 40), { tone: "faint" }));
  out.push(S(G.disc(40, PY0, 20, F, P), { tone: "mid" }));                                        // planetary gearbox
  out.push(L(G.arcOf(F, 48, 20, P, {}), { tone: "faint" }));
  out.push(box(cx - 7, 13, WHEEL_Z + 15, 14, 12, 7, "mid", 1.5));                                 // connector
  out.push(hose([[cx, 20, WHEEL_Z + 22], [cx, 20, Z_LID]], "lo"));
  out.push(S(G.disc(PY0, PY1, 32, F, P), { tone: "hi" }));                                        // back plate
  out.push(L(G.circleOf(F, PY1, 28, P, 56), { tone: "faint" }));
  out.push(D(G.dotsOf(F, PY1, 24.5, 8, P, { all: true }), { size: 0.45 }));
  out.push(`<g data-wheel="${tag}" transform="matrix(${planeY(cx, WHEEL_Z, PY1 + 0.3).join(" ")})"><g data-spin>${wheelFace()}</g></g>`);
  out.push(S(G.disc(PY1 + 0.3, PY1 + 8, 6, F, P), { tone: "mid" }));
  out.push(L(G.circleOf(F, PY1 + 8, 3.4, P, 16), { tone: "lo" }));
  return out.join("");
}
function collar(cx) {
  const out = [], F = FZ(cx, YC);
  out.push(box(cx - 8, 18, Z_LID, 16, YC - 39 - 18, 8, "hi", 2));
  out.push(S(G.ringBand(Z_LID, Z_LID + 8, 26, 39, F, P), { tone: "hi" }));
  out.push(L(G.circleOf(F, Z_LID + 8, 31, P, 48), { tone: "faint" }));
  return out.join("");
}
function chute() {
  const out = [], F = FZ(XS[0], YC), z0 = Z_LID + 8, z1 = 296;
  out.push(`<g class="rv-glass">` + L(G.silhouetteOf([[z0, 27], [z1, 27]], F, P), { tone: "mid" }) +
    L(G.circleOf(F, z0, 27, P, 48), { tone: "mid" }) + L(G.circleOf(F, z1, 27, P, 48), { tone: "mid" }) + `</g>`);
  out.push(S(G.ringBand(z1, z1 + 5, 22, 31, F, P), { tone: "mid" }));
  out.push(L(G.spokesOf(F, z1 + 5, 22, 29, 10, P), { tone: "faint" }));
  out.push(`<g data-ir>` + L(seg([XS[0] - 27, YC, 252], [XS[0] + 27, YC, 252]), { tone: "red", dotted: true }) + `</g>`);
  out.push(box(XS[0] + 33, YC - 6, Z_LID + 8, 8, 12, 24, "mid", 1.5), box(XS[0] - 41, YC - 6, Z_LID + 8, 8, 12, 24, "mid", 1.5));
  out.push(D([at([XS[0] + 37, YC, 246]), at([XS[0] - 37, YC, 246])], { size: 1, tone: "lit" }));
  return out.join("");
}
function stackColumn() {
  const out = [], cx = XS[5], top = STACK_Z + NEST * STACK_MAX + CUP_H + 8;
  for (const [dx, dy] of [[-27, 0], [14, -23], [14, 23]]) out.push(cyl(cx + dx, YC + dy, 1.6, Z_LID + 8, top - Z_LID - 8, "mid", 10));
  out.push(S(G.ringBand(top, top + 4, 24, 32, FZ(cx, YC), P), { tone: "mid" }));
  for (const [dx, dy] of [[-27, 0], [14, -23]]) out.push(box(cx + dx - 3, YC + dy - 3, STACK_Z - 6, 6, 6, 5, "hi", 1, 2, 0));
  return out.join("");
}

// ───────────── transfer: rails, guides, walking beam, drive cylinder ─────────────
const BAR_X0 = 63, BAR_X1 = 341, STROKE = PITCH;
function railsStatic() {
  const out = [];
  for (const x of [118, 170, 222, 274, 326]) for (const y of [YC - 12.5, YC + 12.5]) out.push(cyl(x, y, 2.6, Z_DECK, 42, "lo", 12));
  out.push(box(62, YC - 16, 94, 310, 7, 6, "mid", 1.2, 2, 0.4));
  out.push(box(62, YC - 27, Z_RAIL, 310, 3, 28, "lo", 1, 2, 0.3));                                 // back cup guide
  // photo-eyes on the back guide, at load and unload
  for (const i of [0, 5]) { const x = XS[i]; out.push(box(x - 5, YC - 33, 112, 10, 6, 10, "mid", 1.2), D([at([x, YC - 33, 123])], { size: 0.8, tone: "lit" }), hose([[x + 5, YC - 30, 116], [x + 14, YC - 30, 116], [x + 14, 12, 116]], "lo")); }
  return out.join("");
}
function railsFront() {
  const out = [];
  out.push(box(62, YC + 9, 94, 310, 7, 6, "mid", 1.2, 2, 0.4));
  out.push(box(62, YC + 24, Z_RAIL, 310, 3, 7, "lo", 1, 2, 0.3));                                 // front guide (low)
  return out.join("");
}
const BEAM = (() => {
  const bars = box(BAR_X0, YC - 23, 90, BAR_X1 - BAR_X0, 6, 6, "mid", 1.2, 2, 0.4) + box(BAR_X0, YC + 17, 90, BAR_X1 - BAR_X0, 6, 6, "mid", 1.2, 2, 0.4) +
    box(BAR_X1 - 6, YC - 23, 82, 6, 46, 8, "mid", 1.5, 2, 0.4) + D([at([BAR_X1 - 3, YC - 18, 90]), at([BAR_X1 - 3, YC + 18, 90]), at([BAR_X0 + 3, YC - 20, 96]), at([BAR_X0 + 3, YC + 20, 96])], { size: 0.5 });
  let fingers = "";
  for (let i = 0; i < 5; i++) {
    const x = XS[i] - 21;
    fingers += box(x, YC - 23, 96, 4, 9.5, 14, "hi", 1, 2, 0.3) + box(x, YC + 13.5, 96, 4, 9.5, 14, "hi", 1, 2, 0.3);
    fingers += D([at([x + 2, YC - 14, 108]), at([x + 2, YC + 14, 108])], { size: 0.4 });
  }
  return { bars, fingers };
})();
function driveStatic() {
  const out = [], F = FX(394, YC, 86);
  out.push(box(402, YC - 8, Z_DECK, 14, 16, 26, "lo", 2));                                       // foot bracket
  out.push(S(G.disc(0, 34, 7, F, P), { tone: "hi" }));
  out.push(S(G.disc(-3, 1, 8.8, F, P), { tone: "mid" }), S(G.disc(33, 37, 8.8, F, P), { tone: "mid" }));
  out.push(L(G.arcOf(F, 17, 7, P, {}), { tone: "faint" }));
  out.push(box(404, YC - 2, 92.4, 8, 4, 2.4, "lo", 0.8, 2, 0), D([at([408, YC, 95.2])], { size: 0.6, tone: "lit" }));   // reed switch
  out.push(hex(394, YC - 8, 2.2, 82, 2, "hi"));
  out.push(hose([[408, YC - 8.5, 86], [408, 30, 86], [390, 30, VB_Z + 12]], "mid"), hose([[422, YC - 8.5, 86], [422, 32, 86], [396, 30, VB_Z + 18]], "mid"));
  return out.join("");
}

// ───────────── spindle lifts (pneumatic) ─────────────
function lifts() {
  const out = [];
  for (const i of [1, 2, 3, 4]) {
    const x = XS[i];
    out.push(box(x - 12, YC - 12, Z_DECK, 24, 24, 5, "mid", 2));
    out.push(cyl(x, YC, 8.5, Z_DECK + 5, 28, "hi", 24));
    out.push(L(k.sideArc(x, YC, 8.5, Z_DECK + 16, P, 16), { tone: "faint" }), L(k.sideArc(x, YC, 8.5, Z_DECK + 26, P, 16), { tone: "faint" }));
    for (const [a, b] of byDepthPairs()) out.push(cyl(x + a, YC + b, 1.1, Z_DECK + 5, 28, "lo", 10));
    out.push(box(x - 12, YC - 12, Z_DECK + 33, 24, 24, 5, "mid", 2));
    out.push(D([[-9.5, -9.5], [9.5, -9.5], [-9.5, 9.5], [9.5, 9.5]].map(([a, b]) => at([x + a, YC + b, Z_DECK + 38])), { size: 0.5 }));
    out.push(box(x + 8.6, YC - 3, 70, 3.4, 6, 4, "lo", 0.8, 2, 0), D([at([x + 10.3, YC, 74.3])], { size: 0.6, tone: "lit" }));   // reed switch
    out.push(hex(x - 6, YC - 12, 2.2, 52.5, 2, "hi"), hex(x + 6, YC - 12, 2.2, 90, 2, "hi"));
    out.push(cyl(x, YC, 5, Z_DECK + 38, 3, "hi", 18));                                              // rod gland
    // pneumatic tubes to the valve bank
    out.push(hose([[x - 6, YC - 12, 57.4], [x - 6, 28.6, 57.4], [x - 6, 28.6, VB_Z + 9]], "mid"));
    out.push(hose([[x + 6, YC - 12, 90.5], [x + 6, 28.6, 90.5], [x + 6, 28.6, VB_Z + 16]], "mid"));
  }
  return out.join("");
}
const byDepthPairs = () => [[-9.5, -9.5], [9.5, -9.5], [-9.5, 9.5], [9.5, 9.5]].sort((p, q) => k.depthOf([p[0], p[1], 0], P) - k.depthOf([q[0], q[1], 0], P));

// ───────────── overhead rail with the four heads ─────────────
function overhead() {
  const out = [], x0 = XS[1] - 22, x1 = XS[4] + 24;
  out.push(box(x0, 14, 204, x1 - x0, 12, 10, "mid", 2, 3, 0.5));
  for (const x of [x0 + 5, x1 - 13]) out.push(box(x, 16, 214, 8, 8, Z_LID - 214, "mid", 1.5));
  out.push(D([at([x0 + 4, 26, 209]), at([x1 - 4, 26, 209])], { size: 0.5 }));
  const heads = [{ i: 1, k: "wash" }, { i: 2, k: "rinse" }, { i: 3, k: "uv" }, { i: 4, k: "dry" }];
  for (const h of heads) {
    const x = XS[h.i], f = YC + 16;
    out.push(box(x - 5, 26, 196, 10, YC - 26 + 4, 7, "mid", 1.5));
    out.push(cyl(x, YC, 3.4, 186, 10, "mid", 14), hex(x, YC, 4.6, 194, 2, "hi"));
    out.push(box(x - 18, YC - 16, 160, 36, 32, 26, "hi", 3, 3, 0.6));
    out.push(L(k.planOutline(k.insetPlan({ x: x - 18, y: YC - 16, w: 36, d: 32, r: 3 }, 3), 186, P, 3), { tone: "faint" }));
    if (h.k === "uv") {
      for (const dx of [-10, 0, 10]) out.push(L(seg([x + dx, f, 164], [x + dx, f, 182]), { tone: "lit", className: "rv-uvline" }));
    } else if (h.k === "dry") {
      const c = k.coil(x - 13, x + 13, [f + 5, 173], 3.4, 4, "x", P);
      out.push(L(c.back, { tone: "red" }), L(c.front, { tone: "red" }));
      out.push(D([at([x - 13, f + 5, 173]), at([x + 13, f + 5, 173])], { size: 0.8, tone: "red" }));
      out.push(box(x - 16, f - 1, 164, 4, 8, 3, "lo", 0.8, 2, 0), box(x + 12, f - 1, 164, 4, 8, 3, "lo", 0.8, 2, 0));
    } else {
      out.push(L(seg([x - 14, f, 165], [x + 14, f, 165]), { tone: "blue" }), L(seg([x - 14, f, 170], [x + 14, f, 170]), { tone: "blue" }));
      out.push(D([at([x - 14, f, 165]), at([x + 14, f, 165])], { size: 0.55, tone: "hi" }));
    }
  }
  return out.join("");
}
function frontPosts() {
  const out = [];
  for (const i of [1, 2]) {
    const x = XS[i];
    out.push(cyl(x, 122, 2.6, Z_DECK, 88, "mid", 14));
    for (const z of [112, 124, 136]) out.push(box(x - 2, 114.6, z - 2, 4, 4.4, 4, "hi", 1, 2, 0));
    out.push(box(x - 7, 117, Z_DECK, 14, 10, 4, "mid", 1.5), cyl(x, 122, 4.4, Z_DECK + 4, 2, "hi", 16));
  }
  return out.join("");
}

// ───────────── fx ─────────────
const BACK_JET_Y = 43;
function fxStation(i, tone) {
  const x = XS[i], out = [];
  for (let a = 0; a < 8; a++) { const t = a * Math.PI / 4; out.push(L(seg([x + 4.5 * Math.cos(t), YC + 4.5 * Math.sin(t), TIP_UP + 2], [x + 16.8 * Math.cos(t), YC + 16.8 * Math.sin(t), 122]), { tone, flow: true })); }
  for (const a of [0, 2, 4, 6]) { const t = a * Math.PI / 4; out.push(L(seg([x + 3 * Math.cos(t), YC + 3 * Math.sin(t), TIP_UP + 5], [x + 8 * Math.cos(t), YC + 8 * Math.sin(t), 143]), { tone, flow: true })); }
  return out.join("");
}
function fxOuter(i, tone, y0 = BACK_JET_Y) {
  const x = XS[i], out = [];
  for (const z of [112, 124, 136]) for (const dx of [-4, 0, 4]) {
    out.push(L(seg([x + dx, y0, z], [x + dx * 0.8, YC - rWall(z) + 0.4, z - 1]), { tone, flow: true }));
    if (i < 3) out.push(L(seg([x + dx, 114, z], [x + dx * 0.8, YC + rWall(z) - 0.4, z - 1]), { tone, flow: true }));
  }
  for (const [dx, dy] of [[-9, -9], [9, -9], [-9, 9], [9, 9], [0, 0]]) out.push(L(seg([x + dx, YC + dy, 160], [x + dx, YC + dy, 147.5]), { tone, flow: true }));
  return out.join("");
}
function fxUV(i) {
  const x = XS[i], out = [];
  for (let a = 0; a < 12; a++) { const t = a * Math.PI / 6; out.push(L(seg([x + 4.2 * Math.cos(t), YC + 4.2 * Math.sin(t), 124], [x + 17.2 * Math.cos(t), YC + 17.2 * Math.sin(t), 118]), { tone: "lit", className: "rv-uvline" })); }
  out.push(L(G.circleOf(FZ(x, YC), 141, 16, P, 28), { tone: "lit", className: "rv-uvline" }), L(G.circleOf(FZ(x, YC), 131, 18, P, 28), { tone: "lit", className: "rv-uvline" }));
  for (const [dx, z] of [[-8, 112], [0, 123], [8, 134]]) out.push(L(seg([x + dx, 52, z], [x + dx * 0.9, YC - rWall(z) + 0.4, z - 1]), { tone: "lit", className: "rv-uvline", dotted: true }));
  for (const [a, b] of [[-9, -9], [9, -9], [-9, 9], [9, 9]]) out.push(L(seg([x + a, YC + b, 160], [x + a * 1.9, YC + b * 1.9, 120]), { tone: "lit", className: "rv-uvline", dotted: true }));
  return out.join("");
}
const pads = XS.map((x, i) => `<path class="rv-pad" data-pad="${i}" d="${k.planOutline({ x: x - 25, y: YC - 34, w: 50, d: 68, r: 8 }, Z_DECK + 0.6, P, 6)}"/>`).join("");

// ───────────── assemble ─────────────
const label =
  "Cutaway of the reenvo Smart Hygiene cup washer with real components: pneumatic spindle lifts, a walking-beam pusher driven by a cylinder, two geared flip wheels, stainless wash risers, UV-C LED column, HEPA hot-air dryer and a service bay with pump, heater tank, valves and PLC.";
const svg = k.figureSvg({
  width: W, height: H, label,
  body: [
    shell() + bay() + display() + backEquipment() + wheelBack(XS[0], "in") + wheelBack(XS[5], "out") + railsStatic() + driveStatic() + pads,
    `<g data-layer="deck">${lifts()}</g>`,
    railsFront(),
    `<g data-beam>${BEAM.bars}</g>`,
    `<g data-fingers>${BEAM.fingers}</g>`,
    `<g data-layer="drive"></g>`,
    `<g data-layer="spindles"></g>`,
    `<g data-layer="cups"><g data-pool></g><g data-wheelcups="in">${IN_FRAMES.map((f) => `<g style="display:none">${f}</g>`).join("")}</g><g data-wheelcups="out">${OUT_FRAMES.map((f) => `<g style="display:none">${f}</g>`).join("")}</g><g data-stack></g><g data-stackold></g></g>`,
    `<g data-layer="rod"></g>`,
    `<g data-fx="1" style="opacity:0">${fxStation(1, "blue")}${fxOuter(1, "blue")}</g>`,
    `<g data-fx="2" style="opacity:0">${fxStation(2, "blue")}${fxOuter(2, "blue")}</g>`,
    `<g data-fx="3" style="opacity:0">${fxUV(3)}</g>`,
    `<g data-fx="4" style="opacity:0">${fxStation(4, "red")}${fxOuter(4, "red", 52)}</g>`,
    frontPosts(),
    overhead(),
    stackColumn(),
    collar(XS[0]), collar(XS[5]),
    chute(),
    bayFront(),
  ],
});

const STATIONS = [
  { name: "Load + flip", parts: "IR gate · soft-catch iris · geared stepper wheel", note: "An IR gate sees the cup, a soft-catch iris slows the drop, and a geared stepper wheel flips it mouth-down onto the rails." },
  { name: "Wash", parts: "Multistage pump · 316 riser · spindle lift", note: "A pneumatic lift raises a spray spindle into the cup while fixed jets wash the outside: 60 °C water with dosed food-safe detergent." },
  { name: "Hot rinse", parts: "2–3 kW heater tank · PT100 · inlet valves", note: "Detergent is rinsed off with 85 °C fresh water, inside and out; it drains through the grill into the sump." },
  { name: "UV-C", parts: "265 nm LED column · finned heat sink", note: "A UV-C LED rod inside and an LED column outside deliver a 40 mJ/cm² dose, the design target for a 4-log kill." },
  { name: "Dry", parts: "H13 HEPA box · EC fan · heater · air knife", note: "A HEPA-filtered, resistance-heated 70 °C air knife dries the cup inside and out." },
  { name: "Flip + lift", parts: "Second geared wheel · push rod · stack pawls", note: "A second wheel turns the cup upright, a push rod lifts it into the dispenser column and pawls hold the stack." },
];
const live = `
const P = ${JSON.stringify(P)};
const XS = ${JSON.stringify(XS)}, YC = ${YC}, PITCH = ${PITCH};
const CUP_UP = ${JSON.stringify(CUP_UP)}, CUP_DN = ${JSON.stringify(CUP_DN)};
const STATIONS = ${JSON.stringify(STATIONS)};
const ROD_FROM = ${ROD_FROM}, TIP_UP = ${TIP_UP}, TIP_DN = ${TIP_DN}, Z_RAIL = ${Z_RAIL};
const BAR_X1 = ${BAR_X1}, DRIVE_X = 394;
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
const pool = $("[data-pool]"), slots = [];
for (let i = 0; i < 9; i++) {
  const g = document.createElementNS("http://www.w3.org/2000/svg", "g");
  g.innerHTML = '<g data-up style="display:none">' + CUP_UP + '</g><g data-dn style="display:none">' + CUP_DN + '</g>';
  g.style.display = "none"; pool.appendChild(g);
  slots.push({ g, up: g.children[0], dn: g.children[1] });
}
const inFrames = [...svg.querySelectorAll('[data-wheelcups="in"]>g')], outFrames = [...svg.querySelectorAll('[data-wheelcups="out"]>g')];
const spinIn = $('[data-wheel="in"] [data-spin]'), spinOut = $('[data-wheel="out"] [data-spin]');
const beam = $("[data-beam]"), fingers = $("[data-fingers]"), driveRod = $('[data-layer="drive"]');
const fanEl = $("[data-fan]"), fanBase = fanEl.getAttribute("transform"), ir = $("[data-ir]");
const fx = [1, 2, 3, 4].map((i) => $('[data-fx="' + i + '"]'));
const spLayer = $('[data-layer="spindles"]'), rodLayer = $('[data-layer="rod"]');
const stackG = $("[data-stack]"), oldG = $("[data-stackold]");
const pads = [...svg.querySelectorAll("[data-pad]")];
const uv = svg.querySelectorAll(".rv-uvline"), leds = $(".rv-ledglow");
const mk = () => { const g = document.createElementNS("http://www.w3.org/2000/svg", "g"); g.innerHTML = CUP_UP; return g; };
const stackCups = [], oldCups = [];
for (let j = 0; j < STACK_MAX; j++) { const a = mk(), b = mk(); stackG.appendChild(a); oldG.appendChild(b); stackCups.push(a); oldCups.push(b); }
const place = (g, x, y, z) => g.setAttribute("transform", translateAlong(P, [x, y, z]));

function cupAt(a) {
  if (a < 0 || a >= 6) return null;
  if (a < 0.16) { const u = a / 0.16; return { kind: "up", x: XS[0], z: 174 + (320 - 174) * (1 - u * u) }; }
  if (a < 0.5) return { kind: "in", f: Math.round(ease((a - 0.16) / 0.34) * 12) };
  if (a < 1) return { kind: "dn", x: XS[0], z: Z_RAIL };
  const i = Math.floor(a), ph = a - i;
  const x = ph < ADV ? XS[i - 1] + PITCH * ease(ph / ADV) : XS[i];
  if (i < 5 || ph < 0.3) return { kind: "dn", x, z: Z_RAIL };
  if (ph < 0.65) return { kind: "out", f: Math.round(ease((ph - 0.3) / 0.35) * 12) };
  if (ph < 0.95) return { kind: "up", x: XS[5], z: 174 + 66 * ease((ph - 0.65) / 0.3) };
  return null;
}
let t = ${7.6 * 5}, running = true, visible = false, frame = 0, last = 0, hot = -1;
function draw() {
  const cyc = t / T, n = Math.floor(cyc), ph = cyc - n;
  // walking beam: push 52 mm, drop the pawls, return, raise the pawls
  const b = ph < ADV ? PITCH * ease(ph / ADV) : ph < 0.34 ? PITCH : ph < 0.58 ? PITCH * (1 - ease((ph - 0.34) / 0.24)) : 0;
  const fz = -12 * smooth(ph, ADV, 0.32) * (1 - smooth(ph, 0.58, 0.64));
  beam.setAttribute("transform", translateAlong(P, [b, 0, 0]));
  fingers.setAttribute("transform", translateAlong(P, [b, 0, fz]));
  driveRod.innerHTML = solidSvg(slabOf({ x: BAR_X1 + b, y: YC - 2.8, w: DRIVE_X - BAR_X1 - b, d: 5.6, r: 2.7 }, 83.2, 5.6, P, 3, 0), { tone: "hi", crease: "none" });
  const thIn = 180 * (n + ease((ph - 0.16) / 0.34)), thOut = 180 * (n + ease((ph - 0.3) / 0.35));
  spinIn.setAttribute("transform", "rotate(" + thIn.toFixed(2) + ")");
  spinOut.setAttribute("transform", "rotate(" + thOut.toFixed(2) + ")");
  const up = ph < 0.3 ? 0 : smooth(ph, 0.32, 0.44) * (1 - smooth(ph, 0.86, 0.97));
  let sp = "";
  for (const i of [1, 2, 3, 4]) {
    const x = XS[i], tip = TIP_DN + (TIP_UP - TIP_DN) * up;
    sp += solidSvg(cylinder(x, YC, 3.2, ROD_FROM, tip - ROD_FROM, P, 16), { tone: "mid", crease: "none" });
    if (i === 3) sp += solidSvg(cylinder(x, YC, 4.4, tip - 24, 24, P, 16), { tone: "lit", lit: true, crease: "none" });
    else if (i === 4) sp += solidSvg(cylinder(x, YC, 6.4, tip, 3.2, P, 18), { tone: "hi" });
    else sp += solidSvg(cylinder(x, YC, 5.4, tip, 4.2, P, 18), { tone: "hi" });
  }
  spLayer.innerHTML = sp;
  const on = smooth(up, 0.8, 1);
  fx.forEach((g) => { g.style.opacity = on.toFixed(2); });
  uv.forEach((l) => { l.style.opacity = (0.2 + 0.8 * on).toFixed(2); });
  leds.style.opacity = (0.25 + 0.75 * on).toFixed(2);
  fanEl.setAttribute("transform", fanBase + " rotate(" + ((t * 540) % 360).toFixed(1) + ")");
  slots.forEach((s) => (s.g.style.display = "none"));
  inFrames.forEach((g) => (g.style.display = "none")); outFrames.forEach((g) => (g.style.display = "none"));
  let irOn = 0, ejecting = null; const counts = [0, 0, 0, 0, 0, 0];
  for (let kk = n - 6; kk <= n; kk++) {
    const st = cupAt(cyc - kk);
    if (!st) continue;
    if (st.kind === "in") { inFrames[st.f].style.display = ""; counts[0]++; continue; }
    if (st.kind === "out") { outFrames[st.f].style.display = ""; counts[5]++; continue; }
    const s = slots[((kk % 9) + 9) % 9];
    s.g.style.display = ""; s.up.style.display = st.kind === "up" ? "" : "none"; s.dn.style.display = st.kind === "dn" ? "" : "none";
    place(s.g, st.x, YC, st.z);
    if (st.kind === "up" && st.x === XS[0]) { irOn = st.z < 290 && st.z > 232 ? 1 : 0; counts[0]++; }
    else if (st.kind === "up") { ejecting = st; counts[5]++; }
    else counts[Math.round((st.x - XS[0]) / PITCH)]++;
  }
  ir.style.opacity = irOn ? 1 : 0.35;
  rodLayer.innerHTML = ejecting ? solidSvg(cylinder(XS[5], YC, 3.2, 164, Math.max(2, ejecting.z - 164), P, 16), { tone: "lit", lit: true, crease: "none" }) : "";
  const lastKk = Math.floor(cyc - 5.95), m = lastKk >= 0 ? (lastKk % STACK_MAX) + 1 : 0;
  const shift = ejecting ? NEST * smooth(ejecting.z, 228, 240) : 0;
  stackCups.forEach((g, j) => { const show = j < m; g.style.display = show ? "" : "none"; if (show) place(g, XS[5], YC, STACK_Z + NEST * j + shift); });
  const since = cyc - (lastKk + 5.95), taken = lastKk >= STACK_MAX && lastKk % STACK_MAX === 0 && since < 0.5;
  oldCups.forEach((g, j) => { g.style.display = taken ? "" : "none"; if (taken) place(g, XS[5] + 40 * ease(since / 0.5), YC, STACK_Z + NEST * j + 30 * ease(since / 0.5)); });
  oldG.style.opacity = taken ? (1 - ease(since / 0.5)).toFixed(2) : 1;
  pads.forEach((p, i) => { p.style.opacity = hot === i ? 1 : counts[i] ? 0.28 : 0; });
  const txt = hot >= 0 ? (hot + 1) + " · " + STATIONS[hot].name + " — " + STATIONS[hot].parts : "served " + Math.max(0, lastKk + 1) + " · " + counts.reduce((a, c) => a + c, 0) + " cups inside";
  if (readout.textContent !== txt) readout.textContent = txt;
  document.querySelectorAll("[data-chip]").forEach((c, i) => c.toggleAttribute("data-on", counts[i] > 0 || hot === i));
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
stage.addEventListener("click", () => { running = !running; });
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
const chips = STATIONS.map((s, i) => `<li data-chip><b>${i + 1}</b><span><strong>${s.name}</strong><em>${s.parts}</em>${s.note}</span></li>`).join("");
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
.rv-steps li em{display:block;font:11px var(--anatomy-mono);color:var(--anatomy-mid);font-style:normal;margin-bottom:3px}
.rv-steps li strong{display:block;color:var(--anatomy-strong);font-weight:600;margin-bottom:2px}
.rv-steps li[data-on]{box-shadow:0 0 0 1px var(--anatomy-hi);color:var(--anatomy-text)}
.rv-steps li[data-on] b{color:var(--anatomy-strong);box-shadow:0 0 0 1px var(--anatomy-hi)}
.iso-stage{cursor:pointer;outline:none}
@media (max-width:560px){.iso-plate-corner[data-corner="hint"]{display:none}.iso-plate-corner[data-corner="readout"]{max-width:100%;left:0;text-align:left;font-size:10px}.iso-plate{padding-bottom:84px}}
.iso-plate-corner[data-corner="readout"]{max-width:60%;text-align:right;white-space:normal;line-height:1.35}
`;
const body = `<style>${css}</style>` + k.plateHtml({
  fig: "Fig 1",
  title: "reenvo · v2 real parts",
  hint: "Hover a station · click to pause",
  readout: "served 2 · 6 cups inside",
  keys: [
    { mark: "lit", label: "Moving core: spindles, push rod and UV-C light" },
    { mark: "dim", label: "Pneumatic and control lines" },
    { mark: "blue", label: "Wash and rinse water" },
    { mark: "red", label: "Hot drying air" },
    { mark: "raised", label: "Glass cup (see-through, shaded)" },
  ],
  caption: "Left: used cups are dropped in. Right: fresh, washed, sterilised and dry cups come out. The front wall and lid are cut away, and the service bay is opened to show the pump, heater tank, valves and PLC. A walking-beam pusher, driven by one cylinder, advances the cups one station every beat.",
  body: `<div class="iso-stage" tabindex="0" role="img" aria-label="reenvo cup washer, animated cutaway. Space pauses, arrow keys pick a station.">${svg}</div>`,
}) + `<ol class="rv-steps">${chips}</ol>`;

const out = theme === "light" ? "reenvo-v2-light.html" : "reenvo-v2.html";
writeFileSync(join(HERE, out), k.pageHtml({ title: "reenvo — Smart Hygiene", theme, body, script: kitScript() + live, width: 1180 }));
console.log("wrote", out, (JSON.stringify(svg).length / 1024).toFixed(0) + " kB svg");
