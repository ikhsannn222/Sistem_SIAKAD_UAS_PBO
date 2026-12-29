import tempfile
import unittest

from services.auth_service import login
from services.mahasiswa_service import MahasiswaService
from storage.penyimpanan_json import PenyimpananJSON


class TestMahasiswaService(unittest.TestCase):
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
        self.storage.simpan("mahasiswa.json", [])
        self.service = MahasiswaService(self.storage)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_tambah_mahasiswa_menyimpan_data_dan_membuat_akun_login(self):
        ok, pesan = self.service.tambah(
            nim="2501002",
            nama="Citra Lestari",
            prodi="Teknik Informatika",
            angkatan=2025,
            username="citra25",
            password="abc",
        )
        self.assertTrue(ok, pesan)

        daftar = self.service.semua()
        self.assertEqual(len(daftar), 1)
        self.assertEqual(daftar[0].nim, "2501002")
        self.assertEqual(daftar[0].nama, "Citra Lestari")
        self.assertEqual(daftar[0].prodi, "Teknik Informatika")
        self.assertEqual(daftar[0].angkatan, 2025)

        pengguna, pesan_login = login("citra25", "abc", path_file=f"{self.temp_dir.name}/users.json")
        self.assertIsNotNone(pengguna, pesan_login)
        self.assertEqual(pengguna.role, "mahasiswa")
        self.assertEqual(pengguna.ref_id, "2501002")
        self.assertEqual(pengguna.nama, "Citra Lestari")

    def test_tambah_mahasiswa_default_username_nim_dan_password_123(self):
        ok, _ = self.service.tambah("2501003", "Deni Pratama", "Sistem Informasi", 2024)
        self.assertTrue(ok)

        pengguna, _ = login("2501003", "123", path_file=f"{self.temp_dir.name}/users.json")
        self.assertIsNotNone(pengguna)
        self.assertEqual(pengguna.ref_id, "2501003")

    def test_tambah_mahasiswa_menolak_nim_duplikat_dan_username_duplikat(self):
        self.service.tambah("2501002", "Citra", "Informatika", 2025, username="citra")

        ok_nim, pesan_nim = self.service.tambah("2501002", "Duplikat", "Informatika", 2025)
        self.assertFalse(ok_nim)
        self.assertIn("sudah terdaftar", pesan_nim.lower())

        ok_user, pesan_user = self.service.tambah(
            "2501009", "Lainnya", "Informatika", 2025, username="admin1"
        )
        self.assertFalse(ok_user)
        self.assertIn("username", pesan_user.lower())
        self.assertEqual(len(self.service.semua()), 1)

    def test_tambah_mahasiswa_menolak_angkatan_tidak_valid(self):
        ok, pesan = self.service.tambah("2501004", "Eka", "Informatika", "bukan_tahun")
        self.assertFalse(ok)
        self.assertIn("angkatan", pesan.lower())

        ok2, _ = self.service.tambah("2501004", "Eka", "Informatika", 1800)
        self.assertFalse(ok2)

    def test_ubah_mahasiswa_memperbarui_json_dan_nama_di_users_json(self):
        self.service.tambah("2501002", "Citra Lama", "Informatika", 2025, username="citra", password="123")

        ok, pesan = self.service.ubah(
            "2501002",
            nama="Citra Baru",
            prodi="Rekayasa Perangkat Lunak",
            angkatan=2026,
        )
        self.assertTrue(ok, pesan)

        mhs = self.service.cari_by_nim("2501002")
        self.assertEqual(mhs.nama, "Citra Baru")
        self.assertEqual(mhs.prodi, "Rekayasa Perangkat Lunak")
        self.assertEqual(mhs.angkatan, 2026)

        pengguna, _ = login("citra", "123", path_file=f"{self.temp_dir.name}/users.json")
        self.assertEqual(pengguna.nama, "Citra Baru")

    def test_ubah_mahasiswa_tidak_ditemukan_mengembalikan_false(self):
        ok, pesan = self.service.ubah("9999999", nama="Tidak Ada")
        self.assertFalse(ok)
        self.assertIn("tidak ditemukan", pesan.lower())

    def test_hapus_mahasiswa_menghapus_data_dan_akun_login_terkait(self):
        self.service.tambah("2501002", "Citra", "Informatika", 2025, username="citra", password="123")

        ok, pesan = self.service.hapus("2501002")
        self.assertTrue(ok, pesan)
        self.assertIsNone(self.service.cari_by_nim("2501002"))
        self.assertEqual(len(self.service.semua()), 0)

        pengguna, _ = login("citra", "123", path_file=f"{self.temp_dir.name}/users.json")
        self.assertIsNone(pengguna)

        # Pastikan akun admin tidak ikut terhapus
        admin, _ = login("admin1", "123", path_file=f"{self.temp_dir.name}/users.json")
        self.assertIsNotNone(admin)

    def test_hapus_mahasiswa_tidak_ditemukan_mengembalikan_false(self):
        ok, pesan = self.service.hapus("9999999")
        self.assertFalse(ok)
        self.assertIn("tidak ditemukan", pesan.lower())

    def test_hapus_mahasiswa_ditolak_jika_masih_punya_krs_atau_nilai(self):
        self.service.tambah("2501002", "Citra", "Informatika", 2025, username="citra", password="123")
        self.storage.simpan(
            "krs.json",
            [{"nim": "2501002", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"}],
        )

        ok_krs, pesan_krs = self.service.hapus("2501002")
        self.assertFalse(ok_krs)
        self.assertIn("krs", pesan_krs.lower())
        self.assertIsNotNone(self.service.cari_by_nim("2501002"))

        self.storage.simpan("krs.json", [])
        self.storage.simpan(
            "nilai.json",
            [{"nim": "2501002", "kode_kelas": "PBO101-A", "kehadiran": 90, "tugas": 85, "uts": 80, "uas": 85}],
        )
        ok_nilai, pesan_nilai = self.service.hapus("2501002")
        self.assertFalse(ok_nilai)
        self.assertIn("nilai", pesan_nilai.lower())
        self.assertIsNotNone(self.service.cari_by_nim("2501002"))


if __name__ == "__main__":
    unittest.main()
