"""Build implants and models, preprocess scenes, and simulate percepts.

Written against **pulse2percept 0.11.0** (see requirements.txt). Several APIs changed in 0.11.0
compared with older tutorials:

* Models are bound to one implant: ``ScoreboardModel(implant, ...)``.
* ``model.predict_percept(stimulus)`` takes the stimulus directly (no more ``implant.stim = ...``).
* ``axlambda`` was renamed ``lam``, and ``xystep`` was renamed ``step``.
* ``ProsthesisSystem`` was renamed ``Implant``. We use ``RetinalImplant``, which also stores the eye.

Coordinate conventions (checked against the 0.11.0 source and by running it):

* Implant coordinates are **microns on the retina**, with (0, 0) at the fovea.
* Percepts are sampled on a grid in **degrees of visual angle (dva)**. Row 0 of ``percept.data``
  is the TOP of the visual field (``model.spatial.grid.y[0, 0]`` is the largest y).
* An image is stretched so its four corners land on the implant's outermost electrode centers.
  The image's top row lands in the upper visual field, so the percept comes out upright.
"""
from pathlib import Path

import numpy as np
import pulse2percept as p2p
from pulse2percept.implants import DiskElectrode, ElectrodeGrid
from pulse2percept.implants.retina import ArgusII, RetinalImplant
from pulse2percept.models.retina import AxonMapModel, ScoreboardModel
from pulse2percept.stimuli import ImageStimulus
from pulse2percept.topography.retina import Watson2014Map
from pulse2percept.units import um
from scipy.ndimage import gaussian_filter
from skimage.morphology import dilation

# ----------------------------------------------------------------------------------------------
# Implant geometry
# ----------------------------------------------------------------------------------------------

# Argus II (from pulse2percept's ArgusII class): 6 x 10 grid, 575 um center-to-center,
# 225 um diameter disk electrodes.
ARGUS_SHAPE = (6, 10)            # (rows, cols)
ARGUS_SPACING = 575.0            # um
ARGUS_RADIUS = 225.0 / 2.0       # um

# Distance between the OUTERMOST electrode centers. All three implants share this footprint,
# so only electrode density changes between them.
FOOTPRINT_WIDTH = (ARGUS_SHAPE[1] - 1) * ARGUS_SPACING    # 9 gaps x 575 = 5175 um
FOOTPRINT_HEIGHT = (ARGUS_SHAPE[0] - 1) * ARGUS_SPACING   # 5 gaps x 575 = 2875 um

IMPLANT_SHAPES = {"low": (6, 10), "medium": (12, 20), "high": (24, 40)}

# ----------------------------------------------------------------------------------------------
# Model defaults
# ----------------------------------------------------------------------------------------------

# PLACEHOLDER: confirm with mentor. rho and lambda vary a lot between patients (Beyeler et al.
# 2019). 150 / 500 um are the illustrative values used in the pulse2percept gallery.
DEFAULT_RHO = 150        # um, phosphene spread (both models)
DEFAULT_AXLAMBDA = 500   # um, spread ALONG the axon (axon map model only; called `lam` in 0.11)

# Visual field to simulate, in dva. The implant footprint spans about +/-9.5 x +/-5.3 dva (run
# make_implant to see the exact numbers). These ranges add a margin of several dva for
# phosphene blur and axonal streaks. All implants share the footprint, so one range fits all.
XRANGE = (-14, 14)
YRANGE = (-10, 10)
# dva between grid points. 0.1 gives about 5 grid points per electrode spacing on the densest
# (24 x 40) implant, whose ~125 um spacing is ~0.46 dva. The old 0.5 was coarser than that
# spacing. Benchmark (results/benchmark_timings.csv): about 18 s of model time for 15 scenes x
# 18 conditions.
DEFAULT_STEP = 0.1

# The axon map model saves nerve-fiber geometry here so it isn't recomputed every run.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
AXON_CACHE = PROJECT_ROOT / ".cache" / "axons.pickle"

CONDITIONS = ("gray", "edges", "highlight")
MODEL_KINDS = ("scoreboard", "axonmap")


def make_implant(level, verbose=True):
    """Create a retinal implant at one of three resolutions.

    All three cover the same retinal area as Argus II (their outermost electrode centers sit
    at the same positions); only electrode density changes.

    Parameters
    ----------
    level : {"low", "medium", "high"}
        "low"    = Argus II, 6 x 10 = 60 electrodes.
        "medium" = custom ElectrodeGrid, 12 x 20 = 240 electrodes.
        "high"   = custom ElectrodeGrid, 24 x 40 = 960 electrodes.
    verbose : bool
        If True, print the implant's extent so you can check that the footprints match.

    Returns
    -------
    implant : pulse2percept.implants.retina.RetinalImplant
        A right-eye implant centered on the fovea. ArgusII is a subclass of RetinalImplant.

    Notes
    -----
    * The custom grids need slightly different x and y spacing so their corners land exactly
      on the Argus II corners (e.g. 12 x 20: 5175/19 = 272.4 um across, 2875/11 = 261.4 um
      down). The resulting difference of about 4% is printed.
    * Electrode radius is scaled with spacing so neighbors don't overlap. Neither model used
      here reads the radius (both use electrode centers only, checked in the 0.11.0 source),
      so it doesn't affect the results.
    * ``encoder=None`` / ``raster=None`` for Argus II: by default ArgusII converts images into
      0-50 uA pulse trains, which the custom grids would not. Turning that off means all three
      implants receive the same input: unitless relative drive in [0, 1]. In a test run the
      default encoder only multiplied brightness by 50 and left the pattern unchanged.
    """
    if level not in IMPLANT_SHAPES:
        raise ValueError(f"level must be one of {list(IMPLANT_SHAPES)}, not {level!r}")

    if level == "low":
        implant = ArgusII(eye="right", encoder=None, raster=None)
    else:
        rows, cols = IMPLANT_SHAPES[level]
        # Spacing that puts the outer electrodes exactly on the Argus II footprint:
        x_spacing = FOOTPRINT_WIDTH / (cols - 1)
        y_spacing = FOOTPRINT_HEIGHT / (rows - 1)
        # Keep Argus II's ratio of electrode diameter to spacing (225/575):
        radius = ARGUS_RADIUS * min(x_spacing, y_spacing) / ARGUS_SPACING
        grid = ElectrodeGrid((rows, cols), (x_spacing, y_spacing),
                             electrode_type=DiskElectrode, radius=radius)
        implant = RetinalImplant(grid, eye="right")

    if verbose:
        _print_extent(level, implant)
    return implant


def _print_extent(level, implant):
    """Print where an implant's electrodes are, in microns and degrees of visual angle."""
    xyz = implant.electrode_array.coordinates(um)       # (n_electrodes, 3) array, in um
    x, y = xyz[:, 0], xyz[:, 1]
    xs, ys = np.unique(np.round(x, 6)), np.unique(np.round(y, 6))
    dx = np.diff(xs).mean() if xs.size > 1 else float("nan")
    dy = np.diff(ys).mean() if ys.size > 1 else float("nan")
    # Convert the footprint corners to degrees with the same retinotopic map the models use:
    vfm = Watson2014Map()
    x0, y0 = vfm.ret_to_dva(x.min(), y.min())
    x1, y1 = vfm.ret_to_dva(x.max(), y.max())
    print(f"[{level:>6}] {implant.n_electrodes:4d} electrodes "
          f"({ys.size} x {xs.size}), spacing x={dx:6.1f} um, y={dy:6.1f} um "
          f"(differ by {abs(dx - dy) / max(dx, dy):.1%})\n"
          f"         electrode centers: x {x.min():8.1f} .. {x.max():7.1f} um, "
          f"y {y.min():8.1f} .. {y.max():7.1f} um  "
          f"(= {(x.max() - x.min()) / 1000:.3f} x {(y.max() - y.min()) / 1000:.3f} mm)\n"
          f"         in visual field:   x {min(x0, x1):6.2f} .. {max(x0, x1):5.2f} dva, "
          f"y {min(y0, y1):6.2f} .. {max(y0, y1):5.2f} dva")


def make_model(kind, implant, rho=DEFAULT_RHO, axlambda=DEFAULT_AXLAMBDA, step=DEFAULT_STEP,
               xrange=XRANGE, yrange=YRANGE):
    """Create and build a perceptual model for one implant.

    In pulse2percept 0.11.0 a model is bound to one implant, and swapping in a different
    implant forces a rebuild. So "build once" here means once per (model, implant) pair:
    build it, then reuse it for every scene and condition.

    Parameters
    ----------
    kind : {"scoreboard", "axonmap"}
        "scoreboard": each electrode produces a round, blurry dot (Gaussian, width `rho`).
        "axonmap": activation also spreads along retinal nerve fibers, producing streaks.
    implant : RetinalImplant
        From make_implant().
    rho : float
        Phosphene spread in microns on the retina. PLACEHOLDER: confirm with mentor.
    axlambda : float
        Spread along the axon in microns (axon map only; ignored for the scoreboard). Named
        to match older tutorials; it is passed to pulse2percept as ``lam``, because
        ``axlambda`` was removed in 0.11.0. PLACEHOLDER: confirm with mentor.
    step : float
        Spacing of the percept grid in degrees of visual angle. Smaller is sharper and slower.
    xrange, yrange : (float, float)
        Visual field to simulate, in dva. The defaults cover the shared implant footprint with
        a margin.

    Returns
    -------
    model : ScoreboardModel or AxonMapModel, already built
    """
    common = dict(rho=rho, xrange=xrange, yrange=yrange, step=step, verbose=False)
    if kind == "scoreboard":
        model = ScoreboardModel(implant, **common)
    elif kind == "axonmap":
        AXON_CACHE.parent.mkdir(exist_ok=True)
        model = AxonMapModel(implant, lam=axlambda, axon_pickle=str(AXON_CACHE), **common)
    else:
        raise ValueError(f"kind must be one of {MODEL_KINDS}, not {kind!r}")
    model.build()     # expensive one-time setup (grid, and for the axon map, axon geometry)
    return model


def load_gray(path):
    """Load an image file as a 2D grayscale float array in [0, 1]."""
    gray = ImageStimulus(path).rgb2gray()
    return gray.data.reshape(_img_shape(gray))


def load_mask(mask_path, shape=None):
    """Load a mask image as a boolean array (True = feature), optionally checking its shape.

    pulse2percept's ImageStimulus converts with skimage's img_as_float32, which divides 8-bit
    images by 255 BEFORE we threshold. So a 0/255 PNG becomes 0.0/1.0, and "> 0.5" means raw
    value >= 128. (Checked in the installed 0.11.0 source, stimuli/base.py.)
    """
    mask = load_gray(mask_path) > 0.5
    if shape is not None and mask.shape != tuple(shape):
        raise ValueError(f"mask {mask_path} has shape {mask.shape}, but the scene has {shape}. "
                         f"Masks must be drawn on the same-size image as the scene.")
    return mask


# ----------------------------------------------------------------------------------------------
# Finding masks for a scene
# ----------------------------------------------------------------------------------------------

SCENE_DIR = PROJECT_ROOT / "data" / "scenes"
MASK_DIR = PROJECT_ROOT / "data" / "masks"
SCENE_EXTS = (".jpg", ".jpeg", ".png")
SINGLE_FEATURE = "main"          # "feature" label for a mask named exactly like its scene


def list_scenes(scene_dir=SCENE_DIR):
    """All scene images in scene_dir (sorted), ignoring files like .gitkeep."""
    return sorted(p for p in Path(scene_dir).iterdir()
                  if p.suffix.lower() in SCENE_EXTS and not p.name.startswith("."))


def list_real_scenes(scene_dir=SCENE_DIR):
    """Every scene in scene_dir except SYNTHETIC test images (used by the real runs)."""
    return [p for p in list_scenes(scene_dir) if "synthetic" not in p.name.lower()]


def assign_masks(scene_dir=SCENE_DIR, mask_dir=MASK_DIR):
    """Match every mask PNG in mask_dir to a scene in scene_dir.

    Naming rules:
      <scene>.png            -> feature "main" (single-feature scene)
      <scene>_<feature>.png  -> feature "<feature>"

    Each mask goes to the scene with the LONGEST matching name, so a scene called "door" never
    claims "door_01_frame.png" when a scene "door_01" exists.

    Returns
    -------
    assigned : dict  {scene_path: {feature: mask_path}}   (every scene appears, maybe empty)
    orphans  : list  mask paths that match no scene
    """
    scenes = list_scenes(scene_dir)
    assigned = {s: {} for s in scenes}
    orphans = []
    for m in sorted(Path(mask_dir).glob("*.png")):
        best, feature = None, None
        for s in scenes:
            if m.stem == s.stem:
                cand = SINGLE_FEATURE
            elif m.stem.startswith(s.stem + "_"):
                cand = m.stem[len(s.stem) + 1:]
            else:
                continue
            if best is None or len(s.stem) > len(best.stem):
                best, feature = s, cand
        if best is None:
            orphans.append(m)
        else:
            assigned[best][feature] = m
    return assigned, orphans


def find_masks(scene_path, mask_dir=MASK_DIR):
    """Every mask for one scene, as {feature: mask_path} (sorted by feature name).

    Uses the scene's own folder to resolve name clashes (see ``assign_masks``).
    """
    scene_path = Path(scene_path)
    assigned, _ = assign_masks(scene_path.parent, mask_dir)
    return dict(sorted(assigned.get(scene_path, {}).items()))



CATEGORY_CSV = PROJECT_ROOT / "data" / "feature_categories.csv"
# Mentor answers 2026-12-24 (METRICS.md): obstacles left the main analysis (canes handle
# them). "landmark" = buses, trains and sign panels, scored with the same metrics; no landmark
# masks exist yet. Excluded masks and scenes are kept in data/excluded/.
CATEGORIES = ("opening", "curb_crossing", "stairs", "landmark")


def load_categories(path=None):
    """Read data/feature_categories.csv as {mask_stem: category}.

    One row per mask file, keyed by the mask's name without ".png" (e.g. "outdoor_05",
    "outdoor_09_curb"). To add a scene, add one row per mask. Categories must be one of
    CATEGORIES, and each mask may appear only once.
    """
    import pandas as pd
    path = CATEGORY_CSV if path is None else path      # looked up at call time (tests patch it)
    df = pd.read_csv(path, dtype=str).apply(lambda col: col.str.strip())
    if list(df.columns) != ["mask", "category"]:
        raise ValueError(f"{path} must have exactly the columns: mask, category")
    dup = df["mask"][df["mask"].duplicated()].tolist()
    bad = df[~df["category"].isin(CATEGORIES)]
    if dup:
        raise ValueError(f"{path}: masks listed more than once: {dup}")
    if len(bad):
        raise ValueError(f"{path}: unknown categories {bad.to_dict('records')}; "
                         f"allowed: {CATEGORIES}")
    return dict(zip(df["mask"], df["category"]))


CREDITS_CSV = PROJECT_ROOT / "data" / "photo_credits.csv"


def load_mask_sources(path=None):
    """Read data/photo_credits.csv as {mask_stem: mask_source}.

    Each v2 photo has one mask with the same name as the photo, so the "photo" column is the
    mask's name. mask_source says how the mask was made (e.g. "Open Images box", "Open Images
    outline", "drawn by Claude"). Masks not listed (practice, SYNTHETIC) are simply absent.
    """
    import pandas as pd
    path = CREDITS_CSV if path is None else path       # looked up at call time (tests patch it)
    df = pd.read_csv(path, dtype=str)
    missing = {"photo", "mask_source"} - set(df.columns)
    if missing:
        raise ValueError(f"{path} is missing columns: {sorted(missing)}")
    dup = df["photo"][df["photo"].duplicated()].tolist()
    if dup:
        raise ValueError(f"{path}: photos listed more than once: {dup}")
    return dict(zip(df["photo"].str.strip(), df["mask_source"].fillna("").str.strip()))


# Per-photo columns copied from data/photo_credits.csv into every output row.
PHOTO_INFO_COLUMNS = ("mask_source", "batch", "lighting", "weather")


def load_photo_info(path=None):
    """Read data/photo_credits.csv as {mask_stem: {column: value}} for PHOTO_INFO_COLUMNS.

    Same rules as load_mask_sources (needs "photo" and "mask_source", no duplicate photos).
    batch, lighting and weather were added in run v3; if a credits file lacks one of them, its
    value is "" for every photo. Masks not listed (practice, SYNTHETIC) are simply absent;
    callers fill "" for them, like `category`.
    """
    import pandas as pd
    path = CREDITS_CSV if path is None else path       # looked up at call time (tests patch it)
    load_mask_sources(path)                            # same column and duplicate checks
    df = pd.read_csv(path, dtype=str)
    for col in PHOTO_INFO_COLUMNS:
        df[col] = df[col].fillna("").str.strip() if col in df.columns else ""
    df["photo"] = df["photo"].str.strip()
    return df.set_index("photo")[list(PHOTO_INFO_COLUMNS)].to_dict("index")


def photo_info_for(info, mask_stem):
    """The PHOTO_INFO_COLUMNS values for one mask, "" for each if the mask is not listed."""
    row = info.get(mask_stem, {})
    return {col: row.get(col, "") for col in PHOTO_INFO_COLUMNS}

def _img_shape(stim):
    """(rows, cols) of an ImageStimulus, dropping any color channels."""
    return tuple(stim.img_shape[:2])


def load_stimulus(path, condition, mask_path=None):
    """Load a scene and apply one preprocessing condition.

    Parameters
    ----------
    path : str or Path
        Scene image (PNG/JPG). Color images are converted to grayscale.
    condition : {"gray", "edges", "highlight"}
        "gray":      plain grayscale (rgb2gray). The baseline.
        "edges":     Scharr edge filter, then morphological dilation to thicken the edges,
                     then rescaled so the strongest edge = 1.
        "highlight": grayscale multiplied by the feature mask, so everything except the
                     feature (doorway, curb, step) goes black.
    mask_path : str or Path, optional
        Required for "highlight". Must be the same size as the scene.

    Returns
    -------
    stim : ImageStimulus
        2D grayscale image with values in [0, 1], used as relative electrode drive.

    Notes
    -----
    The "edges" rescaling keeps electrode drive in the same 0-1 range as the other
    conditions. Scharr outputs are otherwise small numbers that depend on image contrast.
    feature_contrast is a ratio, so it doesn't depend on this scaling.
    """
    if condition not in CONDITIONS:
        raise ValueError(f"condition must be one of {CONDITIONS}, not {condition!r}")

    gray = ImageStimulus(path).rgb2gray()           # always 2D, values in [0, 1]

    if condition == "gray":
        return gray

    if condition == "edges":
        edges = gray.filter("scharr").apply(dilation)  # edge magnitude, thickened
        peak = float(edges.data.max())
        if peak > 0:
            edges = edges.apply(lambda img: img / peak)
        return edges

    # condition == "highlight"
    if mask_path is None:
        raise ValueError("condition 'highlight' needs mask_path")
    mask = load_mask(mask_path, shape=_img_shape(gray))
    return gray.apply(lambda img: img * mask)


def antialias_for_implant(stim, implant):
    """Blur an image to the implant's electrode spacing so each electrode sees a local average.

    Why: pulse2percept 0.11.0 reads the image at each electrode CENTER only (point sampling,
    ``Implant.reshape_stim``). Thin features such as edges can fall between electrodes and
    vanish completely. On the synthetic door, the point-sampled "edges" image drove 0% of the
    electrodes on the 12x20 and 24x40 grids. Blurring first means every electrode responds to
    its neighborhood, which is roughly what a camera-based implant does when it downsamples
    video.

    The blur width follows scikit-image's anti-aliasing rule, sigma = (scale - 1) / 2, where
    scale = electrode spacing measured in image pixels (separately for rows and columns). We
    blur the full image instead of resizing it, so the image-to-retina geometry stays exactly
    what metrics.image_to_percept_grid assumes.

    PLACEHOLDER: confirm with mentor that anti-aliased sampling is the right model of the
    camera/processor.
    """
    rows, cols = implant.electrode_array.shape          # electrode grid, e.g. (6, 10)
    h, w = stim.img_shape[:2]                           # image size in pixels
    scale_r = (h - 1) / max(rows - 1, 1)                # pixels between electrode rows
    scale_c = (w - 1) / max(cols - 1, 1)                # pixels between electrode columns
    sigma = (max((scale_r - 1) / 2, 0), max((scale_c - 1) / 2, 0))
    return stim.apply(lambda img: gaussian_filter(img, sigma=sigma, mode="nearest"))


def simulate(scene_path, mask_path, implant, model, condition, antialias=True):
    """Run one simulation: scene -> preprocessing -> anti-aliasing -> implant -> model -> percept.

    Parameters
    ----------
    scene_path, mask_path : str or Path
        Scene image and its feature mask (the mask is only used by "highlight").
    implant : RetinalImplant
        From make_implant(). Must be the implant the model was built with.
    model : ScoreboardModel or AxonMapModel
        From make_model(kind, implant, ...).
    condition : {"gray", "edges", "highlight"}
    antialias : bool
        Blur the image to the electrode spacing before sampling (see antialias_for_implant).
        Leave True. False reproduces pulse2percept's raw point sampling, for comparison only.

    Returns
    -------
    percept : pulse2percept.percepts.Percept
        ``percept.data`` has shape (rows, cols, 1): brightness on the model's dva grid, with
        row 0 at the top of the visual field.
    """
    # In 0.11.0 the model already knows its implant. We accept `implant` anyway so the call
    # reads clearly, and check that the two match:
    if model.implant is not implant:
        raise ValueError("This model was built for a different implant. "
                         "Use make_model(kind, implant) for each implant.")
    stim = load_stimulus(scene_path, condition, mask_path=mask_path)
    if antialias:
        stim = antialias_for_implant(stim, implant)
    return model.predict_percept(stim)
