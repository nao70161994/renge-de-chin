"""Regression checks for the microwave bell, F2 oven WAV, and toaster Ogg."""
import hashlib
import importlib.util
import struct
import unittest
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
F2_SHA256 = "12364fbecf5777794fe15eb9336bf210cbd753142745a33abb9d93828ff361e2"
# Pin the existing repository asset, not the output of a generator.
TOASTER_SHA256 = "fc208d4cce9d32f1d27257131e89a6ec9d1a27a765ca049824e6f2e69aa3f585"

spec = importlib.util.spec_from_file_location(
    "generate_sounds", ROOT / "tools" / "generate_sounds.py")
sounds = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sounds)


class SoundAssetTests(unittest.TestCase):
    def test_microwave_bell_matches_generator(self):
        expected = sounds.bell_samples()
        with wave.open(str(ASSETS / "bell.wav"), "rb") as audio:
            self.assertEqual(audio.getnchannels(), 1)
            self.assertEqual(audio.getsampwidth(), 2)
            self.assertEqual(audio.getframerate(), sounds.RATE)
            self.assertEqual(audio.getnframes(), sounds.RATE * 1200 // 1000)
            actual = struct.unpack("<" + "h" * len(expected),
                                   audio.readframes(len(expected)))
        self.assertEqual(list(actual), expected)

    def test_oven_is_approved_f2_not_previous_experiment(self):
        path = ASSETS / "oven.wav"
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), F2_SHA256)
        with wave.open(str(path), "rb") as audio:
            self.assertEqual(audio.getnchannels(), 1)
            self.assertEqual(audio.getsampwidth(), 2)
            self.assertEqual(audio.getframerate(), 44100)
            self.assertEqual(audio.getnframes(), 10804)  # ~0.245 seconds
            samples = struct.unpack("<" + "h" * 10804, audio.readframes(10804))
            self.assertGreater(max(map(abs, samples)), 10000)

    def test_toaster_is_intact_ogg_vorbis_asset(self):
        path = ASSETS / "toos.ogg"
        self.assertTrue(path.is_file(), f"Missing toaster sound: {path}")
        data = path.read_bytes()

        # Ogg capture pattern, stream structure version and first-page BOS flag.
        self.assertEqual(data[:6], b"OggS\x00\x02")
        self.assertGreaterEqual(len(data), 27)
        segment_count = data[26]
        packet_offset = 27 + segment_count
        self.assertGreater(segment_count, 0)
        self.assertGreaterEqual(len(data), packet_offset + 30)
        self.assertEqual(data[27], 30)  # Vorbis identification packet length.

        packet = data[packet_offset:packet_offset + 30]
        self.assertEqual(packet[:7], b"\x01vorbis")
        self.assertEqual(struct.unpack_from("<IBI", packet, 7), (0, 1, 44100))
        self.assertEqual(packet[29] & 1, 1)  # Vorbis framing bit.

        # The digest also detects damage beyond the header, including truncation.
        self.assertEqual(hashlib.sha256(data).hexdigest(), TOASTER_SHA256)


if __name__ == "__main__":
    unittest.main()
