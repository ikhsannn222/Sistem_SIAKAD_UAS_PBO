import tempfile
import unittest

from models.mata_kuliah import MataKuliah
from services.mata_kuliah_service import MataKuliahService
from storage.penyimpanan_json import PenyimpananJSON


class TestMataKuliahService(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.storage = PenyimpananJSON(self.temp_dir.name)
        self.storage.simpan("mata_kuliah.json", [])
        self.service = MataKuliahService(self.storage)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_mata_kuliah_from_dan_to_dict(self):
        raw = {
            "kode": "PBO101",
            "nama": "Object Oriented Programming 1",
            "sks": 3,
        }
        mk = MataKuliah.from_dict(raw)
        self.assertEqual(mk.kode, "PBO101")
        self.assertEqual(mk.nama, "Object Oriented Programming 1")
        self.assertEqual(mk.sks, 3)
        self.assertEqual(mk.to_dict(), raw)

    def test_tambah_mata_kuliah_menyimpan_ke_json(self):
        ok, pesan = self.service.tambah(
            kode="IF201",
            nama="Struktur Data",
            sks=3,
        )
        self.assertTrue(ok, pesan)

        daftar = self.service.semua()
        self.assertEqual(len(daftar), 1)
        self.assertEqual(daftar[0].kode, "IF201")
        self.assertEqual(daftar[0].nama, "Struktur Data")
        self.assertEqual(daftar[0].sks, 3)

    def test_tambah_mata_kuliah_menolak_input_kosong(self):
        ok, pesan = self.service.tambah("", "Struktur Data", 3)
        self.assertFalse(ok)
        self.assertIn("tidak boleh kosong", pesan.lower())

        ok2, _ = self.service.tambah("IF201", "   ", 3)
        self.assertFalse(ok2)

    def test_tambah_mata_kuliah_menolak_kode_duplikat(self):
        self.service.tambah("IF201", "Struktur Data", 3)

        ok, pesan = self.service.tambah("if201", "Duplikat", 2)
        self.assertFalse(ok)
        self.assertIn("sudah terdaftar", pesan.lower())
        self.assertEqual(len(self.service.semua()), 1)

    def test_tambah_mata_kuliah_menolak_sks_tidak_valid(self):
        for sks_invalid in ("bukan_angka", 0, -2, 7, True):
            ok, pesan = self.service.tambah("IF202", "Basis Data", sks_invalid)
            self.assertFalse(ok, f"Seharusnya menolak SKS={sks_invalid!r}")
            self.assertIn("sks", pesan.lower())

    def test_ubah_mata_kuliah_memperbarui_data(self):
        self.service.tambah("IF201", "Struktur Data Lama", 3)

        ok, pesan = self.service.ubah("if201", nama="Struktur Data & Algoritma", sks=4)
        self.assertTrue(ok, pesan)

        mk = self.service.cari_by_kode("IF201")
        self.assertEqual(mk.kode, "IF201")
        self.assertEqual(mk.nama, "Struktur Data & Algoritma")
        self.assertEqual(mk.sks, 4)

    def test_ubah_mata_kuliah_mempertahankan_data_lama_jika_kosong(self):
        self.service.tambah("IF201", "Struktur Data", 3)

        ok, pesan = self.service.ubah("IF201", nama="", sks=None)
        self.assertTrue(ok, pesan)

        mk = self.service.cari_by_kode("IF201")
        self.assertEqual(mk.nama, "Struktur Data")
        self.assertEqual(mk.sks, 3)

    def test_ubah_mata_kuliah_menolak_sks_tidak_valid(self):
        self.service.tambah("IF201", "Struktur Data", 3)

        ok, pesan = self.service.ubah("IF201", sks=10)
        self.assertFalse(ok)
        self.assertIn("sks", pesan.lower())
        self.assertEqual(self.service.cari_by_kode("IF201").sks, 3)

    def test_ubah_mata_kuliah_tidak_ditemukan_mengembalikan_false(self):
        ok, pesan = self.service.ubah("ZZ999", nama="Tidak Ada")
        self.assertFalse(ok)
        self.assertIn("tidak ditemukan", pesan.lower())

    def test_hapus_mata_kuliah_menghapus_data(self):
        self.service.tambah("IF201", "Struktur Data", 3)

        ok, pesan = self.service.hapus("if201")
        self.assertTrue(ok, pesan)
        self.assertIsNone(self.service.cari_by_kode("IF201"))
        self.assertEqual(len(self.service.semua()), 0)

    def test_hapus_mata_kuliah_tidak_ditemukan_mengembalikan_false(self):
        ok, pesan = self.service.hapus("ZZ999")
        self.assertFalse(ok)
        self.assertIn("tidak ditemukan", pesan.lower())

    def test_hapus_mata_kuliah_ditolak_jika_masih_dipakai_kelas(self):
        self.service.tambah("IF201", "Struktur Data", 3)
        self.storage.simpan(
            "kelas_kuliah.json",
            [{"kode_kelas": "IF201-A", "kode_mk": "IF201", "nidn_dosen": "0412018801", "kapasitas": 30}],
        )

        ok, pesan = self.service.hapus("IF201")
        self.assertFalse(ok)
        self.assertIn("masih digunakan pada kelas", pesan.lower())
        self.assertIn("IF201-A", pesan)
        self.assertIsNotNone(self.service.cari_by_kode("IF201"))


if __name__ == "__main__":
    unittest.main()
