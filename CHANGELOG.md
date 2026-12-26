# Changelog

All notable changes to EZPy2STL are recorded here. Format loosely
follows [Keep a Changelog](https://keepachangelog.com/).

## [Unreleased]

### Added
- **Windows build (untested on real hardware).** `build_windows.ps1` freezes the
  app with PyInstaller and makes a zip plus an Inno Setup installer; a new
  workflow builds both on GitHub's Windows runners and attaches them to the
  release. The spec now builds for macOS or Windows, with a Windows icon and a
  bundled `VERSION` file for the update check. Not code-signed. The Windows
  build generates its own third-party notices (the committed file covers the
  macOS packages only).

### Fixed
- Browse in the Parameters panel now works with Windows paths (it refused any
  path containing a backslash); they are written with forward slashes.

### Changed
- Groundwork for Windows and Linux: per-user data and log folders follow each
  OS's convention (macOS locations are unchanged); "Open in OrcaSlicer" and
  "open the release page" are OS-aware (`EZPY2STL_SLICER` overrides the
  slicer path); the packaged version can come from a bundled `VERSION` file;
  scripts, autosave and file dialogs read and write UTF-8 explicitly, so
  non-ASCII text survives on Windows; build subprocesses no longer flash a
  console window on Windows. No change in behavior on macOS.

## [0.9.0]

### Added
- **Mesh scripts.** `manifold3d` and `numpy` are now dependencies and are
  bundled in the .app, so scripts can build faceted models (knurling,
  threads, lattices) with mesh booleans and write their own STL, the way
  OpenSCAD does, instead of going through build123d's slower solid kernel.
  New example and smoke tests: `tests/fixtures/mesh_example.py`,
  `tests/test_mesh_script.py`. Scripts that write STL directly get no
  STEP/3MF companions (those only come from `build123d.export_stl`).

### Changed
- build123d is now limited to `>=0.14.0,<0.15`.
- US spelling throughout ("license", "center", "color"), including the
  generated `THIRD_PARTY_NOTICES.md`, which is regenerated for all current
  dependencies.
- `ezpy2stl.spec` no longer collects scikit-learn (build123d 0.14 stopped
  needing it), and the .app no longer bundles numpy's test suites (about
  800 data files and thousands of test modules nothing imports at run time).
- `build_app.sh`'s smoke test now also checks `manifold3d` and the anyio
  backend.

### Fixed
- The .app could build but quit ~10 s after launch ("Server did not start"):
  anyio's asyncio backend (loaded by name at runtime) was missing from the
  bundle, so every sync endpoint including `/healthz` returned a 500. The spec
  now collects `anyio` itself instead of relying on a PyInstaller contrib hook,
  and a failed startup logs the last `/healthz` problem.
- `tools/generate_notices.py` refuses to run off macOS (it would silently drop
  macOS-only packages) and labels packages whose license is only in a file.

## [0.8.2]

### Added
- Help > Check for Updates...: checks GitHub on demand and says plainly
  whether you're up to date, an update is available, or why the check
  couldn't run.

### Fixed
- The launch-time update check could fail silently in the packaged app
  (the bundled Python has no usable certificate list, so HTTPS to GitHub
  failed verification). It now also trusts the certifi bundle shipped in
  the app, and a failed check is reported instead of hidden when you ask
  for it from the menu.

## [0.8.1]

### Fixed
- Settings written without a leading zero (`.8`, `-.5`, `8.`) or in exponent
  form (`1e-3`) now show up as editable fields in the parameter panel.

## [0.8.0]

### Added
- Update check: on launch the app asks GitHub for the latest release and,
  if it is newer, shows a banner with a Download button that opens the
  release page. Notify-only (the app isn't code-signed, so it can't replace
  itself). One request to api.github.com per launch, nothing identifying
  sent; set `EZPY2STL_NO_UPDATE_CHECK=1` to turn it off.
- Smoke tests that build the card-box script for real (`tests/fixtures/cardbox.py`)
  with the script's own deprecation warnings treated as errors, so a
  build123d change that breaks real scripts fails CI early.

### Changed
- build123d is limited to `>=0.12.0,<0.14` (the range actually tested).

## [0.7.2]

### Changed
- The disk image is now named with its version, `EZPy2STL-<version>.dmg`
  (read from `pyproject.toml`, which the release workflow already checks
  against the git tag), locally and on the GitHub Release.

## [0.7.1]

### Security
- Minimum Python raised from 3.10 to 3.11. The lockfile had to keep older
  Pillow (12.3.0) and dnspython (2.8.0) for 3.10, and GitHub raised ~40
  Dependabot alerts against those entries. The packaged app is built on a
  newer Python and is unaffected; the lockfile now has Pillow 13.0.0 and
  dnspython 2.9.1 only.

### Changed
- CI: the required `test` and `build` checks now run on every pull request
  (the file-path filter is gone, so a docs-only PR can't get stuck waiting).
- Dependabot/Claude branches are created without bypass; `main` changes only
  through pull requests.

## [0.7.0]

### Added
- **Dropdown parameters.** A string constant whose comment contains
  `[choice: a|b|c]` is shown as a dropdown instead of a free-text box, so only
  values the script understands can be picked.
- **Conditional parameters.** A comment tag `[when NAME=value]` shows a row only
  while parameter `NAME` has that value (case-insensitive; works with
  dropdowns and True/False switches). Settings for an unselected mode simply
  disappear. An unknown `NAME` never hides a row.
- Tests for both tags (22 front-end tests).

## [0.6.2]

### Fixed
- **0.6.1 shipped without two Three.js files** (`frontend/vendor/three/build/`),
  because a `build/` rule in `.gitignore` kept them out of git. The page's
  scripts failed to load, so the app opened but nothing responded. They are
  now committed. **Skip 0.6.1; use this release.**

### Added
- Tests that check the front-end files the page and its imports need are
  actually tracked by git, so this can't recur silently.

## [0.6.1]

### Security
- **No more third-party scripts.** Three.js, CodeMirror and the IBM Plex fonts
  are bundled in `frontend/vendor/` instead of loaded from CDNs. A CDN script
  ran in the same page that can POST to `/build` (run Python as you), so a
  compromised CDN file could have meant code execution. Side effect: the
  viewer and editor now work offline.
- The server now picks a free port at launch (was a fixed 8000, which could
  collide with another local server and be mistaken for ours) and confirms
  its own `/healthz` marker before opening the window.
- Requests whose `Host` header isn't localhost are refused (blocks DNS
  rebinding from web pages).

### Changed
- **Faster builds in the packaged app:** `--run-user-script` now runs before
  the GUI/server imports (uvicorn, pywebview, FastAPI) instead of after, so
  each Build no longer pays for a stack it never uses, and no longer opens the
  app log file.
- `build_app.sh` ad-hoc signs the bundle itself (after clearing Finder/iCloud
  attributes) and explains the common cause if signing fails.
- CI: tests run on every PR/tag; tag builds verify the tag matches the version
  files and CHANGELOG; the release job (the only one with write access)
  publishes the `.dmg` with the CHANGELOG section as release notes.
- Dependabot groups routine minor/patch updates into one weekly PR.
- `.gitignore`: also ignores `.step`/`.3mf` output, `.autosave.py` and tool caches.

### Added
- Tests for the file-serving whitelist (path-escape attempts), the Host
  check, autosave, `/open-in-slicer`, and the build fast path.
- Notices generator includes the bundled front-end libraries' licenses.

## [0.6.0]

### Added
- **Browse button** in the Parameters panel for file-path constants (names
  ending in `IMAGE`, `PATH` or `FILE`, or a `[browse]` tag in the comment):
  opens the native file picker (desktop app only) and writes the chosen path
  into the script.
- `build_app.sh` now smoke-tests the finished bundle (build123d, lib3mf,
  numpy, Pillow, potrace must import) and fails the build if any is missing,
  instead of leaving a broken `.app` that only fails when a script runs.
- `THIRD_PARTY_NOTICES.md` (generated by `tools/generate_notices.py`) and
  `LICENSE` now ship inside the `.app`; copyright line added.
- `LICENSE` (GPL-2.0-or-later) and a README license section; `license` field
  in `pyproject.toml`.

## [0.5.1]

### Changed
- CI build runner moved from `macos-14` (retired Nov 2, 2026) to `macos-15`.
- Lockfile bumped: urllib3 to 2.8.0+ and setuptools to 84.1.0+ to clear
  Dependabot alerts (none affect normal use of the app).

## [0.5.0]

### Added
- Bundled `pillow` and `potracer` so user scripts can read PNG/JPG files
  and trace them to vector shapes (used by the card-box generator's
  `LID_IMAGE` option; any script may import `PIL` / `potrace`).

### Notes
- Run `uv lock` after pulling so `uv.lock` picks up the two new packages.

## [0.4.2]

### Changed
- Toolbar button order: Open, Build, Save, Save As -- Build moved up
  next to Open rather than sitting after Save/Save As.
- View menu moved out of the button group entirely and pinned to the
  far right edge of the toolbar (same `margin-left: auto` pattern
  already used for the current-filename label), rather than sitting
  immediately after Build.

## [0.4.1]

### Fixed
- `pyproject.toml`'s `version` and `ezpy2stl.spec`'s
  `CFBundleShortVersionString` were never bumped alongside the
  v0.3.1/v0.4.0 releases (both still said 0.3.0) -- purely cosmetic,
  didn't affect functionality, but worth keeping accurate since
  they're the source the built .app's own version metadata comes
  from.

## [0.4.0]

### Added
- View menu (toolbar) with checkboxes to show/hide each panel:
  Parameters, Script editor, Console/output, Generated files, 3D
  viewer. Hidden panels vanish completely (not collapsed to a header
  bar); closing a panel also hides the divider that resizes it, since
  a divider with nothing to resize is a dead control. Closing the 3D
  viewer stretches the script/console column to full width instead of
  leaving a blank gap.
- State is in-memory/per-session only -- everything reopens on
  relaunch. Not persisted to disk (would need a small `desktop.py`
  API addition, similar to recent-files, if that's wanted later).

## [0.3.1]

### Changed
- Generated files list is now grouped by type: STLs first, STEP/3MF
  companions below. STEP/3MF are hidden by default behind a "Show
  STEP / 3MF" toggle in the panel header (view-only -- doesn't affect
  what actually gets exported).
- Generated files panel now has a fixed, draggable height (same
  divider pattern as Parameters/console) with its own scrollbar,
  instead of growing unbounded and pushing files off-screen with no
  way to reach them.

### Fixed
- `selectFile()`'s active-row highlighting looped over direct
  children only; broke once file rows were nested inside per-type
  group containers. Now walks all `.file-row` elements regardless of
  nesting.

## [0.3.0]

### Added
- Startup/crash logging to `~/Library/Logs/EZPy2STL/app.log`. The
  packaged app runs with no console window, so a launch failure was
  previously completely silent -- this is the only way to see what
  happened.
- Autosave: the script editor is saved to a recovery file every few
  seconds. On next launch, if a recovery copy exists, a banner offers
  to restore or discard it (never silently, so it can't clobber an
  intentional blank start).
- Recent files: the last 8 opened/saved files are tracked and
  available from a dropdown next to Open.
- Syntax highlighting and line numbers in the script editor (CodeMirror).
- STEP and 3MF files are now detected as build output alongside STL
  (previously STL-only). Non-STL formats are listed for
  download/OrcaSlicer but not previewed -- no loader for them in the
  current 3D viewer.
- Automatic STEP and 3MF export: any `export_stl(part, path)` call in
  a script now also produces sibling `.step` and `.3mf` files from the
  same in-memory part, regardless of whether the script asks for them.
  Wrapped in error handling throughout -- a failure in the bonus
  formats surfaces in the build output but never breaks the STL build
  itself.
- `download_file` native API: Download now goes through a native Save
  dialog instead of an HTML `<a download>` link, which turned out to
  be unreliable inside WKWebView (the desktop app's embedded browser
  engine) even though it worked fine in a plain browser tab.
- `tests/test_executor.py` (pytest) and `frontend/params.test.mjs`
  (Node's built-in test runner) covering the workspace-isolation
  logic, the auto STEP/3MF export mechanism, and parameter-detection
  logic.
- `frontend/params.js`: parameter-parsing logic extracted out of
  `app.js` so it's testable without a browser.

### Fixed
- A race condition where `hasNativeApi` could stay `false` even when
  running the real desktop app, if pywebview's ready event fired
  before the page finished registering the listener for it (made more
  likely once CodeMirror's CDN scripts started delaying page load).
  Save/Save As/Download would incorrectly claim they needed the
  desktop app.
- The initial auto-export implementation assumed a plain
  `build123d.export_3mf(part, path)` function; the real API is a
  separate `Mesher` class (`Mesher().add_shape(part).write(path)`).
- A `subprocess.TimeoutExpired.stdout`/`.stderr` type inconsistency
  (can come back as `None`, `str`, or raw `bytes` depending on timing)
  that could crash the timeout-handling path itself.

## [0.2.1]
### Added
- CI check that builds (but doesn't publish) on every pull request
  touching dependency or app files -- catches a broken Dependabot
  update before merging, not after.
- Documented the merge discipline in the README: pull a Dependabot
  branch and smoke-test/rebuild locally before merging, one PR at a
  time.

## [0.2.0]
### Fixed
- `lib3mf`'s compiled binary wasn't being bundled by PyInstaller
  (`collect_all` didn't reach it), which broke every build in the
  packaged `.app` since `import build123d` pulls it in unconditionally
  via `build123d.mesher`.
### Added
- Draggable panel dividers: script/viewer split, and within the left
  column, Parameters/script and script/console splits.
- Native window is explicitly resizable.
- Editor starts blank instead of pre-loading a default example script.

## [0.1.0]
Initial release.
- FastAPI + build123d backend; converts a Python build123d script to
  STL and previews it in a Three.js viewer, oriented to match how it
  would sit on a print bed.
- Native desktop shell via pywebview (`desktop.py`), with real
  Open/Save/Save As dialogs -- not possible from a plain browser tab,
  since browsers never expose a picked file's real filesystem path to
  JavaScript.
- Multi-file build output support (a script can produce more than one
  STL).
- "Open in OrcaSlicer" per output file.
- Auto-detected parameter panel: any top-level `NAME = value  #
  comment` line in the loaded script becomes an editable form control.
- Standalone `.app` packaging via PyInstaller, bundling build123d/OCP
  directly (no separate Python install required to run it).
- GitHub Actions: automated `.app`/`.dmg` build + GitHub Release on
  tag push; Dependabot for `uv` and `github-actions` ecosystems.
