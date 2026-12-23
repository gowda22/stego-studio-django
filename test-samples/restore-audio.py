from pathlib import Path
from hashlib import sha256

root = Path(__file__).resolve().parent
parts = [root / "audio-parts" / f"encoded-audio.part-{i:02d}" for i in range(5)]
data = b"".join(p.read_bytes() for p in parts)
expected = "d258eab0526c485fec4db779bf8efc9716c03b240885aafe94c81f459582cb92"
if sha256(data).hexdigest() != expected:
    raise SystemExit("Fixture integrity check failed")
(root / "encoded-audio.wav").write_bytes(data)
print("Restored encoded-audio.wav (SHA-256 verified)")
