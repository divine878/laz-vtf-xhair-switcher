# -*- coding: utf-8 -*-
from typing import Type

from .abstract_format import AbstractFormat
from .abgr8888 import ABGR8888
from .argb8888 import ARGB8888
from .bgr888 import BGR888
from .bgra8888 import BGRA8888
from .bgrx8888 import BGRX8888
from .bluescreen import BGR888Bluescreen, RGB888Bluescreen
from .bump import UV88, UVLX8888, UVWQ8888
from .dxt1 import DXT1, DXT1OneBitAlpha
from .dxt3 import DXT3
from .dxt5 import DXT5
from .packed16 import BGR565, BGRA4444, BGRA5551, BGRX5551, RGB565
from .rgb888 import RGB888
from .rgba16161616 import RGBA16161616, RGBA16161616F
from .rgba8888 import RGBA8888
from .single_channel import A8, I8, IA88, P8

available_formats = [
    RGBA8888, ABGR8888, RGB888, BGR888, RGB565, I8, IA88, P8, A8, RGB888Bluescreen, BGR888Bluescreen, ARGB8888,
    BGRA8888, DXT1, DXT3, DXT5, BGRX8888, BGR565, BGRX5551, BGRA4444, DXT1OneBitAlpha, BGRA5551, UV88, UVWQ8888,
    RGBA16161616F, RGBA16161616, UVLX8888
]


def get_parser(image_format: int) -> Type[AbstractFormat]:
    for parser in available_formats:
        if image_format == parser.id:
            return parser

    raise TypeError(f"Unknown image format {image_format}")


__all__ = ["AbstractFormat", "get_parser"]
