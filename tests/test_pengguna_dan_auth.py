import io
import unittest
from contextlib import redirect_stdout

from models.pengguna import Admin, Dosen, Mahasiswa, Pengguna
from services.auth_service import login_dari_data


class TestPenggunaDanAuth(unittest.TestCase):
    def test_pewarisan_class_pengguna(self):
        admin = Admin("admin1", "123", nama="Administrator")
        dosen = Dosen("dosen1", "123", "0412018801", nama="Pak Erryck")
        mhs = Mahasiswa("mhs1", "123", "2501001", nama="Andi", prodi="Teknik Informatika", angkatan=2025)

        self.assertIsInstance(admin, Pengguna)
        self.assertIsInstance(dosen, Pengguna)
        self.assertIsInstance(mhs, Pengguna)
        self.assertEqual(admin.nama, "Administrator")
        self.assertEqual(dosen.nama, "Pak Erryck")
        self.assertEqual(mhs.nim, "2501001")
        self.assertEqual(mhs.prodi, "Teknik Informatika")
        self.assertEqual(mhs.angkatan, 2025)

    def test_pengguna_login_dan_logout_mengubah_status(self):
        admin = Admin("admin1", "123", nama="Admin BAAK")
        self.assertFalse(admin.is_logged_in)
        self.assertFalse(admin.login("salah"))
        self.assertFalse(admin.is_logged_in)

        self.assertTrue(admin.login("123"))
        self.assertTrue(admin.is_logged_in)

        admin.logout()
        self.assertFalse(admin.is_logged_in)

    def test_tampilkan_menu_polimorfik_tiap_role(self):
        admin = Admin("admin1", "123", nama="Admin BAAK")
        dosen = Dosen("dosen1", "123", "0412018801", nama="Dosen A")
        mhs = Mahasiswa("mhs1", "123", "2501001", nama="Mhs A")

        for pengguna, kata_kunci in [
            (admin, "Kelola Data Mahasiswa"),
            (dosen, "Input Nilai Mahasiswa"),
            (mhs, "Pengisian KRS"),
        ]:
            buf = io.StringIO()
            with redirect_stdout(buf):
                pengguna.tampilkan_menu()
            output = buf.getvalue()
            self.assertIn(kata_kunci, output)
            self.assertIn("Logout", output)

    def test_dosen_from_dan_to_dosen_dict(self):
        raw = {
            "nidn": "0412018801",
            "nama": "Erryck Norrys, S.Kom.",
            "prodi": "Teknik Informatika",
        }
        dosen = Dosen.from_dosen_dict(raw)
        self.assertEqual(dosen.nidn, "0412018801")
        self.assertEqual(dosen.ref_id, "0412018801")
        self.assertEqual(dosen.nama, "Erryck Norrys, S.Kom.")
        self.assertEqual(dosen.prodi, "Teknik Informatika")
        self.assertEqual(dosen.to_dosen_dict(), raw)

    def test_mahasiswa_from_dan_to_mahasiswa_dict(self):
        raw = {
            "nim": "2501001",
            "nama": "Siti Aminah",
            "prodi": "Teknik Informatika",
            "angkatan": 2025,
        }
        mhs = Mahasiswa.from_mahasiswa_dict(raw)
        self.assertEqual(mhs.nim, "2501001")
        self.assertEqual(mhs.ref_id, "2501001")
        self.assertEqual(mhs.nama, "Siti Aminah")
        self.assertEqual(mhs.to_mahasiswa_dict(), raw)

    def test_login_dari_data_menandai_pengguna_logged_in_dan_memuat_nama(self):
        users = [
            {
                "username": "mhs1",
                "password": "123",
                "nama": "Siti Aminah",
                "role": "mahasiswa",
                "ref_id": "2501001",
            }
        ]
        pengguna, pesan = login_dari_data("mhs1", "123", users)
        self.assertIsInstance(pengguna, Mahasiswa)
        self.assertTrue(pengguna.is_logged_in)
        self.assertEqual(pengguna.nama, "Siti Aminah")
        self.assertIn("berhasil", pesan.lower())

    def test_login_ditolak_jika_password_atau_username_salah(self):
        users = [{"username": "admin1", "password": "123", "role": "admin", "ref_id": None}]
        pengguna, pesan = login_dari_data("admin1", "999", users)
        self.assertIsNone(pengguna)
        self.assertIn("salah", pesan.lower())

        pengguna2, pesan2 = login_dari_data("ghost", "123", users)
        self.assertIsNone(pengguna2)
        self.assertIn("tidak ditemukan", pesan2.lower())


if __name__ == "__main__":
    unittest.main()
