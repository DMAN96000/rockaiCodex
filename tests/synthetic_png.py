"""Synthetic PNG data for tests: built here from nothing, so no real screenshot is ever stored in the repository."""
import struct
import zlib

SIGNATURE = b"\x89PNG\r\n\x1a\n"


def chunk(kind, data=b""):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def header(width, height, depth=8, colour=2, compression=0, filtering=0, interlace=0):
    return chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, depth, colour, compression, filtering, interlace))


def pixels(width, height, shade=120):
    """Real image data for a small RGB picture."""
    return chunk(b"IDAT", zlib.compress(b"".join(b"\x00" + bytes((shade, row % 256, 200)) * width for row in range(height))))


def png(width=4, height=3, *, text=None, size=None, declared=None):
    """A valid PNG. text embeds a marker in a tEXt chunk. size pads with a private ancillary chunk to exactly that
    many bytes. declared is the (width, height) the header claims, for limits that are checked without decoding."""
    parts = [SIGNATURE, header(*(declared or (width, height)))]
    if text is not None:
        parts.append(chunk(b"tEXt", b"Comment\x00" + text.encode("latin-1")))
    body, end = pixels(width, height), chunk(b"IEND")
    if size is not None:
        missing = size - sum(map(len, parts)) - len(body) - len(end) - 12
        assert missing >= 0, "size is smaller than the picture"
        parts.append(chunk(b"prVt", b"\x00" * missing))
    return b"".join(parts + [body, end])
