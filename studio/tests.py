from hashlib import sha256
from io import BytesIO
from pathlib import Path
from uuid import UUID
import wave

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, SimpleTestCase, TestCase, override_settings
from PIL import Image

from .crypto import decrypt_message, encrypt_message
from .media import MAX_FILE_BYTES, hide_message, recover_message
from .metadata import read_metadata
from .models import EmbedRecord

PASSWORD = "sample password 2026"
MESSAGE = "Hello! ನಮಸ್ಕಾರ 🔐\nSecond line."
SAMPLES = Path(__file__).parent / "static" / "studio" / "samples"
PNG = (SAMPLES / "sample-image.png").read_bytes()
WAV = (SAMPLES / "sample-audio.wav").read_bytes()
AJAX = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}


def upload(data=PNG, filename="sample.png"):
    return SimpleUploadedFile(filename, data)


def make_png(mode, width=32, height=32, color=None):
    file = BytesIO()
    Image.new(mode, (width, height), color).save(file, format="PNG")
    return file.getvalue()


class MediaTests(SimpleTestCase):
    def test_png_round_trip_and_pixel_difference(self):
        kind, output = hide_message(PNG, MESSAGE, PASSWORD)
        self.assertEqual(kind, "png")
        self.assertEqual(recover_message(output, PASSWORD), MESSAGE)
        original = Image.open(BytesIO(PNG))
        modified = Image.open(BytesIO(output))
        self.assertEqual(original.size, modified.size)
        self.assertTrue(all(abs(a - b) <= 1 for a, b in zip(original.tobytes(), modified.tobytes())))

    def test_transparency_is_preserved(self):
        image = make_png("RGBA", color=(20, 40, 60, 90))
        _, output = hide_message(image, "transparent image", PASSWORD)
        self.assertEqual(Image.open(BytesIO(output)).getchannel("A").getextrema(), (90, 90))
        self.assertEqual(recover_message(output, PASSWORD), "transparent image")

    def test_png_with_transparent_colour(self):
        file = BytesIO()
        Image.new("RGB", (32, 32), (20, 40, 60)).save(file, format="PNG", transparency=(20, 40, 60))
        _, output = hide_message(file.getvalue(), "transparent image", PASSWORD)
        self.assertEqual(Image.open(BytesIO(output)).getchannel("A").getextrema(), (0, 0))
        self.assertEqual(recover_message(output, PASSWORD), "transparent image")

    def test_wav_round_trip_and_sample_difference(self):
        kind, output = hide_message(WAV, MESSAGE, PASSWORD)
        self.assertEqual(kind, "wav")
        self.assertEqual(recover_message(output, PASSWORD), MESSAGE)
        with wave.open(BytesIO(WAV)) as original, wave.open(BytesIO(output)) as modified:
            self.assertEqual(original.getparams(), modified.getparams())
            before = memoryview(original.readframes(original.getnframes())).cast("h")
            after = memoryview(modified.readframes(modified.getnframes())).cast("h")
            self.assertTrue(all(abs(a - b) <= 1 for a, b in zip(before, after)))

    def test_wrong_password_is_rejected(self):
        _, result = hide_message(PNG, MESSAGE, PASSWORD)
        with self.assertRaisesMessage(ValueError, "Incorrect password"):
            recover_message(result, "another long password")

    def test_changed_payload_is_rejected(self):
        _, result = hide_message(PNG, MESSAGE, PASSWORD)
        image = Image.open(BytesIO(result))
        channels = bytearray(image.tobytes())
        channels[320] ^= 1
        damaged = BytesIO()
        Image.frombytes("RGB", image.size, bytes(channels)).save(damaged, format="PNG")
        with self.assertRaisesMessage(ValueError, "hidden data was changed"):
            recover_message(damaged.getvalue(), PASSWORD)

    def test_original_media_has_no_payload(self):
        for media in (PNG, WAV):
            with self.subTest(kind=media[:4]):
                with self.assertRaisesMessage(ValueError, "No Stego Studio message"):
                    recover_message(media, PASSWORD)

    def test_unsupported_and_corrupt_formats(self):
        for media in (b"GIF89a", PNG[:12], WAV[:16]):
            with self.subTest(kind=media[:4]):
                with self.assertRaises(ValueError):
                    hide_message(media, MESSAGE, PASSWORD)

    def test_image_too_small_for_message(self):
        with self.assertRaisesMessage(ValueError, "too small"):
            hide_message(make_png("RGB", 5, 5), MESSAGE, PASSWORD)

    def test_image_dimensions_are_bounded(self):
        with self.assertRaisesMessage(ValueError, "980,000 pixels"):
            recover_message(make_png("RGB", 1_000, 1_000), PASSWORD)

    def test_password_and_whitespace_round_trip(self):
        password = "  original password  "
        message = "  text with spaces  "
        self.assertEqual(decrypt_message(encrypt_message(message, password), password), message)

    def test_same_text_produces_different_ciphertexts(self):
        self.assertNotEqual(encrypt_message(MESSAGE, PASSWORD), encrypt_message(MESSAGE, PASSWORD))

    def test_message_at_exact_byte_limit(self):
        message = "🔐" * 2048
        _, result = hide_message(WAV, message, PASSWORD)
        self.assertEqual(recover_message(result, PASSWORD), message)


class WebsiteTests(TestCase):
    def test_both_modes_load(self):
        self.assertContains(self.client.get("/"), "Create a hidden message")
        self.assertContains(self.client.get("/?mode=recover"), "Read a hidden message")

    def test_post_hide_recover_and_encrypted_record(self):
        response = self.client.post(
            "/hide/", {"media": upload(), "password": PASSWORD, "message": MESSAGE}, **AJAX
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/png")
        self.assertIn("no-store", response["Cache-Control"])
        self.assertIn("stego-message.png", response["Content-Disposition"])
        record = EmbedRecord.objects.get(pk=UUID(response["X-Receipt-ID"]))
        ciphertext = bytes(record.encrypted_metadata)
        self.assertNotIn(MESSAGE.encode(), ciphertext)
        self.assertNotIn(PASSWORD.encode(), ciphertext)
        self.assertNotIn(b"media_type", ciphertext)
        self.assertEqual(read_metadata(record), {
            "media_type": "png",
            "message_bytes": len(MESSAGE.encode()),
            "output_sha256": sha256(response.content).hexdigest(),
        })
        recovered = self.client.post(
            "/recover/", {"media": upload(response.content), "password": PASSWORD}, **AJAX
        )
        self.assertEqual(recovered.status_code, 200)
        self.assertEqual(recovered.json(), {"message": MESSAGE})
        self.assertEqual(EmbedRecord.objects.count(), 1)

    def test_no_javascript_recover_escapes_html(self):
        message = "<script>alert(1)</script>"
        hidden = self.client.post(
            "/hide/", {"media": upload(WAV, "audio.wav"), "password": PASSWORD, "message": message}
        )
        self.assertEqual(hidden["Content-Type"], "audio/wav")
        page = self.client.post(
            "/recover/", {"media": upload(hidden.content, "hidden.wav"), "password": PASSWORD}
        )
        self.assertContains(page, "&lt;script&gt;alert(1)&lt;/script&gt;")
        self.assertNotContains(page, message)

    def test_problem_request_returns_friendly_error(self):
        response = self.client.post(
            "/recover/", {"media": upload(), "password": PASSWORD}, **AJAX
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("No Stego Studio message", response.json()["error"])

    def test_oversized_file_and_message_are_rejected(self):
        for media, message, expected in (
            (b"0" * (MAX_FILE_BYTES + 1), "Hello", "4 MB"),
            (PNG, "🔐" * 2049, "8,192 bytes"),
        ):
            with self.subTest(expected=expected):
                response = self.client.post(
                    "/hide/", {"media": upload(media), "password": PASSWORD, "message": message}, **AJAX
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn(expected, response.json()["error"])
        self.assertFalse(EmbedRecord.objects.exists())

    def test_password_length_and_csrf_are_required(self):
        data = {"media": upload(), "password": "short", "message": "Hello"}
        self.assertEqual(self.client.post("/hide/", data, **AJAX).status_code, 400)
        self.assertEqual(Client(enforce_csrf_checks=True).post("/hide/", {}).status_code, 403)

    @override_settings(DEMO_MODE=True)
    def test_demo_mode_runs_without_creating_metadata(self):
        response = self.client.post(
            "/hide/", {"media": upload(), "password": PASSWORD, "message": MESSAGE}, **AJAX
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("X-Receipt-ID", response)
        self.assertFalse(EmbedRecord.objects.exists())
        self.assertEqual(recover_message(response.content, PASSWORD), MESSAGE)
