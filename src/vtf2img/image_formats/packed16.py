# -*- coding: utf-8 -*-

from .pixel_format import PixelFormat


def expand(value, bits):
    """ Scale a value that uses the given number of bits up to the full 0-255 range """
    value <<= 8 - bits

    while bits < 8:
        value |= value >> bits
        bits *= 2

    return value


class Packed16(PixelFormat):
    """ Formats that fit all of their channels into 16 bits """

    pixel_size = 2

    # (channel, bits) starting from the lowest bit
    layout = ()

    @classmethod
    def _pixel_to_rgba(cls, pixel):
        value = pixel[0] | pixel[1] << 8
        channels = {"a": 0xFF}

        for channel, bits in cls.layout:
            channels[channel] = expand(value & ((1 << bits) - 1), bits)
            value >>= bits

        return channels["r"], channels["g"], channels["b"], channels["a"]


class RGB565(Packed16):
    id = 4
    layout = (("r", 5), ("g", 6), ("b", 5))


class BGR565(Packed16):
    id = 17
    layout = (("b", 5), ("g", 6), ("r", 5))


class BGRX5551(Packed16):
    id = 18
    layout = (("b", 5), ("g", 5), ("r", 5))


class BGRA4444(Packed16):
    id = 19
    has_alpha = True
    layout = (("b", 4), ("g", 4), ("r", 4), ("a", 4))


class BGRA5551(Packed16):
    id = 21
    has_alpha = True
    layout = (("b", 5), ("g", 5), ("r", 5), ("a", 1))
