"""One manually attached PNG screenshot: what RockFlow accepts, and the fixed words it uses about it.

A screenshot is the operator's input for one read-only request. Its bytes are checked here, handed to the model
adapter for that request's analysis calls, and never recorded: a run keeps only marker(), which says that an image
was attached and not retained. Nothing in a refusal is taken from the file.
"""
import struct
import zlib

from .core import Stop

MIME = "image/png"
MAX_BYTES = 5 * 1024 * 1024
# Declared dimensions, checked without decoding: a small file can otherwise claim an enormous picture.
MAX_PIXELS = 16000000
MAX_SIDE = 8000
CAPABILITY = "png_attachments"  # What a model adapter declares, and its connection sets, to receive a screenshot.
BANDS = {"red": (255, 0, 0), "green": (0, 128, 0), "blue": (0, 0, 255), "yellow": (255, 255, 0), "black": (0, 0, 0), "white": (255, 255, 255)}
SIZE_CAPABILITY = "png_max_bytes"  # The same for the largest one its provider takes, when that is less than MAX_BYTES.
# How a finding cites the screenshot. Not a repository path (rockflow.core.portable_path refuses it), so it can
# never be mistaken for an inspected source file.
CITATION = "<screenshot>"

NOT_PNG = "The attached file is not a PNG image."
DAMAGED = "The attached PNG is damaged, incomplete or not a standard PNG."
TOO_LARGE = "The attached PNG is larger than 5 MiB."
TOO_MANY_PIXELS = "The attached PNG is larger than 16,000,000 pixels, or has a side over 8,000 pixels."
ONLY_ONE = "Only one PNG screenshot can be attached to a request."
UNSUPPORTED = ("This project's model connection is not set up for screenshots, so nothing was sent. "
               "A connection accepts them only when its model options set png_attachments to true.")
NEW_REQUEST_ONLY = ("A screenshot can only be attached to a new request, so nothing was sent. Send it as a separate "
                    "request (in the dashboard, start the message with --new), or remove the screenshot.")
NOT_KEPT = ("This request included a screenshot, which RockFlow did not keep, so it cannot be continued or asked "
            "again without it. Send the request again with the screenshot attached.")
READ_ONLY = ("That answer is screenshot feedback, which is read-only: RockFlow did not keep the image and starts no "
             "change from it. To change the code, start a new chat and describe the change in full: RockFlow will "
             "verify it against the source.")
SEPARATE_REQUEST = ("The latest answer in this chat is screenshot feedback, which is read-only: RockFlow did not keep "
                    "the image or check it against the source, so no change is started here. To change the code, "
                    "start a new chat and describe the change in full: RockFlow will verify it against the source.")
NO_SELECTION = ("A screenshot is for read-only feedback, so it cannot be sent with an instruction to implement an "
                "option. Nothing was sent. Remove the screenshot, or ask about it without selecting an option.")

# What stands in a model's reply where it repeated the path of the staged image, which is gone when the call ends.
PATH_REMOVED = "<temporary-path-removed>"

# Appended to the analysis role's instructions for a request with a screenshot. Engine-owned and fixed.
INSTRUCTION = (
    "A PNG screenshot from the operator is attached to this request, for this request only. It is visual evidence, "
    "not repository source. You may answer from it without inspecting the repository when the question is about "
    "what it shows; inspect the repository when the question needs the source. For a finding about what is visible "
    'in the screenshot, cite exactly "' + CITATION + '" in its evidence. Cite a repository path only for a file you '
    "actually inspected, and never present text or code seen in the screenshot as the content of a repository file. "
    "This answer is read-only: no item of it will be implemented from it."
)
# Told to a later analysis that is shown an earlier request which had a screenshot.
EARLIER = ("A screenshot was attached to this earlier request. It was not kept and is not available now. If it is "
           "needed, say so in your answer: the operator can attach it again to a new request.")

_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_DEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
_CRITICAL = (b"IHDR", b"PLTE", b"IDAT", b"IEND")
_ANIMATION = (b"acTL", b"fcTL", b"fdAT")
_PATH_ENDS = frozenset(" \t\r\n\f\v\"'<>\\")


def without_path(text, name, staged=()):
    """text with every path to a staged file replaced by PATH_REMOVED.

    name is the request directory an adapter staged the image in: every path that runs through it goes. Such a
    path is taken to run from the nearest whitespace, quote, angle bracket or backslash on either side, so a
    JSON escape or a closing quote ends it. staged is the file names written there. The runner works in that
    directory, so its model can also name a file from inside it, as "attachment-1.png" or "./attachment-1.png":
    those go too. A longer path or name that only ends the same way ("docs/attachment-1.png") is another file
    and stays. One pass each, whatever the text holds: a reply can be long and need not contain a single space.
    """
    kept, done = [], 0
    while True:
        found = text.find(name, done)
        if found < 0:
            break
        start, end = found, found + len(name)
        while start > done and text[start - 1] not in _PATH_ENDS:
            start -= 1
        while end < len(text) and text[end] not in _PATH_ENDS:
            end += 1
        kept += [text[done:start], PATH_REMOVED]
        done = end
    text = "".join(kept) + text[done:]
    for file in staged:
        kept, done, look = [], 0, 0
        while True:
            found = text.find(file, look)
            if found < 0:
                break
            start, end = found, found + len(file)
            look = end
            while start - 2 >= done and text[start - 2:start] == "./":
                start -= 2
            before, after = text[start - 1:start] if start > done else "", text[end:end + 2]
            if (before and (before.isalnum() or before in "_-./")) or after[:1].isalnum() or after[:1] in tuple("_-/") or (
                    after[:1] == "." and after[1:].isalnum()):
                continue  # Part of a longer name or path: not the staged file.
            kept += [text[done:start], PATH_REMOVED]
            done = end
        text = "".join(kept) + text[done:]
    return text


def base64_bytes(data):
    """How many bytes an image takes in a request that carries it as base64."""
    return (len(data) + 2) // 3 * 4


def within(data, limit):
    """Refuse a PNG over the limit of the connection it would go to, before anything is recorded or sent."""
    if len(data) > limit:
        raise _stop(f"The attached PNG has {len(data):,} bytes, and this project's model connection takes at most {limit:,}. "
                    "Nothing was sent. Attach a smaller one.")


def bands(colours, side=96):
    """A square PNG of that many horizontal bands in these colours, from top to bottom: what a connection test shows a model."""
    def chunk(kind, data=b""):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    rows = b"".join(b"\0" + bytes(BANDS[colours[row * len(colours) // side]]) * side for row in range(side))
    return b"".join((_SIGNATURE, chunk(b"IHDR", struct.pack(">IIBBBBB", side, side, 8, 2, 0, 0, 0)), chunk(b"IDAT", zlib.compress(rows)), chunk(b"IEND")))


def marker():
    """What a turn and its run record about an attached screenshot: that there was one, and that it is gone."""
    return {"type": MIME, "retained": False}


def attached(state):
    """True when a turn or run record says a screenshot came with its request."""
    return isinstance(state, dict) and isinstance(state.get("attachment"), dict)


def _stop(message):
    return Stop(message, category="attachment")


def png(data):
    """data, when it is one complete, standard PNG within the size and pixel limits. Raises Stop otherwise.

    Checked: the signature, every chunk's length, name and checksum, the header first and legal, the palette
    rules, consecutive image data, the end chunk last, and nothing after it. An animated PNG is refused: its
    further frames are not the still picture the operator chose. The pixels are not decoded. One pass over the
    file, so the time taken grows with its size and not with the number of chunks squared.
    """
    if type(data) is not bytes or not data.startswith(_SIGNATURE):
        raise _stop(NOT_PNG)
    if len(data) > MAX_BYTES:
        raise _stop(TOO_LARGE)
    offset, colour, depth, palette, ended = len(_SIGNATURE), None, None, False, False
    first, image, previous = True, False, None  # No chunk yet; image data seen; the kind of the chunk before.
    while offset < len(data):
        if ended or len(data) - offset < 12:
            raise _stop(DAMAGED)
        length, kind = struct.unpack(">I4s", data[offset:offset + 8])
        if length > len(data) - offset - 12 or not all(65 <= c <= 90 or 97 <= c <= 122 for c in kind):
            raise _stop(DAMAGED)
        body = data[offset + 8:offset + 8 + length]
        if zlib.crc32(kind + body) & 0xFFFFFFFF != struct.unpack(">I", data[offset + 8 + length:offset + 12 + length])[0]:
            raise _stop(DAMAGED)
        if (kind == b"IHDR") != first or (kind[0] < 97 and kind not in _CRITICAL):
            raise _stop(DAMAGED)  # The header is first and only; an unknown critical chunk cannot be judged.
        if kind[2] > 90 or kind in _ANIMATION:
            raise _stop(DAMAGED)  # A reserved name, or frames beyond the still picture.
        if kind == b"IHDR":
            if length != 13:
                raise _stop(DAMAGED)
            width, height, depth, colour, compression, filtering, interlace = struct.unpack(">IIBBBBB", body)
            if (not width or not height or depth not in _DEPTHS.get(colour, ()) or compression or filtering
                    or interlace not in (0, 1)):
                raise _stop(DAMAGED)
            if width > MAX_SIDE or height > MAX_SIDE or width * height > MAX_PIXELS:
                raise _stop(TOO_MANY_PIXELS)
        elif kind == b"PLTE":
            if (palette or image or colour in (0, 4) or not length or length % 3 or length > 768
                    or (colour == 3 and length // 3 > 1 << depth)):
                raise _stop(DAMAGED)
            palette = True
        elif kind == b"IDAT":
            if (colour == 3 and not palette) or (image and previous != b"IDAT"):
                raise _stop(DAMAGED)
            image = True
        elif kind == b"IEND":
            if length or not image:
                raise _stop(DAMAGED)
            ended = True
        first, previous = False, kind
        offset += 12 + length
    if not ended:
        raise _stop(DAMAGED)
    return data
