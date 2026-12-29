import tempfile
import unittest

from services.auth_service import login
from services.dosen_service import DosenService
from storage.penyimpanan_json import PenyimpananJSON


class TestDosenService(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.storage = PenyimpananJSON(self.temp_dir.name)
        self.storage.simpan(
            "users.json",
            [
                {
                    "username": "admin1",
                    "password": "123",
                    "nama": "Admin Akademik",
                    "role": "admin",
                    "ref_id": None,
                }
            ],
        )
        self.storage.simpan("dosen.json", [])
        self.service = DosenService(self.storage)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_tambah_dosen_menyimpan_data_dan_membuat_akun_login(self):
        ok, pesan = self.service.tambah(
            nidn="0412018802",
            nama="Dr. Sari Wulandari",
            prodi="Teknik Informatika",
            username="sari02",
            password="abc",
        )
        self.assertTrue(ok, pesan)

        daftar = self.service.semua()
        self.assertEqual(len(daftar), 1)
        self.assertEqual(daftar[0].nidn, "0412018802")
        self.assertEqual(daftar[0].nama, "Dr. Sari Wulandari")
        self.assertEqual(daftar[0].prodi, "Teknik Informatika")

        pengguna, pesan_login = login("sari02", "abc", path_file=f"{self.temp_dir.name}/users.json")
        self.assertIsNotNone(pengguna, pesan_login)
        self.assertEqual(pengguna.role, "dosen")
        self.assertEqual(pengguna.ref_id, "0412018802")
        self.assertEqual(pengguna.nama, "Dr. Sari Wulandari")

    def test_tambah_dosen_default_username_nidn_dan_password_123(self):
        ok, _ = self.service.tambah("0412018803", "Andi Wijaya, M.Kom.", "Sistem Informasi")
        self.assertTrue(ok)

        pengguna, _ = login("0412018803", "123", path_file=f"{self.temp_dir.name}/users.json")
        self.assertIsNotNone(pengguna)
        self.assertEqual(pengguna.ref_id, "0412018803")

    def test_tambah_dosen_menolak_input_kosong(self):
        ok, pesan = self.service.tambah("", "Nama", "Teknik Informatika")
        self.assertFalse(ok)
        self.assertIn("tidak boleh kosong", pesan.lower())

        ok2, _ = self.service.tambah("0412018804", "   ", "Teknik Informatika")
        self.assertFalse(ok2)

        ok3, _ = self.service.tambah("0412018804", "Nama", "")
        self.assertFalse(ok3)

    def test_tambah_dosen_menolak_nidn_duplikat_dan_username_duplikat(self):
        self.service.tambah("0412018802", "Dr. Sari", "Informatika", username="sari")

        ok_nidn, pesan_nidn = self.service.tambah("0412018802", "Duplikat", "Informatika")
        self.assertFalse(ok_nidn)
        self.assertIn("sudah terdaftar", pesan_nidn.lower())

        ok_user, pesan_user = self.service.tambah(
            "0412018809", "Lainnya", "Informatika", username="admin1"
        )
        self.assertFalse(ok_user)
        self.assertIn("username", pesan_user.lower())
        self.assertEqual(len(self.service.semua()), 1)

    def test_ubah_dosen_memperbarui_json_dan_nama_di_users_json(self):
        self.service.tambah("0412018802", "Sari Lama", "Informatika", username="sari", password="123")

        ok, pesan = self.service.ubah(
            "0412018802",
            nama="Dr. Sari Baru",
            prodi="Rekayasa Perangkat Lunak",
        )
        self.assertTrue(ok, pesan)

        dosen = self.service.cari_by_nidn("0412018802")
        self.assertEqual(dosen.nama, "Dr. Sari Baru")
        self.assertEqual(dosen.prodi, "Rekayasa Perangkat Lunak")

        pengguna, _ = login("sari", "123", path_file=f"{self.temp_dir.name}/users.json")
        self.assertEqual(pengguna.nama, "Dr. Sari Baru")

    def test_ubah_dosen_mempertahankan_data_lama_jika_kosong(self):
        self.service.tambah("0412018802", "Sari Lama", "Informatika", username="sari", password="123")

        ok, pesan = self.service.ubah("0412018802", nama="", prodi=None)
        self.assertTrue(ok, pesan)

        dosen = self.service.cari_by_nidn("0412018802")
        self.assertEqual(dosen.nama, "Sari Lama")
        self.assertEqual(dosen.prodi, "Informatika")

    def test_ubah_dosen_tidak_ditemukan_mengembalikan_false(self):
        ok, pesan = self.service.ubah("9999999999", nama="Tidak Ada")
        self.assertFalse(ok)
        self.assertIn("tidak ditemukan", pesan.lower())

    def test_hapus_dosen_menghapus_data_dan_akun_login_terkait(self):
        self.service.tambah("0412018802", "Dr. Sari", "Informatika", username="sari", password="123")

        ok, pesan = self.service.hapus("0412018802")
        self.assertTrue(ok, pesan)
        self.assertIsNone(self.service.cari_by_nidn("0412018802"))
        self.assertEqual(len(self.service.semua()), 0)

        pengguna, _ = login("sari", "123", path_file=f"{self.temp_dir.name}/users.json")
        self.assertIsNone(pengguna)

        # Pastikan akun admin tidak ikut terhapus
        admin, _ = login("admin1", "123", path_file=f"{self.temp_dir.name}/users.json")
        self.assertIsNotNone(admin)

    def test_hapus_dosen_tidak_ditemukan_mengembalikan_false(self):
        ok, pesan = self.service.hapus("9999999999")
        self.assertFalse(ok)
        self.assertIn("tidak ditemukan", pesan.lower())

    def test_hapus_dosen_ditolak_jika_masih_mengampu_kelas(self):
        self.service.tambah("0412018802", "Dr. Sari", "Informatika", username="sari", password="123")
        self.storage.simpan(
            "kelas_kuliah.json",
            [{"kode_kelas": "IF202-A", "kode_mk": "IF202", "nidn_dosen": "0412018802", "kapasitas": 30}],
        )

        ok, pesan = self.service.hapus("0412018802")
        self.assertFalse(ok)
        self.assertIn("masih mengampu kelas", pesan.lower())
        self.assertIn("IF202-A", pesan)
        self.assertIsNotNone(self.service.cari_by_nidn("0412018802"))


if __name__ == "__main__":
    unittest.main()
