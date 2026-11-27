# LEARNING.md: how the code works, in plain language

This walks through every function in `src/`, in the order data flows through them:

```
photo + mask  ->  load_stimulus  ->  antialias_for_implant  ->  implant  ->  model  ->  percept
                  (preprocessing)    (blur to electrode size)   (samples)   (phosphenes)
                                                                                  |
                                     feature_contrast, ssim_score  <---------------+
```

Written for **pulse2percept 0.11.0**. Older tutorials online use names that no longer exist
(`axlambda`, `xystep`, `ProsthesisSystem`, `implant.stim = ...`).

---

## Three ideas to hold onto first

1. **Three coordinate systems.** An *image* is measured in pixels (row, col). The *retina*,
   where electrodes sit, is measured in microns (µm), with (0, 0) at the fovea (the center of
   gaze). The *percept*, what the person sees, is measured in degrees of visual angle (dva).
   pulse2percept converts between them with the Watson (2014) map. Checked by running it:
   about 268–271 µm per degree over our implant's range (0–9.5 dva). It's nearly linear here,
   but it becomes nonlinear farther from the fovea.
2. **The eye flips images.** The lower half of the retina sees the upper half of the world.
   pulse2percept handles this: a doorway at the top of your photo shows up at the top of the
   percept.
3. **A model is bound to one implant.** In 0.11.0 you build a model *for* a specific implant,
   so 3 implants × 2 model types = 6 models.

---

## `src/simulate.py`

### `make_implant(level, verbose=True)`
Builds the electrode array, the "pixels" of artificial vision.

| Parameter | Meaning |
|---|---|
| `level` | `"low"` = Argus II, a real device with 6 × 10 = 60 electrodes, 575 µm apart. `"medium"` = 12 × 20 = 240 electrodes. `"high"` = 24 × 40 = 960 electrodes. |
| `verbose` | Print the implant's size, so you can check that all three cover the same area. |

All three implants have their **outermost electrodes in exactly the same places**
(5.175 × 2.875 mm on the retina, about ±9.5 × ±5.3 dva). Only the number of electrodes
squeezed into that area changes. This is the "resolution" variable of the experiment. To make
the corners match exactly, the custom grids use slightly different horizontal and vertical
spacing (about 4–6% apart, which gets printed).

Argus II is created with `encoder=None, raster=None`. By default pulse2percept converts images
into 0–50 µA electrical pulse trains for Argus II but not for custom grids. Switching that
off means all three implants get the same kind of input: a number from 0 to 1 per electrode
("relative drive").

*(Helper `_print_extent` does the printing. It converts the corner positions from µm to dva
with the same Watson map the models use.)*

### `make_model(kind, implant, rho=150, axlambda=500, step=0.1, xrange=(-14, 14), yrange=(-10, 10))`
Builds the perceptual model: the rule that turns electrode activity into what someone sees.

| Parameter | Meaning |
|---|---|
| `kind` | `"scoreboard"`: each electrode makes a round, blurry dot (a *phosphene*). `"axonmap"`: activation also spreads along the retina's nerve fibers (axons), so dots become **streaks**. Patients with epiretinal implants like Argus II often report streaks. |
| `implant` | The implant from `make_implant`. The model is built for this implant only. |
| `rho` | How wide each phosphene is, in µm on the retina. **PLACEHOLDER: confirm with mentor.** |
| `axlambda` | How long the streaks are (spread along the axon), in µm. Axon map only. pulse2percept now calls this `lam`. **PLACEHOLDER: confirm with mentor.** |
| `step` | Spacing of the percept's grid, in dva. Default 0.1, which gives about 5 grid points per electrode spacing on the densest implant (~0.46 dva apart). A coarser step is faster but smears fine detail. |
| `xrange`, `yrange` | Which part of the visual field to simulate, in dva. Covers the implant plus a margin for blur and streaks. |

`model.build()` does the slow setup once. The axon map's nerve-fiber geometry is cached in
`.cache/axons.pickle`, which git ignores.

⚠️ With `rho = 150 µm`, pulse2percept warns that the "high" implant's spacing (about 125 µm)
is *smaller* than `rho`. Neighboring phosphenes then blur into each other, so adding more
electrodes may stop helping. That's a real modeling issue to discuss, not a bug.

### `load_gray(path)` and `load_mask(mask_path, shape=None)`
`load_gray` reads an image file as a 2D grayscale array with values from 0 (black) to 1
(white). `load_mask` reads a mask image and turns it into True/False (True = the feature). It
also checks that the mask is the same size as the scene, because a mask drawn on a resized
photo wouldn't line up. *(Helper `_img_shape` returns (rows, cols) without color channels.)*

### `load_stimulus(path, condition, mask_path=None)`
Loads a scene and applies one **preprocessing condition**, the third experimental variable.

| `condition` | What it does | Why |
|---|---|---|
| `"gray"` | Plain grayscale. | Baseline: what a basic camera system sends. |
| `"edges"` | Scharr edge filter (bright where brightness changes quickly), then *dilation* (makes the edges thicker), then rescaled so the strongest edge = 1. | Edges (door frames, curb lips) might survive low resolution better than flat areas. |
| `"highlight"` | Grayscale × mask, so everything except the feature goes black. | An upper bound: "what if a perfect detector found the doorway?" |

`mask_path` is only needed for `"highlight"`. Returns a pulse2percept `ImageStimulus`.

### `antialias_for_implant(stim, implant)`
Blurs the image to roughly the size of one electrode's neighborhood **before** the implant
samples it. pulse2percept reads the image only at each electrode's exact center. Without this
blur, a thin line can fall *between* electrodes and disappear. That really happened in the
first synthetic run: the edges image reached 0% of electrodes on the denser grids. The blur
strength follows scikit-image's rule, σ = (spacing in pixels − 1) / 2. **PLACEHOLDER: confirm
with mentor that this models the camera correctly.**

### `simulate(scene_path, mask_path, implant, model, condition, antialias=True)`
Runs one full simulation: load and preprocess → anti-alias → `model.predict_percept`. It checks
that `model` was built for this `implant`. It returns a `Percept`, whose `percept.data` is a
3D array of shape (rows, cols, 1): brightness at each point of the dva grid, with **row 0 at
the top of the visual field**.

---

## `src/metrics.py`

### `image_to_percept_grid(img, model, order=0)`
The key alignment step. For every pixel of the percept, it finds which pixel of the original
photo sits "behind" it:

1. It reads that percept pixel's retinal position (µm) from `model.spatial.grid.ret`. That's
   the exact table the model itself used.
2. It undoes pulse2percept's stretch of the photo over the electrode array: the photo's
   corners sit on the outermost electrodes, and everything in between is linear.

`order=0` takes the nearest pixel (for masks, so they stay 0/1). `order=1` interpolates (for
photos). Percept pixels outside the electrode area get **NaN** ("not a number"), meaning no
data. *(Helper `_check_default_placement` refuses to run if the implant has been moved or
rotated, because the stretch would then be different.)*

### `mask_to_percept_grid(mask, model)`
`image_to_percept_grid` for masks: 1 = feature, 0 = background, NaN = off the implant.

### `feature_contrast(percept, mask, model)`
**Mean brightness inside the feature ÷ mean brightness outside it**, counting only percept
pixels over the implant.
- Greater than 1: the feature stands out (brighter than its surroundings).
- About 1: you can't tell it apart.
- NaN: undefined (e.g. the surroundings are completely black).

It's a ratio, so it doesn't change if every brightness is doubled.
*(Helper `_frame` picks the brightest time frame. Our percepts have just one.)*

### `ssim_score(percept, original, model, blur_sigma_dva=1.0)`
**SSIM** (structural similarity) scores from −1 to 1 how similar two images' *structure*
(patterns of light and dark) is. 1 = identical. We compare the percept with the *original
grayscale scene*, mapped onto the percept grid, cropped to the implant, and blurred by
`blur_sigma_dva` (**PLACEHOLDER**: it stands for the best an ideal blurry viewer could do).
Both images are scaled to a maximum of 1 first, because they're in different units.

---

## `src/synthetic.py`

### `make_synthetic_door(shape=(300, 540))` and `save_synthetic_door(project_root)`
Draws a fake test scene: a dark wall (0.25), a slightly lighter floor (0.35), and a bright door
(0.85), plus a mask of the door. 540 × 300 has the same 1.8 : 1 shape as the implant, so the
image isn't stretched. It's saved as `SYNTHETIC_door.png`. **Anything with SYNTHETIC in the
name is test data, not results.**

---

## Quiz

1. Why do the "medium" and "high" implants use slightly different horizontal and vertical
   electrode spacing, instead of one round number like Argus II's 575 µm?
2. You switch from the scoreboard model to the axon map model and the phosphenes turn into
   streaks. Which parameter makes the streaks longer, and what is it called inside
   pulse2percept 0.11.0?
3. In the first synthetic run, the `edges` condition gave all-black percepts on the 240- and
   960-electrode implants but not on Argus II. Why, and what fixed it?
4. A `feature_contrast` of 1.0 for a curb edge means what? What about 3.0?
5. Why does `feature_contrast` ignore percept pixels outside the implant's electrode area
   (the NaN pixels)?

<br><br><br><br><br><br>

### Answers

1. So that all three implants cover **exactly the same retinal area** (their outermost
   electrodes coincide with Argus II's). Then the only thing that changes is density. The
   width (5175 µm) and height (2875 µm) don't split evenly into 19 and 11 equal gaps (or 39
   and 23), so x and y spacing differ by a few percent.
2. `axlambda` (λ, the spread **along** the axon). Bigger means longer streaks. pulse2percept
   0.11.0 renamed it `lam`. `make_model` keeps the name `axlambda` and passes it on as `lam`.
3. pulse2percept reads the image only at each electrode's center. The dilated edges are just a
   few pixels wide, and on the denser grids every electrode center happened to land *between*
   the edge lines, so the implant received zero input. On Argus II one column happened to line
   up with the door edge. Blurring the image to the electrode spacing first
   (`antialias_for_implant`) lets every electrode respond to its neighborhood.
4. 1.0: the curb is, on average, exactly as bright as its surroundings, so it's indistinguishable
   by brightness. 3.0: the curb region is three times brighter than the surrounding area
   covered by the implant.
5. No electrode sits there, so any light in those pixels is only blur spilling over from the
   edge of the array. Including them would pull the "outside" average toward black (making
   contrast look better than it is) and would depend on how big we made `xrange`/`yrange`,
   which is an arbitrary simulation choice, not part of the vision.
