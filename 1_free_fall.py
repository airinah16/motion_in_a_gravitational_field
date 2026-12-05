import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation
from matplotlib.widgets import Button

# Disable default Matplotlib keymaps so arrow keys and R work freely
plt.rcParams["keymap.back"] = []
plt.rcParams["keymap.forward"] = []
plt.rcParams["keymap.home"] = []

# --- Physical parameters ---
h0 = 80.0          # initial height [m]
g = 10.0           # gravitational acceleration [m/s^2]
INTERVAL_MS = 60   # increase this value for even slower motion

t_f = float(np.sqrt(2 * h0 / g))
v_max = -float(np.sqrt(2 * g * h0))

# Precomputed trajectory (220 slow frames + 35 pause frames at impact)
t_anim = np.concatenate([np.linspace(0, t_f, 220), np.full(35, t_f)])
h_all = h0 - 0.5 * g * t_anim**2
v_all = -g * t_anim

# --- Figure setup ---
fig, (ax, ax_info) = plt.subplots(
    1, 2, figsize=(11.5, 6.2), gridspec_kw={"width_ratios": [1.5, 1.2]}
)
fig.subplots_adjust(left=0.08, right=0.97, top=0.90, bottom=0.17, wspace=0.12)
fig.suptitle("1. Free Fall (Oy axis pointing upward)", fontsize=14, fontweight="bold")

ax.set_xlim(-18, 28)
ax.set_ylim(-32, h0 + 16)
ax.axhline(0, color="black", linewidth=2)
ax.axvline(0, color="gray", linewidth=1, linestyle="--")
ax.axhline(h0, color="#1B365D", linestyle="--", linewidth=1, alpha=0.5)
ax.plot([8, 8], [0, h0], color="lightgray", linestyle=":", linewidth=1.6)
ax.set_xlabel("x [m]")
ax.set_ylabel("h [m]")
ax.grid(True, alpha=0.3)

# Fixed dimension arrow for initial height h0
ax.annotate(
    "", xy=(-8, h0), xytext=(-8, 0),
    arrowprops={"arrowstyle": "<->", "color": "#1B365D", "lw": 1.6},
)
ax.text(-9.5, h0 / 2, rf"$h_0 = {h0:.0f}\,\mathrm{{m}}$", color="#1B365D",
        fontsize=11, fontweight="bold", ha="right", va="center")

# Gravity vector g (constant)
ax.quiver([20], [h0 * 0.72], [0], [-18], angles="xy", scale_units="xy", scale=1,
          color="#C53030", width=0.012)
ax.text(21.5, h0 * 0.72 - 10, r"$\vec{g}$", color="#C53030", fontsize=14)

# Animated elements
ball, = ax.plot([], [], "o", color="#1B365D", markersize=12, zorder=6)
v_scale = 1.5
vec_v = ax.quiver([8], [h0], [0], [0], angles="xy", scale_units="xy",
                  scale=v_scale, color="#2563EB", width=0.014, zorder=5)
v_label = ax.text(10, h0, r"$\vec{v}(t)$", color="#2563EB", fontsize=12)

# Dynamic height indicator h(t) and impact highlight
h_line, = ax.plot([], [], color="#15803D", linewidth=2.2, alpha=0.75)
h_label = ax.text(2.5, h0 / 2, "", color="#15803D", fontsize=10, ha="center")
impact_dot, = ax.plot([], [], "o", color="#C53030", markersize=15, alpha=0.4, zorder=4)
impact_text = ax.text(
    8, 6, "", color="#C53030", fontsize=10, fontweight="bold", ha="center",
    bbox={"boxstyle": "round,pad=0.3", "facecolor": "#FEF2F2", "edgecolor": "#C53030"},
    visible=False,
)

# Formulas panel + live readout
ax_info.axis("off")
formulas = (
    "Formulas (Case I, Oy upward):\n\n"
    r"$v_0 = 0, \quad a = -g$" + "\n\n"
    r"$h(t) = h_0 - \frac{1}{2}gt^2$" + "\n\n"
    r"$v(t) = -gt$" + "\n\n"
    r"$t_f = \sqrt{\frac{2h_0}{g}}$" + "\n\n"
    r"$|v_{\max}| = \sqrt{2gh_0}$"
)
ax_info.text(0.04, 0.96, formulas, fontsize=12, va="top",
             bbox={"boxstyle": "round,pad=0.6", "facecolor": "#F1F5FB", "edgecolor": "#CBD5E1"})
live_text = ax_info.text(0.04, 0.30, "", fontsize=11, va="top", family="monospace",
                         bbox={"boxstyle": "round,pad=0.5", "facecolor": "#FEFCE8", "edgecolor": "#CA8A04"})
ax_info.text(0.04, 0.02, "Keys: [Space] Pause/Resume  |  [←/→] Step by step  |  [R] Restart",
             fontsize=9, color="#475569")

state = {"paused": False, "idx": 0}


def draw_frame(idx):
    t = t_anim[idx]
    h = h_all[idx]
    v = v_all[idx]

    ball.set_data([8], [h])
    vec_v.set_offsets([[8, h]])
    vec_v.set_UVC([0], [v])
    v_label.set_position((10.0, h + v / (2 * v_scale)))

    # Live height indicator h(t)
    h_line.set_data([2.5, 2.5], [0, h])
    if h > 5:
        h_label.set_position((2.5, h / 2))
        h_label.set_text(f"h={h:.1f}m")
    else:
        h_label.set_text("")

    # Impact highlight
    at_impact = t >= t_f - 1e-6
    if at_impact:
        impact_dot.set_data([8], [0])
        impact_text.set_text(f"IMPACT!\nt_f = {t_f:.2f} s\n|v_max| = {abs(v_max):.1f} m/s")
        impact_text.set_visible(True)
    else:
        impact_dot.set_data([], [])
        impact_text.set_visible(False)

    status = "PAUSED" if state["paused"] else ("IMPACT" if at_impact else "Falling")
    live_text.set_text(
        f"Status: {status}\n"
        f"t    = {t:5.2f} s   (t_f = {t_f:.2f} s)\n"
        f"h(t) = {h:5.2f} m   (h0 = {h0:.0f} m)\n"
        f"v(t) = {v:6.2f} m/s (|v_max| = {abs(v_max):.1f} m/s)"
    )


def update(_frame):
    if not state["paused"]:
        state["idx"] = (state["idx"] + 1) % len(t_anim)
    draw_frame(state["idx"])


# Interactive buttons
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
