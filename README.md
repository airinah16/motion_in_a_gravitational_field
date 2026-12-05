# Motion in a Gravitational Field — Interactive 9th-Grade Physics App

An interactive cross-platform desktop application (`PySide6` + `Matplotlib` + `NumPy` + `Pillow`) built for teaching and studying **Motion in a Gravitational Field** (*Mișcarea în câmp gravitațional*, 9th-grade Classical Mechanics).

> **Standalone Downloads:** Pre-built portable applications for **Windows (`.exe`)**, **Linux (`.tar.gz`)**, and **macOS (`.app`)** are automatically published on the [**Releases**](../../releases) page — no Python installation required.

---

## Gravitational Motion Animations

All animations below are rendered directly by the application's built-in off-screen GIF exporter (without UI buttons), preserving exact milestone highlights at **PEAK** ($v_y = 0$) and **IMPACT** ($h = 0$).

---

### 1. Free Fall

A body released from rest ($v_0 = 0$) at initial height $h_0$ under constant gravitational acceleration $\vec{g}$:

$$h(t) = h_0 - \frac{1}{2}gt^2, \qquad v(t) = -gt, \qquad t_f = \sqrt{\frac{2h_0}{g}}, \qquad |v_{\max}| = \sqrt{2gh_0}$$

<p align="center">
  <img src="assets/animations/1_free_fall.gif" alt="1. Free Fall Animation" width="880">
</p>

---

### 2. Vertical Throw (Upward & Downward)

Vertical launch along the $Oy$ axis with initial speed $v_0$ (from ground level $h_0 = 0$ or an elevated height $h_0 > 0$). During upward motion, velocity decreases linearly until reaching $v = 0$ at maximum height $h_{\max}$, followed by symmetric free fall:

$$h(t) = h_0 \pm v_0 t - \frac{1}{2}gt^2, \qquad v(t) = \pm v_0 - gt, \qquad h_{\max} = h_0 + \frac{v_0^2}{2g}, \qquad t_{\mathrm{up}} = \frac{v_0}{g}$$

<p align="center">
  <img src="assets/animations/2_vertical_throw_upward.gif" alt="2. Vertical Throw Upward Animation" width="880">
</p>

<details>
  <summary><b>View Sub-Mode: Vertical Throw Downward (from height h₀)</b></summary>
  <br>
  <p align="center">
    <img src="assets/animations/2b_vertical_throw_downward.gif" alt="2b. Vertical Throw Downward Animation" width="880">
  </p>
</details>

---

### 3. Horizontal Throw

Superposition of **uniform rectilinear motion** along $Ox$ ($v_x = v_0 = \text{const.}$) and **free fall** along $Oy$ from launch height $h_0$:

$$x(t) = v_0 t, \qquad h(t) = h_0 - \frac{1}{2}gt^2, \qquad t_f = \sqrt{\frac{2h_0}{g}}, \qquad d = v_0\sqrt{\frac{2h_0}{g}}$$

<p align="center">
  <img src="assets/animations/3_horizontal_throw.gif" alt="3. Horizontal Throw Animation" width="880">
</p>

---

### 4. Oblique Throw

Projectile launched with initial speed $v_0$ at angle $\alpha \in (0^\circ, 90^\circ)$ above the horizontal (compared against the optimal $\alpha = 45^\circ$ maximum-range reference trajectory):

$$x(t) = (v_0\cos\alpha)\,t, \qquad h(t) = h_0 + (v_0\sin\alpha)\,t - \frac{1}{2}gt^2, \qquad h_{\max} = h_0 + \frac{v_0^2\sin^2\alpha}{2g}, \qquad R = \frac{v_0^2\sin 2\alpha}{g}$$

<p align="center">
  <img src="assets/animations/4_oblique_throw.gif" alt="4. Oblique Throw Animation" width="880">
</p>

---

## Interactive Desktop Features

- **Unified Desktop Launcher (`main.py`)**:
  - Single-window interface with visual motion cards (LaTeX-formatted equations + vector diagrams) and Simulation Workspace.
  - Instant **RO / EN** bilingual switching across all UI controls, formulas, and plot annotations.
- **Classroom-Ready Playback & Step-by-Step Controls**:
  - Native toolbar: `[⏮ Step -]`, `[⏯ Play/Pause]`, `[⏭ Step +]`, `[↺ Restart]`, interactive time scrubber, inline playback speed pills (`0.25x`–`2.0x`), and window-wide keyboard shortcuts (`Space`, `←`, `→`, `R`, `Esc`, `1`–`4`).
  - Step-by-step snaps directly onto exact `PEAK` and `IMPACT` milestones without getting stuck on duplicate frames.
- **Uncluttered „Study Mode” Selector** (one active toolset at a time, defaulting to *1. Standard / Theoretical*):
  1. *Standard / Theoretical* — textbook baseline demo ready for immediate classroom explanation.
  2. *Custom Parameters* — configure $v_0, \alpha, h_0 \ge 0$, and $g$ presets (`10.0` Textbook, `9.81` Earth, `1.62` Moon, `3.72` Mars, or custom); previews only the initial $t = 0$ state until **Run Animation** is clicked.
  3. *Parallel Comparison* — animate two trajectories simultaneously ($30^\circ$ vs $60^\circ$ complementary angles, Free Fall vs Horizontal Throw from the same $h_0$, Earth vs Moon, or custom).
  4. *Synchronized Kinematic & Mechanical Energy Graphs* — real-time $h(t)$, $v_y(t)$, and Conservation of Mechanical Energy ($E_k, E_p, E_m$).
  5. *Stroboscopic Markers* — equal-time positions with optional $Ox/Oy$ projection lines.
  6. *Target / Problem Checker* — solve an exercise on paper, place a visual target on the graph, and run the simulation to verify.
- **Clean High-Resolution GIF & PNG Export**:
  - Off-screen `Pillow` + `Matplotlib Agg` rendering (zero UI buttons, zero external `ffmpeg`/`ImageMagick` requirement).
  - Screen-matched resolution (`Auto`, `Full HD 1080p`, `2K QHD`, `4K UHD`), choice between **Current Parameters** or **Theoretical Baseline**, and **Complete View** or **Trajectory Plot Only**.

---

## Project Structure

```text
motion_in_a_gravitational_field/
├── main.py                          # Application entry point & CLI flags
├── pyproject.toml                   # Dependencies, ruff & pytest configuration
├── assets/animations/               # Showcase GIF animations displayed in README
├── app/
│   ├── physics/                     # Analytical physics models & milestone solvers
│   ├── rendering/                   # UI-agnostic Matplotlib scene & card renderers
│   ├── export/                      # Atomic off-screen GIF & high-DPI PNG exporter
│   ├── i18n/                        # Bilingual dictionaries (RO / EN)
│   └── ui/                          # PySide6 main window, screens, playback bar & panels
├── packaging/
│   └── gravitational_motion.spec    # Cross-platform PyInstaller build specification
├── tests/                           # Physics, export, and headless Qt UI test suites
└── .github/workflows/release.yml    # Multi-OS build, binary self-test & GitHub Release CI
```

---

## Running Locally from Source

```bash
python -m venv .venv
source .venv/bin/activate   # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python main.py
```

Optional CLI flags:
```bash
python main.py --case 4 --lang en
```

Run tests & linter:
```bash
QT_QPA_PLATFORM=offscreen pytest -v
ruff check app main.py tests
```

---

## Automated Multi-OS Releases (Windows, Linux, macOS)

Pushing a `v*` Git tag triggers `.github/workflows/release.yml` (running natively on Node 24 GitHub Actions) to execute unit tests, build standalone applications for **Windows (`GravitationalMotion-Windows-x64.exe`)**, **Linux (`GravitationalMotion-Linux-x64.tar.gz`)**, and **macOS (`GravitationalMotion-macOS.zip`)**, self-test each compiled binary headlessly, and publish a GitHub Release with `SHA256SUMS.txt`:

```bash
git tag v1.0.1
git push origin v1.0.1
```
