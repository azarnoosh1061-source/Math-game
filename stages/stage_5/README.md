# Stage 5 — Set Theory Laboratory

This stage currently contains the first explorable laboratory-map prototype.

## Files

- `stage.py`: stage lifecycle, player, camera and HUD.
- `lab_map.py`: visible map loading and pixel-mask generation.
- `systems/collision.py`: player-footprint collision checks.
- `map/lab_map.png`: visible map artwork (**add the image asset**).
- `map/collision_map.png`: collision artwork (**add the image asset**).

## Collision-map format

Both images must have exactly the same pixel dimensions and alignment.

- Pure white (`#FFFFFF`): walkable.
- Black (`#000000`): blocked.

The collision image is scaled using nearest-neighbour interpolation so its
hard black/white boundaries remain crisp. The visible map is smoothly scaled.

## Player spawn

Change `PLAYER_SPAWN` in `stage.py`. Coordinates are world coordinates.
The stage checks the spawn against the collision map and raises a clear error
if the player would start on a blocked pixel.

The stage reuses the project's shared Player, PlayerController and Camera.
No changes to `main.py` or `stage_manager.py` are required.
