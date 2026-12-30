# -*- coding: utf-8 -*-

from .pixel_format import PixelFormat


class I8(PixelFormat):
    """ Grayscale """

    id = 5
    pixel_size = 1

    @staticmethod
    def _pixel_to_rgba(pixel):
        return pixel[0], pixel[0], pixel[0], 0xFF


class IA88(PixelFormat):
    """ Grayscale with alpha """

    id = 6
    has_alpha = True
    pixel_size = 2

    @staticmethod
    def _pixel_to_rgba(pixel):
        return pixel[0], pixel[0], pixel[0], pixel[1]


class P8(I8):
    """
    Each pixel is an index into a list of colors, but VTF files don't include that list.
    The real colors can't be known, so the index is shown as grayscale
    """

    id = 7


class A8(PixelFormat):
    """ Only alpha, the color is always black """

    id = 8
    has_alpha = True
    pixel_size = 1

    @staticmethod
    def _pixel_to_rgba(pixel):
        return 0, 0, 0, pixel[0]
