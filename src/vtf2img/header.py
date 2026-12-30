# -*- coding: utf-8 -*-

from .buffer import Buffer


class Header:
    """
    A class to parse a VTF file's header data, according to Valve's specifications:
    https://developer.valvesoftware.com/wiki/Valve_Texture_Format#VTF_header

    Attributes:
        * width: the hi-res image width (integer)
        * height: the hi-res image height (integer)
        * image_format: an id refering to the image format used for the hi-res image (integer)
        * version: the VTF version (string)
        * image_end: where the hi-res image data ends in the file (integer)
    """

    def __init__(self, buffer: Buffer):
        signature = buffer.read_char(4)
        version_major = buffer.read_uint32()
        version_minor = buffer.read_uint32()

        buffer.skip(4)

        self.width = buffer.read_ushort()
        self.height = buffer.read_ushort()

        buffer.skip(4 + 2 + 2 + 4 + 4 * 3 + 4 + 4)

        self.image_format = buffer.read_uint32()

        if signature != b"VTF\0":
            raise TypeError("Invalid VTF file")

        # 7.0 and 7.1 have the same layout as 7.2 for everything read here
        if version_major != 7:
            raise TypeError("Incompatible VTF version")

        self.version = f"{version_major}.{version_minor}"
        self.image_end = self._find_image_end(buffer, version_minor)

    @staticmethod
    def _find_image_end(buffer: Buffer, version_minor: int) -> int:
        """
        The image is normally the last thing in the file, but since version 7.3 other data can come after it,
        like the author information that VTFEdit can add
        """
        file_size = buffer.getbuffer().nbytes

        if version_minor < 3:
            return file_size

        buffer.seek(68)
        resource_count = buffer.read_uint32()
        buffer.seek(80)

        image_start = None
        offsets = []

        # Each resource has a 3 byte type, a flag and the position of its data
        for _ in range(min(resource_count, 32)):
            resource_type = buffer.read_char(3)
            flag = buffer.read_uint8()
            offset = buffer.read_uint32()

            if resource_type == b"\x30\0\0":
                image_start = offset
            elif not flag & 2:  # 2 means that the value is the data itself instead of a position
                offsets.append(offset)

        if image_start is None:
            return file_size

        return min([x for x in offsets if x > image_start] + [file_size])
