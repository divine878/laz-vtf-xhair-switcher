# -*- coding: utf-8 -*-

from .abstract_format import AbstractFormat


class PixelFormat(AbstractFormat):
    """ Base for uncompressed formats, where every pixel takes up the same number of bytes """

    pixel_size = 0

    @property
    def image_size(self):
        return self.header.width * self.header.height * self.pixel_size

    @staticmethod
    def _pixel_to_rgba(pixel):
        """ Convert the bytes of one pixel into (r, g, b, a), each from 0 to 255 """
        raise NotImplementedError

    def _convert_to_rgba(self):
        data = self.buffer.read(self.image_size)
        size = self.pixel_size
        converted = {}
        decoded = bytearray()

        for i in range(0, len(data), size):
            pixel = data[i:i + size]

            # Crosshairs only have a few different colors, so remember the ones already converted
            if pixel not in converted:
                converted[pixel] = bytes(self._pixel_to_rgba(pixel))

            decoded += converted[pixel]

        return decoded
