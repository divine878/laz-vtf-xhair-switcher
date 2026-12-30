# -*- coding: utf-8 -*-

from .pixel_format import PixelFormat


class BGRX8888(PixelFormat):
    """ BGRA8888, but the last byte is unused """

    id = 16
    pixel_size = 4

    @staticmethod
    def _pixel_to_rgba(pixel):
        return pixel[2], pixel[1], pixel[0], 0xFF
