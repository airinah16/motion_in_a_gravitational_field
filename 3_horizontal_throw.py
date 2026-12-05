import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation
from matplotlib.widgets import Button

plt.rcParams["keymap.back"] = []
plt.rcParams["keymap.forward"] = []
plt.rcParams["keymap.home"] = []

# --- Physical parameters ---
h_max = 45.0       # launch height [m]
v0 = 20.0          # initial horizontal velocity [m/s]
g = 10.0           # gravitational acceleration [m/s^2]
INTERVAL_MS = 60   # increase this value for even slower motion

t_f = float(np.sqrt(2 * h_max / g))
d = v0 * t_f
v_max = float(np.sqrt(v0**2 + 2 * g * h_max))
alpha_max = float(np.degrees(np.arctan2(g * t_f, v0)))

t_anim = np.concatenate([np.linspace(0, t_f, 210), np.full(35, t_f)])
x_all = v0 * t_anim
h_all = h_max - 0.5 * g * t_anim**2
vy_all = -g * t_anim

# --- Figure setup ---
fig, (ax, ax_info) = plt.subplots(
    1, 2, figsize=(12.2, 6.2), gridspec_kw={"width_ratios": [1.8, 1.15]}
)
fig.subplots_adjust(left=0.06, right=0.98, top=0.90, bottom=0.17, wspace=0.08)
fig.suptitle("3. Horizontal Throw (Uniform Motion on Ox + Free Fall on Oy)",
             fontsize=14, fontweight="bold")

ax.set_xlim(-14, d + 24)
ax.set_ylim(-26, h_max + 12)
ax.set_aspect("equal", adjustable="box")
ax.axhline(0, color="black", linewidth=2)
ax.axvline(0, color="gray", linewidth=1)
ax.set_xlabel("x [m]")
ax.set_ylabel("h [m]")
ax.grid(True, alpha=0.3)

# Full parabola guide (dashed)
ax.plot(x_all, h_all, color="#94A3B8", linestyle="--", linewidth=1.1, zorder=1)

# Fixed dimension arrows for h_max and horizontal distance d
ax.annotate(
    "", xy=(-6, h_max), xytext=(-6, 0),
    arrowprops={"arrowstyle": "<->", "color": "#1B365D", "lw": 1.5},
)
ax.text(-7.5, h_max / 2, r"$h_{\max}$" + f"\n{h_max:.0f} m", color="#1B365D",
        fontsize=10, fontweight="bold", ha="right", va="center")

ax.annotate(
    "", xy=(d, -10), xytext=(0, -10),
    arrowprops={"arrowstyle": "<->", "color": "#0F5156", "lw": 1.6},
)
ax.text(d / 2, -13.5, rf"$d = {d:.1f}\,\mathrm{{m}}$ (range)", color="#0F5156",
        fontsize=10.5, fontweight="bold", ha="center", va="top")

# Gravity vector g (constant)
ax.quiver([d * 0.88], [h_max], [0], [-14], angles="xy", scale_units="xy", scale=1,
          color="#C53030", width=0.008)
ax.text(d * 0.88 + 2.5, h_max - 8, r"$\vec{g}$", color="#C53030", fontsize=13)

# Animated elements
trajectory, = ax.plot([], [], color="#1B365D", linewidth=2.4, zorder=2)
ball, = ax.plot([], [], "o", color="#1B365D", markersize=10, zorder=6)
proj_h, = ax.plot([], [], ":", color="gray", linewidth=1)
proj_v, = ax.plot([], [], ":", color="gray", linewidth=1)

v_scale = 1.6
vec_vx = ax.quiver([0], [h_max], [v0], [0], angles="xy", scale_units="xy",
                   scale=v_scale, color="#2563EB", width=0.009,
                   label=r"$\vec{v}_x = \vec{v}_0$ (const.)", zorder=4)
vec_vy = ax.quiver([0], [h_max], [0], [0], angles="xy", scale_units="xy",
                   scale=v_scale, color="#15803D", width=0.009,
                   label=r"$\vec{v}_y(t) = -gt$", zorder=4)
vec_v = ax.quiver([0], [h_max], [v0], [0], angles="xy", scale_units="xy",
                  scale=v_scale, color="#C53030", width=0.011,
                  label=r"$\vec{v}(t)$ resultant", zorder=5)
ax.legend(loc="lower left", fontsize=9)

impact_dot, = ax.plot([], [], "o", color="#C53030", markersize=14, alpha=0.4, zorder=4)
impact_text = ax.text(
    d - 2, 10,
    f"IMPACT:\nd = {d:.1f} m, t_f = {t_f:.2f} s\n|v_max| = {v_max:.1f} m/s\nα_max = {alpha_max:.1f}°",
    color="#C53030", fontsize=9, fontweight="bold", ha="right",
    bbox={"boxstyle": "round,pad=0.3", "facecolor": "#FEF2F2", "edgecolor": "#C53030"},
    visible=False,
)

# Formulas panel
ax_info.axis("off")
formulas = (
    "Formulas:\n\n"
    r"Ox: $x(t) = v_0 t, \quad v_x = v_0$" + "\n\n"
    r"Oy: $h(t) = h_{\max} - \frac{1}{2}gt^2, \quad v_y = -gt$" + "\n\n"
    r"$t_f = \sqrt{\frac{2h_{\max}}{g}}, \quad d = v_0\sqrt{\frac{2h_{\max}}{g}}$" + "\n\n"
    r"$v(t) = \sqrt{v_0^2 + g^2 t^2}$" + "\n\n"
    r"$\tan\alpha(t) = \frac{gt}{v_0}$"
)
ax_info.text(0.02, 0.96, formulas, fontsize=11.2, va="top",
             bbox={"boxstyle": "round,pad=0.55", "facecolor": "#F1F5FB", "edgecolor": "#CBD5E1"})
live_text = ax_info.text(0.02, 0.34, "", fontsize=10.2, va="top", family="monospace",
                         bbox={"boxstyle": "round,pad=0.45", "facecolor": "#FEFCE8", "edgecolor": "#CA8A04"})
ax_info.text(0.02, 0.02, "Keys: [Space] Pause  |  [←/→] Step by step  |  [R] Restart",
             fontsize=8.8, color="#475569")

state = {"paused": False, "idx": 0}


def draw_frame(idx):
    t = t_anim[idx]
    x = x_all[idx]
    h = h_all[idx]
    vx = v0
    vy = vy_all[idx]
    v_mag = float(np.hypot(vx, vy))
    alpha = float(np.degrees(np.arctan2(abs(vy), vx)))

    trajectory.set_data(x_all[: idx + 1], h_all[: idx + 1])
    ball.set_data([x], [h])

    for q, (u, w) in [(vec_vx, (vx, 0)), (vec_vy, (0, vy)), (vec_v, (vx, vy))]:
        q.set_offsets([[x, h]])
        q.set_UVC([u], [w])

    dx_v, dy_v = vx / v_scale, vy / v_scale
    proj_h.set_data([x, x + dx_v], [h + dy_v, h + dy_v])
    proj_v.set_data([x + dx_v, x + dx_v], [h, h + dy_v])

    at_impact = t >= t_f - 1e-6
    if at_impact:
        impact_dot.set_data([d], [0])
        impact_text.set_visible(True)
    else:
        impact_dot.set_data([], [])
        impact_text.set_visible(False)

    status = "PAUSED" if state["paused"] else ("IMPACT" if at_impact else "In flight")
    live_text.set_text(
        f"Status: {status}\n"
        f"t     = {t:5.2f} s  (t_f = {t_f:.2f} s)\n"
        f"x, h  = {x:5.1f} m, {h:5.1f} m\n"
        f"vx    = {vx:5.1f} m/s  (constant)\n"
        f"vy    = {vy:+6.1f} m/s\n"
        f"|v|   = {v_mag:5.1f} m/s  (α = {alpha:4.1f}°)"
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
