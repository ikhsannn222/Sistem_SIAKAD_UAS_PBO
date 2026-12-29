import tempfile
import unittest

from models.krs import KRS
from services.dosen_portal_service import DosenPortalService
from services.dosen_service import DosenService
from services.kelas_kuliah_service import KelasKuliahService
from services.krs_service import KRSService
from services.laporan_service import LaporanService
from services.mahasiswa_service import MahasiswaService
from services.mata_kuliah_service import MataKuliahService
from services.nilai_service import NilaiService
from storage.penyimpanan_json import PenyimpananJSON


class TestKRSService(unittest.TestCase):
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
        self.krs_service = KRSService(
            self.storage,
            mahasiswa_service=self.mahasiswa_service,
            mata_kuliah_service=self.mk_service,
            kelas_kuliah_service=self.kelas_service,
        )
        self.laporan_service = LaporanService(
            self.storage,
            mahasiswa_service=self.mahasiswa_service,
            dosen_service=self.dosen_service,
            mata_kuliah_service=self.mk_service,
            kelas_kuliah_service=self.kelas_service,
        )
        self.dosen_portal = DosenPortalService(
            self.storage,
            dosen_service=self.dosen_service,
            mata_kuliah_service=self.mk_service,
            kelas_kuliah_service=self.kelas_service,
            laporan_service=self.laporan_service,
        )
        self.nilai_service = NilaiService(
            self.storage,
            kelas_kuliah_service=self.kelas_service,
            laporan_service=self.laporan_service,
        )

        self.mahasiswa_service.tambah(
            "2501001", "Budi Santoso", "Teknik Informatika", 2025, "mhs_budi", "pw"
        )
        self.mahasiswa_service.tambah(
            "2501002", "Citra Lestari", "Sistem Informasi", 2025, "mhs_citra", "pw"
        )
        self.dosen_service.tambah(
            "0412018801", "Erryck Norrys, S.Kom.", "Teknik Informatika", "dosen_erryck", "pw"
        )
        self.dosen_service.tambah(
            "0412018802", "Dr. Sari Wulandari, M.Kom.", "Teknik Informatika", "dosen_sari", "pw"
        )
        self.mk_service.tambah("PBO101", "Object Oriented Programming 1", 3)
        self.mk_service.tambah("IF202", "Basis Data", 3)
        self.mk_service.tambah("IF203", "Algoritma dan Struktur Data", 4)
        self.mk_service.tambah("IF204", "Jaringan Komputer", 2)

        self.kelas_service.tambah("PBO101-A", "PBO101", "0412018801", 2)
        self.kelas_service.atur_jadwal("PBO101-A", "Senin", "08:00-10:30", "R.302")
        self.kelas_service.tambah("PBO101-B", "PBO101", "0412018801", 30)
        self.kelas_service.atur_jadwal("PBO101-B", "Rabu", "10:30-13:00", "R.302")
        self.kelas_service.tambah("IF202-A", "IF202", "0412018802", 1)
        self.kelas_service.atur_jadwal("IF202-A", "Senin", "09:00-11:30", "Lab.01")
        self.kelas_service.tambah("IF203-A", "IF203", "0412018802", 30)
        self.kelas_service.atur_jadwal("IF203-A", "Senin", "10:30-13:00", "R.201")
        self.kelas_service.tambah("IF204-A", "IF204", "0412018802", 30)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_model_krs_serialisasi(self):
        krs = KRS(
            nim="2501001",
            kode_kelas="PBO101-A",
            kode_mk="PBO101",
            semester="2026/2027 Ganjil",
            status="Aktif",
            tanggal_ambil="2026-12-29 12:00:00",
        )
        data = krs.to_dict()
        hasil = KRS.from_dict(data)
        self.assertEqual(hasil.nim, "2501001")
        self.assertEqual(hasil.kode_kelas, "PBO101-A")
        self.assertEqual(hasil.kode_mk, "PBO101")
        self.assertEqual(hasil.semester, "2026/2027 Ganjil")
        self.assertEqual(hasil.status, "Aktif")
        self.assertEqual(hasil.tanggal_ambil, "2026-12-29 12:00:00")

    def test_ambil_kelas_berhasil_dan_tersimpan_json(self):
        ok, pesan = self.krs_service.ambil_kelas("2501001", "PBO101-A")
        self.assertTrue(ok)
        self.assertIn("berhasil diambil", pesan)
        self.assertIn("3/24", pesan)

        data_json = self.storage.baca("krs.json", default=[])
        self.assertEqual(len(data_json), 1)
        self.assertEqual(data_json[0]["nim"], "2501001")
        self.assertEqual(data_json[0]["kode_kelas"], "PBO101-A")
        self.assertEqual(data_json[0]["kode_mk"], "PBO101")
        self.assertEqual(data_json[0]["semester"], KRS.SEMESTER_DEFAULT)
        self.assertEqual(data_json[0]["status"], "Aktif")
        self.assertTrue(bool(data_json[0].get("tanggal_ambil")))

        # Terhubung dengan LaporanService & DosenPortalService
        detail = self.laporan_service.detail_krs_mahasiswa("2501001")
        self.assertEqual(detail["total_sks"], 3)
        peserta, err = self.dosen_portal.daftar_mahasiswa_kelas("0412018801", "PBO101-A")
        self.assertIsNone(err)
        self.assertEqual(peserta["jumlah_peserta"], 1)
        self.assertEqual(peserta["mahasiswa"][0]["nim"], "2501001")

    def test_tolak_kelas_atau_mahasiswa_tidak_ditemukan(self):
        ok_mhs, pesan_mhs = self.krs_service.ambil_kelas("9999999", "PBO101-A")
        self.assertFalse(ok_mhs)
        self.assertIn("tidak ditemukan", pesan_mhs.lower())

        ok_kls, pesan_kls = self.krs_service.ambil_kelas("2501001", "TIDAK-ADA")
        self.assertFalse(ok_kls)
        self.assertIn("tidak ditemukan", pesan_kls.lower())

    def test_tolak_duplikat_kelas_dan_duplikat_mata_kuliah(self):
        ok, _ = self.krs_service.ambil_kelas("2501001", "PBO101-A")
        self.assertTrue(ok)

        ok_dup_kelas, pesan_dup_kelas = self.krs_service.ambil_kelas("2501001", "pbo101-a")
        self.assertFalse(ok_dup_kelas)
        self.assertIn("sudah anda ambil", pesan_dup_kelas.lower())

        ok_dup_mk, pesan_dup_mk = self.krs_service.ambil_kelas("2501001", "PBO101-B")
        self.assertFalse(ok_dup_mk)
        self.assertIn("pbo101", pesan_dup_mk.lower())
        self.assertIn("sudah anda ambil", pesan_dup_mk.lower())

    def test_tolak_kuota_penuh(self):
        ok1, _ = self.krs_service.ambil_kelas("2501001", "IF202-A")
        self.assertTrue(ok1)

        ok2, pesan2 = self.krs_service.ambil_kelas("2501002", "IF202-A")
        self.assertFalse(ok2)
        self.assertIn("penuh", pesan2.lower())

    def test_tolak_jadwal_bentrok_dan_izinkan_berurutan_atau_belum_dijadwalkan(self):
        ok1, _ = self.krs_service.ambil_kelas("2501001", "PBO101-A")  # Senin 08:00-10:30
        self.assertTrue(ok1)

        ok_bentrok, pesan_bentrok = self.krs_service.ambil_kelas(
            "2501001", "IF202-A"
        )  # Senin 09:00-11:30
        self.assertFalse(ok_bentrok)
        self.assertIn("bentrok", pesan_bentrok.lower())

        ok_berurutan, _ = self.krs_service.ambil_kelas(
            "2501001", "IF203-A"
        )  # Senin 10:30-13:00
        self.assertTrue(ok_berurutan)

        ok_belum_jadwal, _ = self.krs_service.ambil_kelas(
            "2501001", "IF204-A"
        )  # Belum diatur jadwalnya
        self.assertTrue(ok_belum_jadwal)

    def test_tolak_melebihi_batas_maks_sks(self):
        krs_ketat = KRSService(
            self.storage,
            mahasiswa_service=self.mahasiswa_service,
            mata_kuliah_service=self.mk_service,
            kelas_kuliah_service=self.kelas_service,
            maks_sks=6,
        )
        ok1, _ = krs_ketat.ambil_kelas("2501001", "PBO101-A")  # 3 SKS
        self.assertTrue(ok1)

        ok2, pesan2 = krs_ketat.ambil_kelas("2501001", "IF203-A")  # +4 = 7 > 6
        self.assertFalse(ok2)
        self.assertIn("melebihi batas maksimal", pesan2.lower())

        ok3, _ = krs_ketat.ambil_kelas("2501001", "IF204-A")  # +2 = 5 <= 6
        self.assertTrue(ok3)

    def test_batalkan_kelas_berhasil_dan_ditolak_jika_sudah_dinilai(self):
        self.krs_service.ambil_kelas("2501001", "PBO101-A")
        self.krs_service.ambil_kelas("2501001", "IF204-A")
        self.assertEqual(self.krs_service.total_sks_mahasiswa("2501001"), 5)

        ok_tidak_ada, pesan_tidak_ada = self.krs_service.batalkan_kelas("2501001", "IF203-A")
        self.assertFalse(ok_tidak_ada)
        self.assertIn("tidak ditemukan", pesan_tidak_ada.lower())

        ok_batal, pesan_batal = self.krs_service.batalkan_kelas("2501001", "IF204-A")
        self.assertTrue(ok_batal)
        self.assertIn("berhasil dibatalkan", pesan_batal.lower())
        self.assertEqual(self.krs_service.total_sks_mahasiswa("2501001"), 3)

        # Beri nilai pada PBO101-A lalu pastikan tidak bisa dibatalkan
        ok_nilai, _ = self.nilai_service.input_nilai(
            "0412018801", "PBO101-A", "2501001", 90, 85, 80, 90
        )
        self.assertTrue(ok_nilai)

        ok_ditolak, pesan_ditolak = self.krs_service.batalkan_kelas("2501001", "PBO101-A")
        self.assertFalse(ok_ditolak)
        self.assertIn("sudah memiliki nilai", pesan_ditolak.lower())


if __name__ == "__main__":
    unittest.main()
