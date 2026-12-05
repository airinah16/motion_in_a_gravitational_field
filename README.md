# Motion in a Gravitational Field — Interactive 9th-Grade Physics App

An interactive cross-platform desktop application (`PySide6` + `Matplotlib` + `NumPy` + `Pillow`) built for teaching and studying **Motion in a Gravitational Field** (*Mișcarea în câmp gravitațional*, 9th-grade Classical Mechanics).

## Features

- **Unified Desktop Launcher (`main.py`)**: Single window with a clean Home Menu (`1`–`4` cards) and Simulation Workspace, supporting instant **RO / EN** bilingual switching.
- **4 Core Gravitational Motions (plus Vertical Throw Downward)**:
  1. **Free Fall** ($v_0 = 0$ from $h_0$)
  2. **Vertical Throw** (Upward $\uparrow$ and Downward $\downarrow$, supporting launch height $h_0 \ge 0$)
  3. **Horizontal Throw** (Uniform $Ox$ + Free Fall $Oy$)
  4. **Oblique Throw** (Angle $\alpha$, optional launch height $h_0 \ge 0$, and $45^\circ$ reference parabola)
- **Overhauled Playback & Step-by-Step Controls**:
  - Native PySide6 toolbar: `[⏮ Step -]`, `[⏯ Play/Pause]`, `[⏭ Step +]`, `[↺ Restart]`, interactive time slider, playback speed (`0.25x`–`2.0x`), and window-wide keyboard shortcuts (`Space`, `←`, `→`, `R`, `Esc`).
  - Automatic playback preserves brief visual holds & highlight badges at **PEAK** ($v_y = 0$) and **IMPACT** ($h = 0$).
  - Step-by-step snaps directly onto exact `PEAK` and `IMPACT` milestones without getting stuck on frozen frames.
- **Clean Off-Screen GIF & 300-DPI PNG Export**:
  - Zero UI buttons or keyboard hints inside exported media.
  - Choose between **Current Parameters** or **Theoretical / Default Variant**, and between **Complete View (Plot + Formulas)** or **Trajectory Plot Only**.
- **Uncluttered „Study Mode” Menu** (one active toolset at a time, defaulting to *Theoretical / Standard*):
  1. *Standard / Theoretical* (default classroom presentation)
  2. *Custom Parameters* ($v_0, \alpha, h_0 \ge 0, g$ presets for Textbook `10`, Earth `9.81`, Moon `1.62`, Mars `3.72`, or custom — shows only the initial $t=0$ state until you press **Run Animation**)
  3. *Parallel Comparison* (e.g., complementary angles $30^\circ$ vs $60^\circ$, Free Fall vs Horizontal Throw from the same $h_0$, Earth vs Moon)
  4. *Synchronized Kinematic & Mechanical Energy Graphs* ($h(t)$, $v_y(t)$, and Conservation of Mechanical Energy $E_k, E_p, E_m$)
  5. *Stroboscopic Markers* (equal-time positions with optional $Ox/Oy$ projection lines)
  6. *Target / Problem Checker* (solve on paper, place your predicted target, and run to verify!)

## Running Locally

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python main.py
```

Optional CLI flags:
```bash
python main.py --case 4 --lang en   # Jump directly to Oblique Throw in English
```

## Automated Multi-OS Releases (Windows, Linux, macOS)

Pushing a version tag automatically triggers `.github/workflows/release.yml` to run linting/tests, package standalone binaries with PyInstaller on `windows-latest`, `ubuntu-latest`, and `macos-latest`, and attach them to a GitHub Release:

```bash
git tag v1.0.0
git push origin v1.0.0
```
