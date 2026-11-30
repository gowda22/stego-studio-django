import hashlib
import hmac
import json
import secrets

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from django.conf import settings

from .models import EmbedRecord

NONCE_SIZE = 12
METADATA_CONTEXT = b"stegostudio-metadata-v1"


def metadata_cipher():
    key = hmac.digest(settings.SECRET_KEY.encode("utf-8"), METADATA_CONTEXT, "sha256")
    return AESGCM(key)


def save_metadata(kind, message_size, output_bytes):
    record = EmbedRecord()
    metadata = {
        "media_type": kind,
        "message_bytes": message_size,
        "output_sha256": hashlib.sha256(output_bytes).hexdigest(),
    }
    nonce = secrets.token_bytes(NONCE_SIZE)
    ciphertext = metadata_cipher().encrypt(
        nonce, json.dumps(metadata).encode("utf-8"), record.id.bytes
    )
    record.encrypted_metadata = nonce + ciphertext
    record.save(force_insert=True)
    return record.id


def read_metadata(record):
    encrypted = bytes(record.encrypted_metadata)
    plaintext = metadata_cipher().decrypt(
        encrypted[:NONCE_SIZE], encrypted[NONCE_SIZE:], record.id.bytes
    )
    return json.loads(plaintext)
