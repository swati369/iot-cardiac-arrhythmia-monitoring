import base64
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
import os
import json

class QuantumSafeEncryption:
    def __init__(self):
        self.backend = default_backend()
    
    def generate_key(self):
        """Generate a random key for encryption"""
        return os.urandom(32)
    
    def derive_key(self, password: str, salt: bytes = None):
        """Derive encryption key from password using HKDF"""
        if salt is None:
            salt = os.urandom(16)
        
        kdf = HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            info=b'health-monitoring-app',
            backend=self.backend
        )
        return kdf.derive(password.encode()), salt
    
    def encrypt_data(self, data: dict, key: bytes):
        """Encrypt sensitive health data"""
        # Convert data to JSON string
        data_str = json.dumps(data)
        
        # Generate random IV
        iv = os.urandom(16)
        
        # Create cipher
        cipher = Cipher(algorithms.AES(key), modes.GCM(iv), backend=self.backend)
        encryptor = cipher.encryptor()
        
        # Encrypt data
        encrypted_data = encryptor.update(data_str.encode()) + encryptor.finalize()
        
        # Return IV + encrypted data + tag
        return base64.b64encode(iv + encryptor.tag + encrypted_data).decode()
    
    def decrypt_data(self, encrypted_data: str, key: bytes):
        """Decrypt sensitive health data"""
        try:
            # Decode from base64
            data_bytes = base64.b64decode(encrypted_data)
            
            # Extract IV, tag, and encrypted data
            iv = data_bytes[:16]
            tag = data_bytes[16:32]
            encrypted = data_bytes[32:]
            
            # Create cipher
            cipher = Cipher(algorithms.AES(key), modes.GCM(iv, tag), backend=self.backend)
            decryptor = cipher.decryptor()
            
            # Decrypt data
            decrypted_data = decryptor.update(encrypted) + decryptor.finalize()
            
            return json.loads(decrypted_data.decode())
        except Exception as e:
            print(f"Decryption error: {e}")
            return None

# Global encryption instance
qse = QuantumSafeEncryption()