"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import blake3, hashlib


class DuplicateHashingMixin:
    def get_duplicate_hash_algorithm(self):
        if hasattr(self, "dup_hash_algorithm"):
            return self.dup_hash_algorithm.currentText().strip().upper()
        return "BLAKE3"

    def file_content_hash(self, path, algorithm="BLAKE3"):
        algorithm = algorithm.upper()
        if algorithm == "BLAKE3":
            if blake3 is None:
                raise ImportError("The 'blake3' Python package is required for BLAKE3 hashing.")
            h = blake3.blake3()
        elif algorithm == "SHA256":
            h = hashlib.sha256()
        else:
            raise ValueError(f"Unsupported hash algorithm: {algorithm}")

        # Read existing local file content only. This function never writes, deletes, uploads, or downloads.
        with open(path, "rb") as f:
            while True:
                getattr(self, "check_cancelled", lambda: None)()
                chunk = f.read(1024 * 1024)
                if not chunk:
                    break
                h.update(chunk)
        return h.hexdigest()
