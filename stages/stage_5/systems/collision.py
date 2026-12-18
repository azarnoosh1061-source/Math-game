# -*- coding: utf-8 -*-
"""Collision queries for Stage 5."""


class CollisionSystem:
    def __init__(self, lab_map, player_half_width=17, player_half_height=13):
        self.lab_map = lab_map
        self.half_width = player_half_width
        self.half_height = player_half_height

    def can_move_to(self, x, y):
        return self.lab_map.player_can_stand(
            x,
            y,
            self.half_width,
            self.half_height
        )
