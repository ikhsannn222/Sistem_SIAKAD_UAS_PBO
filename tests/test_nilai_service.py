import tempfile
import unittest

from models.nilai import Nilai
from services.dosen_service import DosenService
from services.kelas_kuliah_service import KelasKuliahService
from services.laporan_service import LaporanService
from services.mahasiswa_service import MahasiswaService
from services.mata_kuliah_service import MataKuliahService
from services.nilai_service import NilaiService
from storage.penyimpanan_json import PenyimpananJSON


class TestNilaiService(unittest.TestCase):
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
        self.service = NilaiService(
            self.storage,
            kelas_kuliah_service=self.kelas_service,
            laporan_service=self.laporan_service,
        )

        self.mahasiswa_service.tambah("2501001", "Budi Santoso", "Teknik Informatika", 2025)
        self.mahasiswa_service.tambah("2501002", "Citra Lestari", "Sistem Informasi", 2025)
        self.dosen_service.tambah("0412018801", "Erryck Norrys, S.Kom.", "Teknik Informatika")
        self.dosen_service.tambah("0412018802", "Dr. Sari Wulandari", "Sistem Informasi")
        self.mk_service.tambah("PBO101", "Object Oriented Programming 1", 3)
        self.mk_service.tambah("IF202", "Basis Data", 3)
        self.kelas_service.tambah("PBO101-A", "PBO101", "0412018801", 30)
        self.kelas_service.tambah("IF202-A", "IF202", "0412018802", 25)
        self.storage.simpan(
            "krs.json",
            [
                {"nim": "2501001", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
                {"nim": "2501002", "kode_kelas": "IF202-A", "semester": "2026/2027 Ganjil"},
            ],
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_model_nilai_menghitung_na_dan_konversi_huruf(self):
        nilai = Nilai("2501001", "PBO101-A", "PBO101", 100, 90, 80, 90)
        # NA = (0.1*100) + (0.2*90) + (0.3*80) + (0.4*90) = 10 + 18 + 24 + 36 = 88.0
        self.assertEqual(nilai.nilai_akhir, 88.0)
        self.assertEqual(nilai.nilai_huruf, "A")

        self.assertEqual(Nilai.konversi_huruf(85), "A")
        self.assertEqual(Nilai.konversi_huruf(70), "B")
        self.assertEqual(Nilai.konversi_huruf(55), "C")
        self.assertEqual(Nilai.konversi_huruf(40), "D")
        self.assertEqual(Nilai.konversi_huruf(39.99), "E")

        nilai.perbarui_komponen(uts=50, uas=50)
        # NA = 10 + 18 + 15 + 20 = 63.0 -> C
        self.assertEqual(nilai.nilai_akhir, 63.0)
        self.assertEqual(nilai.nilai_huruf, "C")

        data = nilai.to_dict()
        nilai_ulang = Nilai.from_dict(data)
        self.assertEqual(nilai_ulang.to_dict(), data)

    def test_input_nilai_valid_dan_sinkron_dengan_laporan(self):
        ok, pesan = self.service.input_nilai(
            nidn_dosen="0412018801",
            kode_kelas="pbo101-a",
            nim="2501001",
            kehadiran=90,
            tugas="85,5",
            uts=80,
            uas=95,
        )
        self.assertTrue(ok, pesan)
        self.assertIn("88.10", pesan)
        self.assertIn("Huruf: A", pesan)

        tersimpan = self.service.cari("2501001", "PBO101-A")
        self.assertIsNotNone(tersimpan)
        self.assertEqual(tersimpan.kode_mk, "PBO101")
        self.assertEqual(tersimpan.tugas, 85.5)
        self.assertEqual(tersimpan.nilai_akhir, 88.1)
        self.assertEqual(tersimpan.nilai_huruf, "A")

        rekap = self.laporan_service.rekap_nilai()
        self.assertEqual(len(rekap["items"]), 1)
        self.assertEqual(rekap["items"][0]["nilai_akhir"], 88.1)
        self.assertEqual(rekap["items"][0]["nilai_huruf"], "A")

    def test_input_nilai_menolak_duplikat(self):
        self.service.input_nilai("0412018801", "PBO101-A", "2501001", 80, 80, 80, 80)

        ok, pesan = self.service.input_nilai("0412018801", "PBO101-A", "2501001", 90, 90, 90, 90)
        self.assertFalse(ok)
        self.assertIn("sudah ada", pesan.lower())
        self.assertEqual(len(self.service.semua()), 1)

    def test_input_nilai_menolak_akses_kelas_dosen_lain_dan_mhs_tidak_terdaftar(self):
        ok_dosen, pesan_dosen = self.service.input_nilai(
            "0412018801", "IF202-A", "2501002", 80, 80, 80, 80
        )
        self.assertFalse(ok_dosen)
        self.assertIn("bukan kelas yang anda ampu", pesan_dosen.lower())

        ok_mhs, pesan_mhs = self.service.input_nilai(
            "0412018801", "PBO101-A", "2501002", 80, 80, 80, 80
        )
        self.assertFalse(ok_mhs)
        self.assertIn("tidak terdaftar", pesan_mhs.lower())

        ok_kelas, pesan_kelas = self.service.input_nilai(
            "0412018801", "ZZ999-A", "2501001", 80, 80, 80, 80
        )
        self.assertFalse(ok_kelas)
        self.assertIn("tidak ditemukan", pesan_kelas.lower())

    def test_input_nilai_menolak_komponen_tidak_valid(self):
        for nilai_invalid in ("abc", -1, 101, True, None, "nan", "inf"):
            ok, pesan = self.service.input_nilai(
                "0412018801", "PBO101-A", "2501001", nilai_invalid, 80, 80, 80
            )
            self.assertFalse(ok, f"Seharusnya menolak kehadiran={nilai_invalid!r}")
            self.assertIn("kehadiran", pesan.lower())
        self.assertEqual(len(self.service.semua()), 0)

    def test_ubah_nilai_memperbarui_sebagian_atau_semua_komponen_dan_hitung_ulang(self):
        self.service.input_nilai("0412018801", "PBO101-A", "2501001", 60, 60, 60, 60)

        ok, pesan = self.service.ubah_nilai(
            nidn_dosen="0412018801",
            kode_kelas="pbo101-a",
            nim="2501001",
            kehadiran="",
            tugas=None,
            uts=80,
            uas="92,5",
        )
        self.assertTrue(ok, pesan)
        # NA = (0.1*60) + (0.2*60) + (0.3*80) + (0.4*92.5) = 6 + 12 + 24 + 37 = 79.0 -> B
        self.assertIn("79.00", pesan)
        self.assertIn("Huruf: B", pesan)

        tersimpan = self.service.cari("2501001", "PBO101-A")
        self.assertEqual(tersimpan.kehadiran, 60.0)
        self.assertEqual(tersimpan.tugas, 60.0)
        self.assertEqual(tersimpan.uts, 80.0)
        self.assertEqual(tersimpan.uas, 92.5)
        self.assertEqual(tersimpan.nilai_akhir, 79.0)
        self.assertEqual(tersimpan.nilai_huruf, "B")

        rekap = self.laporan_service.rekap_nilai()
        self.assertEqual(rekap["items"][0]["nilai_akhir"], 79.0)
        self.assertEqual(rekap["items"][0]["nilai_huruf"], "B")

    def test_ubah_nilai_menolak_akses_kelas_dosen_lain_dan_nilai_belum_ada(self):
        self.service.input_nilai("0412018802", "IF202-A", "2501002", 80, 80, 80, 80)

        ok_dosen, pesan_dosen = self.service.ubah_nilai(
            "0412018801", "IF202-A", "2501002", uts=90
        )
        self.assertFalse(ok_dosen)
        self.assertIn("bukan kelas yang anda ampu", pesan_dosen.lower())

        ok_belum, pesan_belum = self.service.ubah_nilai(
            "0412018801", "PBO101-A", "2501001", uts=90
        )
        self.assertFalse(ok_belum)
        self.assertIn("belum ada", pesan_belum.lower())

        ok_kelas, pesan_kelas = self.service.ubah_nilai(
            "0412018801", "ZZ999-A", "2501001", uts=90
        )
        self.assertFalse(ok_kelas)
        self.assertIn("tidak ditemukan", pesan_kelas.lower())

    def test_ubah_nilai_menolak_komponen_tidak_valid_tanpa_mengubah_data_lama(self):
        self.service.input_nilai("0412018801", "PBO101-A", "2501001", 80, 80, 80, 80)

        ok, pesan = self.service.ubah_nilai("0412018801", "PBO101-A", "2501001", uas=150)
        self.assertFalse(ok)
        self.assertIn("uas", pesan.lower())

        tersimpan = self.service.cari("2501001", "PBO101-A")
        self.assertEqual(tersimpan.uas, 80.0)
        self.assertEqual(tersimpan.nilai_akhir, 80.0)


if __name__ == "__main__":
    unittest.main()
