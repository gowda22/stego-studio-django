# Local QA report — 2026-12-23

Tested commit: `74bbcb3958cfc44bdb2e73e4bd8d594ccdb48c48`.

- `python manage.py test`: 20/20 tests passed; Django system checks passed.
- Recovered encoded PNG and WAV both decoded to the expected synthetic text with the fixture password.
- Original landscape PNG and WAV match the existing GitHub sample blobs byte-for-byte.

No production PostgreSQL or live demo mutation was performed. Live demo: https://stego-studio-django.vercel.app/.
