# Stego Studio test samples

Recovered original synthetic PNG and WAV test fixtures. Source samples and encoded PNG are stored directly. The exact original encoded WAV is split into five binary parts; run `python test-samples/restore-audio.py` from the repository root to restore and checksum-verify it.

## Hide and recover

Choose `original-landscape.png`, `original-transparent.png`, or `original-audio.wav`. Hide a sample message using a new test password, then recover it from the downloaded file.

For the pre-encoded `encoded-transparent.png` or reconstructed `encoded-audio.wav`, use **the intentionally public fixture password** `StegoDemo2026`. Both should recover the synthetic message `Hello from Stego Studio!`. An incorrect password such as `WrongDemo2026` should fail. Original unencoded files should not contain a message. Never reuse the fixture password for real data.

Live demo: https://stego-studio-django.vercel.app/
