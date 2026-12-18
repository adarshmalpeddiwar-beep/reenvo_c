# reenvo · Smart Hygiene: Blender 3D model

A parametric, animated Blender model of the reusable-cup washer. You drop a used cup on the left. It is flipped mouth-down, indexed through **wash → hot rinse → UV-C → hot-air dry**, flipped upright, and nested into a fresh-cup stack on the right.

| File | What it is |
|---|---|
| `reenvo_machine.blend` | The scene: about 200 named parts in 17 sub-assembly groups, animated, with an exploded-view control |
| `reenvo_machine.py` | Script that builds the whole scene from parameters (all dimensions in mm at the top) |
| `render.py` | Headless render helper (stills or animation, Cycles) |
| `project_labels.py`, `annotate.py` | Project the exploded-view anchors to the screen and draw the callouts and captions |
| `reenvo_film.py` | Builds `reenvo_film.blend`: the multi-shot film (14 shots + an in-Blender edit with titles, captions and callouts) |
| `render_film.py` | Renders the film's shots to PNG and encodes the edit to MP4 with Blender's FFmpeg |
| `reenvo_film.mp4` | 71 s Apple-style product film, 1280×720 |
| `film_assets/dot.png` | Callout dot used by the edit |
| `check_collisions.py` | Interference check: BVH triangle overlap of every moving body against every solid, frame by frame |
| `reenvo_animation.mp4` | 27.5 s film: closed product, cut-away, infeed, process tunnel, outfeed, exploded view |
| `renders/*.png` | 1600×900 stills: hero, cut-away, infeed, process tunnel, outfeed, exploded view with callouts |
| `renders/film/*.png` | 1280×720 stills from the film: reveal, wash station, exploded view with callouts, end card |

## Using the .blend

* Open `reenvo_machine.blend` (Blender 4.2+ / 5.x) and press play. Timeline markers switch cameras:
  `cam_hero` (frame 1) → `cam_infeed` (150) → `cam_process` (246) → `cam_outfeed` (346) → `cam_explode` (481).
* **Exploded view**: select the empty **`CTRL_explode`** and slide the custom property `explode` (0 = assembled, 1 = fully exploded). It is keyframed 0→1 over frames 492–576. Every group root (`G_*`) is driven by it, with a stagger, so sub-assemblies separate in order (lid, skins, dispenser, tunnel, process stations, flip wheels, walking beam, utilities, lifts).
* **Cut-away**: `CTRL_explode["cut"]` slides the front skins down into the floor (frames 30–70).
* Moving parts are children of pivot empties (`in_flip_pivot`, `out_flip_pivot`, `beam_carriage`, `finger_shaft_F/B`, `lift1..4`, `ejector`, `in_gate_pin_*`, `*_flap`). The beat is baked per frame for 4 beats (frames 1–480); edit the timing functions in the script and rebuild if needed.
* To rebuild with other dimensions: `python reenvo_machine.py` with Blender's Python, or `pip install bpy` (Python 3.13) and run the script with that interpreter.

## The film (`reenvo_film.blend`)

A product film in the style of a launch video: slow camera moves, shallow depth of field, slow-motion mechanism, short captions and fades through white. Everything is made in Blender.

* **Scene `reenvo`** holds the 3-D shots, back-to-back on one timeline (frames 1–1452). Each shot has its own camera with depth of field and its own mechanism time base, so the flip wheels run at about one-third speed. The cut-away and the explode are keyed per shot. Timeline markers switch the cameras.
* **Scene `film`** is a Video Sequence Editor edit (1704 frames, 24 fps) made of:
  * scene strips for the shots;
  * text strips for the title cards and captions;
  * exploded-view callouts: a dot, a leader line and a boxed label, keyframed every frame to follow the parts as the camera orbits;
  * a white background with fades.
  Open the blend, switch to the `film` scene and press play. In the Sequencer, the preview draws the shots with the viewport (solid) shading.
* Shots: hero, tower, cup drop, cut-away reveal, infeed flip, walking beam, wash, UV-C, dryer, outfeed and stacking, taking a cup, exploded orbit with callouts, exploded detail, re-assembly to the hero.
* To change a shot, edit `SHOTS` in `reenvo_film.py`: camera keys in mm, lens, f-stop, mechanism start time and speed, explode and cut-away ramps, caption. Then run `python reenvo_film.py`.
* To render:
  * `python render_film.py shots frames/ 8` renders the 3-D frames (Cycles, 8 samples plus the denoiser, about 6–11 s a frame on 4 CPU cores). Finished frames are skipped, so it resumes.
  * `python render_film.py edit frames/ reenvo_film.mp4` swaps those frames into the edit and encodes it with Blender's FFmpeg.

## Machine cycle (one beat; animation 5 s, real machine 12–20 s)

| Beat phase | Action | Actuator |
|---|---|---|
| 0.00–0.26 | Walking beam pushes every cup one station (pitch 104 mm, stroke 121.6 mm incl. 17.6 mm pick-up gap) | Ø32×125 cylinder with adjustable cushions, MGN12 guides |
| 0.26–0.34 | Finger shafts swing 90° **up**, so the fingers stand clear of the cups and the rails | 2 pneumatic rotary actuators |
| 0.27–0.40 | Infeed wheel returns empty to the top (bottom → left → top) | NEMA17 + 10:1 planetary |
| 0.30–0.40 | 4 spindles rise 100 mm into the inverted cups | 4 guided Ø25×100 cylinders |
| 0.34–0.50 | Beam returns with the fingers raised | |
| 0.40–0.50 | Chute gate pins retract; the waiting cup drops into the pocket (0.42–0.47) | 2 pull solenoids |
| 0.42–0.62 | Outfeed wheel turns the cup upright (bottom → right → top), after finger 5 has moved away | NEMA17 + 10:1 planetary |
| 0.42–0.84 | Process: wash pump + detergent / 85 °C rinse valve / UV-C LEDs / heater + blower | pumps, solenoid valves, LED driver, SSR |
| 0.48–0.62 | Infeed wheel turns the new cup mouth-down (top → left → bottom). Over the last 18° a fixed cam opens the clamp gate and the rim settles about 3 mm onto the rails | |
| 0.62–0.70 | Fingers swing back down behind the next cups | |
| 0.62–0.90 | Fork ejector lifts the cup past 3 spring pawls; the stack nests 24 mm | Ø20×130 cylinder |
| 0.86–0.96 | Spindles lower | |
| 0.88–1.00 | Outfeed wheel returns to the bottom, ready for the next cup | |

## Sub-assemblies and real components

| # | Group | Real parts modelled |
|---|---|---|
| 1 | Frame (`G_frame`) | 30×30 T-slot aluminium extrusion skeleton, corner brackets, 304 mid deck and base tray, M12 levelling feet |
| 2 | Shell | White powder-coated skins, lid with stainless drop recess, drain grill and funnel, louvres, smoked window, HMI, back service ports (water in, drain, IEC power) |
| 3 | Wet tunnel (`G_tunnel`) | 316 hood, back and end walls with cup ports, sump tray with drain, lip seals for the spindles, PVC strip curtains, LED service light |
| 4 | Rails (`G_rails`) | Two 316 flat-bar rails that carry the cup rim (mouth-down) from under the infeed wheel to under the outfeed wheel, posts to the deck, hangers on the tunnel end walls, Ø8 side-guide rods |
| 5 | Walking beam (`G_beam`) | 2× MGN12 rails + 4 blocks, carriage bars, 6 pillow blocks, 2× Ø12 finger shafts, 10 clamp-on fingers with PEEK pads, 2 Ø22 rotary vane actuators, Ø32×125 ISO cylinder with adjustable end cushions, reed switch, rod eye and clevis |
| 6 | Spindle lifts (`G_lift`) | 4× guided Ø25×100 cylinders hung under the deck, guide plates, twin guide rods and bushings, rotary unions, Ø16 hollow 316 spindles, heads: 2 spray balls, UV-C LED rod in a quartz sleeve, air nozzle, supply hoses |
| 7 | Wash / rinse (`G_wash`) | Ø12 316 risers, 6 full-cone nozzles per station, overhead shower, tri-clamp ferrules, bulkhead fittings |
| 8 | UV-C (`G_uv`) | 2× 265 nm LED boards (12 LEDs each) on finned aluminium heat sinks, light baffles, UV warning label |
| 9 | Dryer (`G_dry`) | 2 aluminium air knives, ducts and plenum, heater duct with coil, H13 HEPA box, EC centrifugal blower |
| 10 | Infeed (`G_in`) | Ø100 316 chute and funnel, 2 pull-solenoid gate pins, IR through-beam, flip wheel (316 hub and 24 mm arm, PEEK seat rib, silicone-lined slat, spring-loaded clamp gate on a radial hinge pin with silicone pad, torsion spring and follower roller, fixed opening cam), Ø10 shaft, jaw coupling, KFL flange bearing, NEMA17 + 10:1 planetary, M8 inductive home sensor |
| 11 | Outfeed (`G_out`) | Mirrored flip wheel whose clamp gate is pushed open by the arriving cup (one-way) and springs shut behind it, Ø20×130 ejector cylinder with PEEK fork, photo-eye |
| 12 | Dispenser (`G_disp`) | 316 stack column with fork slot, pawl ring with 3 spring PEEK pawls, clear PC tower, stack-height sensor |
| 13 | Utilities (`G_util`) | 8 L 316 rinse boiler (3 kW element, PT100, safety cut-out, saddles), wash tank, multistage vertical pump, drain pump, 5 L detergent canister, peristaltic dosing pump, 3 inlet solenoid valves + PRV, oil-free compressor + receiver, FRL unit, 7-station 5/2 valve island, DIN-rail panel (24 V PSU, PLC CPU + I/O, relays/SSRs, contactors, terminals), hoses and PU air lines |

## Feasibility checks (sizing estimates; validate on a bench rig)

* **Beam force**: Ø32 at 6 bar ≈ 480 N available. Load ≈ 5 wet cups × 0.15 kg × μ 0.3 on 316 rails ≈ 2.5 N, plus carriage friction. Large margin; a Ø20 would also work. Ø32 is chosen for cushioning and stiffness.
* **Spindle lifts**: Ø25 at 6 bar ≈ 290 N vs ≈ 0.5 kg moving mass plus hose drag. Guided cylinders take the side load from the hose.
* **Flip wheels**: static torque ≈ 0.15 kg cup × 74 mm + ≈ 0.35 kg arm × 60 mm ≈ 0.32 N·m. NEMA17 (0.4 N·m) × 10:1 × 0.8 efficiency ≈ 3.2 N·m, so 180° in 1.25 s with about a 10× margin.
* **Ejector**: Ø20 at 6 bar ≈ 190 N vs a 6-cup stack (≈ 0.6 kg) plus 3 pawl springs (≈ 5 N each).
* **Flip-wheel retention**: the torsion-sprung gate pad squeezes the cup against the silicone slat liner. With ≈ 5 N spring force and μ ≈ 0.6 on two faces, friction is ≈ 6 N against a ≈ 1.5 N wet cup, so the cup cannot slide out while the pocket points down.
* **Interference check** (`check_collisions.py 1 480 1`): all 4 beats, every frame. It tests every moving rigid body (beam, finger shafts, lifts, both wheels and gates, ejector, gate pins, every cup) against every solid by triangle overlap. Result: **0 unintended intersections**. The remaining contacts are the intended ones: cup on rails, pocket, gate pad and fork; roller on cam; pins in solenoids; shafts in bearings. The check drove these changes:
  * The fingers first swung down and cut through the rails, so now they swing up.
  * Rim ledges on the wheels were dropped: they trapped the cup at the top. The rails now run under both wheels. Near the bottom the rail lifts the rim by up to 2.9 mm, and the pocket gives the cup 3 mm of radial float for this.
  * The retention gate moved to a radial hinge just inside the arm. All gate parts stay ≥ 7 mm above the raised fingers (local z ≤ 62).
  * The arm was narrowed to 24 mm so the follower roller's swing clears it.
  * The outfeed flip waits until finger 5 has moved away (starts at 0.42).
  * The tunnel end-wall openings were enlarged for the raised fingers.
* **UV-C dose**: target ≥ 40 mJ/cm² (design target to verify with a radiometer). Example: about 4 mW/cm² at the cup wall × 10 s.
* **Hygiene**: wetted parts are 316, PEEK and silicone. The sump slopes to the drain. The spindles pass through lip seals. Pneumatics and electrics sit below the deck, outside the wet zone.

These are first-order numbers. No FEA, CFD or tolerance stack-up was done. The cup is assumed to be a Ø86 × 92 mm PP cup with a rolled rim. Other cups need a pocket and pitch change (parameters at the top of the script).

## Prior art the mechanisms are based on

Each mechanism follows a type found in patents. I worked from the patent titles, abstracts and claim snippets returned by search, not from full-text review, and this is **not** a freedom-to-operate opinion.

* **Container inversion / flip wheel**:
  * [US4104080](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/4104080): washer/dryer for reusable containers with a transfer that flips containers 180°.
  * [US3940944](https://patents.google.com/patent/US3940944): Ferris-wheel rotary transfer carrying inverted glasses.
* **Spray into an inverted cup**:
  * [US2235885](https://patents.google.com/patent/US2235885): glassware washer and sterilizer.
  * [US5154200](https://patentimages.storage.googleapis.com/64/dd/57/73c3fc22ca9035/US5154200.pdf): upward spray box.
  * [US4832064](https://patents.google.com/patent/US4832064): glass washer with rotary carrier and load zone.
  * [US2148486](https://patents.google.com/patent/US2148486): glass scrubber and sterilizer.
* **Reusable-cup washers**:
  * [US11930981](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11930981) and [US12178378](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12178378): dishwashers for drinking vessels next to a drinks machine.
  * [US12329340](https://patents.google.com/patent/US12329340): high-speed washing and sanitising of reusable beverage containers.
* **Walking beam / pawl indexing with pneumatic cylinders**:
  * [CA1054964](https://brevets-patents.ic.gc.ca/opic-cipo/cpd/eng/patent/1054964/summary.html) and [US4102450](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/4102450): container washing machine with a walking beam on pneumatic rams.
  * [US4569435](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/4569435): pneumatic cylinder + pawl indexing.
  * [US3481450](https://patents.google.com/patent/US3481450A/en), [US4270655](https://patents.google.com/patent/US4270655), [US3970008](https://patents.google.com/patent/US3970008).
* **UV-C LED sterilisation (260–285 nm)**:
  * [US9566358](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/9566358), [US10828382](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10828382).
  * NIST background on 265 nm LEDs: [J. Res. NIST 126.045](https://nvlpubs.nist.gov/nistpubs/jres/126/jres.126.045.pdf).
* **Nesting stack with escapement / spring pawls**:
  * [US3007607](https://patents.google.com/patent/US3007607A/en): V-shaped spring pawls.
  * [US4436222](https://patents.google.com/patent/US4436222): supports under the cup rim.
  * [EP0535855](https://data.epo.org/publication-server/rest/v1.2/patents/EP0535855NWA2/document.pdf): rim escapement members.
  * [US1157645](https://patents.google.com/patent/US1157645).

The visual style (light studio, white enclosure, aluminium extrusion, captions, callouts with leader lines, exploded parts) follows the reference video.
