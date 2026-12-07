import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from services.transcode import calculate_target_bitrates, compress_video_to_limit, max_short_side


class TranscodeTests(unittest.TestCase):
    def test_bitrate_bounds(self):
        video, audio = calculate_target_bitrates(18 * 1024 * 1024, 30.0, 0.95)
        self.assertGreaterEqual(audio, 96000)
        self.assertGreaterEqual(video, 300000)

    def test_bitrates_fill_but_do_not_exceed_upload_limit(self):
        limit = 18 * 1024 * 1024
        video, audio = calculate_target_bitrates(limit, 60.0, 0.95)
        encoded_bytes = (video + audio) * 60 / 8
        self.assertLessEqual(encoded_bytes, limit * 0.95)
        self.assertGreater(encoded_bytes, limit * 0.94)

    def test_zero_duration_safe(self):
        video, audio = calculate_target_bitrates(18 * 1024 * 1024, 0.0, 0.95)
        self.assertGreater(video, 0)
        self.assertEqual(audio, 96000)

    def test_resolution_cap_follows_bitrate(self):
        for bitrate, expected in (
            (6_000_000, None), (5_999_999, 1080), (2_500_000, 1080), (2_499_999, 720),
            (1_000_000, 720), (999_999, 480), (500_000, 480), (499_999, 360), (300_000, 360),
        ):
            with self.subTest(bitrate=bitrate):
                self.assertEqual(max_short_side(bitrate), expected)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
class CompressionScalingTests(unittest.TestCase):
    def compress(self, size, limit, pix_fmt="yuv420p"):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source.mp4"
            subprocess.run(
                ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=s={size}:r=10:d=4,noise=alls=40:allf=t",
                 "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", pix_fmt, str(source)],
                check=True, timeout=60,
            )
            self.assertGreater(source.stat().st_size, limit)
            output = compress_video_to_limit(
                str(source), limit, ffprobe_timeout_seconds=15, ffmpeg_timeout_seconds=60,
                headroom_ratio=0.95, use_nvidia_gpu=False,
            )
            self.assertIsNotNone(output)
            probe = subprocess.run(
                ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,pix_fmt",
                 "-of", "json", output], capture_output=True, text=True, check=True, timeout=15,
            )
            stream = json.loads(probe.stdout)["streams"][0]
            self.assertEqual(stream["pix_fmt"], "yuv420p")
            return stream["width"], stream["height"]

    def test_low_bitrate_scales_by_short_side_without_upscaling(self):
        # 400 kB over 4 s leaves roughly 660 kbps for video: the 480p step.
        for size, expected in (
            ("1280x720", (854, 480)),
            ("720x1280", (480, 854)),
            ("720x720", (480, 480)),
            ("640x360", (640, 360)),
        ):
            with self.subTest(size=size):
                self.assertEqual(self.compress(size, 400_000), expected)

    def test_ten_bit_source_is_converted_to_eight_bit(self):
        self.assertEqual(self.compress("1280x720", 400_000, pix_fmt="yuv420p10le"), (854, 480))


if __name__ == "__main__":
    unittest.main()
