# -*- coding: utf-8 -*-

from .pixel_format import PixelFormat


class RGB888Bluescreen(PixelFormat):
    """ No alpha channel, pixels that are pure blue are transparent instead """

    id = 9
    has_alpha = True
    pixel_size = 3

    @staticmethod
    def _pixel_to_rgba(pixel):
        return (0, 0, 0, 0) if tuple(pixel) == (0, 0, 0xFF) else (*pixel, 0xFF)


class BGR888Bluescreen(RGB888Bluescreen):
    id = 10

    @staticmethod
    def _pixel_to_rgba(pixel):
        return RGB888Bluescreen._pixel_to_rgba(pixel[::-1])
