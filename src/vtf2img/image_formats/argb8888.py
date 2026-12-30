# -*- coding: utf-8 -*-

from .rgba8888 import RGBA8888


class ARGB8888(RGBA8888):
    id = 11

    # Despite the name, the bytes are stored in the order G, B, A, R
    @staticmethod
    def _sort_pixel_rgba(pixel):
        return [pixel[3], pixel[0], pixel[1], pixel[2]]
