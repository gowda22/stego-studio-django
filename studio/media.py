from io import BytesIO
import struct
import wave
import zlib

from PIL import Image

from .crypto import MAX_MESSAGE_BYTES, PAYLOAD_OVERHEAD, decrypt_message, encrypt_message

MAX_FILE_BYTES = 4_000_000
MAX_IMAGE_PIXELS = 980_000
MAGIC = b"STG1"
HEADER_SIZE = len(MAGIC) + 4
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def write_bits(carrier, data):
    position = 0
    for value in data:
        for shift in range(7, -1, -1):
            bit = (value >> shift) & 1
            # Clear the last bit, then put the secret bit in its place.
            carrier[position] = (carrier[position] & 254) | bit
            position += 1


def read_bits(carrier, length, start=0):
    data = bytearray()
    position = start
    for _ in range(length):
        value = 0
        for _ in range(8):
            value = (value << 1) | (carrier[position] & 1)
            position += 1
        data.append(value)
    return bytes(data)


def write_payload(carrier, payload):
    header = MAGIC + len(payload).to_bytes(4, "big")
    if (len(header) + len(payload)) * 8 > len(carrier):
        raise ValueError("This file is too small for the message. Try a larger file or shorter text.")
    write_bits(carrier, header + payload)


def read_payload(carrier):
    if len(carrier) < HEADER_SIZE * 8:
        raise ValueError("No Stego Studio message was found in this file.")

    header = read_bits(carrier, HEADER_SIZE)
    if not header.startswith(MAGIC):
        raise ValueError("No Stego Studio message was found in this file.")

    payload_size = int.from_bytes(header[len(MAGIC):], "big")
    if not PAYLOAD_OVERHEAD < payload_size <= PAYLOAD_OVERHEAD + MAX_MESSAGE_BYTES:
        raise ValueError("The hidden data has an invalid length.")
    if (HEADER_SIZE + payload_size) * 8 > len(carrier):
        raise ValueError("The hidden data is incomplete.")

    return read_bits(carrier, payload_size, start=HEADER_SIZE * 8)


def open_png(file_bytes):
    try:
        with Image.open(BytesIO(file_bytes), formats=["PNG"]) as image:
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise ValueError("Use a PNG with at most 980,000 pixels, such as 980 × 1,000.")
            if image.is_animated:
                raise ValueError("Use a still PNG image.")
            if image.mode == "RGBA" or (image.mode == "RGB" and "transparency" not in image.info):
                return image.copy()
            return image.convert("RGBA")
    except (OSError, SyntaxError, Image.DecompressionBombError, struct.error, zlib.error) as error:
        raise ValueError("This PNG is damaged or too large to open.") from error


def open_wav(file_bytes):
    try:
        with wave.open(BytesIO(file_bytes), "rb") as audio:
            if audio.getsampwidth() != 2 or audio.getnchannels() not in {1, 2}:
                raise ValueError("Use a 16-bit PCM WAV with one or two channels.")
            if audio.getframerate() < 1:
                raise ValueError("This WAV has an invalid sample rate.")
            frames = audio.readframes(audio.getnframes())
            if len(frames) != audio.getnframes() * audio.getnchannels() * 2:
                raise ValueError("This WAV file ends before all the audio samples.")
            return audio.getparams(), frames
    except (wave.Error, EOFError, OSError, struct.error, OverflowError) as error:
        raise ValueError("Use a valid uncompressed 16-bit PCM WAV file.") from error


def media_type(file_bytes):
    if file_bytes.startswith(PNG_SIGNATURE):
        return "png"
    if file_bytes.startswith(b"RIFF") and file_bytes[8:12] == b"WAVE":
        return "wav"
    raise ValueError("Choose a PNG image or a 16-bit PCM WAV file.")


def hide_message(file_bytes, message, password):
    kind = media_type(file_bytes)
    output = BytesIO()

    if kind == "png":
        image = open_png(file_bytes)
        carrier = bytearray(image.convert("RGB").tobytes())
        write_payload(carrier, encrypt_message(message, password))
        result = Image.frombytes("RGB", image.size, bytes(carrier))
        if image.mode == "RGBA":
            # Restore the original opacity for every pixel.
            result.putalpha(image.getchannel("A"))
        result.save(output, format="PNG")
    else:
        params, frames = open_wav(file_bytes)
        samples = bytearray(frames)
        # Every other byte is the low byte of a little-endian 16-bit sample.
        write_payload(memoryview(samples)[::2], encrypt_message(message, password))
        with wave.open(output, "wb") as audio:
            audio.setparams(params)
            audio.writeframes(samples)

    result_bytes = output.getvalue()
    if len(result_bytes) > MAX_FILE_BYTES:
        raise ValueError("The generated file is over 4 MB. Try a smaller image or audio clip.")
    return kind, result_bytes


def recover_message(file_bytes, password):
    if media_type(file_bytes) == "png":
        image = open_png(file_bytes)
        carrier = image.convert("RGB").tobytes()
    else:
        _, frames = open_wav(file_bytes)
        carrier = memoryview(frames)[::2]
    payload = read_payload(carrier)
    return decrypt_message(payload, password)
