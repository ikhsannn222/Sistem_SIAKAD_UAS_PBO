import tempfile
import unittest

from models.kelas_kuliah import KelasKuliah
from services.dosen_service import DosenService
from services.kelas_kuliah_service import KelasKuliahService
from services.mata_kuliah_service import MataKuliahService
from storage.penyimpanan_json import PenyimpananJSON


class TestKelasKuliahService(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.storage = PenyimpananJSON(self.temp_dir.name)
        self.storage.simpan("users.json", [])
        self.storage.simpan("dosen.json", [])
        self.storage.simpan("mata_kuliah.json", [])
        self.storage.simpan("kelas_kuliah.json", [])

        self.dosen_service = DosenService(self.storage)
        self.mk_service = MataKuliahService(self.storage)
        self.service = KelasKuliahService(
            self.storage,
            mata_kuliah_service=self.mk_service,
            dosen_service=self.dosen_service,
        )

        self.dosen_service.tambah("0412018801", "Erryck Norrys, S.Kom.", "Teknik Informatika")
        self.dosen_service.tambah("0412018802", "Dr. Sari Wulandari", "Sistem Informasi")
        self.mk_service.tambah("PBO101", "Object Oriented Programming 1", 3)
        self.mk_service.tambah("IF202", "Basis Data", 3)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_kelas_kuliah_from_dan_to_dict_dan_format_jadwal(self):
        raw = {
            "kode_kelas": "PBO101-A",
            "kode_mk": "PBO101",
            "nidn_dosen": "0412018801",
            "kapasitas": 30,
            "hari": "Senin",
            "jam": "08:00-10:30",
            "ruangan": "R.301",
        }
        kelas = KelasKuliah.from_dict(raw)
        self.assertTrue(kelas.sudah_dijadwalkan())
        self.assertEqual(kelas.format_jadwal(), "Senin, 08:00-10:30 (R.301)")
        self.assertEqual(kelas.to_dict(), raw)

        belum = KelasKuliah("IF202-A", "IF202", "0412018802", 25)
        self.assertFalse(belum.sudah_dijadwalkan())
        self.assertEqual(belum.format_jadwal(), "Belum diatur")

    def test_tambah_kelas_valid_menyimpan_ke_json(self):
        ok, pesan = self.service.tambah("PBO101-A", "pbo101", "0412018801", 30)
        self.assertTrue(ok, pesan)

        kelas = self.service.cari_by_kode("pbo101-a")
        self.assertIsNotNone(kelas)
        self.assertEqual(kelas.kode_mk, "PBO101")
        self.assertEqual(kelas.nidn_dosen, "0412018801")
        self.assertEqual(kelas.kapasitas, 30)
        self.assertFalse(kelas.sudah_dijadwalkan())

    def test_tambah_kelas_validasi_mk_dosen_duplikat_dan_kapasitas(self):
        ok_mk, pesan_mk = self.service.tambah("K1", "ZZ999", "0412018801", 30)
        self.assertFalse(ok_mk)
        self.assertIn("mata kuliah", pesan_mk.lower())

        ok_dosen, pesan_dosen = self.service.tambah("K1", "PBO101", "999999", 30)
        self.assertFalse(ok_dosen)
        self.assertIn("dosen", pesan_dosen.lower())

        for kap_invalid in ("abc", 0, -5, 201, True):
            ok_kap, pesan_kap = self.service.tambah("K1", "PBO101", "0412018801", kap_invalid)
            self.assertFalse(ok_kap, f"Seharusnya menolak kapasitas={kap_invalid!r}")
            self.assertIn("kapasitas", pesan_kap.lower())

        self.service.tambah("PBO101-A", "PBO101", "0412018801", 30)
        ok_dup, pesan_dup = self.service.tambah("pbo101-a", "IF202", "0412018802", 25)
        self.assertFalse(ok_dup)
        self.assertIn("sudah terdaftar", pesan_dup.lower())

    def test_ubah_dan_hapus_kelas(self):
        self.service.tambah("PBO101-A", "PBO101", "0412018801", 30)

        ok, pesan = self.service.ubah("PBO101-A", kode_mk="IF202", nidn_dosen="0412018802", kapasitas=40)
        self.assertTrue(ok, pesan)

        kelas = self.service.cari_by_kode("PBO101-A")
        self.assertEqual(kelas.kode_mk, "IF202")
        self.assertEqual(kelas.nidn_dosen, "0412018802")
        self.assertEqual(kelas.kapasitas, 40)

        ok_hapus, pesan_hapus = self.service.hapus("pbo101-a")
        self.assertTrue(ok_hapus, pesan_hapus)
        self.assertEqual(len(self.service.semua()), 0)

        ok_tidak_ada, _ = self.service.hapus("TIDAK-ADA")
        self.assertFalse(ok_tidak_ada)

    def test_atur_jadwal_valid_dan_hapus_jadwal(self):
        self.service.tambah("PBO101-A", "PBO101", "0412018801", 30)

        ok, pesan = self.service.atur_jadwal("PBO101-A", "senin", "08:00 - 10:30", "R.301")
        self.assertTrue(ok, pesan)

        kelas = self.service.cari_by_kode("PBO101-A")
        self.assertEqual(kelas.hari, "Senin")
        self.assertEqual(kelas.jam, "08:00-10:30")
        self.assertEqual(kelas.ruangan, "R.301")

        ok_kosong, _ = self.service.hapus_jadwal("PBO101-A")
        self.assertTrue(ok_kosong)
        self.assertFalse(self.service.cari_by_kode("PBO101-A").sudah_dijadwalkan())

    def test_atur_jadwal_menolak_hari_jam_dan_ruangan_tidak_valid(self):
        self.service.tambah("PBO101-A", "PBO101", "0412018801", 30)

        ok_hari, _ = self.service.atur_jadwal("PBO101-A", "Minggu", "08:00-10:30", "R.301")
        self.assertFalse(ok_hari)

        for jam_invalid in ("8-10", "25:00-26:00", "10:00-08:00", "08:00-08:00"):
            ok_jam, _ = self.service.atur_jadwal("PBO101-A", "Senin", jam_invalid, "R.301")
            self.assertFalse(ok_jam, f"Seharusnya menolak jam={jam_invalid!r}")

        ok_ruang, _ = self.service.atur_jadwal("PBO101-A", "Senin", "08:00-10:30", "   ")
        self.assertFalse(ok_ruang)

    def test_atur_jadwal_dan_ubah_dosen_mendeteksi_bentrok(self):
        self.service.tambah("PBO101-A", "PBO101", "0412018801", 30)
        self.service.tambah("IF202-A", "IF202", "0412018802", 25)
        self.service.atur_jadwal("PBO101-A", "Senin", "08:00-10:30", "R.301")

        # Bentrok ruangan (beda dosen, ruangan sama, jam tumpang tindih)
        ok_ruang, pesan_ruang = self.service.atur_jadwal("IF202-A", "Senin", "09:00-11:00", "r.301")
        self.assertFalse(ok_ruang)
        self.assertIn("bentrok", pesan_ruang.lower())
        self.assertIn("ruangan", pesan_ruang.lower())

        # Jadwal tidak bentrok untuk dosen berbeda & ruangan berbeda
        ok_ok, _ = self.service.atur_jadwal("IF202-A", "Senin", "09:00-11:00", "R.302")
        self.assertTrue(ok_ok)

        # Ubah dosen IF202-A ke dosen PBO101-A -> harus ditolak karena bentrok jadwal dosen
        ok_ubah_dosen, pesan_ubah = self.service.ubah("IF202-A", nidn_dosen="0412018801")
        self.assertFalse(ok_ubah_dosen)
        self.assertIn("bentrok", pesan_ubah.lower())
        self.assertIn("dosen", pesan_ubah.lower())

        # Bentrok dosen saat mengatur jadwal baru pada ruangan berbeda
        self.service.tambah("PBO101-B", "PBO101", "0412018801", 30)
        ok_dosen, pesan_dosen = self.service.atur_jadwal("PBO101-B", "Senin", "10:00-12:00", "R.303")
        self.assertFalse(ok_dosen)
        self.assertIn("dosen", pesan_dosen.lower())

        # Jam berurutan tepat di batas (10:30-12:00) TIDAK bentrok
        ok_batas, _ = self.service.atur_jadwal("PBO101-B", "Senin", "10:30-12:00", "R.301")
        self.assertTrue(ok_batas)

    def test_cari_by_dosen_mengembalikan_kelas_diampu(self):
        self.service.tambah("PBO101-A", "PBO101", "0412018801", 30)
        self.service.tambah("IF202-A", "IF202", "0412018802", 25)
        self.service.tambah("PBO101-B", "PBO101", "0412018801", 30)

        hasil = self.service.cari_by_dosen("0412018801")
        self.assertEqual([k.kode_kelas for k in hasil], ["PBO101-A", "PBO101-B"])

    def test_hapus_kelas_ditolak_jika_masih_ada_krs_atau_nilai(self):
        self.service.tambah("PBO101-A", "PBO101", "0412018801", 30)
        self.storage.simpan(
            "krs.json",
            [{"nim": "2501001", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"}],
        )
        ok_krs, pesan_krs = self.service.hapus("PBO101-A")
        self.assertFalse(ok_krs)
        self.assertIn("krs", pesan_krs.lower())
        self.assertIsNotNone(self.service.cari_by_kode("PBO101-A"))

        self.storage.simpan("krs.json", [])
        self.storage.simpan(
            "nilai.json",
            [{"nim": "2501001", "kode_kelas": "PBO101-A", "kehadiran": 90, "tugas": 85, "uts": 80, "uas": 85}],
        )
        ok_nilai, pesan_nilai = self.service.hapus("PBO101-A")
        self.assertFalse(ok_nilai)
        self.assertIn("nilai", pesan_nilai.lower())
        self.assertIsNotNone(self.service.cari_by_kode("PBO101-A"))


if __name__ == "__main__":
    unittest.main()
