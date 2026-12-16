import os, base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

MAGIC = "CRYPTPIX1:"

def _derive_key(password: str, salt: bytes) -> bytes:
    if not password:
        raise ValueError("Password tidak boleh kosong.")
    kdf = Scrypt(salt=salt, length=32, n=2**14, r=8, p=1)
    return kdf.derive(password.encode("utf-8"))

def encrypt_message(message: str, password: str) -> str:
    salt = os.urandom(16)
    nonce = os.urandom(12)
    key = _derive_key(password, salt)
    ciphertext = AESGCM(key).encrypt(nonce, message.encode("utf-8"), None)
    payload = MAGIC.encode() + salt + nonce + ciphertext
    return base64.urlsafe_b64encode(payload).decode("ascii")

def decrypt_message(encoded: str, password: str) -> str:
    try:
        payload = base64.urlsafe_b64decode(encoded.encode("ascii"))
        prefix = MAGIC.encode()
        if not payload.startswith(prefix):
            raise ValueError("Data bukan pesan CRYPTPIX yang valid.")
        payload = payload[len(prefix):]
        salt, nonce, ciphertext = payload[:16], payload[16:28], payload[28:]
        if len(salt) != 16 or len(nonce) != 12 or not ciphertext:
            raise ValueError("Data pesan rusak atau tidak lengkap.")
        key = _derive_key(password, salt)
        return AESGCM(key).decrypt(nonce, ciphertext, None).decode("utf-8")
    except ValueError:
        raise
    except Exception:
        raise ValueError("Dekripsi gagal. Password salah atau data telah berubah.")
