import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation
from matplotlib.widgets import Button

plt.rcParams["keymap.back"] = []
plt.rcParams["keymap.forward"] = []
plt.rcParams["keymap.home"] = []

# --- Physical parameters ---
v0 = 30.0          # initial upward velocity [m/s]
g = 10.0           # gravitational acceleration [m/s^2]
INTERVAL_MS = 55   # increase this value for even slower motion

t_up = v0 / g
T = 2 * t_up
h_max = v0**2 / (2 * g)

# Slow ascent + brief pause at peak (v=0) + slow descent + pause at ground
t_anim = np.concatenate([
    np.linspace(0, t_up, 130),
    np.full(25, t_up),
    np.linspace(t_up, T, 130),
    np.full(30, T),
])
h_all = v0 * t_anim - 0.5 * g * t_anim**2
v_all = v0 - g * t_anim

# --- Figure setup ---
fig, (ax, ax_info) = plt.subplots(
    1, 2, figsize=(11.5, 6.2), gridspec_kw={"width_ratios": [1.5, 1.2]}
)
fig.subplots_adjust(left=0.08, right=0.97, top=0.90, bottom=0.17, wspace=0.12)
fig.suptitle("2. Vertical Throw Upward", fontsize=14, fontweight="bold")

ax.set_xlim(-16, 26)
ax.set_ylim(-24, h_max + 15)
ax.axhline(0, color="black", linewidth=2)
ax.axhline(h_max, color="#C53030", linestyle="--", linewidth=1.2, alpha=0.8)
ax.plot([6, 6], [0, h_max], color="lightgray", linestyle=":", linewidth=1.6)
ax.set_xlabel("x [m]")
ax.set_ylabel("h [m]")
ax.grid(True, alpha=0.3)

# Dimension arrow for h_max
ax.annotate(
    "", xy=(-7, h_max), xytext=(-7, 0),
    arrowprops={"arrowstyle": "<->", "color": "#C53030", "lw": 1.6},
)
ax.text(-8.2, h_max / 2, rf"$h_{{\max}} = {h_max:.1f}\,\mathrm{{m}}$", color="#C53030",
        fontsize=11, fontweight="bold", ha="right", va="center")

# Gravity vector g (constant)
ax.quiver([19], [h_max * 0.78], [0], [-14], angles="xy", scale_units="xy", scale=1,
          color="#C53030", width=0.012)
ax.text(20.5, h_max * 0.78 - 8, r"$\vec{g}$", color="#C53030", fontsize=14)

# Animated elements
ball, = ax.plot([], [], "o", color="#1B365D", markersize=12, zorder=6)
v_scale = 1.6
vec_v = ax.quiver([6], [0], [0], [v0], angles="xy", scale_units="xy",
                  scale=v_scale, color="#2563EB", width=0.014, zorder=5)
v_label = ax.text(8, 5, r"$\vec{v}(t)$", color="#2563EB", fontsize=12)

# Peak (h_max) and ground return highlights
peak_dot, = ax.plot([], [], "o", color="#C53030", markersize=15, alpha=0.35, zorder=4)
peak_text = ax.text(
    7.8, h_max + 2.5,
    rf"PEAK: $h_{{\max}} = {h_max:.1f}$ m" + f"\nv = 0, t_up = {t_up:.1f} s",
    color="#C53030", fontsize=9.5, fontweight="bold", ha="left", va="bottom",
    bbox={"boxstyle": "round,pad=0.3", "facecolor": "#FEF2F2", "edgecolor": "#C53030"},
    visible=False,
)
ground_text = ax.text(
    14, 4, f"GROUND: T = 2·t_up = {T:.1f} s\nv = -v0 = {-v0:.0f} m/s",
    color="#15803D", fontsize=9.5, fontweight="bold", ha="center",
    bbox={"boxstyle": "round,pad=0.3", "facecolor": "#F0FDF4", "edgecolor": "#15803D"},
    visible=False,
)

# Formulas panel
ax_info.axis("off")
formulas = (
    "Formulas (Oy upward):\n\n"
    r"$a = -g$" + "\n\n"
    r"$h(t) = v_0 t - \frac{1}{2}gt^2$" + "\n\n"
    r"$v(t) = v_0 - gt$" + "\n\n"
    r"$h_{\max} = \frac{v_0^2}{2g}$" + "\n\n"
    r"$t_{\mathrm{up}} = \frac{v_0}{g}, \quad T = 2t_{\mathrm{up}} = \frac{2v_0}{g}$"
)
ax_info.text(0.04, 0.96, formulas, fontsize=12, va="top",
             bbox={"boxstyle": "round,pad=0.6", "facecolor": "#F1F5FB", "edgecolor": "#CBD5E1"})
live_text = ax_info.text(0.04, 0.30, "", fontsize=10.8, va="top", family="monospace",
                         bbox={"boxstyle": "round,pad=0.5", "facecolor": "#FEFCE8", "edgecolor": "#CA8A04"})
ax_info.text(0.04, 0.02, "Keys: [Space] Pause/Resume  |  [←/→] Step by step  |  [R] Restart",
             fontsize=9, color="#475569")

state = {"paused": False, "idx": 0}


def draw_frame(idx):
    t = t_anim[idx]
    h = h_all[idx]
    v = v_all[idx]

    ball.set_data([6], [h])
    vec_v.set_offsets([[6, h]])
    vec_v.set_UVC([0], [v])

    if abs(v) < 0.6:
        phase = "PEAK (v = 0)"
        vec_v.set_color("#C53030")
        v_label.set_text("v = 0")
        v_label.set_color("#C53030")
        v_label.set_position((8.0, h))
    elif v > 0:
        phase = "Rising (v > 0)"
        vec_v.set_color("#2563EB")
        v_label.set_text(r"$\vec{v}(t)$")
        v_label.set_color("#2563EB")
        v_label.set_position((8.0, h + v / (2 * v_scale)))
    else:
        phase = "Falling (v < 0)"
        vec_v.set_color("#15803D")
        v_label.set_text(r"$\vec{v}(t)$")
        v_label.set_color("#15803D")
        v_label.set_position((8.0, h + v / (2 * v_scale)))

    # Display peak label once the body reaches h_max
    if t >= t_up - 1e-6:
        peak_dot.set_data([6], [h_max])
        peak_text.set_visible(True)
    else:
        peak_dot.set_data([], [])
        peak_text.set_visible(False)

    ground_text.set_visible(t >= T - 1e-6)

    prefix = "[PAUSED] " if state["paused"] else ""
    live_text.set_text(
        f"Phase: {prefix}{phase}\n"
        f"t    = {t:5.2f} s  (t_up={t_up:.1f}s, T={T:.1f}s)\n"
        f"h(t) = {h:5.2f} m  (h_max={h_max:.1f} m)\n"
        f"v(t) = {v:+6.2f} m/s"
    )


def update(_frame):
    if not state["paused"]:
        state["idx"] = (state["idx"] + 1) % len(t_anim)
    draw_frame(state["idx"])


ax_btn_pause = fig.add_axes((0.14, 0.03, 0.16, 0.06))
ax_btn_reset = fig.add_axes((0.33, 0.03, 0.13, 0.06))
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
