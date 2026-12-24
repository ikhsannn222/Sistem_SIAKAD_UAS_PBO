import json
import tempfile
import unittest
from pathlib import Path

from storage.penyimpanan_json import PenyimpananJSON


class TestPenyimpananJSON(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.storage = PenyimpananJSON(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_baca_file_tidak_ada_mengembalikan_default_list(self):
        hasil = self.storage.baca("belum_ada.json")
        self.assertEqual(hasil, [])

    def test_baca_file_tidak_ada_mengembalikan_default_custom(self):
        hasil = self.storage.baca("belum_ada.json", default={"aktif": True})
        self.assertEqual(hasil, {"aktif": True})

    def test_simpan_dan_baca_kembali_data_persisten(self):
        data = [
            {"nim": "2501001", "nama": "Budi Santoso", "prodi": "Informatika", "angkatan": 2025}
        ]
        self.assertTrue(self.storage.simpan("mahasiswa.json", data))

        storage_baru = PenyimpananJSON(self.temp_dir.name)
        hasil = storage_baru.baca("mahasiswa.json")
        self.assertEqual(hasil, data)

    def test_baca_json_rusak_tidak_crash_dan_kembalikan_default(self):
        path_rusak = Path(self.temp_dir.name) / "rusak.json"
        path_rusak.write_text("{json tidak valid", encoding="utf-8")

        hasil = self.storage.baca("rusak.json", default=[])
        self.assertEqual(hasil, [])

    def test_simpan_otomatis_membuat_direktori_induk(self):
        nested_dir = Path(self.temp_dir.name) / "sub" / "data"
        storage = PenyimpananJSON(nested_dir)
        storage.simpan("users.json", [{"username": "admin1"}])

        file_path = nested_dir / "users.json"
        self.assertTrue(file_path.exists())
        self.assertEqual(json.loads(file_path.read_text(encoding="utf-8")), [{"username": "admin1"}])

    def test_pastikan_file_ada_membuat_file_jika_kosong_dan_tidak_menimpa(self):
        self.storage.pastikan_file_ada("mahasiswa.json", default=[])
        self.assertEqual(self.storage.baca("mahasiswa.json"), [])

        self.storage.simpan("mahasiswa.json", [{"nim": "1"}])
        self.storage.pastikan_file_ada("mahasiswa.json", default=[])
        self.assertEqual(self.storage.baca("mahasiswa.json"), [{"nim": "1"}])


if __name__ == "__main__":
    unittest.main()
