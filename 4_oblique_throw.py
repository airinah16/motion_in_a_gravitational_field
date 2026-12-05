import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation
from matplotlib.widgets import Button

plt.rcParams["keymap.back"] = []
plt.rcParams["keymap.forward"] = []
plt.rcParams["keymap.home"] = []

# --- Physical parameters (try alpha_deg = 30, 45, 60!) ---
v0 = 30.0          # initial velocity [m/s]
alpha_deg = 60.0   # launch angle [degrees]
g = 10.0           # gravitational acceleration [m/s^2]
INTERVAL_MS = 55   # increase this value for even slower motion

alpha = float(np.radians(alpha_deg))
v0x = v0 * float(np.cos(alpha))
v0y = v0 * float(np.sin(alpha))

t_up = v0y / g
T = 2 * t_up
h_max = v0y**2 / (2 * g)
R = (v0**2 * float(np.sin(2 * alpha))) / g

# Reference trajectory for optimal angle (45° -> maximum range R_max)
R_max = v0**2 / g
T_45 = 2 * v0 * float(np.sin(np.pi / 4)) / g
t_ref = np.linspace(0, T_45, 120)
x_ref = v0 * float(np.cos(np.pi / 4)) * t_ref
h_ref = v0 * float(np.sin(np.pi / 4)) * t_ref - 0.5 * g * t_ref**2
h_max_45 = v0**2 / (4 * g)

# Slow ascent + brief pause at peak + slow descent + pause at impact
t_anim = np.concatenate([
    np.linspace(0, t_up, 120),
    np.full(22, t_up),
    np.linspace(t_up, T, 120),
    np.full(30, T),
])
x_all = v0x * t_anim
h_all = v0y * t_anim - 0.5 * g * t_anim**2
vy_all = v0y - g * t_anim

# --- Figure setup ---
fig, (ax, ax_info) = plt.subplots(
    1, 2, figsize=(12.6, 6.2), gridspec_kw={"width_ratios": [1.85, 1.15]}
)
fig.subplots_adjust(left=0.06, right=0.98, top=0.90, bottom=0.17, wspace=0.08)
fig.suptitle(rf"4. Oblique Throw ($v_0 = {v0:.0f}$ m/s, $\alpha = {alpha_deg:.0f}^\circ$)",
             fontsize=14, fontweight="bold")

y_top = max(h_max, h_max_45) + 22
ax.set_xlim(-10, R_max + 26)
ax.set_ylim(-28, y_top)
ax.set_aspect("equal", adjustable="box")
ax.axhline(0, color="black", linewidth=2)
ax.axvline(0, color="gray", linewidth=1)
ax.set_xlabel("x [m]")
ax.set_ylabel("h [m]")
ax.grid(True, alpha=0.3)

# Reference 45° trajectory (R_max) and current trajectory guide
ax.plot(x_ref, h_ref, color="#F59E0B", linestyle=":", linewidth=1.5,
        label=rf"Reference $\alpha=45^\circ$ ($R_{{\max}}={R_max:.0f}$ m)", zorder=1)
ax.plot(R_max, 0, "D", color="#D97706", markersize=6, zorder=4)
ax.plot(x_all, h_all, color="#94A3B8", linestyle="--", linewidth=1.1, zorder=1)

# Dimension arrow for h_max at trajectory midpoint (x = R/2)
ax.annotate(
    "", xy=(R / 2, h_max), xytext=(R / 2, 0),
    arrowprops={"arrowstyle": "<->", "color": "#C53030", "lw": 1.4, "ls": "--"},
)
ax.text(R / 2 + 1.8, h_max * 0.45, rf"$h_{{\max}} = {h_max:.1f}$ m", color="#C53030",
        fontsize=9.5, fontweight="bold", ha="left", va="center")

# Dimension arrow for range R
ax.annotate(
    "", xy=(R, -10), xytext=(0, -10),
    arrowprops={"arrowstyle": "<->", "color": "#0F5156", "lw": 1.6},
)
ax.text(R / 2, -13.5, rf"$R = {R:.1f}\,\mathrm{{m}}$ (range)", color="#0F5156",
        fontsize=10.5, fontweight="bold", ha="center", va="top")

# Gravity vector g (constant)
ax.quiver([R_max + 12], [y_top - 6], [0], [-14], angles="xy", scale_units="xy", scale=1,
          color="#C53030", width=0.007)
ax.text(R_max + 14.5, y_top - 14, r"$\vec{g}$", color="#C53030", fontsize=13)

# Animated elements
trajectory, = ax.plot([], [], color="#1B365D", linewidth=2.4, zorder=2)
ball, = ax.plot([], [], "o", color="#1B365D", markersize=10, zorder=6)
proj_h, = ax.plot([], [], ":", color="gray", linewidth=1)
proj_v, = ax.plot([], [], ":", color="gray", linewidth=1)

v_scale = 1.3
vec_vx = ax.quiver([0], [0], [v0x], [0], angles="xy", scale_units="xy",
                   scale=v_scale, color="#2563EB", width=0.008,
                   label=r"$\vec{v}_{0x} = v_0\cos\alpha$ (const.)", zorder=4)
vec_vy = ax.quiver([0], [0], [0], [v0y], angles="xy", scale_units="xy",
                   scale=v_scale, color="#15803D", width=0.008,
                   label=r"$\vec{v}_y(t) = v_0\sin\alpha - gt$", zorder=4)
vec_v = ax.quiver([0], [0], [v0x], [v0y], angles="xy", scale_units="xy",
                  scale=v_scale, color="#C53030", width=0.010,
                  label=r"$\vec{v}(t)$ resultant", zorder=5)
ax.legend(loc="upper left", fontsize=8.5)

# Peak and impact highlights
peak_dot, = ax.plot([], [], "o", color="#C53030", markersize=14, alpha=0.4, zorder=4)
peak_text = ax.text(
    R / 2, h_max + 4.5,
    rf"PEAK: $v_y = 0$, $t_{{\mathrm{{up}}}} = {t_up:.2f}$ s",
    color="#C53030", fontsize=9.2, fontweight="bold", ha="center",
    bbox={"boxstyle": "round,pad=0.25", "facecolor": "#FEF2F2", "edgecolor": "#C53030"},
    visible=False,
)
impact_dot, = ax.plot([], [], "o", color="#0F5156", markersize=13, alpha=0.4, zorder=4)
impact_text = ax.text(
    R + 2, 6,
    f"IMPACT:\nR = {R:.1f} m\nT = {T:.2f} s",
    color="#0F5156", fontsize=9, fontweight="bold", ha="left",
    bbox={"boxstyle": "round,pad=0.25", "facecolor": "#ECFEFF", "edgecolor": "#0F5156"},
    visible=False,
)

# Formulas panel
ax_info.axis("off")
formulas = (
    "Formulas:\n\n"
    r"$v_{0x} = v_0\cos\alpha, \quad v_{0y} = v_0\sin\alpha$" + "\n\n"
    r"$x(t) = v_0\cos\alpha \cdot t$" + "\n"
    r"$h(t) = v_0\sin\alpha \cdot t - \frac{1}{2}gt^2$" + "\n\n"
    r"$h_{\max} = \frac{v_0^2 \sin^2\alpha}{2g}, \quad t_{\mathrm{up}} = \frac{v_0\sin\alpha}{g}$" + "\n\n"
    r"$T = \frac{2v_0\sin\alpha}{g}, \quad R = \frac{v_0^2 \sin 2\alpha}{g}$" + "\n\n"
    r"$R_{\max} = \frac{v_0^2}{g}$ (for $\alpha = 45^\circ$)"
)
ax_info.text(0.02, 0.97, formulas, fontsize=10.8, va="top",
             bbox={"boxstyle": "round,pad=0.5", "facecolor": "#F1F5FB", "edgecolor": "#CBD5E1"})
live_text = ax_info.text(0.02, 0.34, "", fontsize=9.8, va="top", family="monospace",
                         bbox={"boxstyle": "round,pad=0.45", "facecolor": "#FEFCE8", "edgecolor": "#CA8A04"})
ax_info.text(0.02, 0.02, "Keys: [Space] Pause  |  [←/→] Step by step  |  [R] Restart",
             fontsize=8.6, color="#475569")

state = {"paused": False, "idx": 0}


def draw_frame(idx):
    t = t_anim[idx]
    x = x_all[idx]
    h = h_all[idx]
    vx = v0x
    vy = vy_all[idx]
    v_mag = float(np.hypot(vx, vy))
    angle_t = float(np.degrees(np.arctan2(vy, vx)))

    trajectory.set_data(x_all[: idx + 1], h_all[: idx + 1])
    ball.set_data([x], [h])

    for q, (u, w) in [(vec_vx, (vx, 0)), (vec_vy, (0, vy)), (vec_v, (vx, vy))]:
        q.set_offsets([[x, h]])
        q.set_UVC([u], [w])

    dx_v, dy_v = vx / v_scale, vy / v_scale
    proj_h.set_data([x, x + dx_v], [h + dy_v, h + dy_v])
    proj_v.set_data([x + dx_v, x + dx_v], [h, h + dy_v])

    if t >= t_up - 1e-6:
        peak_dot.set_data([R / 2], [h_max])
        peak_text.set_visible(True)
    else:
        peak_dot.set_data([], [])
        peak_text.set_visible(False)

    at_impact = t >= T - 1e-6
    if at_impact:
        impact_dot.set_data([R], [0])
        impact_text.set_visible(True)
    else:
        impact_dot.set_data([], [])
        impact_text.set_visible(False)

    if state["paused"]:
        status = "PAUSED"
    elif abs(vy) < 0.6:
        status = "PEAK (vy = 0)"
    elif at_impact:
        status = "IMPACT"
    else:
        status = "Rising" if vy > 0 else "Falling"

    live_text.set_text(
        f"Status: {status}\n"
        f"R = {R:.1f} m  (R_max@45° = {R_max:.0f} m)\n"
        f"t     = {t:5.2f} s  (t_up={t_up:.2f}s, T={T:.2f}s)\n"
        f"x, h  = {x:5.1f} m, {h:5.1f} m\n"
        f"vx    = {vx:5.1f} m/s  (constant)\n"
        f"vy    = {vy:+6.1f} m/s\n"
        f"|v|   = {v_mag:5.1f} m/s  (α(t) = {angle_t:+5.1f}°)"
    )


def update(_frame):
    if not state["paused"]:
        state["idx"] = (state["idx"] + 1) % len(t_anim)
    draw_frame(state["idx"])


ax_btn_pause = fig.add_axes((0.14, 0.03, 0.15, 0.06))
ax_btn_reset = fig.add_axes((0.32, 0.03, 0.12, 0.06))
btn_pause = Button(ax_btn_pause, "Pause", color="#E2E8F0", hovercolor="#CBD5E1")
btn_reset = Button(ax_btn_reset, "Restart", color="#E2E8F0", hovercolor="#CBD5E1")


def toggle_pause(_event=None):
    state["paused"] = not state["paused"]
    btn_pause.label.set_text("Resume" if state["paused"] else "Pause")
    draw_frame(state["idx"])
    fig.canvas.draw_idle()


def reset_anim(_event=None):
    state["idx"] = 0
    draw_frame(0)
    fig.canvas.draw_idle()


def on_key(event):
    if event.key == " ":
        toggle_pause()
    elif event.key in ("r", "R"):
        reset_anim()
    elif event.key == "right":
        state["paused"] = True
        btn_pause.label.set_text("Resume")
        state["idx"] = min(state["idx"] + 1, len(t_anim) - 1)
        draw_frame(state["idx"])
        fig.canvas.draw_idle()
    elif event.key == "left":
        state["paused"] = True
        btn_pause.label.set_text("Resume")
        state["idx"] = max(state["idx"] - 1, 0)
        draw_frame(state["idx"])
        fig.canvas.draw_idle()


btn_pause.on_clicked(toggle_pause)
btn_reset.on_clicked(reset_anim)
fig.canvas.mpl_connect("key_press_event", on_key)

draw_frame(0)
ani = FuncAnimation(fig, update, interval=INTERVAL_MS, cache_frame_data=False)
plt.show()
