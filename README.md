# What Survives? A Simulated Prosthetic Vision Project

## Research question

How do **implant resolution**, **perceptual model** and **image preprocessing** affect whether
navigation-critical features (doorways, curb edges, steps) remain detectable in simulated
retinal-implant vision?

Simulations use [pulse2percept](https://github.com/pulse2percept/pulse2percept) (installed
version pinned in `requirements.txt`).

## Setup

Requires Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run the tests:

```bash
pytest
```

Open the notebooks:

```bash
jupyter notebook notebooks/
```

> **macOS note:** pulse2percept 0.11.0 switches matplotlib to the `TkAgg` backend on import, and
> Homebrew's Python has no Tk. In notebooks, import `pulse2percept` *before*
> `matplotlib.pyplot`, then run `%matplotlib inline` (see `notebooks/00_gallery_examples.ipynb`).

## Folder layout

```
data/
  scenes/     input images (photos of doorways, curbs, steps)
  masks/      binary masks marking the feature in each scene (same filename as the scene)
notebooks/    exploration and analysis notebooks
src/          reusable pipeline code (simulation + metrics)
tests/        pytest checks for src/
results/      generated figures and tables
```

Any file whose name contains `SYNTHETIC` / `synthetic` was generated in code for testing and is
**not** real data.

## Project log

## Acknowledgments

This project uses pulse2percept, an open-source (BSD 3-Clause) simulation framework for bionic
vision. The notebook `notebooks/00_gallery_examples.ipynb` adapts examples from the
pulse2percept gallery, credited inline.

> M. Beyeler, G. M. Boynton, I. Fine, A. Rokem (2017). pulse2percept: A Python-based
> simulation framework for bionic vision. *Proceedings of the 16th Python in Science
> Conference (SciPy)*, pp. 81–88. doi:[10.25080/shinma-7f4c6e7-00c](https://doi.org/10.25080/shinma-7f4c6e7-00c)
