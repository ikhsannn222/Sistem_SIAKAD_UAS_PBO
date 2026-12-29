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
        storage.simpan(
            "dosen.json",
            [
                {
                    "nidn": "0412018801",
                    "nama": "Pak Erryck",
                    "prodi": "Teknik Informatika",
                }
            ],
        )
        storage.simpan(
            "mata_kuliah.json",
            [
                {
                    "kode": "PBO101",
                    "nama": "Object Oriented Programming 1",
                    "sks": 3,
                }
            ],
        )
        storage.simpan("kelas_kuliah.json", [])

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
        self.assertIn("Teknik Informatika", output)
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

    def test_alur_lengkap_admin_crud_dosen_sampai_dosen_login_dan_hapus(self):
        output = self._jalankan_skenario(
            [
                # 1. Login sebagai Admin
                "1",
                "admin1",
                "123",
                # 2. Masuk Kelola Data Dosen -> Tambah Dosen
                "2",          # Kelola Data Dosen
                "2",          # Tambah Dosen
                "0412018899", # NIDN
                "Dewi Anggraini, M.T.",  # Nama
                "Sistem Informasi",      # Program Studi
                "dewi99",     # Username akun
                "pass99",     # Password akun
                # 3. Tampilkan daftar dosen
                "1",
                # 4. Ubah dosen 0412018899
                "3",
                "0412018899",
                "Dr. Dewi Anggraini",    # Nama baru
                "",           # Program studi tetap
                # 5. Kembali ke menu admin & logout
                "5",
                "8",
                # 6. Login pakai akun dosen yang baru dibuat Admin
                "1",
                "dewi99",
                "pass99",
                "1",          # Profil Dosen
                "7",          # Logout
                # 7. Login kembali sebagai Admin & hapus dosen 0412018899
                "1",
                "admin1",
                "123",
                "2",          # Kelola Data Dosen
                "4",          # Hapus Dosen
                "0412018899",
                "y",          # Konfirmasi hapus
                "5",          # Kembali ke Menu Admin
                "8",          # Logout
                # 8. Coba login lagi pakai akun yang sudah dihapus -> harus ditolak
                "1",
                "dewi99",
                "pass99",
                # 9. Keluar aplikasi
                "2",
            ]
        )
        self.assertIn("berhasil ditambahkan", output)
        self.assertIn("0412018899", output)
        self.assertIn("berhasil diperbarui", output)
        self.assertIn("Dr. Dewi Anggraini", output)
        self.assertIn("Sistem Informasi", output)
        self.assertIn("berhasil dihapus", output)
        self.assertIn("Username tidak ditemukan", output)

    def test_alur_lengkap_admin_crud_mata_kuliah(self):
        output = self._jalankan_skenario(
            [
                # 1. Login sebagai Admin
                "1",
                "admin1",
                "123",
                # 2. Masuk Kelola Mata Kuliah -> Tambah Mata Kuliah
                "3",          # Kelola Mata Kuliah
                "2",          # Tambah Mata Kuliah
                "IF202",      # Kode
                "Basis Data", # Nama
                "abc",        # SKS tidak valid (harus ditolak tanpa crash)
                "3",          # SKS valid
                # 3. Tampilkan daftar mata kuliah
                "1",
                # 4. Ubah mata kuliah IF202
                "3",
                "IF202",
                "Sistem Basis Data",  # Nama baru
                "4",                  # SKS baru
                # 5. Hapus mata kuliah IF202
                "4",
                "IF202",
                "y",          # Konfirmasi hapus
                # 6. Kembali ke Menu Admin, logout, keluar
                "5",
                "8",
                "2",
            ]
        )
        self.assertIn("harus berupa angka bulat", output)
        self.assertIn("berhasil ditambahkan", output)
        self.assertIn("IF202", output)
        self.assertIn("berhasil diperbarui", output)
        self.assertIn("Sistem Basis Data", output)
        self.assertIn("berhasil dihapus", output)

    def test_alur_lengkap_admin_kelola_kelas_dan_jadwal(self):
        output = self._jalankan_skenario(
            [
                # 1. Login sebagai Admin
                "1",
                "admin1",
                "123",
                # 2. Kelola Kelas Perkuliahan -> Buat Kelas Baru
                "4",              # Kelola Kelas Perkuliahan
                "2",              # Buat Kelas Baru
                "PBO101-A",       # Kode kelas
                "PBO101",         # Kode MK
                "0412018801",     # NIDN dosen pengampu
                "35",             # Kapasitas
                # 3. Tampilkan Daftar Kelas
                "1",
                # 4. Ubah kapasitas kelas
                "3",
                "PBO101-A",
                "",               # MK tetap
                "",               # Dosen tetap
                "40",             # Kapasitas baru
                # 5. Kembali ke Menu Admin
                "5",
                # 6. Kelola Jadwal Perkuliahan -> Atur Jadwal
                "5",              # Kelola Jadwal Perkuliahan
                "2",              # Atur / Ubah Jadwal Kelas
                "PBO101-A",       # Kode kelas
                "Selasa",         # Hari
                "08:00-10:30",    # Jam
                "Lab.02",         # Ruangan
                # 7. Tampilkan Jadwal Perkuliahan
                "1",
                # 8. Kosongkan Jadwal Kelas
                "3",
                "PBO101-A",
                "y",
                # 9. Kembali ke Menu Admin, Hapus Kelas
                "4",
                "4",              # Kelola Kelas Perkuliahan
                "4",              # Hapus Kelas
                "PBO101-A",
                "y",
                # 10. Kembali, logout, keluar
                "5",
                "8",
                "2",
            ]
        )
        self.assertIn("berhasil dibuat", output)
        self.assertIn("PBO101-A", output)
        self.assertIn("berhasil diperbarui", output)
        self.assertIn("berhasil diatur", output)
        self.assertIn("Selasa", output)
        self.assertIn("08:00-10:30", output)
        self.assertIn("Lab.02", output)
        self.assertIn("berhasil dikosongkan", output)
        self.assertIn("berhasil dihapus", output)


    def test_admin_lihat_krs_dan_laporan_aman_saat_file_belum_ada(self):
        output = self._jalankan_skenario(
            [
                "1",          # Login
                "admin1",
                "123",
                # Menu #6: Lihat Data KRS Mahasiswa
                "6",
                "1",          # Tampilkan Semua Data KRS
                "2",          # Lihat Mahasiswa per Mata Kuliah
                "PBO101",
                "4",          # Cari Detail KRS Berdasarkan NIM
                "2501001",
                "5",          # Kembali ke Menu Admin
                # Menu #7: Laporan Akademik
                "7",
                "1",          # Ringkasan Akademik Umum
                "2",          # Rekap Mahasiswa
                "3",          # Rekap Kelas
                "4",          # Rekap KRS dan Nilai
                "5",          # Kembali ke Menu Admin
                "8",          # Logout
                "2",          # Keluar
            ]
        )
        self.assertIn("data/krs.json belum tersedia", output)
        self.assertIn("data/nilai.json belum tersedia", output)
        self.assertIn("RINGKASAN AKADEMIK UMUM", output)
        self.assertIn("Total Mahasiswa", output)
        self.assertIn("Belum tersedia", output)
        self.assertIn("REKAP DATA MAHASISWA", output)
        self.assertIn("Teknik Informatika", output)
        self.assertIn("REKAP KELAS PERKULIAHAN", output)
        self.assertIn("REKAP KRS DAN NILAI", output)

    def test_admin_lihat_krs_dan_laporan_dengan_data_terisi(self):
        storage = PenyimpananJSON(self.temp_dir.name)
        storage.simpan(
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
                }
            ],
        )
        storage.simpan(
            "krs.json",
            [
                {"nim": "2501001", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
            ],
        )
        storage.simpan(
            "nilai.json",
            [
                {
                    "nim": "2501001",
                    "kode_kelas": "PBO101-A",
                    "kehadiran": 100,
                    "tugas": 90,
                    "uts": 80,
                    "uas": 90,
                }
            ],
        )

        output = self._jalankan_skenario(
            [
                "1",          # Login
                "admin1",
                "123",
                # Menu #6: Lihat Data KRS Mahasiswa
                "6",
                "1",          # Semua Data KRS
                "2",          # Per Mata Kuliah
                "PBO101",
                "3",          # Per Kelas
                "PBO101-A",
                "4",          # Detail per NIM
                "2501001",
                "5",          # Kembali
                # Menu #7: Laporan Akademik
                "7",
                "1",          # Ringkasan Akademik Umum
                "3",          # Rekap Kelas
                "4",          # Rekap KRS dan Nilai
                "5",          # Kembali
                "8",          # Logout
                "2",          # Keluar
            ]
        )
        self.assertIn("Budi Santoso", output)
        self.assertIn("PBO101-A", output)
        self.assertIn("1/30", output)
        self.assertIn("Total SKS : 3", output)
        self.assertIn("88.00", output)
        self.assertIn("A=1, B=0, C=0, D=0, E=0", output)

    def test_dosen_lihat_profil_dan_jadwal_mengajar_kosong(self):
        output = self._jalankan_skenario(
            [
                "1",          # Login
                "dosen1",
                "123",
                "1",          # Profil Dosen
                "2",          # Lihat Jadwal Mengajar
                "7",          # Logout
                "2",          # Keluar
            ]
        )
        self.assertIn("PROFIL DOSEN", output)
        self.assertIn("0412018801", output)
        self.assertIn("Pak Erryck", output)
        self.assertIn("Teknik Informatika", output)
        self.assertIn("JADWAL MENGAJAR", output)
        self.assertIn("Belum ada kelas yang diampu", output)

    def test_dosen_lihat_profil_dan_jadwal_mengajar_hanya_kelas_sendiri(self):
        storage = PenyimpananJSON(self.temp_dir.name)
        storage.simpan(
            "dosen.json",
            [
                {
                    "nidn": "0412018801",
                    "nama": "Pak Erryck",
                    "prodi": "Teknik Informatika",
                },
                {
                    "nidn": "0412018802",
                    "nama": "Bu Sari",
                    "prodi": "Sistem Informasi",
                },
            ],
        )
        storage.simpan(
            "mata_kuliah.json",
            [
                {"kode": "PBO101", "nama": "Object Oriented Programming 1", "sks": 3},
                {"kode": "IF202", "nama": "Basis Data", "sks": 4},
            ],
        )
        storage.simpan(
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
                    "kode_kelas": "IF202-B",
                    "kode_mk": "IF202",
                    "nidn_dosen": "0412018801",
                    "kapasitas": 25,
                    "hari": "",
                    "jam": "",
                    "ruangan": "",
                },
                {
                    "kode_kelas": "IF202-A",
                    "kode_mk": "IF202",
                    "nidn_dosen": "0412018802",
                    "kapasitas": 40,
                    "hari": "Selasa",
                    "jam": "10:00-12:30",
                    "ruangan": "Lab.02",
                },
            ],
        )
        storage.simpan(
            "krs.json",
            [
                {"nim": "2501001", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
            ],
        )

        output = self._jalankan_skenario(
            [
                "1",          # Login
                "dosen1",
                "123",
                "1",          # Profil Dosen
                "2",          # Lihat Jadwal Mengajar
                "7",          # Logout
                "2",          # Keluar
            ]
        )
        self.assertIn("PROFIL DOSEN", output)
        self.assertIn("Jumlah Kelas Diampu : 2", output)
        self.assertIn("Total SKS Mengajar  : 7", output)
        self.assertIn("JADWAL MENGAJAR", output)
        self.assertIn("PBO101-A", output)
        self.assertIn("Object Oriented Programming 1", output)
        self.assertIn("Senin", output)
        self.assertIn("08:00-10:30", output)
        self.assertIn("R.301", output)
        self.assertIn("1/30", output)
        self.assertIn("IF202-B", output)
        self.assertIn("0/25", output)
        # Kelas milik dosen lain tidak boleh tampil di jadwal dosen1
        self.assertNotIn("IF202-A", output)
        self.assertNotIn("Lab.02", output)

    def test_dosen_lihat_daftar_mahasiswa_kelas_diampu_dan_tolak_kelas_lain(self):
        storage = PenyimpananJSON(self.temp_dir.name)
        storage.simpan(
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
                    "prodi": "Sistem Informasi",
                    "angkatan": 2025,
                },
            ],
        )
        storage.simpan(
            "dosen.json",
            [
                {
                    "nidn": "0412018801",
                    "nama": "Pak Erryck",
                    "prodi": "Teknik Informatika",
                },
                {
                    "nidn": "0412018802",
                    "nama": "Bu Sari",
                    "prodi": "Sistem Informasi",
                },
            ],
        )
        storage.simpan(
            "mata_kuliah.json",
            [
                {"kode": "PBO101", "nama": "Object Oriented Programming 1", "sks": 3},
                {"kode": "IF202", "nama": "Basis Data", "sks": 3},
            ],
        )
        storage.simpan(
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
                    "nidn_dosen": "0412018802",
                    "kapasitas": 25,
                    "hari": "Selasa",
                    "jam": "09:00-11:30",
                    "ruangan": "Lab.02",
                },
            ],
        )
        storage.simpan(
            "krs.json",
            [
                {"nim": "2501001", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
                {"nim": "2501002", "kode_kelas": "IF202-A", "semester": "2026/2027 Ganjil"},
            ],
        )

        output = self._jalankan_skenario(
            [
                "1",          # Login
                "dosen1",
                "123",
                "3",          # Lihat Daftar Mahasiswa
                "PBO101-A",   # Kelas yang diampu
                "3",          # Lihat Daftar Mahasiswa
                "IF202-A",    # Kelas milik dosen lain -> harus ditolak
                "3",          # Lihat Daftar Mahasiswa
                "",           # Kosongkan untuk kembali
                "7",          # Logout
                "2",          # Keluar
            ]
        )
        self.assertIn("DAFTAR MAHASISWA PER KELAS", output)
        self.assertIn("Budi Santoso", output)
        self.assertIn("Peserta : 1/30", output)
        self.assertIn("Total mahasiswa : 1", output)
        self.assertNotIn("Citra Lestari", output)
        self.assertIn("bukan kelas yang Anda ampu", output)

    def test_dosen_lihat_daftar_mahasiswa_saat_belum_ada_kelas_dan_krs_kosong(self):
        output_tanpa_kelas = self._jalankan_skenario(
            [
                "1",
                "dosen1",
                "123",
                "3",          # Lihat Daftar Mahasiswa
                "7",          # Logout
                "2",          # Keluar
            ]
        )
        self.assertIn("Belum ada kelas yang diampu", output_tanpa_kelas)

        storage = PenyimpananJSON(self.temp_dir.name)
        storage.simpan(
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
                }
            ],
        )
        output_krs_kosong = self._jalankan_skenario(
            [
                "1",
                "dosen1",
                "123",
                "3",          # Lihat Daftar Mahasiswa
                "PBO101-A",
                "7",
                "2",
            ]
        )
        self.assertIn("data/krs.json belum tersedia", output_krs_kosong)
        self.assertIn("Total mahasiswa : 0", output_krs_kosong)

    def test_dosen_input_nilai_mahasiswa_dan_tolak_duplikat_atau_kelas_lain(self):
        storage = PenyimpananJSON(self.temp_dir.name)
        storage.simpan(
            "mahasiswa.json",
            [
                {
                    "nim": "2501001",
                    "nama": "Budi Santoso",
                    "prodi": "Teknik Informatika",
                    "angkatan": 2025,
                },
            ],
        )
        storage.simpan(
            "dosen.json",
            [
                {
                    "nidn": "0412018801",
                    "nama": "Pak Erryck",
                    "prodi": "Teknik Informatika",
                },
                {
                    "nidn": "0412018802",
                    "nama": "Bu Sari",
                    "prodi": "Sistem Informasi",
                },
            ],
        )
        storage.simpan(
            "mata_kuliah.json",
            [
                {"kode": "PBO101", "nama": "Object Oriented Programming 1", "sks": 3},
                {"kode": "IF202", "nama": "Basis Data", "sks": 3},
            ],
        )
        storage.simpan(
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
                    "nidn_dosen": "0412018802",
                    "kapasitas": 25,
                    "hari": "Selasa",
                    "jam": "09:00-11:30",
                    "ruangan": "Lab.02",
                },
            ],
        )
        storage.simpan(
            "krs.json",
            [
                {"nim": "2501001", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
            ],
        )

        output = self._jalankan_skenario(
            [
                "1",          # Login
                "dosen1",
                "123",
                # Coba akses kelas dosen lain
                "4",          # Input Nilai Mahasiswa
                "IF202-A",
                # Input nilai valid untuk Budi di PBO101-A (dengan input invalid dulu)
                "4",          # Input Nilai Mahasiswa
                "PBO101-A",
                "2501001",
                "abc",        # Invalid kehadiran
                "100",        # Kehadiran (10)
                "90",         # Tugas (18)
                "150",        # Di luar rentang UTS
                "80",         # UTS (24)
                "90",         # UAS (36) -> NA = 88.00 (A)
                # Coba input ulang untuk NIM yang sama -> harus ditolak sebagai duplikat
                "4",
                "PBO101-A",
                "2501001",
                "7",          # Logout
                # Login sebagai Admin dan cek rekap nilai muncul di Laporan Akademik
                "1",
                "admin1",
                "123",
                "7",          # Laporan Akademik
                "4",          # Rekap KRS dan Nilai
                "5",
                "8",
                "2",          # Keluar
            ]
        )
        self.assertIn("bukan kelas yang Anda ampu", output)
        self.assertIn("harus berupa angka", output)
        self.assertIn("Nilai maksimal adalah 100", output)
        self.assertIn("berhasil disimpan", output)
        self.assertIn("NA: 88.00 (Huruf: A)", output)
        self.assertIn("sudah ada", output)
        self.assertIn("A=1, B=0, C=0, D=0, E=0", output)

    def test_dosen_ubah_nilai_mahasiswa_dan_sinkron_dengan_laporan(self):
        storage = PenyimpananJSON(self.temp_dir.name)
        storage.simpan(
            "mahasiswa.json",
            [
                {
                    "nim": "2501001",
                    "nama": "Budi Santoso",
                    "prodi": "Teknik Informatika",
                    "angkatan": 2025,
                },
            ],
        )
        storage.simpan(
            "dosen.json",
            [
                {
                    "nidn": "0412018801",
                    "nama": "Pak Erryck",
                    "prodi": "Teknik Informatika",
                },
                {
                    "nidn": "0412018802",
                    "nama": "Bu Sari",
                    "prodi": "Sistem Informasi",
                },
            ],
        )
        storage.simpan(
            "mata_kuliah.json",
            [
                {"kode": "PBO101", "nama": "Object Oriented Programming 1", "sks": 3},
                {"kode": "IF202", "nama": "Basis Data", "sks": 3},
            ],
        )
        storage.simpan(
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
                    "nidn_dosen": "0412018802",
                    "kapasitas": 25,
                    "hari": "Selasa",
                    "jam": "09:00-11:30",
                    "ruangan": "Lab.02",
                },
            ],
        )
        storage.simpan(
            "krs.json",
            [
                {"nim": "2501001", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
            ],
        )
        storage.simpan(
            "nilai.json",
            [
                {
                    "nim": "2501001",
                    "kode_kelas": "PBO101-A",
                    "kode_mk": "PBO101",
                    "kehadiran": 60,
                    "tugas": 60,
                    "uts": 60,
                    "uas": 60,
                    "nilai_akhir": 60.0,
                    "nilai_huruf": "C",
                }
            ],
        )

        output = self._jalankan_skenario(
            [
                "1",          # Login
                "dosen1",
                "123",
                # Coba ubah nilai kelas dosen lain
                "5",          # Ubah Nilai Mahasiswa
                "IF202-A",
                # Ubah nilai valid untuk Budi di PBO101-A (biarkan K & T tetap, ubah UTS & UAS)
                "5",
                "PBO101-A",
                "2501001",
                "",           # K tetap (60)
                "",           # T tetap (60)
                "abc",        # Invalid UTS
                "80",         # UTS baru (24)
                "120",        # Di luar rentang UAS
                "92,5",       # UAS baru (37) -> NA = 79.00 (B)
                "7",          # Logout
                # Login sebagai Admin dan cek laporan akademik terupdate
                "1",
                "admin1",
                "123",
                "7",          # Laporan Akademik
                "4",          # Rekap KRS dan Nilai
                "5",
                "8",
                "2",          # Keluar
            ]
        )
        self.assertIn("UBAH NILAI MAHASISWA", output)
        self.assertIn("bukan kelas yang Anda ampu", output)
        self.assertIn("harus berupa angka", output)
        self.assertIn("Nilai maksimal adalah 100", output)
        self.assertIn("berhasil diperbarui", output)
        self.assertIn("NA: 79.00 (Huruf: B)", output)
        self.assertIn("A=0, B=1, C=0, D=0, E=0", output)

    def test_dosen_rekap_nilai_kelas_diampu_dan_tolak_kelas_lain(self):
        storage = PenyimpananJSON(self.temp_dir.name)
        storage.simpan(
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
                    "prodi": "Sistem Informasi",
                    "angkatan": 2025,
                },
            ],
        )
        storage.simpan(
            "dosen.json",
            [
                {
                    "nidn": "0412018801",
                    "nama": "Pak Erryck",
                    "prodi": "Teknik Informatika",
                },
                {
                    "nidn": "0412018802",
                    "nama": "Bu Sari",
                    "prodi": "Sistem Informasi",
                },
            ],
        )
        storage.simpan(
            "mata_kuliah.json",
            [
                {"kode": "PBO101", "nama": "Object Oriented Programming 1", "sks": 3},
                {"kode": "IF202", "nama": "Basis Data", "sks": 3},
            ],
        )
        storage.simpan(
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
                    "nidn_dosen": "0412018802",
                    "kapasitas": 25,
                    "hari": "Selasa",
                    "jam": "09:00-11:30",
                    "ruangan": "Lab.02",
                },
            ],
        )
        storage.simpan(
            "krs.json",
            [
                {"nim": "2501001", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
                {"nim": "2501002", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
            ],
        )
        storage.simpan(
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
                }
            ],
        )

        output = self._jalankan_skenario(
            [
                "1",          # Login
                "dosen1",
                "123",
                # Coba akses rekap kelas dosen lain
                "6",          # Rekap Nilai Perkuliahan
                "IF202-A",
                # Lihat rekap kelas sendiri
                "6",
                "PBO101-A",
                # Kosongkan untuk kembali
                "6",
                "",
                "7",          # Logout
                "2",          # Keluar
            ]
        )
        self.assertIn("REKAP NILAI PERKULIAHAN", output)
        self.assertIn("bukan kelas yang Anda ampu", output)
        self.assertIn("Budi Santoso", output)
        self.assertIn("Citra Lestari", output)
        self.assertIn("Sudah Dinilai : 1 (Belum Dinilai: 1)", output)
        self.assertIn("88.00", output)
        self.assertIn("Rata-rata Nilai Akhir : 88.00", output)
        self.assertIn("Tertinggi / Terendah  : 88.00 / 88.00", output)
        self.assertIn("A=1, B=0, C=0, D=0, E=0", output)

    def test_mahasiswa_lihat_profil_dan_mata_kuliah_serta_kelas_tersedia(self):
        storage = PenyimpananJSON(self.temp_dir.name)
        storage.simpan(
            "mata_kuliah.json",
            [
                {"kode": "PBO101", "nama": "Object Oriented Programming 1", "sks": 3},
                {"kode": "IF202", "nama": "Basis Data", "sks": 3},
                {"kode": "IF203", "nama": "Algoritma dan Struktur Data", "sks": 3},
            ],
        )
        storage.simpan(
            "kelas_kuliah.json",
            [
                {
                    "kode_kelas": "PBO101-A",
                    "kode_mk": "PBO101",
                    "nidn_dosen": "0412018801",
                    "kapasitas": 30,
                    "hari": "Senin",
                    "jam": "08:00-10:30",
                    "ruangan": "R.302",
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
        storage.simpan(
            "krs.json",
            [
                {"nim": "2501001", "kode_kelas": "PBO101-A", "semester": "2026/2027 Ganjil"},
            ],
        )

        output = self._jalankan_skenario(
            [
                "1",          # Login
                "mhs1",
                "123",
                "1",          # Profil Mahasiswa
                "2",          # Lihat Mata Kuliah
                "8",          # Logout
                "2",          # Keluar
            ]
        )
        self.assertIn("MENU MAHASISWA", output)
        self.assertNotIn("Kelola Data Mahasiswa", output)
        self.assertNotIn("Input Nilai Mahasiswa", output)
        self.assertIn("PROFIL MAHASISWA", output)
        self.assertIn("2501001", output)
        self.assertIn("Budi Santoso", output)
        self.assertIn("Teknik Informatika", output)
        self.assertIn("2025", output)
        self.assertIn("Jumlah Kelas Diambil: 1", output)
        self.assertIn("Total SKS Diambil   : 3", output)
        self.assertIn("DAFTAR MATA KULIAH & KELAS TERSEDIA", output)
        self.assertIn("PBO101-A", output)
        self.assertIn("Object Oriented Programming 1", output)
        self.assertIn("Pak Erryck", output)
        self.assertIn("Senin, 08:00-10:30 (R.302)", output)
        self.assertIn("Sudah Diambil", output)
        self.assertIn("IF202-A", output)
        self.assertIn("Tersedia", output)
        self.assertIn("1 mata kuliah yang belum memiliki kelas perkuliahan", output)
        self.assertIn("1 kelas yang jadwalnya belum diatur", output)
        self.assertIn("Logout berhasil", output)

    def test_mahasiswa_lihat_mata_kuliah_aman_saat_kosong(self):
        storage = PenyimpananJSON(self.temp_dir.name)
        storage.simpan("mata_kuliah.json", [])
        storage.simpan("kelas_kuliah.json", [])

        output = self._jalankan_skenario(
            [
                "1",          # Login
                "mhs1",
                "123",
                "1",          # Profil Mahasiswa
                "2",          # Lihat Mata Kuliah
                "8",          # Logout
                "2",          # Keluar
            ]
        )
        self.assertIn("Jumlah Kelas Diambil: 0", output)
        self.assertIn("Total SKS Diambil   : 0", output)
        self.assertIn("Belum ada data mata kuliah yang tersedia", output)
        self.assertIn("Belum ada kelas perkuliahan yang dibuka oleh Admin", output)

    def test_mahasiswa_pengisian_krs_terhubung_dengan_admin_dan_dosen(self):
        storage = PenyimpananJSON(self.temp_dir.name)
        storage.simpan(
            "mata_kuliah.json",
            [
                {"kode": "PBO101", "nama": "Object Oriented Programming 1", "sks": 3},
                {"kode": "IF202", "nama": "Basis Data", "sks": 3},
            ],
        )
        storage.simpan(
            "kelas_kuliah.json",
            [
                {
                    "kode_kelas": "PBO101-A",
                    "kode_mk": "PBO101",
                    "nidn_dosen": "0412018801",
                    "kapasitas": 30,
                    "hari": "Senin",
                    "jam": "08:00-10:30",
                    "ruangan": "R.302",
                },
                {
                    "kode_kelas": "IF202-A",
                    "kode_mk": "IF202",
                    "nidn_dosen": "0412018801",
                    "kapasitas": 25,
                    "hari": "Senin",
                    "jam": "09:00-11:30",
                    "ruangan": "Lab.01",
                },
            ],
        )

        output = self._jalankan_skenario(
            [
                # Mahasiswa login dan mengisi KRS
                "1",          # Login
                "mhs1",
                "123",
                "3",          # Pengisian KRS
                "1",          # Ambil Mata Kuliah / Kelas
                "PBO101-A",
                "",           # Semester default
                "y",          # Konfirmasi ambil
                # Coba ambil kelas duplikat
                "1",
                "PBO101-A",
                # Coba ambil kelas yang jadwalnya bentrok
                "1",
                "IF202-A",
                # Lihat KRS sementara
                "3",
                "4",          # Kembali ke Menu Mahasiswa
                "8",          # Logout
                # Dosen login dan cek daftar mahasiswa pada PBO101-A
                "1",          # Login
                "dosen1",
                "123",
                "3",          # Lihat Daftar Mahasiswa
                "PBO101-A",
                "7",          # Logout
                # Admin login dan cek KRS mahasiswa
                "1",          # Login
                "admin1",
                "123",
                "6",          # Lihat Data KRS Mahasiswa
                "4",          # Detail KRS per NIM
                "2501001",
                "5",          # Kembali
                "8",          # Logout
                "2",          # Keluar
            ]
        )

        self.assertIn("PENGISIAN KRS", output)
        self.assertIn("berhasil diambil", output)
        self.assertIn("sudah Anda ambil sebelumnya", output)
        self.assertIn("Jadwal bentrok dengan kelas 'PBO101-A'", output)
        self.assertIn("KRS SEMENTARA SAYA", output)
        self.assertIn("Total kelas : 1 | Total SKS : 3/24", output)
        self.assertIn("Total mahasiswa : 1", output)
        self.assertIn("Budi Santoso", output)
        self.assertIn("Total SKS : 3", output)

        krs_data = storage.baca("krs.json", default=[])
        self.assertEqual(len(krs_data), 1)
        self.assertEqual(krs_data[0]["kode_kelas"], "PBO101-A")

    def test_mahasiswa_batalkan_kelas_krs_dan_aman_saat_kelas_kosong(self):
        storage = PenyimpananJSON(self.temp_dir.name)
        storage.simpan("mata_kuliah.json", [])
        storage.simpan("kelas_kuliah.json", [])

        output_kosong = self._jalankan_skenario(
            [
                "1",
                "mhs1",
                "123",
                "3",          # Pengisian KRS
                "1",          # Ambil saat kelas kosong
                "2",          # Batalkan saat KRS kosong
                "4",          # Kembali
                "8",          # Logout
                "2",          # Keluar
            ]
        )
        self.assertIn("Belum ada kelas perkuliahan yang dibuka oleh Admin", output_kosong)
        self.assertIn("Belum ada kelas yang diambil pada KRS", output_kosong)

        storage.simpan(
            "mata_kuliah.json",
            [{"kode": "PBO101", "nama": "Object Oriented Programming 1", "sks": 3}],
        )
        storage.simpan(
            "kelas_kuliah.json",
            [
                {
                    "kode_kelas": "PBO101-A",
                    "kode_mk": "PBO101",
                    "nidn_dosen": "0412018801",
                    "kapasitas": 30,
                    "hari": "Senin",
                    "jam": "08:00-10:30",
                    "ruangan": "R.302",
                }
            ],
        )
        storage.simpan(
            "krs.json",
            [{"nim": "2501001", "kode_kelas": "PBO101-A", "kode_mk": "PBO101"}],
        )

        output_batal = self._jalankan_skenario(
            [
                "1",
                "mhs1",
                "123",
                "3",          # Pengisian KRS
                "2",          # Batalkan kelas
                "PBO101-A",
                "y",
                "4",
                "8",
                "2",
            ]
        )
        self.assertIn("berhasil dibatalkan dari KRS", output_batal)
        self.assertEqual(storage.baca("krs.json", default=[]), [])

    def test_mahasiswa_lihat_krs_jadwal_dan_nilai_dengan_data_terisi(self):
        storage = PenyimpananJSON(self.temp_dir.name)
        storage.simpan(
            "mata_kuliah.json",
            [
                {"kode": "PBO101", "nama": "Object Oriented Programming 1", "sks": 3},
                {"kode": "IF202", "nama": "Basis Data", "sks": 3},
            ],
        )
        storage.simpan(
            "kelas_kuliah.json",
            [
                {
                    "kode_kelas": "PBO101-A",
                    "kode_mk": "PBO101",
                    "nidn_dosen": "0412018801",
                    "kapasitas": 30,
                    "hari": "Rabu",
                    "jam": "10:30-13:00",
                    "ruangan": "R.302",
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
        storage.simpan(
            "krs.json",
            [
                {"nim": "2501001", "kode_kelas": "PBO101-A", "kode_mk": "PBO101", "semester": "2026/2027 Ganjil"},
                {"nim": "2501001", "kode_kelas": "IF202-A", "kode_mk": "IF202", "semester": "2026/2027 Ganjil"},
            ],
        )
        storage.simpan(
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
                }
            ],
        )

        output = self._jalankan_skenario(
            [
                "1",
                "mhs1",
                "123",
                "4",          # Lihat KRS Saya
                "5",          # Jadwal Perkuliahan
                "6",          # Lihat Nilai
                "8",          # Logout
                "2",          # Keluar
            ]
        )
        # Menu 4: Lihat KRS Saya
        self.assertIn("KRS SAYA", output)
        self.assertIn("Total kelas : 2 | Total SKS : 6/24", output)
        # Menu 5: Jadwal Perkuliahan
        self.assertIn("JADWAL PERKULIAHAN SAYA", output)
        self.assertIn("Rabu", output)
        self.assertIn("10:30-13:00", output)
        self.assertIn("Total kelas : 2 (1 terjadwal) | Total SKS : 6", output)
        self.assertIn("1 kelas pada KRS yang jadwalnya belum diatur", output)
        # Menu 6: Lihat Nilai
        self.assertIn("NILAI MATA KULIAH SAYA", output)
        self.assertIn("88.00", output)
        self.assertIn("Sudah Dinilai", output)
        self.assertIn("Belum Dinilai", output)
        self.assertIn("Total mata kuliah : 2 | Sudah dinilai : 1 | Belum dinilai : 1", output)
        self.assertIn("Rata-rata Nilai Akhir : 88.00", output)

    def test_mahasiswa_lihat_krs_jadwal_nilai_aman_saat_kosong(self):
        storage = PenyimpananJSON(self.temp_dir.name)
        storage.simpan("mata_kuliah.json", [])
        storage.simpan("kelas_kuliah.json", [])

        output = self._jalankan_skenario(
            [
                "1",
                "mhs1",
                "123",
                "4",
                "5",
                "6",
                "8",
                "2",
            ]
        )
        self.assertIn("data/krs.json belum tersedia", output)
        self.assertIn("Total kelas : 0 | Total SKS : 0/24", output)
        self.assertIn("Total kelas : 0 (0 terjadwal) | Total SKS : 0", output)
        self.assertIn("Belum ada data KRS maupun nilai", output)

    def test_mahasiswa_transkrip_nilai_dan_ipk(self):
        storage = PenyimpananJSON(self.temp_dir.name)
        storage.simpan(
            "mata_kuliah.json",
            [
                {"kode": "PBO101", "nama": "Object Oriented Programming 1", "sks": 3},
                {"kode": "IF202", "nama": "Basis Data", "sks": 3},
            ],
        )
        storage.simpan(
            "kelas_kuliah.json",
            [
                {
                    "kode_kelas": "PBO101-A",
                    "kode_mk": "PBO101",
                    "nidn_dosen": "0412018801",
                    "kapasitas": 30,
                    "hari": "Senin",
                    "jam": "08:00-10:30",
                    "ruangan": "R.302",
                },
                {
                    "kode_kelas": "IF202-A",
                    "kode_mk": "IF202",
                    "nidn_dosen": "0412018801",
                    "kapasitas": 25,
                    "hari": "Selasa",
                    "jam": "08:00-10:30",
                    "ruangan": "Lab.01",
                },
            ],
        )
        storage.simpan(
            "krs.json",
            [
                {"nim": "2501001", "kode_kelas": "PBO101-A", "kode_mk": "PBO101"},
                {"nim": "2501001", "kode_kelas": "IF202-A", "kode_mk": "IF202"},
            ],
        )
        storage.simpan(
            "nilai.json",
            [
                {
                    "nim": "2501001",
                    "kode_kelas": "PBO101-A",
                    "kode_mk": "PBO101",
                    "kehadiran": 100,
                    "tugas": 90,
                    "uts": 80,
                    "uas": 90,  # A (4.0) * 3 = 12.00
                },
                {
                    "nim": "2501001",
                    "kode_kelas": "IF202-A",
                    "kode_mk": "IF202",
                    "kehadiran": 80,
                    "tugas": 80,
                    "uts": 70,
                    "uas": 70,  # B (3.0) * 3 = 9.00
                },
            ],
        )

        output = self._jalankan_skenario(
            [
                "1",
                "mhs1",
                "123",
                "7",          # Transkrip Nilai
                "8",          # Logout
                "2",          # Keluar
            ]
        )
        self.assertIn("TRANSKRIP NILAI & IPK", output)
        self.assertIn("Budi Santoso", output)
        self.assertIn("Total SKS Diambil : 6 | Total SKS Dinilai : 6", output)
        self.assertIn("Total Mutu (SKS x Bobot) : 21.00", output)
        self.assertIn("IPK               : 3.50 / 4.00", output)
        self.assertIn("A=1, B=1, C=0, D=0, E=0", output)
        self.assertIn("Keterangan Bobot  : A=4.0, B=3.0, C=2.0, D=1.0, E=0.0", output)

    def test_mahasiswa_transkrip_aman_saat_kosong(self):
        storage = PenyimpananJSON(self.temp_dir.name)
        storage.simpan("mata_kuliah.json", [])
        storage.simpan("kelas_kuliah.json", [])

        output = self._jalankan_skenario(
            [
                "1",
                "mhs1",
                "123",
                "7",
                "8",
                "2",
            ]
        )
        self.assertIn("TRANSKRIP NILAI & IPK", output)
        self.assertIn("Belum ada data KRS maupun nilai", output)
        self.assertIn("IPK               : - (belum ada mata kuliah yang dinilai)", output)


if __name__ == "__main__":
    unittest.main()
