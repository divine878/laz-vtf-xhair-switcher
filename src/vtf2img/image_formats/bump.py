# -*- coding: utf-8 -*-

from .pixel_format import PixelFormat


class UV88(PixelFormat):
    """ Made for surface effects rather than pictures. Shown with U as red and V as green, like VTFEdit """

    id = 22
    pixel_size = 2

    @staticmethod
    def _pixel_to_rgba(pixel):
        return pixel[0], pixel[1], 0, 0xFF


class UVWQ8888(PixelFormat):
    id = 23
    has_alpha = True
    pixel_size = 4

    @staticmethod
    def _pixel_to_rgba(pixel):
        return pixel


class UVLX8888(UVWQ8888):
    id = 26
