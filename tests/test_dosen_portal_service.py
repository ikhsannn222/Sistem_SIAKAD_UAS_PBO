import tempfile
import unittest

from models.pengguna import Dosen
from services.dosen_portal_service import DosenPortalService
from services.dosen_service import DosenService
from services.kelas_kuliah_service import KelasKuliahService
from services.laporan_service import LaporanService
from services.mahasiswa_service import MahasiswaService
from services.mata_kuliah_service import MataKuliahService
from storage.penyimpanan_json import PenyimpananJSON


class TestDosenPortalService(unittest.TestCase):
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
        self.portal = DosenPortalService(
            self.storage,
            dosen_service=self.dosen_service,
            mata_kuliah_service=self.mk_service,
            kelas_kuliah_service=self.kelas_service,
            laporan_service=self.laporan_service,
        )

        self.dosen_service.tambah(
            "0412018801",
            "Erryck Norrys, S.Kom.",
            "Teknik Informatika",
            username="dosen1",
            password="123",
        )
        self.dosen_service.tambah(
            "0412018802",
            "Dr. Sari Wulandari, M.Kom.",
            "Sistem Informasi",
            username="dosen2",
            password="123",
        )
        self.mk_service.tambah("PBO101", "Object Oriented Programming 1", 3)
        self.mk_service.tambah("IF202", "Basis Data", 4)
        self.mk_service.tambah("IF303", "Algoritma & Struktur Data", 3)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_profil_dosen_mengembalikan_identitas_dan_ringkasan_mengajar(self):
        self.kelas_service.tambah("PBO101-A", "PBO101", "0412018801", 30)
        self.kelas_service.atur_jadwal("PBO101-A", "Senin", "08:00-10:30", "R.301")
        self.kelas_service.tambah("IF202-A", "IF202", "0412018801", 25)
        # Kelas milik dosen lain tidak boleh terhitung
        self.kelas_service.tambah("IF303-A", "IF303", "0412018802", 30)

        dosen_aktif = Dosen("dosen1", "123", "0412018801", nama="Nama Lama", prodi="")
        profil = self.portal.profil_dosen("0412018801", dosen_aktif=dosen_aktif)

        self.assertIsNotNone(profil)
        self.assertEqual(profil["nidn"], "0412018801")
        self.assertEqual(profil["nama"], "Erryck Norrys, S.Kom.")
        self.assertEqual(profil["prodi"], "Teknik Informatika")
        self.assertEqual(profil["username"], "dosen1")
        self.assertEqual(profil["jumlah_kelas"], 2)
        self.assertEqual(profil["jumlah_kelas_terjadwal"], 1)
        self.assertEqual(profil["total_sks"], 7)

    def test_profil_dosen_fallback_saat_tidak_ada_di_master_dosen(self):
        dosen_aktif = Dosen("dosen_x", "123", "999999", nama="Dosen Tamu", prodi="")
        profil = self.portal.profil_dosen("999999", dosen_aktif=dosen_aktif)

        self.assertIsNotNone(profil)
        self.assertEqual(profil["nidn"], "999999")
        self.assertEqual(profil["nama"], "Dosen Tamu")
        self.assertEqual(profil["prodi"], "-")
        self.assertEqual(profil["jumlah_kelas"], 0)
        self.assertEqual(profil["total_sks"], 0)

        self.assertIsNone(self.portal.profil_dosen("999999"))

    def test_jadwal_mengajar_hanya_kelas_dosen_tersebut_dan_terurut_hari_jam(self):
        self.kelas_service.tambah("IF303-B", "IF303", "0412018801", 30)
        self.kelas_service.tambah("IF202-A", "IF202", "0412018801", 25)
        self.kelas_service.atur_jadwal("IF202-A", "Rabu", "13:00-15:30", "R.202")
        self.kelas_service.tambah("PBO101-B", "PBO101", "0412018801", 35)
        self.kelas_service.atur_jadwal("PBO101-B", "Senin", "13:00-15:30", "R.302")
        self.kelas_service.tambah("PBO101-A", "PBO101", "0412018801", 30)
        self.kelas_service.atur_jadwal("PBO101-A", "Senin", "08:00-10:30", "R.301")
        # Kelas milik dosen lain
        self.kelas_service.tambah("IF303-A", "IF303", "0412018802", 40)
        self.kelas_service.atur_jadwal("IF303-A", "Senin", "08:00-10:30", "Lab.01")

        # Tambahkan KRS untuk mengecek jumlah peserta
        self.storage.simpan(
            "krs.json",
            [
                {"nim": "2501001", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
                {"nim": "2501002", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
            ],
        )

        jadwal = self.portal.jadwal_mengajar("0412018801")
        self.assertEqual(
            [item["kode_kelas"] for item in jadwal],
            ["PBO101-A", "PBO101-B", "IF202-A", "IF303-B"],
        )

        pertama = jadwal[0]
        self.assertEqual(pertama["kode_mk"], "PBO101")
        self.assertEqual(pertama["nama_mk"], "Object Oriented Programming 1")
        self.assertEqual(pertama["sks"], 3)
        self.assertEqual(pertama["hari"], "Senin")
        self.assertEqual(pertama["jam"], "08:00-10:30")
        self.assertEqual(pertama["ruangan"], "R.301")
        self.assertTrue(pertama["sudah_dijadwalkan"])
        self.assertEqual(pertama["kapasitas"], 30)
        self.assertEqual(pertama["jumlah_peserta"], 2)

        belum = jadwal[-1]
        self.assertFalse(belum["sudah_dijadwalkan"])
        self.assertEqual(belum["hari"], "-")
        self.assertEqual(belum["jam"], "-")
        self.assertEqual(belum["ruangan"], "-")
        self.assertEqual(belum["jumlah_peserta"], 0)

    def test_jadwal_mengajar_kosong_dan_aman_saat_krs_belum_ada(self):
        self.assertEqual(self.portal.jadwal_mengajar("0412018801"), [])

        self.kelas_service.tambah("PBO101-A", "PBO101", "0412018801", 30)
        jadwal = self.portal.jadwal_mengajar("0412018801")
        self.assertEqual(len(jadwal), 1)
        self.assertEqual(jadwal[0]["jumlah_peserta"], 0)

    def test_daftar_mahasiswa_kelas_mengembalikan_peserta_terurut_dan_lengkap(self):
        self.mahasiswa_service.tambah("2501002", "Citra Lestari", "Sistem Informasi", 2025)
        self.mahasiswa_service.tambah("2501001", "Budi Santoso", "Teknik Informatika", 2024)
        self.kelas_service.tambah("PBO101-A", "PBO101", "0412018801", 30)
        self.kelas_service.atur_jadwal("PBO101-A", "Senin", "08:00-10:30", "R.301")
        self.kelas_service.tambah("IF202-A", "IF202", "0412018802", 25)
        self.storage.simpan(
            "krs.json",
            [
                {"nim": "2501002", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
                {"nim": "2501001", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
                {"nim": "2501001", "kode_kelas": "IF202-A", "semester": "2026/2027 Ganjil"},
            ],
        )

        hasil, pesan = self.portal.daftar_mahasiswa_kelas("0412018801", "pbo101-a")
        self.assertIsNone(pesan)
        self.assertIsNotNone(hasil)
        self.assertEqual(hasil["kode_kelas"], "PBO101-A")
        self.assertEqual(hasil["nama_mk"], "Object Oriented Programming 1")
        self.assertEqual(hasil["sks"], 3)
        self.assertEqual(hasil["kapasitas"], 30)
        self.assertEqual(hasil["jumlah_peserta"], 2)
        self.assertEqual([m["nim"] for m in hasil["mahasiswa"]], ["2501001", "2501002"])
        self.assertEqual(hasil["mahasiswa"][0]["nama_mahasiswa"], "Budi Santoso")
        self.assertEqual(hasil["mahasiswa"][0]["prodi"], "Teknik Informatika")
        self.assertEqual(hasil["mahasiswa"][0]["angkatan"], 2024)
        self.assertEqual(hasil["mahasiswa"][1]["nama_mahasiswa"], "Citra Lestari")
        self.assertEqual(hasil["mahasiswa"][1]["prodi"], "Sistem Informasi")
        self.assertEqual(hasil["mahasiswa"][1]["angkatan"], 2025)

    def test_daftar_mahasiswa_kelas_menolak_akses_kelas_dosen_lain(self):
        self.kelas_service.tambah("IF202-A", "IF202", "0412018802", 25)

        hasil, pesan = self.portal.daftar_mahasiswa_kelas("0412018801", "IF202-A")
        self.assertIsNone(hasil)
        self.assertIn("bukan kelas yang anda ampu", pesan.lower())

    def test_daftar_mahasiswa_kelas_tidak_ditemukan(self):
        hasil, pesan = self.portal.daftar_mahasiswa_kelas("0412018801", "ZZ999-A")
        self.assertIsNone(hasil)
        self.assertIn("tidak ditemukan", pesan.lower())

    def test_daftar_mahasiswa_kelas_kosong_dan_aman_saat_krs_belum_ada(self):
        self.kelas_service.tambah("PBO101-A", "PBO101", "0412018801", 30)

        hasil, pesan = self.portal.daftar_mahasiswa_kelas("0412018801", "PBO101-A")
        self.assertIsNone(pesan)
        self.assertEqual(hasil["jumlah_peserta"], 0)
        self.assertEqual(hasil["mahasiswa"], [])

    def test_rekap_nilai_kelas_menampilkan_peserta_statistik_dan_belum_dinilai(self):
        self.mahasiswa_service.tambah("2501001", "Budi Santoso", "Teknik Informatika", 2025)
        self.mahasiswa_service.tambah("2501002", "Citra Lestari", "Sistem Informasi", 2025)
        self.mahasiswa_service.tambah("2501003", "Deni Pratama", "Teknik Informatika", 2025)
        self.kelas_service.tambah("PBO101-A", "PBO101", "0412018801", 30)
        self.kelas_service.atur_jadwal("PBO101-A", "Senin", "08:00-10:30", "R.301")
        self.storage.simpan(
            "krs.json",
            [
                {"nim": "2501001", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
                {"nim": "2501002", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
                {"nim": "2501003", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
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
                    "nim": "2501002",
                    "kode_kelas": "PBO101-A",
                    "kode_mk": "PBO101",
                    "kehadiran": 70,
                    "tugas": 70,
                    "uts": 70,
                    "uas": 70,
                },
            ],
        )

        hasil, pesan = self.portal.rekap_nilai_kelas("0412018801", "pbo101-a")
        self.assertIsNone(pesan)
        self.assertEqual(hasil["jumlah_peserta"], 3)
        self.assertEqual(hasil["jumlah_dinilai"], 2)
        self.assertEqual(hasil["jumlah_belum_dinilai"], 1)
        # 2501001 -> 88.0 (A), 2501002 -> 70.0 (B), 2501003 -> belum dinilai
        self.assertEqual(hasil["rata_rata"], 79.0)
        self.assertEqual(hasil["nilai_tertinggi"], 88.0)
        self.assertEqual(hasil["nilai_terendah"], 70.0)
        self.assertEqual(hasil["distribusi"], {"A": 1, "B": 1, "C": 0, "D": 0, "E": 0})
        self.assertEqual([i["nim"] for i in hasil["items"]], ["2501001", "2501002", "2501003"])
        self.assertTrue(hasil["items"][0]["sudah_dinilai"])
        self.assertFalse(hasil["items"][2]["sudah_dinilai"])
        self.assertIsNone(hasil["items"][2]["nilai_akhir"])
        self.assertEqual(hasil["items"][2]["nilai_huruf"], "-")

    def test_rekap_nilai_kelas_menolak_akses_kelas_dosen_lain_dan_tidak_ditemukan(self):
        self.kelas_service.tambah("IF202-A", "IF202", "0412018802", 25)

        hasil_lain, pesan_lain = self.portal.rekap_nilai_kelas("0412018801", "IF202-A")
        self.assertIsNone(hasil_lain)
        self.assertIn("bukan kelas yang anda ampu", pesan_lain.lower())

        hasil_hilang, pesan_hilang = self.portal.rekap_nilai_kelas("0412018801", "ZZ999-A")
        self.assertIsNone(hasil_hilang)
        self.assertIn("tidak ditemukan", pesan_hilang.lower())

    def test_rekap_nilai_kelas_aman_saat_nilai_dan_krs_belum_ada(self):
        self.kelas_service.tambah("PBO101-A", "PBO101", "0412018801", 30)

        hasil, pesan = self.portal.rekap_nilai_kelas("0412018801", "PBO101-A")
        self.assertIsNone(pesan)
        self.assertEqual(hasil["jumlah_peserta"], 0)
        self.assertEqual(hasil["jumlah_dinilai"], 0)
        self.assertIsNone(hasil["rata_rata"])
        self.assertEqual(hasil["items"], [])


if __name__ == "__main__":
    unittest.main()
