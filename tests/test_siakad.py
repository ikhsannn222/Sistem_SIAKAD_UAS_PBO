import io
import tempfile
import unittest
from contextlib import redirect_stdout

from services.siakad import SIAKAD
from storage.penyimpanan_json import PenyimpananJSON


class TestSIAKAD(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        storage = PenyimpananJSON(self.temp_dir.name)
        storage.simpan(
            "users.json",
            [
                {
                    "username": "admin1",
                    "password": "123",
                    "nama": "Admin Akademik",
                    "role": "admin",
                    "ref_id": None,
                },
                {
                    "username": "dosen1",
                    "password": "123",
                    "nama": "Pak Erryck",
                    "role": "dosen",
                    "ref_id": "0412018801",
                },
                {
                    "username": "mhs1",
                    "password": "123",
                    "nama": "Budi Santoso",
                    "role": "mahasiswa",
                    "ref_id": "2501001",
                },
            ],
        )
        storage.simpan(
            "mahasiswa.json",
            [
                {
                    "nim": "2501001",
                    "nama": "Budi Santoso",
                    "prodi": "Teknik Informatika",
                    "angkatan": 2025,
                }
            ],
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def _jalankan_skenario(self, daftar_input):
        iterator = iter(daftar_input)
        buf = io.StringIO()
        app = SIAKAD(data_dir=self.temp_dir.name, input_fn=lambda _: next(iterator))
        with redirect_stdout(buf):
            app.jalankan()
        return buf.getvalue()

    def test_input_salah_dan_login_gagal_tidak_crash(self):
        output = self._jalankan_skenario(
            [
                "abc",        # pilihan menu utama salah (bukan angka)
                "99",         # pilihan menu utama di luar rentang
                "1",          # Login
                "admin1",
                "salah_pw",   # password salah -> ditolak
                "2",          # Keluar
            ]
        )
        self.assertIn("Password salah", output)
        self.assertIn("Terima kasih", output)

    def test_login_dosen_hanya_masuk_menu_dosen_dan_bisa_logout(self):
        output = self._jalankan_skenario(
            [
                "1",          # Login
                "dosen1",
                "123",
                "1",          # Profil Dosen
                "7",          # Logout
                "2",          # Keluar
            ]
        )
        self.assertIn("MENU DOSEN", output)
        self.assertIn("0412018801", output)
        self.assertNotIn("Kelola Data Mahasiswa", output)
        self.assertIn("Logout berhasil", output)

    def test_alur_lengkap_admin_crud_mahasiswa_sampai_mahasiswa_login_dan_hapus(self):
        output = self._jalankan_skenario(
            [
                # 1. Login sebagai Admin
                "1",
                "admin1",
                "123",
                # 2. Masuk Kelola Data Mahasiswa -> Tambah Mahasiswa
                "1",          # Kelola Data Mahasiswa
                "2",          # Tambah Mahasiswa
                "2501099",    # NIM
                "Rina Wijaya",  # Nama
                "Sistem Informasi",  # Prodi
                "2025",       # Angkatan
                "rina25",     # Username akun
                "pass99",     # Password akun
                # 3. Tampilkan daftar mahasiswa
                "1",
                # 4. Ubah mahasiswa 2501099
                "3",
                "2501099",
                "Rina Wijaya Updated",  # Nama baru
                "",           # Prodi tetap
                "2026",       # Angkatan baru
                # 5. Kembali ke menu admin & logout
                "5",
                "8",
                # 6. Login pakai akun mahasiswa yang baru dibuat Admin
                "1",
                "rina25",
                "pass99",
                "1",          # Profil Mahasiswa
                "8",          # Logout
                # 7. Login kembali sebagai Admin & hapus mahasiswa 2501099
                "1",
                "admin1",
                "123",
                "1",          # Kelola Data Mahasiswa
                "4",          # Hapus Mahasiswa
                "2501099",
                "y",          # Konfirmasi hapus
                "5",          # Kembali ke Menu Admin
                "8",          # Logout
                # 8. Coba login lagi pakai akun yang sudah dihapus -> harus ditolak
                "1",
                "rina25",
                "pass99",
                # 9. Keluar aplikasi
                "2",
            ]
        )
        self.assertIn("berhasil ditambahkan", output)
        self.assertIn("2501099", output)
        self.assertIn("berhasil diperbarui", output)
        self.assertIn("Rina Wijaya Updated", output)
        self.assertIn("Sistem Informasi", output)
        self.assertIn("2026", output)
        self.assertIn("berhasil dihapus", output)
        self.assertIn("Username tidak ditemukan", output)


if __name__ == "__main__":
    unittest.main()
