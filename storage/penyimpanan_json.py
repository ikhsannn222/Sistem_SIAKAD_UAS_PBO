import copy
import json
import os
from pathlib import Path


class PenyimpananJSON:
    """Mengelola pembacaan dan penyimpanan data ke file JSON secara aman."""

    def __init__(self, base_dir="data"):
        self.base_dir = Path(base_dir)

    def _resolve_path(self, nama_file):
        path = Path(nama_file)
        if path.is_absolute() or path.parent != Path("."):
            return path
        return self.base_dir / path

    @staticmethod
    def _salin_default(default):
        if default is None:
            return []
        return copy.deepcopy(default)

    def baca(self, nama_file, default=None):
        path = self._resolve_path(nama_file)
        fallback = self._salin_default(default)
        try:
            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)
                return data
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return fallback

    def simpan(self, nama_file, data):
        path = self._resolve_path(nama_file)
        path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = path.with_suffix(path.suffix + ".tmp")
        with temp_path.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=2, ensure_ascii=False)
            file.write("\n")
        os.replace(temp_path, path)
        return True

    def pastikan_file_ada(self, nama_file, default=None):
        path = self._resolve_path(nama_file)
        if not path.exists():
            self.simpan(nama_file, self._salin_default(default))
        return path
