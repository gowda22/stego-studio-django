# Stego Studio

## Live Demo

[**Open Stego Studio**](https://stego-studio-django.vercel.app/)

Choose a sample image or WAV file to try hiding and recovering a message. The live demo also resizes large photos automatically.

A Django project that hides password-protected text in a PNG image or 16-bit PCM WAV audio file. It uses Python, Django templates, plain CSS and vanilla JavaScript.

## Run it on your computer

Install [Python 3.12 or newer](https://www.python.org/downloads/) and [uv](https://docs.astral.sh/uv/getting-started/installation/). Extract the ZIP and open a terminal in the folder containing `manage.py`.

```bash
uv sync
uv run python manage.py migrate
uv run python manage.py runserver
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The project uses SQLite locally. It switches to PostgreSQL when you set `DATABASE_URL` and run `migrate` again.

## Try it

1. Click **PNG image** or **WAV audio** to load a sample, or upload a file up to 4 MB.
2. Enter a message such as `Hello from Django!` and a password of at least 12 characters.
3. Click **Encrypt and hide** and download the result.
4. Open **Recover a message**. Upload the download and enter the same password.
5. Repeat with a wrong password to see the error. The project includes both types of sample files.

Use still PNG images with at most 980,000 pixels or uncompressed 16-bit PCM WAV with one or two channels. The message limit is 8,192 UTF-8 bytes. Small files may fit less. Keep the downloaded file as-is. Resizing, lossy compression and audio conversion can change the bits that carry the message.

## How the code works

| File | What to read |
| --- | --- |
| `config/urls.py` | Routes for the home page, hiding and recovering |
| `studio/views.py` and `studio/forms.py` | Upload validation, error messages and file downloads |
| `studio/media.py` | PNG/WAV parsing and the loops that write and read bits |
| `studio/crypto.py` | Password-to-key conversion, AES-GCM encryption and SHA-256 verification |
| `studio/models.py` and `studio/metadata.py` | The Django model and encrypted metadata saved after a successful hide |
| `studio/templates/studio/home.html` | The form HTML and the two modes |
| `studio/static/studio/` | CSS, JavaScript and downloadable samples |
| `studio/tests.py` | Tests for successful round trips and common errors |

**Hide.** Python converts the text to UTF-8 bytes and calculates its SHA-256 digest. Scrypt turns the password and a fresh random salt into an AES key. AES-GCM encrypts the digest and message together. A short header identifies the payload and its size. The Python loops store one bit per colour channel or audio sample. For example, changing the last bit of `10110010` to `1` changes its value from 178 to 179.

**Recover.** Django reads back those bits. The salt gives Scrypt the same starting point. With the correct password, AES-GCM decrypts the payload and verifies its authentication tag. Python then calculates SHA-256 again and compares the digest to the stored copy. SHA-256 here is a checksum for the restored bytes. AES-GCM provides authenticated encryption.

**Database.** Each successful hide saves a receipt ID, creation time and encrypted metadata. The encrypted part contains the carrier type, message byte count and SHA-256 digest of the generated file. The app processes uploads and passwords in memory for each normal request. PostgreSQL stores no message text, password or media file. Recovery uses the original download and password, so it works without a receipt.

For your interview: “I built a Django app that encrypts a text message with AES-GCM and hides the encrypted bits inside PNG or WAV files. I use SHA-256 to check the recovered bytes and store encrypted metadata in PostgreSQL.”

## Deploy on Vercel

1. Sign in to Vercel and import the project folder with the Vercel CLI or import its Git repository. Use the Django framework preset.
2. Connect PostgreSQL through Vercel Marketplace or use an existing database. Set `DATABASE_URL` to the PostgreSQL connection string for each environment you deploy. Keep preview and production databases separate if you enable preview deployments.
3. Set `DJANGO_SECRET_KEY` to a strong random value. Generate one with `uv run python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"` and paste it into the Vercel environment variable field. Keep that value stable to read previously encrypted metadata.
4. Deploy. Vercel uses `manage.py` to find the WSGI application, runs `build.py` to migrate PostgreSQL and collects the CSS, JavaScript and samples. Open the production link and repeat the PNG and WAV tests above.
5. If you add a custom domain, set `DJANGO_ALLOWED_HOSTS` to the hostname and redeploy.

The optional `STEGO_DEMO=1` environment variable runs a sample deployment without a database or receipts. Leave it unset when you want PostgreSQL logging.

## Run the tests

```bash
uv run python manage.py test
```

The tests cover PNG and WAV recovery, transparency, Unicode, passwords, tampering, file and message limits, CSRF protection and encrypted metadata.

## Résumé notes

The supplied résumé identifies the architecture clearly. Add **Django, HTML, CSS and JavaScript** to the project’s technology line if you use this version. Describe the two supported formats and what the PostgreSQL table actually stores. Use a verified live demo URL if you include a deployment link.

## Recovered sample files and QA

- [Original test samples and restore instructions](test-samples/README.md)
- [Local QA report](QA-REPORT.md)
