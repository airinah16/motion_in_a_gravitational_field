"""Physics engine registry and convenience exports."""

from app.physics.base import (
    GRAVITY_PRESETS,
    MotionModel,
    MotionSummary,
    MotionType,
    SimulationParams,
    StateAtTime,
    StudyMode,
    VerticalDirection,
)
from app.physics.free_fall import FreeFallModel
from app.physics.horizontal_throw import HorizontalThrowModel
from app.physics.oblique_throw import ObliqueThrowModel
from app.physics.vertical_throw import VerticalThrowModel

MODELS: dict[MotionType, MotionModel] = {
    MotionType.FREE_FALL: FreeFallModel(),
    MotionType.VERTICAL_THROW: VerticalThrowModel(),
    MotionType.HORIZONTAL_THROW: HorizontalThrowModel(),
    MotionType.OBLIQUE_THROW: ObliqueThrowModel(),
}


def get_model(motion_type: MotionType) -> MotionModel:
    return MODELS[motion_type]


__all__ = [
    "GRAVITY_PRESETS",
    "MODELS",
    "FreeFallModel",
    "HorizontalThrowModel",
    "MotionModel",
    "MotionSummary",
    "MotionType",
    "ObliqueThrowModel",
    "SimulationParams",
    "StateAtTime",
    "StudyMode",
    "VerticalDirection",
    "VerticalThrowModel",
    "get_model",
]
