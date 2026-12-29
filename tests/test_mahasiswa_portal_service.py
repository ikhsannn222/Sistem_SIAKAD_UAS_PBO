import tempfile
import unittest

from models.pengguna import Mahasiswa
from services.dosen_service import DosenService
from services.kelas_kuliah_service import KelasKuliahService
from services.laporan_service import LaporanService
from services.mahasiswa_portal_service import MahasiswaPortalService
from services.mahasiswa_service import MahasiswaService
from services.mata_kuliah_service import MataKuliahService
from storage.penyimpanan_json import PenyimpananJSON


class TestMahasiswaPortalService(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.storage = PenyimpananJSON(self.temp_dir.name)
        self.storage.simpan("users.json", [])
        self.storage.simpan("mahasiswa.json", [])
        self.storage.simpan("dosen.json", [])
        self.storage.simpan("mata_kuliah.json", [])
        self.storage.simpan("kelas_kuliah.json", [])

        self.mahasiswa_service = MahasiswaService(self.storage)
        self.dosen_service = DosenService(self.storage)
        self.mk_service = MataKuliahService(self.storage)
        self.kelas_service = KelasKuliahService(
            self.storage,
            mata_kuliah_service=self.mk_service,
            dosen_service=self.dosen_service,
        )
        self.laporan_service = LaporanService(
            self.storage,
            mahasiswa_service=self.mahasiswa_service,
            dosen_service=self.dosen_service,
            mata_kuliah_service=self.mk_service,
            kelas_kuliah_service=self.kelas_service,
        )
        self.portal = MahasiswaPortalService(
            self.storage,
            mahasiswa_service=self.mahasiswa_service,
            dosen_service=self.dosen_service,
            mata_kuliah_service=self.mk_service,
            kelas_kuliah_service=self.kelas_service,
            laporan_service=self.laporan_service,
        )

        self.mahasiswa_service.tambah(
            "2501001",
            "Budi Santoso",
            "Teknik Informatika",
            2025,
            username="mhs_budi",
            password="budi2025",
        )
        self.mahasiswa_service.tambah(
            "2501002",
            "Citra Lestari",
            "Sistem Informasi",
            2025,
            username="mhs_citra",
            password="citra2025",
        )
        self.dosen_service.tambah(
            "0412018801",
            "Erryck Norrys, S.Kom.",
            "Teknik Informatika",
            username="dosen_erryck",
            password="erryck123",
        )
        self.dosen_service.tambah(
            "0412018802",
            "Dr. Sari Wulandari, M.Kom.",
            "Teknik Informatika",
            username="dosen_sari",
            password="sari123",
        )
        self.mk_service.tambah("PBO101", "Object Oriented Programming 1", 3)
        self.mk_service.tambah("IF202", "Basis Data", 3)
        self.mk_service.tambah("IF203", "Algoritma dan Struktur Data", 4)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_profil_mahasiswa_mengembalikan_identitas_dan_ringkasan_krs(self):
        self.kelas_service.tambah("PBO101-A", "PBO101", "0412018801", 30)
        self.kelas_service.tambah("IF202-A", "IF202", "0412018802", 25)
        self.storage.simpan(
            "krs.json",
            [
                {"nim": "2501001", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
                {"nim": "2501001", "kode_kelas": "IF202-A", "semester": "2026/2027 Ganjil"},
                {"nim": "2501002", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
            ],
        )

        mhs_aktif = Mahasiswa("mhs_budi", "budi2025", "2501001", nama="Nama Lama")
        profil = self.portal.profil_mahasiswa("2501001", mahasiswa_aktif=mhs_aktif)

        self.assertIsNotNone(profil)
        self.assertEqual(profil["nim"], "2501001")
        self.assertEqual(profil["nama"], "Budi Santoso")
        self.assertEqual(profil["prodi"], "Teknik Informatika")
        self.assertEqual(profil["angkatan"], 2025)
        self.assertEqual(profil["username"], "mhs_budi")
        self.assertEqual(profil["jumlah_kelas_diambil"], 2)
        self.assertEqual(profil["total_sks"], 6)

    def test_profil_mahasiswa_fallback_saat_tidak_ada_di_master_dan_krs_kosong(self):
        mhs_aktif = Mahasiswa("mhs_x", "pw", "999999", nama="Mahasiswa Tamu")
        profil = self.portal.profil_mahasiswa("999999", mahasiswa_aktif=mhs_aktif)

        self.assertIsNotNone(profil)
        self.assertEqual(profil["nim"], "999999")
        self.assertEqual(profil["nama"], "Mahasiswa Tamu")
        self.assertEqual(profil["prodi"], "-")
        self.assertEqual(profil["angkatan"], "-")
        self.assertEqual(profil["jumlah_kelas_diambil"], 0)
        self.assertEqual(profil["total_sks"], 0)

        self.assertIsNone(self.portal.profil_mahasiswa("999999"))

    def test_daftar_mata_kuliah_mengembalikan_terurut_beserta_jumlah_kelas(self):
        self.kelas_service.tambah("PBO101-A", "PBO101", "0412018801", 30)
        self.kelas_service.tambah("PBO101-B", "PBO101", "0412018801", 30)
        self.kelas_service.tambah("IF202-A", "IF202", "0412018802", 25)

        daftar_mk = self.portal.daftar_mata_kuliah()
        self.assertEqual([item["kode"] for item in daftar_mk], ["IF202", "IF203", "PBO101"])
        peta = {item["kode"]: item for item in daftar_mk}
        self.assertEqual(peta["PBO101"]["jumlah_kelas"], 2)
        self.assertEqual(peta["IF202"]["jumlah_kelas"], 1)
        self.assertEqual(peta["IF203"]["jumlah_kelas"], 0)

    def test_daftar_kelas_tersedia_menghitung_kuota_dan_status_dengan_benar(self):
        self.kelas_service.tambah("PBO101-A", "PBO101", "0412018801", 30)
        self.kelas_service.atur_jadwal("PBO101-A", "Senin", "08:00-10:30", "R.302")
        self.kelas_service.tambah("IF202-A", "IF202", "0412018802", 1)
        self.kelas_service.atur_jadwal("IF202-A", "Selasa", "08:00-10:30", "Lab.01")
        self.kelas_service.tambah("IF203-A", "IF203", "0412018802", 25)

        self.storage.simpan(
            "krs.json",
            [
                {"nim": "2501001", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
                {"nim": "2501002", "kode_kelas": "IF202-A", "semester": "2026/2027 Ganjil"},
            ],
        )

        kelas_budi = self.portal.daftar_kelas_tersedia(nim="2501001")
        self.assertEqual(
            [item["kode_kelas"] for item in kelas_budi],
            ["IF202-A", "IF203-A", "PBO101-A"],
        )
        peta = {item["kode_kelas"]: item for item in kelas_budi}

        # PBO101-A sudah diambil oleh Budi
        self.assertTrue(peta["PBO101-A"]["sudah_diambil"])
        self.assertEqual(peta["PBO101-A"]["status"], "Sudah Diambil")
        self.assertEqual(peta["PBO101-A"]["jumlah_peserta"], 1)
        self.assertEqual(peta["PBO101-A"]["sisa_kuota"], 29)
        self.assertEqual(peta["PBO101-A"]["nama_dosen"], "Erryck Norrys, S.Kom.")
        self.assertEqual(peta["PBO101-A"]["jadwal"], "Senin, 08:00-10:30 (R.302)")

        # IF202-A penuh (kapasitas 1, diambil Citra)
        self.assertTrue(peta["IF202-A"]["penuh"])
        self.assertEqual(peta["IF202-A"]["status"], "Penuh")
        self.assertEqual(peta["IF202-A"]["sisa_kuota"], 0)

        # IF203-A tersedia dan jadwal belum diatur
        self.assertEqual(peta["IF203-A"]["status"], "Tersedia")
        self.assertFalse(peta["IF203-A"]["sudah_dijadwalkan"])
        self.assertEqual(peta["IF203-A"]["jadwal"], "Belum diatur")

        # Filter berdasarkan kode_mk
        hanya_pbo = self.portal.daftar_kelas_tersedia(nim="2501001", kode_mk="pbo101")
        self.assertEqual([item["kode_kelas"] for item in hanya_pbo], ["PBO101-A"])

    def test_aman_saat_mata_kuliah_kelas_dan_krs_kosong(self):
        self.storage.simpan("mata_kuliah.json", [])
        self.storage.simpan("kelas_kuliah.json", [])

        self.assertEqual(self.portal.daftar_mata_kuliah(), [])
        self.assertEqual(self.portal.daftar_kelas_tersedia(nim="2501001"), [])


if __name__ == "__main__":
    unittest.main()
