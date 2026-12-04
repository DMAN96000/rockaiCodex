import struct
import time
import unittest
import zlib

from rockflow import attachments
from rockflow.core import Stop

from synthetic_png import SIGNATURE, chunk, header, pixels, png

MARKER = "PRIVATE_FIXTURE_MARKER"


class PngValidationTests(unittest.TestCase):
    def refused(self, data, message):
        with self.assertRaises(Stop) as caught:
            attachments.png(data)
        self.assertEqual(str(caught.exception), message)
        self.assertEqual(caught.exception.category, "attachment")

    def test_a_valid_png_is_returned_unchanged(self):
        data = png(text=MARKER)
        self.assertIs(attachments.png(data), data)

    def test_the_size_limit_is_five_mebibytes_inclusive(self):
        limit = 5 * 1024 * 1024
        self.assertEqual(attachments.MAX_BYTES, limit)
        self.assertEqual(len(attachments.png(png(size=limit))), limit)
        self.refused(png(size=limit + 1), attachments.TOO_LARGE)

    def test_the_declared_pixel_count_is_limited_without_decoding(self):
        self.assertEqual((attachments.MAX_PIXELS, attachments.MAX_SIDE), (16000000, 8000))
        attachments.png(png(declared=(4000, 4000)))
        attachments.png(png(declared=(8000, 2000)))
        self.refused(png(declared=(4000, 4001)), attachments.TOO_MANY_PIXELS)
        self.refused(png(declared=(8001, 1)), attachments.TOO_MANY_PIXELS)
        self.refused(png(declared=(1, 8001)), attachments.TOO_MANY_PIXELS)

    def test_another_format_under_a_png_name_is_refused_by_its_content(self):
        for data in (b"\xff\xd8\xff\xe0" + b"\x00" * 64, b"GIF89a" + b"\x00" * 64, MARKER.encode() * 8, b"",
                     SIGNATURE[:7]):
            with self.subTest(data=data[:8]):
                self.refused(data, attachments.NOT_PNG)

    def test_only_bytes_are_accepted(self):
        for data in (None, "text", bytearray(png()), memoryview(png()), 7):
            with self.subTest(kind=type(data).__name__):
                self.refused(data, attachments.NOT_PNG)

    def test_a_damaged_or_incomplete_png_is_refused(self):
        good = png()
        end = chunk(b"IEND")
        bad_crc = bytearray(good)
        bad_crc[-len(end) - 5] ^= 1  # One bit inside the image data's checksum.
        cases = {
            "truncated": good[:-7],
            "bad checksum": bytes(bad_crc),
            "trailing bytes": good + b"\x00",
            "appended archive": good + b"PK\x03\x04" + MARKER.encode(),
            "no image data": SIGNATURE + header(4, 3) + end,
            "no end": SIGNATURE + header(4, 3) + pixels(4, 3),
            "header not first": SIGNATURE + chunk(b"tEXt", b"a\x00b") + header(4, 3) + pixels(4, 3) + end,
            "two headers": SIGNATURE + header(4, 3) + header(4, 3) + pixels(4, 3) + end,
            "short header": SIGNATURE + chunk(b"IHDR", b"\x00" * 12) + pixels(4, 3) + end,
            "zero width": SIGNATURE + header(0, 3) + pixels(4, 3) + end,
            "illegal depth": SIGNATURE + header(4, 3, depth=3) + pixels(4, 3) + end,
            "illegal colour": SIGNATURE + header(4, 3, colour=5) + pixels(4, 3) + end,
            "illegal depth for colour": SIGNATURE + header(4, 3, depth=4, colour=2) + pixels(4, 3) + end,
            "illegal compression": SIGNATURE + header(4, 3, compression=1) + pixels(4, 3) + end,
            "illegal filter": SIGNATURE + header(4, 3, filtering=1) + pixels(4, 3) + end,
            "illegal interlace": SIGNATURE + header(4, 3, interlace=2) + pixels(4, 3) + end,
            "data after end": SIGNATURE + header(4, 3) + pixels(4, 3) + end + pixels(4, 3),
            "end with content": SIGNATURE + header(4, 3) + pixels(4, 3) + chunk(b"IEND", b"x"),
            "split image data": SIGNATURE + header(4, 3) + pixels(4, 3) + chunk(b"tEXt", b"a\x00b") + pixels(4, 3) + end,
            "length past the end": SIGNATURE + header(4, 3) + struct.pack(">I", 2 ** 31 - 1) + b"IDAT" + b"\x00" * 16,
            "unknown critical chunk": SIGNATURE + header(4, 3) + chunk(b"XyZa", b"\x00") + pixels(4, 3) + end,
            "chunk name not letters": SIGNATURE + header(4, 3) + chunk(b"te1t", b"\x00") + pixels(4, 3) + end,
            "palette image without a palette": SIGNATURE + header(4, 3, colour=3) + pixels(4, 3) + end,
            "palette in a greyscale image": SIGNATURE + header(4, 3, colour=0) + chunk(b"PLTE", b"\x00" * 3)
                                            + pixels(4, 3) + end,
            "palette not in triples": SIGNATURE + header(4, 3, colour=3) + chunk(b"PLTE", b"\x00" * 4) + pixels(4, 3) + end,
            "palette after image data": SIGNATURE + header(4, 3, colour=3) + pixels(4, 3) + chunk(b"PLTE", b"\x00" * 3) + end,
            "palette longer than the depth allows": SIGNATURE + header(4, 3, depth=2, colour=3)
                                                    + chunk(b"PLTE", b"\x00" * 15) + pixels(4, 3) + end,
            "reserved bit in a chunk name": SIGNATURE + header(4, 3) + chunk(b"prvt", b"\x00") + pixels(4, 3) + end,
            # An animated PNG carries further frames that the still picture the operator chose does not show.
            "animation control": SIGNATURE + header(4, 3) + chunk(b"acTL", b"\x00" * 8) + pixels(4, 3) + end,
            "frame control": SIGNATURE + header(4, 3) + chunk(b"fcTL", b"\x00" * 26) + pixels(4, 3) + end,
            "frame data": SIGNATURE + header(4, 3) + pixels(4, 3) + chunk(b"fdAT", b"\x00" * 8) + end,
        }
        for name, data in cases.items():
            with self.subTest(name):
                self.refused(data, attachments.DAMAGED)

    def test_ordinary_variants_are_accepted(self):
        end = chunk(b"IEND")
        attachments.png(SIGNATURE + header(4, 3, colour=3) + chunk(b"PLTE", b"\x00" * 6) + pixels(4, 3) + end)
        attachments.png(SIGNATURE + header(4, 3, depth=16, colour=6, interlace=1) + pixels(4, 3) + end)
        # Several consecutive image data chunks and unknown ancillary chunks, as real screenshots carry.
        attachments.png(SIGNATURE + header(4, 3) + chunk(b"iDOT", b"\x00" * 28) + pixels(4, 3) + pixels(4, 3)
                        + chunk(b"tIME", b"\x00" * 7) + end)

    def test_a_file_of_very_many_chunks_is_checked_in_time_that_grows_with_its_size(self):
        # 80,000 chunks in under 1 MiB. Checking each against all the earlier ones took several seconds here.
        many = (SIGNATURE + header(4, 3) + chunk(b"prVt") * 40000
                + b"".join(chunk(b"IDAT", bytes([number % 251])) for number in range(40000)) + chunk(b"IEND"))
        self.assertLess(len(many), 1024 * 1024)
        started = time.process_time()
        self.assertIs(attachments.png(many), many)
        self.assertLess(time.process_time() - started, 1.5)

    def test_refusals_say_nothing_taken_from_the_file(self):
        for data in (MARKER.encode() * 4, png(text=MARKER)[:-3], png(text=MARKER) + MARKER.encode(),
                     png(text=MARKER, size=attachments.MAX_BYTES + 1)):
            with self.assertRaises(Stop) as caught:
                attachments.png(data)
            self.assertIn(str(caught.exception), (attachments.NOT_PNG, attachments.DAMAGED, attachments.TOO_LARGE))
            self.assertNotIn(MARKER, str(caught.exception))

    def test_the_record_marker_holds_nothing_about_the_image(self):
        self.assertEqual(attachments.marker(), {"type": "image/png", "retained": False})
        self.assertIsNot(attachments.marker(), attachments.marker())

    def test_the_screenshot_citation_cannot_be_a_repository_path(self):
        from rockflow.core import portable_path
        self.assertFalse(portable_path(attachments.CITATION))
        self.assertEqual(zlib.crc32(b""), 0)  # The checksum used above is the standard one.


class TemporaryPathTests(unittest.TestCase):
    """What a model repeats of the staged image's path is taken out of its reply before the reply is used."""

    NAME = "rockflow-runner-k3x9q2ab"
    GONE = attachments.PATH_REMOVED

    def test_every_path_through_the_request_directory_is_replaced_whole(self):
        staged = "/tmp/" + self.NAME + "/attachment-1.png"
        for text, wanted in (
                ('{"evidence": ["' + staged + '"]}', '{"evidence": ["' + self.GONE + '"]}'),
                ("See file://" + staged + " and " + staged + " here.", f"See {self.GONE} and {self.GONE} here."),
                ("(" + self.NAME + ")", self.GONE),
                ("/private" + staged + "\nnext line", self.GONE + "\nnext line"),  # A JSON escape ends the path.
                (self.NAME + self.NAME, self.GONE),
                ("Nothing of it here: rockflow-runner-other/attachment-1.png",
                 "Nothing of it here: rockflow-runner-other/attachment-1.png")):
            self.assertEqual(attachments.without_path(text, self.NAME), wanted)

    def test_the_staged_file_named_from_inside_its_directory_is_replaced_too(self):
        # The runner starts in the request directory, so the staged file can be named without it.
        staged = ("attachment-1.png",)
        for text, wanted in (
                ('{"evidence": ["./attachment-1.png"]}', '{"evidence": ["' + self.GONE + '"]}'),
                ('{"evidence": ["attachment-1.png"]}', '{"evidence": ["' + self.GONE + '"]}'),
                ("See ./attachment-1.png. Then (././attachment-1.png), and attachment-1.png",
                 f"See {self.GONE}. Then ({self.GONE}), and {self.GONE}"),
                ("/tmp/" + self.NAME + "/attachment-1.png", self.GONE),  # Once, as before, not twice.
                # Another file that only shares the name is left alone: a tracked one can be cited.
                ("docs/attachment-1.png ../attachment-1.png my-attachment-1.png attachment-1.png.orig attachment-1.pngs",
                 "docs/attachment-1.png ../attachment-1.png my-attachment-1.png attachment-1.png.orig attachment-1.pngs")):
            self.assertEqual(attachments.without_path(text, self.NAME, staged), wanted)
        self.assertEqual(attachments.without_path("./attachment-1.png", self.NAME), "./attachment-1.png")  # None staged.

    def test_a_long_unbroken_reply_is_read_once(self):
        # A reply is the model's own, up to the adapter's response limit, and may hold no space at all.
        text = "x" * 150000 + self.NAME + "y" * 150000 + " " + "z" * 300000
        started = time.monotonic()
        self.assertEqual(attachments.without_path(text, self.NAME), self.GONE + " " + "z" * 300000)
        text = "./" * 150000 + "attachment-1.png" * 20000
        self.assertEqual(len(attachments.without_path(text, self.NAME, ("attachment-1.png",))), len(text))
        self.assertLess(time.monotonic() - started, 2)


if __name__ == "__main__":
    unittest.main()
