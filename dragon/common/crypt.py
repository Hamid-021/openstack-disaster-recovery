# vim: tabstop=4 shiftwidth=4 softtabstop=4

#
#    Licensed under the Apache License, Version 2.0 (the "License"); you may
#    not use this file except in compliance with the License. You may obtain
#    a copy of the License at
#
#         http://www.apache.org/licenses/LICENSE-2.0
#
#    Unless required by applicable law or agreed to in writing, software
#    distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
#    WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
#    License for the specific language governing permissions and limitations
#    under the License.

import base64
from os import urandom
import hashlib

from oslo_config import cfg

from dragon.openstack.common import log as logging

# Use cryptography library instead of deprecated pycrypto
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend


auth_opts = [
    cfg.StrOpt('auth_encryption_key',
               default='notgood but just long enough i think',
               help="Encryption key used for authentication info in database")
]

cfg.CONF.register_opts(auth_opts)

logger = logging.getLogger(__name__)


def encrypt(auth_info):
    """Encrypt authentication info using AES-128 CFB mode.
    
    Args:
        auth_info: bytes or string to encrypt
        
    Returns:
        base64-encoded IV + ciphertext
    """
    if auth_info is None:
        return None
    
    # Ensure auth_info is bytes
    if isinstance(auth_info, str):
        auth_info = auth_info.encode('utf-8')
    
    # Derive a 32-byte key from the config key using SHA256 for better key derivation
    key_material = cfg.CONF.auth_encryption_key
    if isinstance(key_material, str):
        key_material = key_material.encode('utf-8')
    # Use SHA256 to derive a consistent 32-byte key
    key = hashlib.sha256(key_material).digest()[:32]
    
    # Generate random IV (16 bytes for AES)
    iv = urandom(16)
    
    # Create AES cipher in CFB8 mode (8-bit feedback for byte-level streaming)
    cipher = Cipher(
        algorithms.AES(key),
        modes.CFB(iv),
        backend=default_backend()
    )
    encryptor = cipher.encryptor()
    ciphertext = encryptor.update(auth_info) + encryptor.finalize()
    
    # Return base64-encoded IV + ciphertext
    res = base64.b64encode(iv + ciphertext)
    return res


def decrypt(auth_info):
    """Decrypt authentication info encrypted with encrypt().
    
    Args:
        auth_info: base64-encoded IV + ciphertext (as returned by encrypt())
        
    Returns:
        decrypted bytes
    """
    if auth_info is None:
        return None
    
    # Decode base64
    auth = base64.b64decode(auth_info)
    
    # Extract IV (first 16 bytes) and ciphertext
    iv = auth[:16]
    ciphertext = auth[16:]
    
    # Derive key (same as in encrypt)
    key_material = cfg.CONF.auth_encryption_key
    if isinstance(key_material, str):
        key_material = key_material.encode('utf-8')
    key = hashlib.sha256(key_material).digest()[:32]
    
    # Create AES cipher in CFB8 mode
    cipher = Cipher(
        algorithms.AES(key),
        modes.CFB(iv),
        backend=default_backend()
    )
    decryptor = cipher.decryptor()
    res = decryptor.update(ciphertext) + decryptor.finalize()
    
    return res
