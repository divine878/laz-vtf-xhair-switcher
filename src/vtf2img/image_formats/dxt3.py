# -*- coding: utf-8 -*-

import itertools

from .dxt5 import DXT5


class DXT3(DXT5):
    """ Same block size and color data as DXT5, but every pixel stores its own 4-bit alpha value """

    id = 14
    has_alpha = True

    def _convert_to_rgba(self):
        decoded = [[0xFF] * 4 * self.header.width for _ in range(self.header.height)]
        for y in range(0, self.header.height, 4):
            for x in range(0, self.header.width, 4):
                for y0 in range(4):
                    row = self.buffer.read_ushort()
                    for x0 in range(4):
                        decoded[y + y0][4 * x + 4 * x0 + 3] = (row & 15) * 17
                        row >>= 4

                c0 = self.buffer.read_ushort()
                c1 = self.buffer.read_ushort()
                ci = self.buffer.read_uint32()

                self.decode_dxt_colors(x, y, c0, c1, ci, decoded)

        return list(itertools.chain(*decoded))
