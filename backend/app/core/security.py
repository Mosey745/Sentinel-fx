from cryptography.fernet import Fernet

from backend.app.core.config import Settings


class SecretManager:
    def __init__(self, settings: Settings) -> None:
        self._fernet = Fernet(settings.encryption_key.encode())

    def encrypt(self, plaintext: str) -> str:
        return self._fernet.encrypt(plaintext.encode()).decode()

    def decrypt(self, ciphertext: str) -> str:
        return self._fernet.decrypt(ciphertext.encode()).decode()

