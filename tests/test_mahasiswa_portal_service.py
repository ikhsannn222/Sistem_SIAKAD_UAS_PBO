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

    def test_krs_mahasiswa_mengembalikan_hanya_milik_sendiri_dan_total_sks(self):
        self.kelas_service.tambah("PBO101-A", "PBO101", "0412018801", 30)
        self.kelas_service.atur_jadwal("PBO101-A", "Senin", "08:00-10:30", "R.302")
        self.kelas_service.tambah("IF202-A", "IF202", "0412018802", 25)
        self.kelas_service.tambah("IF203-A", "IF203", "0412018802", 25)

        self.storage.simpan(
            "krs.json",
            [
                {"nim": "2501001", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
                {"nim": "2501001", "kode_kelas": "IF203-A", "semester": "2026/2027 Ganjil"},
                {"nim": "2501002", "kode_kelas": "IF202-A", "semester": "2026/2027 Ganjil"},
            ],
        )

        hasil = self.portal.krs_mahasiswa("2501001")
        self.assertTrue(hasil["file_krs_ada"])
        self.assertEqual(hasil["jumlah_kelas"], 2)
        self.assertEqual(hasil["total_sks"], 7)
        self.assertEqual(
            [item["kode_kelas"] for item in hasil["items"]],
            ["IF203-A", "PBO101-A"],
        )
        peta = {item["kode_kelas"]: item for item in hasil["items"]}
        self.assertEqual(peta["PBO101-A"]["nama_dosen"], "Erryck Norrys, S.Kom.")
        self.assertEqual(peta["PBO101-A"]["jadwal"], "Senin, 08:00-10:30 (R.302)")
        self.assertEqual(peta["IF203-A"]["jadwal"], "Belum diatur")

    def test_jadwal_mahasiswa_terurut_hari_jam_dan_kelas_belum_dijadwalkan_di_akhir(self):
        self.kelas_service.tambah("PBO101-A", "PBO101", "0412018801", 30)
        self.kelas_service.atur_jadwal("PBO101-A", "Rabu", "10:30-13:00", "R.302")
        self.kelas_service.tambah("IF202-A", "IF202", "0412018802", 25)
        self.kelas_service.atur_jadwal("IF202-A", "Senin", "08:00-10:30", "Lab.01")
        self.kelas_service.tambah("IF203-A", "IF203", "0412018802", 25)

        self.storage.simpan(
            "krs.json",
            [
                {"nim": "2501001", "kode_kelas": "IF203-A", "semester": "2026/2027 Ganjil"},
                {"nim": "2501001", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
                {"nim": "2501001", "kode_kelas": "IF202-A", "semester": "2026/2027 Ganjil"},
            ],
        )

        jadwal = self.portal.jadwal_mahasiswa("2501001")
        self.assertEqual(
            [item["kode_kelas"] for item in jadwal],
            ["IF202-A", "PBO101-A", "IF203-A"],
        )
        self.assertTrue(jadwal[0]["sudah_dijadwalkan"])
        self.assertEqual(jadwal[0]["hari"], "Senin")
        self.assertEqual(jadwal[0]["ruangan"], "Lab.01")
        self.assertFalse(jadwal[2]["sudah_dijadwalkan"])
        self.assertEqual(jadwal[2]["hari"], "-")

    def test_nilai_mahasiswa_menggabungkan_krs_dan_nilai_serta_rata_rata(self):
        self.kelas_service.tambah("PBO101-A", "PBO101", "0412018801", 30)
        self.kelas_service.tambah("IF202-A", "IF202", "0412018802", 25)
        self.kelas_service.tambah("IF203-A", "IF203", "0412018802", 25)

        self.storage.simpan(
            "krs.json",
            [
                {"nim": "2501001", "kode_kelas": "PBO101-A", "kode_mk": "PBO101"},
                {"nim": "2501001", "kode_kelas": "IF202-A", "kode_mk": "IF202"},
            ],
        )
        self.storage.simpan(
            "nilai.json",
            [
                {
                    "nim": "2501001",
                    "kode_kelas": "PBO101-A",
                    "kode_mk": "PBO101",
                    "kehadiran": 100,
                    "tugas": 90,
                    "uts": 80,
                    "uas": 90,
                },
                {
                    "nim": "2501001",
                    "kode_kelas": "IF203-A",
                    "kode_mk": "IF203",
                    "kehadiran": 80,
                    "tugas": 80,
                    "uts": 70,
                    "uas": 70,
                },
                {
                    "nim": "2501002",
                    "kode_kelas": "PBO101-A",
                    "kode_mk": "PBO101",
                    "kehadiran": 50,
                    "tugas": 50,
                    "uts": 50,
                    "uas": 50,
                },
            ],
        )

        hasil = self.portal.nilai_mahasiswa("2501001")
        self.assertTrue(hasil["file_krs_ada"])
        self.assertTrue(hasil["file_nilai_ada"])
        self.assertEqual(hasil["jumlah_mk"], 3)
        self.assertEqual(hasil["jumlah_dinilai"], 2)
        self.assertEqual(hasil["jumlah_belum_dinilai"], 1)
        self.assertEqual(hasil["rata_rata"], 80.5)  # (88.0 + 73.0) / 2

        peta = {item["kode_kelas"]: item for item in hasil["items"]}
        self.assertEqual(peta["PBO101-A"]["nilai_akhir"], 88.0)
        self.assertEqual(peta["PBO101-A"]["nilai_huruf"], "A")
        self.assertEqual(peta["IF202-A"]["status"], "Belum Dinilai")
        self.assertIsNone(peta["IF202-A"]["nilai_akhir"])
        self.assertEqual(peta["IF203-A"]["nilai_akhir"], 73.0)
        self.assertEqual(peta["IF203-A"]["nilai_huruf"], "B")

    def test_krs_jadwal_nilai_aman_saat_file_belum_ada(self):
        hasil_krs = self.portal.krs_mahasiswa("2501001")
        self.assertFalse(hasil_krs["file_krs_ada"])
        self.assertEqual(hasil_krs["items"], [])
        self.assertEqual(hasil_krs["total_sks"], 0)

        self.assertEqual(self.portal.jadwal_mahasiswa("2501001"), [])

        hasil_nilai = self.portal.nilai_mahasiswa("2501001")
        self.assertFalse(hasil_nilai["file_krs_ada"])
        self.assertFalse(hasil_nilai["file_nilai_ada"])
        self.assertEqual(hasil_nilai["items"], [])
        self.assertIsNone(hasil_nilai["rata_rata"])

    def test_transkrip_mahasiswa_menghitung_bobot_mutu_dan_ipk(self):
        self.kelas_service.tambah("PBO101-A", "PBO101", "0412018801", 30)  # 3 SKS
        self.kelas_service.tambah("IF202-A", "IF202", "0412018802", 25)    # 3 SKS
        self.kelas_service.tambah("IF203-A", "IF203", "0412018802", 25)    # 4 SKS

        self.storage.simpan(
            "krs.json",
            [
                {"nim": "2501001", "kode_kelas": "PBO101-A", "kode_mk": "PBO101"},
                {"nim": "2501001", "kode_kelas": "IF202-A", "kode_mk": "IF202"},
                {"nim": "2501001", "kode_kelas": "IF203-A", "kode_mk": "IF203"},
            ],
        )
        self.storage.simpan(
            "nilai.json",
            [
                {
                    "nim": "2501001",
                    "kode_kelas": "PBO101-A",
                    "kode_mk": "PBO101",
                    "kehadiran": 100,
                    "tugas": 90,
                    "uts": 80,
                    "uas": 90,  # NA = 88.0 -> A (4.0) -> mutu = 12.0
                },
                {
                    "nim": "2501001",
                    "kode_kelas": "IF203-A",
                    "kode_mk": "IF203",
                    "kehadiran": 80,
                    "tugas": 80,
                    "uts": 70,
                    "uas": 70,  # NA = 73.0 -> B (3.0) -> mutu = 12.0
                },
            ],
        )

        transkrip = self.portal.transkrip_mahasiswa("2501001")
        self.assertEqual(transkrip["total_sks_diambil"], 10)
        self.assertEqual(transkrip["total_sks_dinilai"], 7)
        self.assertEqual(transkrip["total_mutu"], 24.0)
        self.assertEqual(transkrip["ipk"], 3.43)  # 24 / 7 = 3.4285... -> 3.43
        self.assertEqual(
            transkrip["distribusi"],
            {"A": 1, "B": 1, "C": 0, "D": 0, "E": 0},
        )

        peta = {item["kode_mk"]: item for item in transkrip["items"]}
        self.assertEqual(peta["PBO101"]["bobot"], 4.0)
        self.assertEqual(peta["PBO101"]["mutu"], 12.0)
        self.assertEqual(peta["IF203"]["bobot"], 3.0)
        self.assertEqual(peta["IF203"]["mutu"], 12.0)
        self.assertIsNone(peta["IF202"]["bobot"])
        self.assertIsNone(peta["IF202"]["mutu"])

    def test_transkrip_mahasiswa_aman_saat_kosong_atau_belum_dinilai(self):
        self.kelas_service.tambah("PBO101-A", "PBO101", "0412018801", 30)
        transkrip_kosong = self.portal.transkrip_mahasiswa("2501001")
        self.assertIsNone(transkrip_kosong["ipk"])
        self.assertEqual(transkrip_kosong["total_sks_diambil"], 0)
        self.assertEqual(transkrip_kosong["total_sks_dinilai"], 0)
        self.assertEqual(transkrip_kosong["total_mutu"], 0.0)

        self.storage.simpan(
            "krs.json",
            [{"nim": "2501001", "kode_kelas": "PBO101-A", "kode_mk": "PBO101"}],
        )
        transkrip_belum_nilai = self.portal.transkrip_mahasiswa("2501001")
        self.assertEqual(transkrip_belum_nilai["total_sks_diambil"], 3)
        self.assertEqual(transkrip_belum_nilai["total_sks_dinilai"], 0)
        self.assertIsNone(transkrip_belum_nilai["ipk"])


if __name__ == "__main__":
    unittest.main()
