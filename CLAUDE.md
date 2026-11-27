# What Survives? A Simulated Prosthetic Vision Project

Research question: how do implant resolution, perceptual model and image preprocessing
affect whether navigation-critical features (doorways, curb edges, steps) stay
detectable in simulated retinal-implant vision? Built on pulse2percept.

## Rules for every session

- The user is learning Python. Before each phase or major step, explain in 2–3 sentences
  what you are about to do and why.
- Ask before doing anything outside this project folder.
- **Never invent results or numbers.** Every number or figure must come from code that was
  actually run. Test images must be clearly labeled synthetic (filenames start with
  `SYNTHETIC_` and results files contain `synthetic`).
- **Check every pulse2percept call** against the installed version's docs or source before
  relying on it. APIs change between versions. A read-only clone of the source is at
  `../pulse2percept-reference`, but the *installed* package in `.venv` is the authority.
- **Commits and PRs:** no "Co-Authored-By", no "Generated with Claude Code", no AI markers
  of any kind. Write plain, descriptive messages in the user's voice.
- Make small commits after each phase or change that works.
- Values marked `PLACEHOLDER: confirm with mentor` (e.g. rho, axlambda) must not be
  presented as final.

## Environment

- Python 3.12 virtualenv at `.venv` (`source .venv/bin/activate`).
- Install with `pip install -r requirements.txt`.
- Run tests with `pytest`.
