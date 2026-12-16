# -*- coding: utf-8 -*-
"""Discovers, validates, opens and closes game stages."""

import importlib
import traceback


class StageManager:
    """Owns stage registration and the currently active stage.

    A stage must expose STAGE_NAME, STAGE_DESCRIPTION, __init__(game),
    handle_event(event), update(dt), and draw(screen).
    """

    def __init__(self, game):
        self.game = game
        self.current_stage = None
        self.stages = []
        self.last_error = ""
        # Each module is imported independently: a broken stage must not
        # prevent the remaining stages (or the main menu) from loading.
        self._stage_specs = (
            ("stages.stage_1.stage", "AbsoluteValueStage"),
            ("stages.stage_2.stage", "MovementTestStage"),
            ("stages.stage_3.stage", "LockedDoorStage"),
        )

    def discover_stages(self):
        self.stages.clear()
        self.last_error = ""
        seen = set()
        for module_name, class_name in self._stage_specs:
            try:
                module = importlib.import_module(module_name)
                stage_class = getattr(module, class_name)
                stage_id = stage_class.__name__
                if stage_id in seen:
                    continue
                if not callable(getattr(stage_class, "__init__", None)):
                    raise TypeError("Missing constructor")
                for method in ("handle_event", "update", "draw"):
                    if not callable(getattr(stage_class, method, None)):
                        raise TypeError(f"Missing method: {method}")
                if not getattr(stage_class, "STAGE_NAME", "").strip():
                    raise ValueError("Stage name is empty")
                if not getattr(stage_class, "STAGE_DESCRIPTION", "").strip():
                    raise ValueError("Stage description is empty")
                seen.add(stage_id)
                self.stages.append(stage_class)
            except Exception as exc:
                self.last_error = f"A stage was skipped: {exc}"
                traceback.print_exc()
        return self.stages

    def open_stage(self, stage_class):
        if stage_class not in self.stages:
            self.last_error = "Requested stage is not registered."
            return False
        try:
            self.current_stage = stage_class(self.game)
            self.last_error = ""
            return True
        except Exception as exc:
            self.current_stage = None
            self.last_error = f"Could not open stage: {exc}"
            traceback.print_exc()
            return False

    def close_stage(self):
        self.current_stage = None
