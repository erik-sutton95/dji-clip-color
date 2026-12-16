"""ColorMode from the DJI metadata track (djmd): Osmo Nano, Osmo 360, Action 6.

These cameras never write com.dji.camera.ColorGammaSxS. The first sample of
their `djmd` track is a protobuf ProductMeta whose StreamMeta carries
ColorMode (D-Log M = 19; Normal = the message present without its field).
"""

import os
import struct
import time
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tests.mp4_fixtures import box, u32
from tests.test_dji_clip_color import FakeClip

import dji_clip_color as dji


def varint(value):
    out = b""
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            out += struct.pack("B", byte | 0x80)
        else:
            return out + struct.pack("B", byte)


def pb_bytes(field, payload):
    return varint((field << 3) | 2) + varint(len(payload)) + payload


def pb_int(field, value):
    return varint(field << 3) + varint(value)


def djmd_sample(proto, color_mode=None, product=None, color_field=4, color_message=True, color_payload=None):
    header = pb_bytes(1, proto.encode("ascii")) + pb_bytes(2, b"02.01.14")
    if product:
        header += pb_bytes(10, product.encode("ascii"))
    clip_meta = pb_bytes(1, header)
    stream = pb_bytes(1, pb_bytes(3, b"video"))
    if color_payload is not None:
        stream += pb_bytes(color_field, color_payload)
    elif color_message:
        stream += pb_bytes(color_field, b"" if color_mode is None else pb_int(1, color_mode))
    return pb_bytes(1, clip_meta) + pb_bytes(2, stream)


def full_box(fourcc, payload):
    return box(fourcc, b"\x00\x00\x00\x00" + payload)


def meta_trak(entry, chunk_offset, sample_size, fixed=None, count=1, per_chunk=1):
    hdlr = full_box("hdlr", u32(0) + b"meta" + b"\x00" * 12 + b"CAM meta\x00")
    stsd = full_box("stsd", u32(1) + box(entry, b"\x00" * 8))
    stco = full_box("stco", u32(1) + u32(chunk_offset))
    stsc = full_box("stsc", u32(1) + u32(1) + u32(per_chunk) + u32(1))
    if fixed is not None:
        stsz = full_box("stsz", u32(fixed) + u32(count))
    else:
        stsz = full_box("stsz", u32(0) + u32(count) + u32(sample_size))
    stbl = box("stbl", stsd + stco + stsc + stsz)
    minf = box("minf", box("gmhd", b"") + stbl)
    mdia = box("mdia", full_box("mdhd", b"\x00" * 20) + hdlr + minf)
    return box("trak", box("tkhd", b"\x00" * 84) + mdia)


def gamma_meta(value):
    name = b"com.dji.camera.ColorGammaSxS"
    keys = box("keys", u32(0) + u32(1) + u32(8 + len(name)) + b"mdta" + name)
    ilst = box("ilst", box(1, box("data", u32(1) + u32(0) + value.encode("ascii"))))
    return box("meta", keys + ilst)


def djmd_mp4(sample, encoder=None, entry="djmd", dbgi_first=False, trak_kwargs=None, gamma=None):
    """ftyp + mdat (sample) + moov at the end, like Osmo Nano / Osmo 360 takes."""
    ftyp = box("ftyp", b"isom\x00\x00\x02\x00isomiso2mp41")
    junk = b"\x01\x02\x03\x04\x05\x06\x07\x08"
    mdat = box("mdat", junk + sample)
    sample_offset = len(ftyp) + 8 + len(junk)
    traks = b""
    if dbgi_first:
        traks += meta_trak("dbgi", len(ftyp) + 8, len(junk))
    traks += meta_trak(entry, sample_offset, len(sample), **(trak_kwargs or {}))
    udta = b""
    if encoder:
        item = box("\xa9too", box("data", u32(1) + u32(0) + encoder.encode("ascii")))
        meta = full_box("meta", full_box("hdlr", u32(0) + b"mdir" + b"appl" + b"\x00" * 9) + box("ilst", item))
        udta = box("udta", meta)
    moov = box("moov", box("mvhd", b"\x00" * 100) + traks + udta + (gamma_meta(gamma) if gamma else b""))
    return ftyp + mdat + moov


class DjmdColorModeTests(unittest.TestCase):
    def write(self, data):
        handle, path = tempfile.mkstemp(suffix=".MP4")
        os.close(handle)
        self.addCleanup(os.remove, path)
        with open(path, "wb") as fh:
            fh.write(data)
        return path

    def test_osmo_nano_d_log_m(self):
        path = self.write(djmd_mp4(djmd_sample("dvtm_ow001.proto", 19, "DJI Osmo Nano")))
        info = dji.djmd_info(path)
        self.assertEqual(info["label"], "D-Log M")
        self.assertEqual(info["color_mode"], 19)
        self.assertEqual(info["model"], "DJI Osmo Nano")
        self.assertEqual(dji.color_label_from_file(path), "D-Log M")

    def test_osmo_nano_normal_is_rec709(self):
        # Normal color: ColorMode message present, enum left at its default.
        path = self.write(djmd_mp4(djmd_sample("dvtm_ow001.proto", None, "DJI Osmo Nano")))
        info = dji.djmd_info(path)
        self.assertEqual(info["color_mode"], 0)
        self.assertEqual(info["label"], "Rec.709")

    def test_missing_color_message_stays_unknown(self):
        path = self.write(djmd_mp4(djmd_sample("dvtm_ow001.proto", color_message=False)))
        info = dji.djmd_info(path)
        self.assertNotIn("label", info)
        self.assertIsNone(dji.color_label_from_file(path))

    def test_osmo_360_model_from_encoder_atom(self):
        path = self.write(djmd_mp4(djmd_sample("dvtm_oq101.proto", 19), encoder="Osmo 360"))
        info = dji.djmd_info(path)
        self.assertEqual(info["label"], "D-Log M")
        self.assertEqual(info["model"], "Osmo 360")

    def test_unlisted_proto_is_not_read(self):
        # dvtm_wa530 uses field 4 for FOVType: never read it as ColorMode.
        path = self.write(djmd_mp4(djmd_sample("dvtm_wa530.proto", 19)))
        info = dji.djmd_info(path)
        self.assertEqual(info["proto"], "dvtm_wa530.proto")
        self.assertNotIn("label", info)

    def test_skips_the_debug_track(self):
        path = self.write(djmd_mp4(djmd_sample("dvtm_ow001.proto", 19), dbgi_first=True))
        self.assertEqual(dji.djmd_info(path)["label"], "D-Log M")

    def test_unknown_enum_is_reported_not_mapped(self):
        path = self.write(djmd_mp4(djmd_sample("dvtm_ow001.proto", 1)))
        info = dji.djmd_info(path)
        self.assertEqual(info["color_mode"], 1)
        self.assertIsNone(info["label"])

    def test_needs_a_djmd_entry(self):
        # Another metadata track is not DJI provenance, even with a known schema.
        path = self.write(djmd_mp4(djmd_sample("dvtm_ow001.proto", 19), entry="mett"))
        self.assertEqual(dji.djmd_info(path), {})

    def test_malformed_color_mode_stays_unknown(self):
        for payload in (b"\x08\x80", b"\x0a\x01x", b"\x00\x01"):
            path = self.write(djmd_mp4(djmd_sample("dvtm_ow001.proto", color_payload=payload)))
            info = dji.djmd_info(path)
            self.assertNotIn("color_mode", info, payload)
            self.assertNotIn("label", info, payload)

    def test_tiny_fixed_samples_do_not_loop(self):
        sample = djmd_sample("dvtm_ow001.proto", 19)
        kwargs = {"fixed": 4, "count": 0xFFFFFFFF, "per_chunk": 0xFFFFFFFF}
        path = self.write(djmd_mp4(sample, trak_kwargs=kwargs))
        started = time.time()
        self.assertEqual(dji.djmd_info(path), {})
        self.assertLess(time.time() - started, 1.0)

    def test_sample_count_is_bounded_by_the_table(self):
        sample = djmd_sample("dvtm_ow001.proto", 19)
        kwargs = {"count": 0xFFFFFFFF, "per_chunk": 0xFFFFFFFF}
        path = self.write(djmd_mp4(sample, trak_kwargs=kwargs))
        started = time.time()
        self.assertEqual(dji.djmd_info(path)["label"], "D-Log M")
        self.assertLess(time.time() - started, 1.0)

    def test_control_characters_in_model_are_dropped(self):
        path = self.write(djmd_mp4(djmd_sample("dvtm_ow001.proto", 19, "DJI\tNano"), encoder="Osmo\nNano"))
        self.assertNotIn("model", dji.djmd_info(path))

    def test_present_but_unrecognized_quicktime_value_wins(self):
        path = self.write(djmd_mp4(djmd_sample("dvtm_ow001.proto", 19), gamma="D-Cinelike"))
        self.assertIsNone(dji.color_label_from_file(path))
        clip = FakeClip(path)
        result = dji.process_clip(clip)
        self.assertNotEqual(clip.metadata.get("Color Space Notes"), "D-Log M")
        self.assertIn("not recognized", result.detail)

    def test_process_clip_stamps_djmd_profile(self):
        path = self.write(djmd_mp4(djmd_sample("dvtm_ow001.proto", 19, "DJI Osmo Nano")))
        clip = FakeClip(path)
        result = dji.process_clip(clip)
        self.assertEqual(result.status, "stamped")
        self.assertEqual(clip.metadata["Color Space Notes"], "D-Log M")
        self.assertEqual(clip.metadata["Camera Type"], "DJI Osmo Nano")
        self.assertEqual(clip.clip_color, "Pink")

    def test_no_moov_is_empty(self):
        path = self.write(box("ftyp", b"isom") + box("mdat", b"\x00" * 32))
        self.assertEqual(dji.djmd_info(path), {})


if __name__ == "__main__":
    unittest.main()
