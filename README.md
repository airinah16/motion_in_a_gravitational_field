# Motion in a Gravitational Field — Interactive 9th-Grade Physics App

An interactive cross-platform desktop application (`PySide6` + `Matplotlib` + `NumPy` + `Pillow`) built for teaching and studying **Motion in a Gravitational Field** (*Mișcarea în câmp gravitațional*, 9th-grade Classical Mechanics).

---

## Key Features

- **Unified Desktop Launcher (`main.py`)**:
  - Single-window interface with visual motion cards (LaTeX-formatted equations + vector diagrams) and Simulation Workspace.
  - Instant **RO / EN** bilingual switching across all UI controls, formulas, and plot annotations.
- **4 Core Gravitational Motions (plus Vertical Throw Downward)**:
  1. **Free Fall** ($v_0 = 0$ from $h_0$)
  2. **Vertical Throw** (Upward $\uparrow$ and Downward $\downarrow$, supporting launch height $h_0 \ge 0$)
  3. **Horizontal Throw** (Uniform $Ox$ + Free Fall $Oy$)
  4. **Oblique Throw** (Angle $\alpha$, optional launch height $h_0 \ge 0$, and $45^\circ$ reference parabola)
- **Classroom-Ready Playback & Step-by-Step Controls**:
  - Native toolbar: `[⏮ Step -]`, `[⏯ Play/Pause]`, `[⏭ Step +]`, `[↺ Restart]`, interactive time scrubber, inline playback speed pills (`0.25x`–`2.0x`), and window-wide keyboard shortcuts (`Space`, `←`, `→`, `R`, `Esc`, `1`–`4`).
  - Automatic playback preserves brief visual holds & highlight badges at **PEAK** ($v_y = 0$) and **IMPACT** ($h = 0$).
  - Step-by-step snaps directly onto exact `PEAK` and `IMPACT` milestones without getting stuck on duplicate frames.
- **Uncluttered „Study Mode” Selector** (one active toolset at a time, defaulting to *1. Standard / Theoretical*):
  1. *Standard / Theoretical* — textbook baseline demo ready for immediate explanation.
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

Pushing a `v*` Git tag triggers `.github/workflows/release.yml` to run unit tests, build standalone applications for **Windows (`GravitationalMotion-Windows-x64.exe`)**, **Linux (`GravitationalMotion-Linux-x64.tar.gz`)**, and **macOS (`GravitationalMotion-macOS.zip`)**, self-test each compiled binary headlessly, and publish a GitHub Release with `SHA256SUMS.txt`:

```bash
git tag v1.0.0
git push origin v1.0.0
```
