# -*- coding: utf-8 -*-

import math
import struct

from .pixel_format import PixelFormat


class RGBA16161616(PixelFormat):
    id = 25
    has_alpha = True
    pixel_size = 8

    @staticmethod
    def _pixel_to_rgba(pixel):
        # The second byte of each channel is the significant one
        return pixel[1::2]


class RGBA16161616F(PixelFormat):
    """ HDR format. Anything brighter than normal white is shown as white """

    id = 24
    has_alpha = True
    pixel_size = 8

    @staticmethod
    def _pixel_to_rgba(pixel):
        return [0xFF if math.isnan(x) else round(min(max(x, 0), 1) * 0xFF) for x in struct.unpack("<4e", pixel)]
