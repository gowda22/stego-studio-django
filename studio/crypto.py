import hashlib
import hmac
import secrets

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

MAX_MESSAGE_BYTES = 8_192
SALT_SIZE = 16
NONCE_SIZE = 12
DIGEST_SIZE = 32
TAG_SIZE = 16
PAYLOAD_OVERHEAD = SALT_SIZE + NONCE_SIZE + DIGEST_SIZE + TAG_SIZE
MESSAGE_CONTEXT = b"stegostudio-message-v1"


def password_key(password, salt):
    """Turn a password into the 32-byte key that AES-256 needs."""
    kdf = Scrypt(salt=salt, length=32, n=2**15, r=8, p=1)
    return kdf.derive(password.encode("utf-8"))


def encrypt_message(message, password):
    message_bytes = message.encode("utf-8")
    if not message_bytes or len(message_bytes) > MAX_MESSAGE_BYTES:
        raise ValueError("Enter a message between 1 and 8,192 bytes.")

    salt = secrets.token_bytes(SALT_SIZE)
    nonce = secrets.token_bytes(NONCE_SIZE)
    digest = hashlib.sha256(message_bytes).digest()

    cipher = AESGCM(password_key(password, salt))
    ciphertext = cipher.encrypt(nonce, digest + message_bytes, MESSAGE_CONTEXT)
    return salt + nonce + ciphertext


def decrypt_message(payload, password):
    salt = payload[:SALT_SIZE]
    nonce_end = SALT_SIZE + NONCE_SIZE
    nonce = payload[SALT_SIZE:nonce_end]
    ciphertext = payload[nonce_end:]

    cipher = AESGCM(password_key(password, salt))
    try:
        plaintext = cipher.decrypt(nonce, ciphertext, MESSAGE_CONTEXT)
    except InvalidTag as error:
        raise ValueError("Incorrect password, or the hidden data was changed.") from error

    saved_digest = plaintext[:DIGEST_SIZE]
    message_bytes = plaintext[DIGEST_SIZE:]
    if not hmac.compare_digest(saved_digest, hashlib.sha256(message_bytes).digest()):
        raise ValueError("The recovered message failed its SHA-256 check.")

    try:
        return message_bytes.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("The recovered message is not valid UTF-8 text.") from error
