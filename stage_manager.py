# -*- coding: utf-8 -*-
"""Automatically discovers and manages game stages."""

import importlib
import inspect
import re
import sys
import traceback
from pathlib import Path


class StageManager:
    """Discover stages from subfolders of stages/."""

    def __init__(self, game):
        self.game = game
        self.current_stage = None
        self.stages = []
        self.last_error = ""
        self.stages_dir = Path(__file__).resolve().parent / "stages"

    @staticmethod
    def natural_sort_key(name):
        return tuple(
            (1, int(part)) if part.isdigit() else (0, part.lower())
            for part in re.split(r"(\d+)", name)
        )

    @staticmethod
    def validate_stage(stage_class):
        if not inspect.isclass(stage_class):
            raise TypeError("Stage candidate is not a class")

        for method in ("__init__", "handle_event", "update", "draw"):
            if not callable(getattr(stage_class, method, None)):
                raise TypeError(f"Missing method: {method}")

        name = getattr(stage_class, "STAGE_NAME", None)
        description = getattr(stage_class, "STAGE_DESCRIPTION", None)

        if not isinstance(name, str) or not name.strip():
            raise ValueError("STAGE_NAME is missing or empty")
        if not isinstance(description, str) or not description.strip():
            raise ValueError("STAGE_DESCRIPTION is missing or empty")

    def discover_stages(self):
        self.stages.clear()
        self.last_error = ""

        if not self.stages_dir.is_dir():
            self.last_error = "Stages directory was not found."
            return self.stages

        importlib.invalidate_caches()

        folders = sorted(
            (
                folder for folder in self.stages_dir.iterdir()
                if folder.is_dir()
                and not folder.name.startswith("_")
                and (folder / "stage.py").is_file()
            ),
            key=lambda folder: self.natural_sort_key(folder.name)
        )

        for folder in folders:
            module_name = f"stages.{folder.name}.stage"

            try:
                if module_name in sys.modules:
                    module = importlib.reload(sys.modules[module_name])
                else:
                    module = importlib.import_module(module_name)

                candidates = [
                    cls for _, cls in inspect.getmembers(module, inspect.isclass)
                    if cls.__module__ == module.__name__
                ]

                valid_classes = []
                for stage_class in candidates:
                    try:
                        self.validate_stage(stage_class)
                        valid_classes.append(stage_class)
                    except Exception as exc:
                        print(f"[Stage skipped] {folder.name}: {exc}")

                if len(valid_classes) != 1:
                    raise ValueError(
                        "Expected exactly one valid stage class; "
                        f"found {len(valid_classes)}"
                    )

                self.stages.append(valid_classes[0])
                print(f"[Stage loaded] {folder.name}")

            except Exception as exc:
                message = f"{folder.name}: {exc}"
                print(f"[Stage error] {message}")
                traceback.print_exc()
                if not self.last_error:
                    self.last_error = f"Some stages could not be loaded: {message}"

        print(f"[StageManager] {len(self.stages)} stage(s) discovered.")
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
