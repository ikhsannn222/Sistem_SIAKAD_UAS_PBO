import tempfile
import unittest
from pathlib import Path

from services.dosen_service import DosenService
from services.kelas_kuliah_service import KelasKuliahService
from services.laporan_service import LaporanService
from services.mahasiswa_service import MahasiswaService
from services.mata_kuliah_service import MataKuliahService
from storage.penyimpanan_json import PenyimpananJSON


class TestLaporanService(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.storage = PenyimpananJSON(self.temp_dir.name)
        self.storage.simpan("users.json", [])
        self.storage.simpan(
            "mahasiswa.json",
            [
                {
                    "nim": "2501001",
                    "nama": "Budi Santoso",
                    "prodi": "Teknik Informatika",
                    "angkatan": 2025,
                },
                {
                    "nim": "2501002",
                    "nama": "Citra Lestari",
                    "prodi": "Teknik Informatika",
                    "angkatan": 2026,
                },
                {
                    "nim": "2501003",
                    "nama": "Deni Pratama",
                    "prodi": "Sistem Informasi",
                    "angkatan": 2025,
                },
            ],
        )
        self.storage.simpan(
            "dosen.json",
            [
                {
                    "nidn": "0412018801",
                    "nama": "Erryck Norrys, S.Kom.",
                    "prodi": "Teknik Informatika",
                }
            ],
        )
        self.storage.simpan(
            "mata_kuliah.json",
            [
                {"kode": "PBO101", "nama": "Object Oriented Programming 1", "sks": 3},
                {"kode": "IF202", "nama": "Basis Data", "sks": 4},
            ],
        )
        self.storage.simpan(
            "kelas_kuliah.json",
            [
                {
                    "kode_kelas": "PBO101-A",
                    "kode_mk": "PBO101",
                    "nidn_dosen": "0412018801",
                    "kapasitas": 30,
                    "hari": "Senin",
                    "jam": "08:00-10:30",
                    "ruangan": "R.301",
                },
                {
                    "kode_kelas": "IF202-A",
                    "kode_mk": "IF202",
                    "nidn_dosen": "0412018801",
                    "kapasitas": 25,
                    "hari": "",
                    "jam": "",
                    "ruangan": "",
                },
            ],
        )

        self.mahasiswa_service = MahasiswaService(self.storage)
        self.dosen_service = DosenService(self.storage)
        self.mata_kuliah_service = MataKuliahService(self.storage)
        self.kelas_kuliah_service = KelasKuliahService(
            self.storage,
            mata_kuliah_service=self.mata_kuliah_service,
            dosen_service=self.dosen_service,
        )
        self.laporan = LaporanService(
            self.storage,
            mahasiswa_service=self.mahasiswa_service,
            dosen_service=self.dosen_service,
            mata_kuliah_service=self.mata_kuliah_service,
            kelas_kuliah_service=self.kelas_kuliah_service,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_aman_saat_krs_dan_nilai_belum_ada(self):
        self.assertEqual(self.laporan.semua_krs(), [])
        self.assertEqual(self.laporan.mahasiswa_pengambil_mk("PBO101"), [])
        self.assertEqual(self.laporan.mahasiswa_pengambil_kelas("PBO101-A"), [])

        detail = self.laporan.detail_krs_mahasiswa("2501001")
        self.assertEqual(detail["mahasiswa"].nama, "Budi Santoso")
        self.assertEqual(detail["items"], [])
        self.assertEqual(detail["total_sks"], 0)

        ringkasan = self.laporan.ringkasan_akademik()
        self.assertEqual(ringkasan["total_mahasiswa"], 3)
        self.assertEqual(ringkasan["total_dosen"], 1)
        self.assertEqual(ringkasan["total_mata_kuliah"], 2)
        self.assertEqual(ringkasan["total_kelas"], 2)
        self.assertEqual(ringkasan["kelas_terjadwal"], 1)
        self.assertEqual(ringkasan["kelas_belum_terjadwal"], 1)
        self.assertEqual(ringkasan["total_krs"], 0)
        self.assertEqual(ringkasan["total_mahasiswa_sudah_krs"], 0)
        self.assertEqual(ringkasan["total_nilai"], 0)
        self.assertIsNone(ringkasan["rata_rata_nilai"])
        self.assertFalse(ringkasan["status_krs"]["file_ada"])
        self.assertFalse(ringkasan["status_nilai"]["file_ada"])

        rekap_kelas = self.laporan.rekap_kelas()
        self.assertEqual(rekap_kelas[0]["jumlah_peserta"], 0)
        self.assertEqual(rekap_kelas[0]["sisa_kuota"], 30)
        self.assertEqual(rekap_kelas[0]["jumlah_nilai"], 0)

    def test_aman_saat_krs_dan_nilai_rusak_atau_format_bukan_list(self):
        (Path(self.temp_dir.name) / "krs.json").write_text("{json rusak", encoding="utf-8")
        self.storage.simpan("nilai.json", {"bukan": "list"})

        self.assertEqual(self.laporan.semua_krs(), [])
        rekap_nilai = self.laporan.rekap_nilai()
        self.assertEqual(rekap_nilai["items"], [])
        self.assertIsNone(rekap_nilai["rata_rata"])

    def test_krs_dan_laporan_terhubung_dengan_data_master(self):
        self.storage.simpan(
            "krs.json",
            [
                {"nim": "2501001", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
                {"nim": "2501002", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
                {"nim": "2501001", "kode_kelas": "IF202-A", "kode_mk": "IF202"},
                "abaikan_entri_bukan_dict",
            ],
        )
        self.storage.simpan(
            "nilai.json",
            [
                {
                    "nim": "2501001",
                    "kode_kelas": "PBO101-A",
                    "kehadiran": 100,
                    "tugas": 90,
                    "uts": 80,
                    "uas": 90,
                },
                {
                    "nim": "2501002",
                    "kode_kelas": "PBO101-A",
                    "nilai_akhir": 72.5,
                    "nilai_huruf": "B",
                },
            ],
        )

        # Lookup KRS per MK (kode_mk otomatis teresolusi dari kelas_kuliah.json)
        pengambil_pbo = self.laporan.mahasiswa_pengambil_mk("pbo101")
        self.assertEqual(len(pengambil_pbo), 2)
        self.assertEqual(pengambil_pbo[0]["nama_mahasiswa"], "Budi Santoso")
        self.assertEqual(pengambil_pbo[0]["nama_mk"], "Object Oriented Programming 1")
        self.assertEqual(pengambil_pbo[0]["sks"], 3)

        pengambil_kelas = self.laporan.mahasiswa_pengambil_kelas("if202-a")
        self.assertEqual(len(pengambil_kelas), 1)
        self.assertEqual(pengambil_kelas[0]["nim"], "2501001")

        # Detail KRS per NIM menghitung total SKS
        detail = self.laporan.detail_krs_mahasiswa("2501001")
        self.assertEqual(len(detail["items"]), 2)
        self.assertEqual(detail["total_sks"], 7)

        # Rumus NA = 0.1*100 + 0.2*90 + 0.3*80 + 0.4*90 = 10 + 18 + 24 + 36 = 88.0 (A)
        rekap_nilai = self.laporan.rekap_nilai()
        self.assertEqual(len(rekap_nilai["items"]), 2)
        self.assertEqual(rekap_nilai["items"][0]["nilai_akhir"], 88.0)
        self.assertEqual(rekap_nilai["items"][0]["nilai_huruf"], "A")
        self.assertEqual(rekap_nilai["items"][1]["nilai_akhir"], 72.5)
        self.assertEqual(rekap_nilai["items"][1]["nilai_huruf"], "B")
        self.assertEqual(rekap_nilai["rata_rata"], 80.25)
        self.assertEqual(rekap_nilai["distribusi"], {"A": 1, "B": 1, "C": 0, "D": 0, "E": 0})

        # Ringkasan akademik
        ringkasan = self.laporan.ringkasan_akademik()
        self.assertEqual(ringkasan["total_krs"], 3)
        self.assertEqual(ringkasan["total_mahasiswa_sudah_krs"], 2)
        self.assertEqual(ringkasan["total_nilai"], 2)
        self.assertEqual(ringkasan["rata_rata_nilai"], 80.25)
        self.assertTrue(ringkasan["status_krs"]["file_ada"])
        self.assertTrue(ringkasan["status_nilai"]["file_ada"])

        # Rekap mahasiswa
        self.assertEqual(
            self.laporan.rekap_mahasiswa_per_prodi(),
            [
                {"prodi": "Sistem Informasi", "jumlah": 1},
                {"prodi": "Teknik Informatika", "jumlah": 2},
            ],
        )
        self.assertEqual(
            self.laporan.rekap_mahasiswa_per_angkatan(),
            [
                {"angkatan": 2025, "jumlah": 2},
                {"angkatan": 2026, "jumlah": 1},
            ],
        )

        # Rekap kelas & rekap KRS per MK
        rekap_kelas = self.laporan.rekap_kelas()
        self.assertEqual(rekap_kelas[0]["jumlah_peserta"], 2)
        self.assertEqual(rekap_kelas[0]["sisa_kuota"], 28)
        self.assertEqual(rekap_kelas[0]["jumlah_nilai"], 2)
        self.assertEqual(rekap_kelas[1]["jumlah_peserta"], 1)
        self.assertEqual(rekap_kelas[1]["sisa_kuota"], 24)

        self.assertEqual(
            self.laporan.rekap_krs_per_mk(),
            [
                {
                    "kode_mk": "IF202",
                    "nama_mk": "Basis Data",
                    "sks": 4,
                    "jumlah_mahasiswa": 1,
                    "total_sks": 4,
                },
                {
                    "kode_mk": "PBO101",
                    "nama_mk": "Object Oriented Programming 1",
                    "sks": 3,
                    "jumlah_mahasiswa": 2,
                    "total_sks": 6,
                },
            ],
        )

    def test_hitung_nilai_akhir_dan_konversi_huruf(self):
        self.assertEqual(LaporanService.hitung_nilai_akhir(100, 100, 100, 100), 100.0)
        self.assertEqual(LaporanService.konversi_nilai_huruf(85), "A")
        self.assertEqual(LaporanService.konversi_nilai_huruf(70), "B")
        self.assertEqual(LaporanService.konversi_nilai_huruf(55), "C")
        self.assertEqual(LaporanService.konversi_nilai_huruf(40), "D")
        self.assertEqual(LaporanService.konversi_nilai_huruf(39.9), "E")
        self.assertIsNone(LaporanService.hitung_nilai_akhir("abc", 80, 80, 80))
        self.assertEqual(LaporanService.konversi_nilai_huruf(None), "-")


if __name__ == "__main__":
    unittest.main()
