"""
Secure credential storage and management.
"""
import json
from pathlib import Path
from typing import Optional, Dict
from cryptography.fernet import Fernet
from core.config import Config


class CredentialManager:
    """Manage encrypted credentials."""

    CREDENTIALS_FILE = Config.DATA_DIR / "credentials.enc"
    KEY_FILE = Config.DATA_DIR / "key.key"

    def __init__(self):
        """Initialize credential manager."""
        self.key = self._get_or_create_key()
        self.fernet = Fernet(self.key)

    def _get_or_create_key(self) -> bytes:
        """Get or create encryption key."""
        if self.KEY_FILE.exists():
            with open(self.KEY_FILE, 'rb') as f:
                return f.read()
        else:
            key = Fernet.generate_key()
            with open(self.KEY_FILE, 'wb') as f:
                f.write(key)
            return key

    def save_credentials(
        self,
        client_id: str,
        client_secret: str,
        user_agent: str
    ):
        """
        Save Reddit API credentials securely.

        Args:
            client_id: Reddit app client ID
            client_secret: Reddit app client secret
            user_agent: User agent string
        """
        credentials = {
            'client_id': client_id,
            'client_secret': client_secret,
            'user_agent': user_agent
        }

        # Encrypt and save
        data = json.dumps(credentials).encode()
        encrypted = self.fernet.encrypt(data)

        with open(self.CREDENTIALS_FILE, 'wb') as f:
            f.write(encrypted)

    def load_credentials(self) -> Optional[Dict[str, str]]:
        """
        Load Reddit API credentials.

        Returns:
            Dictionary with credentials or None if not found
        """
        if not self.CREDENTIALS_FILE.exists():
            return None

        try:
            with open(self.CREDENTIALS_FILE, 'rb') as f:
                encrypted = f.read()

            decrypted = self.fernet.decrypt(encrypted)
            credentials = json.loads(decrypted.decode())

            return credentials

        except Exception:
            return None

    def has_credentials(self) -> bool:
        """Check if credentials are stored."""
        return self.CREDENTIALS_FILE.exists()

    def delete_credentials(self):
        """Delete stored credentials."""
        if self.CREDENTIALS_FILE.exists():
            self.CREDENTIALS_FILE.unlink()
