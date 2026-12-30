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
