"""Bilingual mathtext formula blocks for all gravitational motion cases."""

from __future__ import annotations

from app.i18n import Translator
from app.physics import MotionType, SimulationParams, VerticalDirection


def get_formulas_text(params: SimulationParams, tr: Translator) -> str:
    header = tr.t("formulas_oy_up")

    if params.motion_type == MotionType.FREE_FALL:
        return (
            f"{header}\n\n"
            r"$v_0 = 0, \quad a = -g$" + "\n\n"
            r"$h(t) = h_0 - \frac{1}{2}gt^2$" + "\n\n"
            r"$v(t) = -gt$" + "\n\n"
            r"$t_f = \sqrt{\frac{2h_0}{g}}$" + "\n\n"
            r"$|v_{\max}| = \sqrt{2gh_0}$"
        )

    if params.motion_type == MotionType.VERTICAL_THROW:
        if params.direction == VerticalDirection.DOWNWARD:
            return (
                f"{header}\n\n"
                r"$v_{0y} = -v_0, \quad a = -g$" + "\n\n"
                r"$h(t) = h_0 - v_0 t - \frac{1}{2}gt^2$" + "\n\n"
                r"$v(t) = -v_0 - gt$" + "\n\n"
                r"$t_f = \frac{-v_0 + \sqrt{v_0^2 + 2gh_0}}{g}$" + "\n\n"
                r"$|v_{\max}| = \sqrt{v_0^2 + 2gh_0}$"
            )
        if params.h0 > 1e-6:
            return (
                f"{header}\n\n"
                r"$a = -g, \quad h_0 > 0$" + "\n\n"
                r"$h(t) = h_0 + v_0 t - \frac{1}{2}gt^2$" + "\n\n"
                r"$v(t) = v_0 - gt$" + "\n\n"
                r"$h_{\max} = h_0 + \frac{v_0^2}{2g}, \quad t_{\mathrm{up}} = \frac{v_0}{g}$" + "\n\n"
                r"$T = \frac{v_0 + \sqrt{v_0^2 + 2gh_0}}{g}$"
            )
        return (
            f"{header}\n\n"
            r"$a = -g$" + "\n\n"
            r"$h(t) = v_0 t - \frac{1}{2}gt^2$" + "\n\n"
            r"$v(t) = v_0 - gt$" + "\n\n"
            r"$h_{\max} = \frac{v_0^2}{2g}$" + "\n\n"
            r"$t_{\mathrm{up}} = \frac{v_0}{g}, \quad T = 2t_{\mathrm{up}} = \frac{2v_0}{g}$"
        )

    if params.motion_type == MotionType.HORIZONTAL_THROW:
        return (
            f"{tr.t('formulas_header')}:\n\n"
            r"Ox: $x(t) = v_0 t, \quad v_x = v_0$" + "\n\n"
            r"Oy: $h(t) = h_0 - \frac{1}{2}gt^2, \quad v_y = -gt$" + "\n\n"
            r"$t_f = \sqrt{\frac{2h_0}{g}}, \quad d = v_0\sqrt{\frac{2h_0}{g}}$" + "\n\n"
            r"$v(t) = \sqrt{v_0^2 + g^2 t^2}$" + "\n\n"
            r"$\tan\alpha(t) = \frac{gt}{v_0}$"
        )

    # Oblique Throw
    if params.h0 > 1e-6:
        return (
            f"{tr.t('formulas_header')}:\n\n"
            r"$v_{0x} = v_0\cos\alpha, \quad v_{0y} = v_0\sin\alpha$" + "\n\n"
            r"$x(t) = v_{0x} t$" + "\n"
            r"$h(t) = h_0 + v_{0y} t - \frac{1}{2}gt^2$" + "\n\n"
            r"$h_{\max} = h_0 + \frac{v_{0y}^2}{2g}, \quad t_{\mathrm{up}} = \frac{v_{0y}}{g}$" + "\n\n"
            r"$T = \frac{v_{0y} + \sqrt{v_{0y}^2 + 2gh_0}}{g}, \quad R = v_{0x} T$"
        )

    for_45 = "pentru" if tr.lang == "ro" else "for"
    return (
        f"{tr.t('formulas_header')}:\n\n"
        r"$v_{0x} = v_0\cos\alpha, \quad v_{0y} = v_0\sin\alpha$" + "\n\n"
        r"$x(t) = v_0\cos\alpha \cdot t$" + "\n"
        r"$h(t) = v_0\sin\alpha \cdot t - \frac{1}{2}gt^2$" + "\n\n"
        r"$h_{\max} = \frac{v_0^2 \sin^2\alpha}{2g}, \quad t_{\mathrm{up}} = \frac{v_0\sin\alpha}{g}$"
        + "\n\n"
        r"$T = \frac{2v_0\sin\alpha}{g}, \quad R = \frac{v_0^2 \sin 2\alpha}{g}$" + "\n\n"
        rf"$R_{{\max}} = \frac{{v_0^2}}{{g}}$ ({for_45} $\alpha = 45^\circ$)"
    )
