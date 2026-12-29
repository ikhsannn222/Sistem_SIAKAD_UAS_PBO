from models.pengguna import Admin, Dosen, Mahasiswa
from services.auth_service import login
from services.dosen_portal_service import DosenPortalService
from services.dosen_service import DosenService
from services.kelas_kuliah_service import KelasKuliahService
from services.krs_service import KRSService
from services.laporan_service import LaporanService
from services.mahasiswa_portal_service import MahasiswaPortalService
from services.mahasiswa_service import MahasiswaService
from services.mata_kuliah_service import MataKuliahService
from services.nilai_service import NilaiService
from storage.penyimpanan_json import PenyimpananJSON
from utils.cli_helper import (
    input_angka,
    input_angka_opsional,
    input_desimal,
    input_desimal_opsional,
    input_pilihan_menu,
    input_teks_opsional,
    input_teks_wajib,
    konfirmasi,
    tampilkan_header,
    tampilkan_menu,
    tampilkan_tabel,
)


class SIAKAD:
    """Mengelola alur utama sistem Mini SIAKAD berbasis CLI."""

    def __init__(self, data_dir="data", input_fn=input):
        self.storage = PenyimpananJSON(data_dir)
        self.storage.pastikan_file_ada("users.json", default=[])
        self.storage.pastikan_file_ada("mahasiswa.json", default=[])
        self.storage.pastikan_file_ada("dosen.json", default=[])
        self.storage.pastikan_file_ada("mata_kuliah.json", default=[])
        self.storage.pastikan_file_ada("kelas_kuliah.json", default=[])
        self.mahasiswa_service = MahasiswaService(self.storage)
        self.dosen_service = DosenService(self.storage)
        self.mata_kuliah_service = MataKuliahService(self.storage)
        self.kelas_kuliah_service = KelasKuliahService(
            self.storage,
            mata_kuliah_service=self.mata_kuliah_service,
            dosen_service=self.dosen_service,
        )
        self.pengguna_aktif = None
        self.laporan_service = LaporanService(
            self.storage,
            mahasiswa_service=self.mahasiswa_service,
            dosen_service=self.dosen_service,
            mata_kuliah_service=self.mata_kuliah_service,
            kelas_kuliah_service=self.kelas_kuliah_service,
        )
        self.dosen_portal_service = DosenPortalService(
            self.storage,
            dosen_service=self.dosen_service,
            mata_kuliah_service=self.mata_kuliah_service,
            kelas_kuliah_service=self.kelas_kuliah_service,
            laporan_service=self.laporan_service,
        )
        self.nilai_service = NilaiService(
            self.storage,
            kelas_kuliah_service=self.kelas_kuliah_service,
            laporan_service=self.laporan_service,
        )
        self.mahasiswa_portal_service = MahasiswaPortalService(
            self.storage,
            mahasiswa_service=self.mahasiswa_service,
            dosen_service=self.dosen_service,
            mata_kuliah_service=self.mata_kuliah_service,
            kelas_kuliah_service=self.kelas_kuliah_service,
            laporan_service=self.laporan_service,
        )
        self.krs_service = KRSService(
            self.storage,
            mahasiswa_service=self.mahasiswa_service,
            mata_kuliah_service=self.mata_kuliah_service,
            kelas_kuliah_service=self.kelas_kuliah_service,
        )
        self.input_fn = input_fn

    def _path_users(self):
        return str(self.storage._resolve_path("users.json"))

    def jalankan(self):
        try:
            while True:
                tampilkan_menu(
                    "MINI SIAKAD - UNIVERSITAS TEKNOLOGI BANDUNG",
                    ["Login", "Keluar"],
                )
                pilihan = input_pilihan_menu(2, input_fn=self.input_fn)
                if pilihan == 1:
                    if self._proses_login():
                        self._loop_menu_role()
                elif pilihan == 2:
                    print("\nTerima kasih telah menggunakan Mini SIAKAD.")
                    break
        except (KeyboardInterrupt, EOFError):
            print("\n\nProgram dihentikan dengan aman. Sampai jumpa!")

    def _proses_login(self):
        tampilkan_header("LOGIN PENGGUNA")
        username = str(self.input_fn("Username : ")).strip()
        password = str(self.input_fn("Password : ")).strip()

        pengguna, pesan = login(username, password, path_file=self._path_users())
        if pengguna is None:
            print(f"\n[!] Login ditolak: {pesan}")
            return False

        if isinstance(pengguna, Mahasiswa):
            data_mhs = self.mahasiswa_service.cari_by_nim(pengguna.nim)
            if data_mhs is not None:
                pengguna.nama = data_mhs.nama
                pengguna.prodi = data_mhs.prodi
                pengguna.angkatan = data_mhs.angkatan
        elif isinstance(pengguna, Dosen):
            data_dosen = self.dosen_service.cari_by_nidn(pengguna.nidn)
            if data_dosen is not None:
                pengguna.nama = data_dosen.nama
                pengguna.prodi = data_dosen.prodi

        self.pengguna_aktif = pengguna
        print(f"\n[+] {pesan} Selamat datang, {pengguna.nama}!")
        return True

    def _logout_pengguna(self):
        if self.pengguna_aktif is not None:
            nama = self.pengguna_aktif.nama
            self.pengguna_aktif.logout()
            self.pengguna_aktif = None
            print(f"\n[+] Logout berhasil. Sampai jumpa, {nama}!")

    def _loop_menu_role(self):
        while self.pengguna_aktif is not None and self.pengguna_aktif.is_logged_in:
            print()
            self.pengguna_aktif.tampilkan_menu()
            jumlah_menu = len(self.pengguna_aktif.daftar_menu())
            pilihan = input_pilihan_menu(jumlah_menu, input_fn=self.input_fn)

            if isinstance(self.pengguna_aktif, Admin):
                self._tangani_menu_admin(pilihan)
            elif isinstance(self.pengguna_aktif, Dosen):
                self._tangani_menu_dosen(pilihan)
            elif isinstance(self.pengguna_aktif, Mahasiswa):
                self._tangani_menu_mahasiswa(pilihan)
            else:
                print("[!] Role pengguna tidak dikenali. Logout otomatis.")
                self._logout_pengguna()

    # ------------------------------------------------------------------
    # MENU ADMIN (Tahap 2)
    # ------------------------------------------------------------------
    def _tangani_menu_admin(self, pilihan):
        if pilihan == 1:
            self._menu_crud_mahasiswa()
        elif pilihan == 2:
            self._menu_crud_dosen()
        elif pilihan == 3:
            self._menu_crud_mata_kuliah()
        elif pilihan == 4:
            self._menu_crud_kelas()
        elif pilihan == 5:
            self._menu_kelola_jadwal()
        elif pilihan == 6:
            self._menu_lihat_krs_mahasiswa()
        elif pilihan == 7:
            self._menu_laporan_akademik()
        elif pilihan == 8:
            self._logout_pengguna()

    def _menu_crud_mahasiswa(self):
        while True:
            tampilkan_menu(
                "KELOLA DATA MAHASISWA (ADMIN)",
                [
                    "Tampilkan Daftar Mahasiswa",
                    "Tambah Mahasiswa",
                    "Ubah Data Mahasiswa",
                    "Hapus Mahasiswa",
                    "Kembali ke Menu Admin",
                ],
            )
            pilihan = input_pilihan_menu(5, input_fn=self.input_fn)
            if pilihan == 1:
                self._tampilkan_daftar_mahasiswa()
            elif pilihan == 2:
                self._tambah_mahasiswa()
            elif pilihan == 3:
                self._ubah_mahasiswa()
            elif pilihan == 4:
                self._hapus_mahasiswa()
            elif pilihan == 5:
                break

    def _tampilkan_daftar_mahasiswa(self):
        tampilkan_header("DAFTAR MAHASISWA")
        daftar = self.mahasiswa_service.semua()
        baris = [
            [idx, mhs.nim, mhs.nama, mhs.prodi, mhs.angkatan]
            for idx, mhs in enumerate(daftar, start=1)
        ]
        tampilkan_tabel(["No", "NIM", "Nama", "Prodi", "Angkatan"], baris)

    def _tambah_mahasiswa(self):
        tampilkan_header("TAMBAH DATA MAHASISWA")
        nim = input_teks_wajib("NIM              : ", input_fn=self.input_fn)
        nama = input_teks_wajib("Nama Lengkap     : ", input_fn=self.input_fn)
        prodi = input_teks_wajib("Program Studi    : ", input_fn=self.input_fn)
        angkatan = input_angka(
            "Angkatan (tahun) : ",
            min_val=MahasiswaService.TAHUN_MIN,
            max_val=MahasiswaService.TAHUN_MAX,
            input_fn=self.input_fn,
        )
        username = input_teks_opsional(
            f"Username login [kosong = {nim}]: ",
            default=nim,
            input_fn=self.input_fn,
        )
        password = input_teks_opsional(
            f"Password login [kosong = {MahasiswaService.PASSWORD_DEFAULT}]: ",
            default=MahasiswaService.PASSWORD_DEFAULT,
            input_fn=self.input_fn,
        )

        ok, pesan = self.mahasiswa_service.tambah(
            nim=nim,
            nama=nama,
            prodi=prodi,
            angkatan=angkatan,
            username=username,
            password=password,
        )
        prefix = "[+]" if ok else "[!]"
        print(f"\n{prefix} {pesan}")

    def _ubah_mahasiswa(self):
        tampilkan_header("UBAH DATA MAHASISWA")
        nim = input_teks_wajib("Masukkan NIM mahasiswa yang ingin diubah: ", input_fn=self.input_fn)
        mhs = self.mahasiswa_service.cari_by_nim(nim)
        if mhs is None:
            print(f"\n[!] Mahasiswa dengan NIM '{nim}' tidak ditemukan.")
            return

        print("\nData saat ini (kosongkan jika tidak ingin mengubah):")
        print(f"  NIM      : {mhs.nim}")
        print(f"  Nama     : {mhs.nama}")
        print(f"  Prodi    : {mhs.prodi}")
        print(f"  Angkatan : {mhs.angkatan}\n")

        nama_baru = input_teks_opsional(f"Nama baru [{mhs.nama}]       : ", default=mhs.nama, input_fn=self.input_fn)
        prodi_baru = input_teks_opsional(f"Prodi baru [{mhs.prodi}]     : ", default=mhs.prodi, input_fn=self.input_fn)
        angkatan_baru = input_angka_opsional(
            f"Angkatan baru [{mhs.angkatan}]: ",
            default=mhs.angkatan,
            min_val=MahasiswaService.TAHUN_MIN,
            max_val=MahasiswaService.TAHUN_MAX,
            input_fn=self.input_fn,
        )

        ok, pesan = self.mahasiswa_service.ubah(
            nim=mhs.nim,
            nama=nama_baru,
            prodi=prodi_baru,
            angkatan=angkatan_baru,
        )
        prefix = "[+]" if ok else "[!]"
        print(f"\n{prefix} {pesan}")

    def _hapus_mahasiswa(self):
        tampilkan_header("HAPUS DATA MAHASISWA")
        nim = input_teks_wajib("Masukkan NIM mahasiswa yang ingin dihapus: ", input_fn=self.input_fn)
        mhs = self.mahasiswa_service.cari_by_nim(nim)
        if mhs is None:
            print(f"\n[!] Mahasiswa dengan NIM '{nim}' tidak ditemukan.")
            return

        print("\nData mahasiswa yang akan dihapus:")
        print(f"  NIM      : {mhs.nim}")
        print(f"  Nama     : {mhs.nama}")
        print(f"  Prodi    : {mhs.prodi}")
        print(f"  Angkatan : {mhs.angkatan}")

        if not konfirmasi("Yakin ingin menghapus mahasiswa ini beserta akun loginnya?", input_fn=self.input_fn):
            print("\n[i] Penghapusan dibatalkan.")
            return

        ok, pesan = self.mahasiswa_service.hapus(mhs.nim)
        prefix = "[+]" if ok else "[!]"
        print(f"\n{prefix} {pesan}")

    def _menu_crud_dosen(self):
        while True:
            tampilkan_menu(
                "KELOLA DATA DOSEN (ADMIN)",
                [
                    "Tampilkan Daftar Dosen",
                    "Tambah Dosen",
                    "Ubah Data Dosen",
                    "Hapus Dosen",
                    "Kembali ke Menu Admin",
                ],
            )
            pilihan = input_pilihan_menu(5, input_fn=self.input_fn)
            if pilihan == 1:
                self._tampilkan_daftar_dosen()
            elif pilihan == 2:
                self._tambah_dosen()
            elif pilihan == 3:
                self._ubah_dosen()
            elif pilihan == 4:
                self._hapus_dosen()
            elif pilihan == 5:
                break

    def _tampilkan_daftar_dosen(self):
        tampilkan_header("DAFTAR DOSEN")
        daftar = self.dosen_service.semua()
        baris = [
            [idx, dosen.nidn, dosen.nama, dosen.prodi]
            for idx, dosen in enumerate(daftar, start=1)
        ]
        tampilkan_tabel(["No", "NIDN", "Nama", "Program Studi"], baris)

    def _tambah_dosen(self):
        tampilkan_header("TAMBAH DATA DOSEN")
        nidn = input_teks_wajib("NIDN             : ", input_fn=self.input_fn)
        nama = input_teks_wajib("Nama Lengkap     : ", input_fn=self.input_fn)
        prodi = input_teks_wajib("Program Studi    : ", input_fn=self.input_fn)
        username = input_teks_opsional(
            f"Username login [kosong = {nidn}]: ",
            default=nidn,
            input_fn=self.input_fn,
        )
        password = input_teks_opsional(
            f"Password login [kosong = {DosenService.PASSWORD_DEFAULT}]: ",
            default=DosenService.PASSWORD_DEFAULT,
            input_fn=self.input_fn,
        )

        ok, pesan = self.dosen_service.tambah(
            nidn=nidn,
            nama=nama,
            prodi=prodi,
            username=username,
            password=password,
        )
        prefix = "[+]" if ok else "[!]"
        print(f"\n{prefix} {pesan}")

    def _ubah_dosen(self):
        tampilkan_header("UBAH DATA DOSEN")
        nidn = input_teks_wajib("Masukkan NIDN dosen yang ingin diubah: ", input_fn=self.input_fn)
        dosen = self.dosen_service.cari_by_nidn(nidn)
        if dosen is None:
            print(f"\n[!] Dosen dengan NIDN '{nidn}' tidak ditemukan.")
            return

        print("\nData saat ini (kosongkan jika tidak ingin mengubah):")
        print(f"  NIDN          : {dosen.nidn}")
        print(f"  Nama          : {dosen.nama}")
        print(f"  Program Studi : {dosen.prodi}\n")

        nama_baru = input_teks_opsional(
            f"Nama baru [{dosen.nama}]          : ",
            default=dosen.nama,
            input_fn=self.input_fn,
        )
        prodi_baru = input_teks_opsional(
            f"Program studi baru [{dosen.prodi}]: ",
            default=dosen.prodi,
            input_fn=self.input_fn,
        )

        ok, pesan = self.dosen_service.ubah(
            nidn=dosen.nidn,
            nama=nama_baru,
            prodi=prodi_baru,
        )
        prefix = "[+]" if ok else "[!]"
        print(f"\n{prefix} {pesan}")

    def _hapus_dosen(self):
        tampilkan_header("HAPUS DATA DOSEN")
        nidn = input_teks_wajib("Masukkan NIDN dosen yang ingin dihapus: ", input_fn=self.input_fn)
        dosen = self.dosen_service.cari_by_nidn(nidn)
        if dosen is None:
            print(f"\n[!] Dosen dengan NIDN '{nidn}' tidak ditemukan.")
            return

        print("\nData dosen yang akan dihapus:")
        print(f"  NIDN          : {dosen.nidn}")
        print(f"  Nama          : {dosen.nama}")
        print(f"  Program Studi : {dosen.prodi}")

        if not konfirmasi("Yakin ingin menghapus dosen ini beserta akun loginnya?", input_fn=self.input_fn):
            print("\n[i] Penghapusan dibatalkan.")
            return

        ok, pesan = self.dosen_service.hapus(dosen.nidn)
        prefix = "[+]" if ok else "[!]"
        print(f"\n{prefix} {pesan}")

    def _menu_crud_mata_kuliah(self):
        while True:
            tampilkan_menu(
                "KELOLA MATA KULIAH (ADMIN)",
                [
                    "Tampilkan Daftar Mata Kuliah",
                    "Tambah Mata Kuliah",
                    "Ubah Data Mata Kuliah",
                    "Hapus Mata Kuliah",
                    "Kembali ke Menu Admin",
                ],
            )
            pilihan = input_pilihan_menu(5, input_fn=self.input_fn)
            if pilihan == 1:
                self._tampilkan_daftar_mata_kuliah()
            elif pilihan == 2:
                self._tambah_mata_kuliah()
            elif pilihan == 3:
                self._ubah_mata_kuliah()
            elif pilihan == 4:
                self._hapus_mata_kuliah()
            elif pilihan == 5:
                break

    def _tampilkan_daftar_mata_kuliah(self):
        tampilkan_header("DAFTAR MATA KULIAH")
        daftar = self.mata_kuliah_service.semua()
        baris = [
            [idx, mk.kode, mk.nama, mk.sks]
            for idx, mk in enumerate(daftar, start=1)
        ]
        tampilkan_tabel(["No", "Kode", "Nama Mata Kuliah", "SKS"], baris)

    def _tambah_mata_kuliah(self):
        tampilkan_header("TAMBAH DATA MATA KULIAH")
        kode = input_teks_wajib("Kode Mata Kuliah : ", input_fn=self.input_fn)
        nama = input_teks_wajib("Nama Mata Kuliah : ", input_fn=self.input_fn)
        sks = input_angka(
            f"SKS ({MataKuliahService.SKS_MIN}-{MataKuliahService.SKS_MAX})          : ",
            min_val=MataKuliahService.SKS_MIN,
            max_val=MataKuliahService.SKS_MAX,
            input_fn=self.input_fn,
        )

        ok, pesan = self.mata_kuliah_service.tambah(kode=kode, nama=nama, sks=sks)
        prefix = "[+]" if ok else "[!]"
        print(f"\n{prefix} {pesan}")

    def _ubah_mata_kuliah(self):
        tampilkan_header("UBAH DATA MATA KULIAH")
        kode = input_teks_wajib("Masukkan kode mata kuliah yang ingin diubah: ", input_fn=self.input_fn)
        mk = self.mata_kuliah_service.cari_by_kode(kode)
        if mk is None:
            print(f"\n[!] Mata kuliah dengan kode '{kode}' tidak ditemukan.")
            return

        print("\nData saat ini (kosongkan jika tidak ingin mengubah):")
        print(f"  Kode : {mk.kode}")
        print(f"  Nama : {mk.nama}")
        print(f"  SKS  : {mk.sks}\n")

        nama_baru = input_teks_opsional(
            f"Nama baru [{mk.nama}]: ",
            default=mk.nama,
            input_fn=self.input_fn,
        )
        sks_baru = input_angka_opsional(
            f"SKS baru [{mk.sks}]      : ",
            default=mk.sks,
            min_val=MataKuliahService.SKS_MIN,
            max_val=MataKuliahService.SKS_MAX,
            input_fn=self.input_fn,
        )

        ok, pesan = self.mata_kuliah_service.ubah(
            kode=mk.kode,
            nama=nama_baru,
            sks=sks_baru,
        )
        prefix = "[+]" if ok else "[!]"
        print(f"\n{prefix} {pesan}")

    def _hapus_mata_kuliah(self):
        tampilkan_header("HAPUS DATA MATA KULIAH")
        kode = input_teks_wajib("Masukkan kode mata kuliah yang ingin dihapus: ", input_fn=self.input_fn)
        mk = self.mata_kuliah_service.cari_by_kode(kode)
        if mk is None:
            print(f"\n[!] Mata kuliah dengan kode '{kode}' tidak ditemukan.")
            return

        print("\nData mata kuliah yang akan dihapus:")
        print(f"  Kode : {mk.kode}")
        print(f"  Nama : {mk.nama}")
        print(f"  SKS  : {mk.sks}")

        if not konfirmasi("Yakin ingin menghapus mata kuliah ini?", input_fn=self.input_fn):
            print("\n[i] Penghapusan dibatalkan.")
            return

        ok, pesan = self.mata_kuliah_service.hapus(mk.kode)
        prefix = "[+]" if ok else "[!]"
        print(f"\n{prefix} {pesan}")

    def _nama_mk_label(self, kode_mk):
        mk = self.mata_kuliah_service.cari_by_kode(kode_mk)
        return f"{kode_mk} - {mk.nama}" if mk is not None else kode_mk

    def _nama_dosen_label(self, nidn_dosen):
        dosen = self.dosen_service.cari_by_nidn(nidn_dosen)
        return f"{dosen.nama} ({nidn_dosen})" if dosen is not None else nidn_dosen

    def _menu_crud_kelas(self):
        while True:
            tampilkan_menu(
                "KELOLA KELAS PERKULIAHAN (ADMIN)",
                [
                    "Tampilkan Daftar Kelas",
                    "Buat Kelas Baru",
                    "Ubah Data Kelas",
                    "Hapus Kelas",
                    "Kembali ke Menu Admin",
                ],
            )
            pilihan = input_pilihan_menu(5, input_fn=self.input_fn)
            if pilihan == 1:
                self._tampilkan_daftar_kelas()
            elif pilihan == 2:
                self._tambah_kelas()
            elif pilihan == 3:
                self._ubah_kelas()
            elif pilihan == 4:
                self._hapus_kelas()
            elif pilihan == 5:
                break

    def _tampilkan_daftar_kelas(self):
        tampilkan_header("DAFTAR KELAS PERKULIAHAN")
        daftar = self.kelas_kuliah_service.semua()
        baris = [
            [
                idx,
                kelas.kode_kelas,
                self._nama_mk_label(kelas.kode_mk),
                self._nama_dosen_label(kelas.nidn_dosen),
                kelas.kapasitas,
                kelas.format_jadwal(),
            ]
            for idx, kelas in enumerate(daftar, start=1)
        ]
        tampilkan_tabel(
            ["No", "Kode Kelas", "Mata Kuliah", "Dosen Pengampu", "Kapasitas", "Jadwal"],
            baris,
        )

    def _tambah_kelas(self):
        tampilkan_header("BUAT KELAS PERKULIAHAN BARU")
        daftar_mk = self.mata_kuliah_service.semua()
        if not daftar_mk:
            print("\n[!] Data mata kuliah belum tersedia. Tambahkan mata kuliah terlebih dahulu.")
            return
        daftar_dosen = self.dosen_service.semua()
        if not daftar_dosen:
            print("\n[!] Data dosen belum tersedia. Tambahkan dosen terlebih dahulu.")
            return

        print("\nDaftar Mata Kuliah Tersedia:")
        tampilkan_tabel(
            ["No", "Kode", "Nama Mata Kuliah", "SKS"],
            [[idx, mk.kode, mk.nama, mk.sks] for idx, mk in enumerate(daftar_mk, start=1)],
        )
        print("\nDaftar Dosen Tersedia:")
        tampilkan_tabel(
            ["No", "NIDN", "Nama", "Program Studi"],
            [[idx, d.nidn, d.nama, d.prodi] for idx, d in enumerate(daftar_dosen, start=1)],
        )
        print()

        kode_kelas = input_teks_wajib("Kode Kelas (mis. PBO101-A) : ", input_fn=self.input_fn)
        kode_mk = input_teks_wajib("Kode Mata Kuliah           : ", input_fn=self.input_fn)
        nidn_dosen = input_teks_wajib("NIDN Dosen Pengampu        : ", input_fn=self.input_fn)
        kapasitas = input_angka(
            f"Kapasitas ({KelasKuliahService.KAPASITAS_MIN}-{KelasKuliahService.KAPASITAS_MAX})          : ",
            min_val=KelasKuliahService.KAPASITAS_MIN,
            max_val=KelasKuliahService.KAPASITAS_MAX,
            input_fn=self.input_fn,
        )

        ok, pesan = self.kelas_kuliah_service.tambah(
            kode_kelas=kode_kelas,
            kode_mk=kode_mk,
            nidn_dosen=nidn_dosen,
            kapasitas=kapasitas,
        )
        prefix = "[+]" if ok else "[!]"
        print(f"\n{prefix} {pesan}")

    def _ubah_kelas(self):
        tampilkan_header("UBAH DATA KELAS PERKULIAHAN")
        kode_kelas = input_teks_wajib("Masukkan kode kelas yang ingin diubah: ", input_fn=self.input_fn)
        kelas = self.kelas_kuliah_service.cari_by_kode(kode_kelas)
        if kelas is None:
            print(f"\n[!] Kelas dengan kode '{kode_kelas}' tidak ditemukan.")
            return

        print("\nData saat ini (kosongkan jika tidak ingin mengubah):")
        print(f"  Kode Kelas     : {kelas.kode_kelas}")
        print(f"  Mata Kuliah    : {self._nama_mk_label(kelas.kode_mk)}")
        print(f"  Dosen Pengampu : {self._nama_dosen_label(kelas.nidn_dosen)}")
        print(f"  Kapasitas      : {kelas.kapasitas}")
        print(f"  Jadwal         : {kelas.format_jadwal()}\n")

        kode_mk_baru = input_teks_opsional(
            f"Kode MK baru [{kelas.kode_mk}]          : ",
            default=kelas.kode_mk,
            input_fn=self.input_fn,
        )
        nidn_baru = input_teks_opsional(
            f"NIDN dosen baru [{kelas.nidn_dosen}] : ",
            default=kelas.nidn_dosen,
            input_fn=self.input_fn,
        )
        kapasitas_baru = input_angka_opsional(
            f"Kapasitas baru [{kelas.kapasitas}]          : ",
            default=kelas.kapasitas,
            min_val=KelasKuliahService.KAPASITAS_MIN,
            max_val=KelasKuliahService.KAPASITAS_MAX,
            input_fn=self.input_fn,
        )

        ok, pesan = self.kelas_kuliah_service.ubah(
            kode_kelas=kelas.kode_kelas,
            kode_mk=kode_mk_baru,
            nidn_dosen=nidn_baru,
            kapasitas=kapasitas_baru,
        )
        prefix = "[+]" if ok else "[!]"
        print(f"\n{prefix} {pesan}")

    def _hapus_kelas(self):
        tampilkan_header("HAPUS KELAS PERKULIAHAN")
        kode_kelas = input_teks_wajib("Masukkan kode kelas yang ingin dihapus: ", input_fn=self.input_fn)
        kelas = self.kelas_kuliah_service.cari_by_kode(kode_kelas)
        if kelas is None:
            print(f"\n[!] Kelas dengan kode '{kode_kelas}' tidak ditemukan.")
            return

        print("\nData kelas yang akan dihapus:")
        print(f"  Kode Kelas     : {kelas.kode_kelas}")
        print(f"  Mata Kuliah    : {self._nama_mk_label(kelas.kode_mk)}")
        print(f"  Dosen Pengampu : {self._nama_dosen_label(kelas.nidn_dosen)}")
        print(f"  Kapasitas      : {kelas.kapasitas}")
        print(f"  Jadwal         : {kelas.format_jadwal()}")

        if not konfirmasi("Yakin ingin menghapus kelas ini?", input_fn=self.input_fn):
            print("\n[i] Penghapusan dibatalkan.")
            return

        ok, pesan = self.kelas_kuliah_service.hapus(kelas.kode_kelas)
        prefix = "[+]" if ok else "[!]"
        print(f"\n{prefix} {pesan}")

    def _menu_kelola_jadwal(self):
        while True:
            tampilkan_menu(
                "KELOLA JADWAL PERKULIAHAN (ADMIN)",
                [
                    "Tampilkan Jadwal Perkuliahan",
                    "Atur / Ubah Jadwal Kelas",
                    "Kosongkan Jadwal Kelas",
                    "Kembali ke Menu Admin",
                ],
            )
            pilihan = input_pilihan_menu(4, input_fn=self.input_fn)
            if pilihan == 1:
                self._tampilkan_jadwal_perkuliahan()
            elif pilihan == 2:
                self._atur_jadwal_kelas()
            elif pilihan == 3:
                self._hapus_jadwal_kelas()
            elif pilihan == 4:
                break

    def _tampilkan_jadwal_perkuliahan(self):
        tampilkan_header("JADWAL PERKULIAHAN")
        daftar = self.kelas_kuliah_service.semua()
        baris = [
            [
                idx,
                kelas.kode_kelas,
                self._nama_mk_label(kelas.kode_mk),
                self._nama_dosen_label(kelas.nidn_dosen),
                kelas.hari or "-",
                kelas.jam or "-",
                kelas.ruangan or "-",
            ]
            for idx, kelas in enumerate(daftar, start=1)
        ]
        tampilkan_tabel(
            ["No", "Kode Kelas", "Mata Kuliah", "Dosen", "Hari", "Jam", "Ruangan"],
            baris,
        )

    def _atur_jadwal_kelas(self):
        tampilkan_header("ATUR / UBAH JADWAL KELAS")
        daftar_kelas = self.kelas_kuliah_service.semua()
        if not daftar_kelas:
            print("\n[!] Data kelas belum tersedia. Buat kelas terlebih dahulu.")
            return

        tampilkan_tabel(
            ["No", "Kode Kelas", "Mata Kuliah", "Dosen", "Jadwal Saat Ini"],
            [
                [
                    idx,
                    k.kode_kelas,
                    self._nama_mk_label(k.kode_mk),
                    self._nama_dosen_label(k.nidn_dosen),
                    k.format_jadwal(),
                ]
                for idx, k in enumerate(daftar_kelas, start=1)
            ],
        )
        print()

        kode_kelas = input_teks_wajib("Kode Kelas                        : ", input_fn=self.input_fn)
        kelas = self.kelas_kuliah_service.cari_by_kode(kode_kelas)
        if kelas is None:
            print(f"\n[!] Kelas dengan kode '{kode_kelas}' tidak ditemukan.")
            return

        hari_list = ", ".join(KelasKuliahService.DAFTAR_HARI)
        hari = input_teks_wajib(f"Hari ({hari_list}): ", input_fn=self.input_fn)
        jam = input_teks_wajib("Jam (HH:MM-HH:MM, mis 08:00-10:30): ", input_fn=self.input_fn)
        ruangan = input_teks_wajib("Ruangan (mis. R.301)              : ", input_fn=self.input_fn)

        ok, pesan = self.kelas_kuliah_service.atur_jadwal(
            kode_kelas=kelas.kode_kelas,
            hari=hari,
            jam=jam,
            ruangan=ruangan,
        )
        prefix = "[+]" if ok else "[!]"
        print(f"\n{prefix} {pesan}")

    def _hapus_jadwal_kelas(self):
        tampilkan_header("KOSONGKAN JADWAL KELAS")
        kode_kelas = input_teks_wajib("Masukkan kode kelas yang jadwalnya akan dikosongkan: ", input_fn=self.input_fn)
        kelas = self.kelas_kuliah_service.cari_by_kode(kode_kelas)
        if kelas is None:
            print(f"\n[!] Kelas dengan kode '{kode_kelas}' tidak ditemukan.")
            return

        print(f"\nJadwal saat ini untuk kelas '{kelas.kode_kelas}': {kelas.format_jadwal()}")
        if not konfirmasi("Yakin ingin mengosongkan jadwal kelas ini?", input_fn=self.input_fn):
            print("\n[i] Pembatalan berhasil.")
            return

        ok, pesan = self.kelas_kuliah_service.hapus_jadwal(kelas.kode_kelas)
        prefix = "[+]" if ok else "[!]"
        print(f"\n{prefix} {pesan}")

    # ------------------------------------------------------------------
    def _menu_lihat_krs_mahasiswa(self):
        while True:
            tampilkan_menu(
                "LIHAT DATA KRS MAHASISWA (ADMIN)",
                [
                    "Tampilkan Semua Data KRS",
                    "Lihat Mahasiswa per Mata Kuliah",
                    "Lihat Mahasiswa per Kelas",
                    "Cari Detail KRS Berdasarkan NIM",
                    "Kembali ke Menu Admin",
                ],
            )
            pilihan = input_pilihan_menu(5, input_fn=self.input_fn)
            if pilihan == 1:
                self._tampilkan_semua_krs()
            elif pilihan == 2:
                self._tampilkan_krs_per_mk()
            elif pilihan == 3:
                self._tampilkan_krs_per_kelas()
            elif pilihan == 4:
                self._tampilkan_detail_krs_mahasiswa()
            elif pilihan == 5:
                break

    def _cetak_info_krs_kosong(self):
        status = self.laporan_service.status_data_krs()
        if not status["file_ada"]:
            print("[i] File data/krs.json belum tersedia (belum ada pengisian KRS dari Mahasiswa).")
        elif status["jumlah"] == 0:
            print("[i] Belum ada mahasiswa yang mengisi KRS.")

    def _tampilkan_semua_krs(self):
        tampilkan_header("DAFTAR DATA KRS MAHASISWA")
        daftar = self.laporan_service.semua_krs()
        if not daftar:
            self._cetak_info_krs_kosong()
        baris = [
            [
                idx,
                item["nim"],
                item["nama_mahasiswa"],
                item["kode_kelas"],
                f"{item['kode_mk']} - {item['nama_mk']}" if item["nama_mk"] != "-" else item["kode_mk"],
                item["sks"],
                item["semester"],
                item["status"],
            ]
            for idx, item in enumerate(daftar, start=1)
        ]
        tampilkan_tabel(
            ["No", "NIM", "Nama Mahasiswa", "Kelas", "Mata Kuliah", "SKS", "Semester", "Status"],
            baris,
        )

    def _tampilkan_krs_per_mk(self):
        tampilkan_header("MAHASISWA PENGAMBIL MATA KULIAH")
        daftar_mk = self.mata_kuliah_service.semua()
        if daftar_mk:
            print("Daftar Mata Kuliah Tersedia:")
            tampilkan_tabel(
                ["No", "Kode", "Nama Mata Kuliah", "SKS"],
                [[idx, mk.kode, mk.nama, mk.sks] for idx, mk in enumerate(daftar_mk, start=1)],
            )
            print()

        kode_mk = input_teks_wajib("Masukkan kode mata kuliah: ", input_fn=self.input_fn)
        mk = self.mata_kuliah_service.cari_by_kode(kode_mk)
        hasil = self.laporan_service.mahasiswa_pengambil_mk(kode_mk)

        if mk is not None:
            print(f"\nMata Kuliah : {mk.kode} - {mk.nama} ({mk.sks} SKS)")
        else:
            print(f"\nMata Kuliah : {kode_mk} (tidak ditemukan di master mata kuliah)")

        if not hasil:
            self._cetak_info_krs_kosong()
        baris = [
            [idx, item["nim"], item["nama_mahasiswa"], item["kode_kelas"], item["semester"], item["status"]]
            for idx, item in enumerate(hasil, start=1)
        ]
        tampilkan_tabel(["No", "NIM", "Nama Mahasiswa", "Kelas", "Semester", "Status"], baris)
        print(f"Total pengambilan : {len(hasil)}")

    def _tampilkan_krs_per_kelas(self):
        tampilkan_header("MAHASISWA PENGAMBIL KELAS")
        daftar_kelas = self.kelas_kuliah_service.semua()
        if daftar_kelas:
            print("Daftar Kelas Tersedia:")
            tampilkan_tabel(
                ["No", "Kode Kelas", "Mata Kuliah", "Dosen Pengampu", "Kapasitas"],
                [
                    [
                        idx,
                        k.kode_kelas,
                        self._nama_mk_label(k.kode_mk),
                        self._nama_dosen_label(k.nidn_dosen),
                        k.kapasitas,
                    ]
                    for idx, k in enumerate(daftar_kelas, start=1)
                ],
            )
            print()

        kode_kelas = input_teks_wajib("Masukkan kode kelas: ", input_fn=self.input_fn)
        kelas = self.kelas_kuliah_service.cari_by_kode(kode_kelas)
        hasil = self.laporan_service.mahasiswa_pengambil_kelas(kode_kelas)

        if kelas is not None:
            print(f"\nKelas       : {kelas.kode_kelas} ({self._nama_mk_label(kelas.kode_mk)})")
            print(f"Dosen       : {self._nama_dosen_label(kelas.nidn_dosen)}")
            print(f"Kapasitas   : {len(hasil)}/{kelas.kapasitas}")
        else:
            print(f"\nKelas       : {kode_kelas} (tidak ditemukan di master kelas)")

        if not hasil:
            self._cetak_info_krs_kosong()
        baris = [
            [idx, item["nim"], item["nama_mahasiswa"], item["semester"], item["status"]]
            for idx, item in enumerate(hasil, start=1)
        ]
        tampilkan_tabel(["No", "NIM", "Nama Mahasiswa", "Semester", "Status"], baris)
        print(f"Total peserta : {len(hasil)}")

    def _tampilkan_detail_krs_mahasiswa(self):
        tampilkan_header("DETAIL KRS MAHASISWA")
        nim = input_teks_wajib("Masukkan NIM mahasiswa: ", input_fn=self.input_fn)
        detail = self.laporan_service.detail_krs_mahasiswa(nim)
        mhs = detail["mahasiswa"]
        items = detail["items"]

        if mhs is not None:
            print(f"\nNIM   : {mhs.nim}")
            print(f"Nama  : {mhs.nama}")
            print(f"Prodi : {mhs.prodi} (Angkatan {mhs.angkatan})")
        else:
            print(f"\n[i] NIM '{nim}' tidak ditemukan di master mahasiswa.")

        if not items:
            self._cetak_info_krs_kosong()
        baris = [
            [
                idx,
                item["kode_kelas"],
                item["kode_mk"],
                item["nama_mk"],
                item["sks"],
                item["semester"],
                item["status"],
            ]
            for idx, item in enumerate(items, start=1)
        ]
        tampilkan_tabel(["No", "Kelas", "Kode MK", "Nama Mata Kuliah", "SKS", "Semester", "Status"], baris)
        print(f"Total SKS : {detail['total_sks']}")

    def _menu_laporan_akademik(self):
        while True:
            tampilkan_menu(
                "LAPORAN AKADEMIK (ADMIN)",
                [
                    "Ringkasan Akademik Umum",
                    "Rekap Mahasiswa (Prodi & Angkatan)",
                    "Rekap Kelas Perkuliahan",
                    "Rekap KRS dan Nilai",
                    "Kembali ke Menu Admin",
                ],
            )
            pilihan = input_pilihan_menu(5, input_fn=self.input_fn)
            if pilihan == 1:
                self._tampilkan_ringkasan_akademik()
            elif pilihan == 2:
                self._tampilkan_rekap_mahasiswa()
            elif pilihan == 3:
                self._tampilkan_rekap_kelas()
            elif pilihan == 4:
                self._tampilkan_rekap_krs_dan_nilai()
            elif pilihan == 5:
                break

    def _tampilkan_ringkasan_akademik(self):
        tampilkan_header("RINGKASAN AKADEMIK UMUM")
        data = self.laporan_service.ringkasan_akademik()
        rata_nilai = (
            f"{data['rata_rata_nilai']:.2f}"
            if data["rata_rata_nilai"] is not None
            else "Belum tersedia"
        )
        baris = [
            ["Total Mahasiswa", data["total_mahasiswa"]],
            ["Total Dosen", data["total_dosen"]],
            ["Total Mata Kuliah", data["total_mata_kuliah"]],
            ["Total Kelas Perkuliahan", data["total_kelas"]],
            ["  - Kelas Sudah Dijadwalkan", data["kelas_terjadwal"]],
            ["  - Kelas Belum Dijadwalkan", data["kelas_belum_terjadwal"]],
            ["Total Pengambilan KRS", data["total_krs"]],
            ["Mahasiswa Sudah Mengisi KRS", data["total_mahasiswa_sudah_krs"]],
            ["Total Data Nilai", data["total_nilai"]],
            ["Rata-rata Nilai Akhir", rata_nilai],
        ]
        tampilkan_tabel(["Indikator", "Nilai"], baris)

        if not data["status_krs"]["file_ada"]:
            print("[i] Status KRS   : File data/krs.json belum tersedia (Tahap 4 - Role Mahasiswa).")
        elif data["status_krs"]["jumlah"] == 0:
            print("[i] Status KRS   : File tersedia, belum ada data pengisian KRS.")
        if not data["status_nilai"]["file_ada"]:
            print("[i] Status Nilai : File data/nilai.json belum tersedia (Tahap 3 - Role Dosen).")
        elif data["status_nilai"]["jumlah"] == 0:
            print("[i] Status Nilai : File tersedia, belum ada data nilai.")

    def _tampilkan_rekap_mahasiswa(self):
        tampilkan_header("REKAP DATA MAHASISWA")
        per_prodi = self.laporan_service.rekap_mahasiswa_per_prodi()
        per_angkatan = self.laporan_service.rekap_mahasiswa_per_angkatan()

        print("Berdasarkan Program Studi:")
        tampilkan_tabel(
            ["No", "Program Studi", "Jumlah Mahasiswa"],
            [[idx, item["prodi"], item["jumlah"]] for idx, item in enumerate(per_prodi, start=1)],
        )
        print("\nBerdasarkan Angkatan:")
        tampilkan_tabel(
            ["No", "Angkatan", "Jumlah Mahasiswa"],
            [[idx, item["angkatan"], item["jumlah"]] for idx, item in enumerate(per_angkatan, start=1)],
        )

    def _tampilkan_rekap_kelas(self):
        tampilkan_header("REKAP KELAS PERKULIAHAN")
        daftar = self.laporan_service.rekap_kelas()
        baris = [
            [
                idx,
                item["kode_kelas"],
                f"{item['kode_mk']} - {item['nama_mk']}" if item["nama_mk"] != "-" else item["kode_mk"],
                f"{item['nama_dosen']} ({item['nidn_dosen']})" if item["nama_dosen"] != "-" else item["nidn_dosen"],
                item["jadwal"],
                item["kapasitas"],
                item["jumlah_peserta"],
                item["sisa_kuota"],
                item["jumlah_nilai"],
            ]
            for idx, item in enumerate(daftar, start=1)
        ]
        tampilkan_tabel(
            ["No", "Kode Kelas", "Mata Kuliah", "Dosen", "Jadwal", "Kapasitas", "Peserta", "Sisa", "Nilai"],
            baris,
        )
        status_krs = self.laporan_service.status_data_krs()
        status_nilai = self.laporan_service.status_data_nilai()
        if not status_krs["file_ada"]:
            print("[i] Jumlah peserta menampilkan 0 karena data/krs.json belum tersedia.")
        if not status_nilai["file_ada"]:
            print("[i] Jumlah nilai menampilkan 0 karena data/nilai.json belum tersedia.")

    def _tampilkan_rekap_krs_dan_nilai(self):
        tampilkan_header("REKAP KRS DAN NILAI")

        print("1. Rekap KRS per Mata Kuliah:")
        rekap_krs = self.laporan_service.rekap_krs_per_mk()
        if not rekap_krs:
            self._cetak_info_krs_kosong()
        tampilkan_tabel(
            ["No", "Kode MK", "Nama Mata Kuliah", "SKS", "Jumlah Mahasiswa", "Total SKS"],
            [
                [
                    idx,
                    item["kode_mk"],
                    item["nama_mk"],
                    item["sks"],
                    item["jumlah_mahasiswa"],
                    item["total_sks"],
                ]
                for idx, item in enumerate(rekap_krs, start=1)
            ],
        )

        print("\n2. Rekap Nilai Mahasiswa:")
        rekap_nilai = self.laporan_service.rekap_nilai()
        status_nilai = self.laporan_service.status_data_nilai()
        if not rekap_nilai["items"]:
            if not status_nilai["file_ada"]:
                print("[i] File data/nilai.json belum tersedia (belum ada input nilai dari Dosen).")
            else:
                print("[i] Belum ada data nilai yang dimasukkan.")
        tampilkan_tabel(
            ["No", "NIM", "Nama Mahasiswa", "Kelas", "Mata Kuliah", "Nilai Akhir", "Huruf"],
            [
                [
                    idx,
                    item["nim"],
                    item["nama_mahasiswa"],
                    item["kode_kelas"],
                    f"{item['kode_mk']} - {item['nama_mk']}" if item["nama_mk"] != "-" else item["kode_mk"],
                    f"{item['nilai_akhir']:.2f}" if item["nilai_akhir"] is not None else "-",
                    item["nilai_huruf"],
                ]
                for idx, item in enumerate(rekap_nilai["items"], start=1)
            ],
        )
        if rekap_nilai["items"]:
            rata = (
                f"{rekap_nilai['rata_rata']:.2f}"
                if rekap_nilai["rata_rata"] is not None
                else "Belum tersedia"
            )
            dist = rekap_nilai["distribusi"]
            print(f"Rata-rata Nilai Akhir : {rata}")
            print(
                "Distribusi Nilai Huruf: "
                f"A={dist['A']}, B={dist['B']}, C={dist['C']}, D={dist['D']}, E={dist['E']}"
            )

    # ------------------------------------------------------------------
    # MENU DOSEN (Tahap 3)
    # ------------------------------------------------------------------
    def _tangani_menu_dosen(self, pilihan):
        if pilihan == 1:
            self._tampilkan_profil_dosen()
        elif pilihan == 2:
            self._tampilkan_jadwal_mengajar()
        elif pilihan == 3:
            self._tampilkan_daftar_mahasiswa_kelas()
        elif pilihan == 4:
            self._input_nilai_mahasiswa()
        elif pilihan == 5:
            self._ubah_nilai_mahasiswa()
        elif pilihan == 6:
            self._tampilkan_rekap_nilai_kelas()
        elif pilihan == 7:
            self._logout_pengguna()

    def _tampilkan_profil_dosen(self):
        tampilkan_header("PROFIL DOSEN")
        profil = self.dosen_portal_service.profil_dosen(
            self.pengguna_aktif.nidn,
            dosen_aktif=self.pengguna_aktif,
        )
        if profil is None:
            print("[!] Data profil dosen tidak ditemukan.")
            return

        self.pengguna_aktif.nama = profil["nama"]
        self.pengguna_aktif.prodi = "" if profil["prodi"] == "-" else profil["prodi"]

        print(f"NIDN                : {profil['nidn']}")
        print(f"Nama                : {profil['nama']}")
        print(f"Program Studi       : {profil['prodi']}")
        print(f"Username            : {profil['username']}")
        print(f"Jumlah Kelas Diampu : {profil['jumlah_kelas']}")
        print(f"Total SKS Mengajar  : {profil['total_sks']}")

    def _tampilkan_jadwal_mengajar(self):
        tampilkan_header("JADWAL MENGAJAR DOSEN")
        profil = self.dosen_portal_service.profil_dosen(
            self.pengguna_aktif.nidn,
            dosen_aktif=self.pengguna_aktif,
        )
        if profil is not None:
            print(f"Dosen : {profil['nama']} (NIDN {profil['nidn']})")
            print(f"Prodi : {profil['prodi']}\n")

        jadwal = self.dosen_portal_service.jadwal_mengajar(self.pengguna_aktif.nidn)
        if not jadwal:
            print("[i] Belum ada kelas yang diampu oleh dosen ini.")

        baris = [
            [
                idx,
                item["kode_kelas"],
                f"{item['kode_mk']} - {item['nama_mk']}" if item["nama_mk"] != "-" else item["kode_mk"],
                item["sks"],
                item["hari"],
                item["jam"],
                item["ruangan"],
                f"{item['jumlah_peserta']}/{item['kapasitas']}",
            ]
            for idx, item in enumerate(jadwal, start=1)
        ]
        tampilkan_tabel(
            ["No", "Kode Kelas", "Mata Kuliah", "SKS", "Hari", "Jam", "Ruangan", "Peserta/Kapasitas"],
            baris,
        )

        if jadwal:
            total_sks = sum(item["sks"] for item in jadwal)
            belum_terjadwal = sum(1 for item in jadwal if not item["sudah_dijadwalkan"])
            print(f"Total kelas diampu : {len(jadwal)} | Total SKS : {total_sks}")
            if belum_terjadwal > 0:
                print(f"[i] Terdapat {belum_terjadwal} kelas yang jadwalnya belum diatur oleh Admin.")

    def _tampilkan_daftar_mahasiswa_kelas(self):
        tampilkan_header("DAFTAR MAHASISWA PER KELAS")
        daftar_kelas = self.dosen_portal_service.jadwal_mengajar(self.pengguna_aktif.nidn)
        if not daftar_kelas:
            print("[i] Belum ada kelas yang diampu oleh dosen ini.")
            return

        print("Kelas yang Anda Ampu:")
        tampilkan_tabel(
            ["No", "Kode Kelas", "Mata Kuliah", "Jadwal", "Peserta/Kapasitas"],
            [
                [
                    idx,
                    item["kode_kelas"],
                    f"{item['kode_mk']} - {item['nama_mk']}" if item["nama_mk"] != "-" else item["kode_mk"],
                    item["jadwal"],
                    f"{item['jumlah_peserta']}/{item['kapasitas']}",
                ]
                for idx, item in enumerate(daftar_kelas, start=1)
            ],
        )
        print()

        kode_kelas = input_teks_opsional(
            "Masukkan kode kelas (kosongkan untuk kembali): ",
            default="",
            input_fn=self.input_fn,
        )
        if not kode_kelas:
            return

        hasil, pesan = self.dosen_portal_service.daftar_mahasiswa_kelas(
            self.pengguna_aktif.nidn,
            kode_kelas,
        )
        if hasil is None:
            print(f"\n[!] {pesan}")
            return

        mk_label = (
            f"{hasil['kode_mk']} - {hasil['nama_mk']}"
            if hasil["nama_mk"] != "-"
            else hasil["kode_mk"]
        )
        print(f"\nKelas   : {hasil['kode_kelas']} ({mk_label}, {hasil['sks']} SKS)")
        print(f"Jadwal  : {hasil['jadwal']}")
        print(f"Peserta : {hasil['jumlah_peserta']}/{hasil['kapasitas']}")

        if not hasil["mahasiswa"]:
            self._cetak_info_krs_kosong()

        baris = [
            [
                idx,
                mhs["nim"],
                mhs["nama_mahasiswa"],
                mhs["prodi"],
                mhs["angkatan"],
                mhs["semester"],
                mhs["status"],
            ]
            for idx, mhs in enumerate(hasil["mahasiswa"], start=1)
        ]
        tampilkan_tabel(
            ["No", "NIM", "Nama Mahasiswa", "Prodi", "Angkatan", "Semester", "Status"],
            baris,
        )
        print(f"Total mahasiswa : {hasil['jumlah_peserta']}")

    def _input_nilai_mahasiswa(self):
        tampilkan_header("INPUT NILAI MAHASISWA")
        daftar_kelas = self.dosen_portal_service.jadwal_mengajar(self.pengguna_aktif.nidn)
        if not daftar_kelas:
            print("[i] Belum ada kelas yang diampu oleh dosen ini.")
            return

        print("Kelas yang Anda Ampu:")
        tampilkan_tabel(
            ["No", "Kode Kelas", "Mata Kuliah", "Jadwal", "Peserta/Kapasitas"],
            [
                [
                    idx,
                    item["kode_kelas"],
                    f"{item['kode_mk']} - {item['nama_mk']}" if item["nama_mk"] != "-" else item["kode_mk"],
                    item["jadwal"],
                    f"{item['jumlah_peserta']}/{item['kapasitas']}",
                ]
                for idx, item in enumerate(daftar_kelas, start=1)
            ],
        )
        print()

        kode_kelas = input_teks_opsional(
            "Masukkan kode kelas (kosongkan untuk kembali): ",
            default="",
            input_fn=self.input_fn,
        )
        if not kode_kelas:
            return

        hasil, pesan = self.dosen_portal_service.daftar_mahasiswa_kelas(
            self.pengguna_aktif.nidn,
            kode_kelas,
        )
        if hasil is None:
            print(f"\n[!] {pesan}")
            return

        mk_label = (
            f"{hasil['kode_mk']} - {hasil['nama_mk']}"
            if hasil["nama_mk"] != "-"
            else hasil["kode_mk"]
        )
        print(f"\nKelas : {hasil['kode_kelas']} ({mk_label})")

        if not hasil["mahasiswa"]:
            self._cetak_info_krs_kosong()
            print("[i] Belum ada mahasiswa yang terdaftar pada kelas ini.")
            return

        baris = []
        peta_nim_peserta = {}
        for idx, mhs in enumerate(hasil["mahasiswa"], start=1):
            nilai_ada = self.nilai_service.cari(mhs["nim"], hasil["kode_kelas"])
            if nilai_ada is not None:
                status_nilai = f"Sudah dinilai ({nilai_ada.nilai_akhir:.2f} / {nilai_ada.nilai_huruf})"
            else:
                status_nilai = "Belum dinilai"
            peta_nim_peserta[str(mhs["nim"]).strip().lower()] = mhs
            baris.append([idx, mhs["nim"], mhs["nama_mahasiswa"], status_nilai])

        tampilkan_tabel(["No", "NIM", "Nama Mahasiswa", "Status Nilai"], baris)
        print()

        nim = input_teks_opsional(
            "Masukkan NIM mahasiswa (kosongkan untuk kembali): ",
            default="",
            input_fn=self.input_fn,
        )
        if not nim:
            return

        mhs_dipilih = peta_nim_peserta.get(nim.strip().lower())
        if mhs_dipilih is None:
            print(f"\n[!] Mahasiswa dengan NIM '{nim}' tidak terdaftar pada kelas '{hasil['kode_kelas']}'.")
            return

        if self.nilai_service.cari(mhs_dipilih["nim"], hasil["kode_kelas"]) is not None:
            print(
                f"\n[!] Nilai untuk mahasiswa NIM '{mhs_dipilih['nim']}' pada kelas '{hasil['kode_kelas']}' "
                "sudah ada. Gunakan menu Ubah Nilai Mahasiswa untuk memperbarui."
            )
            return

        print(f"\nInput nilai untuk {mhs_dipilih['nama_mahasiswa']} (NIM {mhs_dipilih['nim']}):")
        kehadiran = input_desimal(
            "  Kehadiran (10%, 0-100) : ",
            min_val=NilaiService.NILAI_MIN,
            max_val=NilaiService.NILAI_MAX,
            input_fn=self.input_fn,
        )
        tugas = input_desimal(
            "  Tugas     (20%, 0-100) : ",
            min_val=NilaiService.NILAI_MIN,
            max_val=NilaiService.NILAI_MAX,
            input_fn=self.input_fn,
        )
        uts = input_desimal(
            "  UTS       (30%, 0-100) : ",
            min_val=NilaiService.NILAI_MIN,
            max_val=NilaiService.NILAI_MAX,
            input_fn=self.input_fn,
        )
        uas = input_desimal(
            "  UAS       (40%, 0-100) : ",
            min_val=NilaiService.NILAI_MIN,
            max_val=NilaiService.NILAI_MAX,
            input_fn=self.input_fn,
        )

        ok, pesan = self.nilai_service.input_nilai(
            nidn_dosen=self.pengguna_aktif.nidn,
            kode_kelas=hasil["kode_kelas"],
            nim=mhs_dipilih["nim"],
            kehadiran=kehadiran,
            tugas=tugas,
            uts=uts,
            uas=uas,
        )
        prefix = "[+]" if ok else "[!]"
        print(f"\n{prefix} {pesan}")

    def _ubah_nilai_mahasiswa(self):
        tampilkan_header("UBAH NILAI MAHASISWA")
        daftar_kelas = self.dosen_portal_service.jadwal_mengajar(self.pengguna_aktif.nidn)
        if not daftar_kelas:
            print("[i] Belum ada kelas yang diampu oleh dosen ini.")
            return

        print("Kelas yang Anda Ampu:")
        tampilkan_tabel(
            ["No", "Kode Kelas", "Mata Kuliah", "Jadwal", "Peserta/Kapasitas"],
            [
                [
                    idx,
                    item["kode_kelas"],
                    f"{item['kode_mk']} - {item['nama_mk']}" if item["nama_mk"] != "-" else item["kode_mk"],
                    item["jadwal"],
                    f"{item['jumlah_peserta']}/{item['kapasitas']}",
                ]
                for idx, item in enumerate(daftar_kelas, start=1)
            ],
        )
        print()

        kode_kelas = input_teks_opsional(
            "Masukkan kode kelas (kosongkan untuk kembali): ",
            default="",
            input_fn=self.input_fn,
        )
        if not kode_kelas:
            return

        hasil, pesan = self.dosen_portal_service.daftar_mahasiswa_kelas(
            self.pengguna_aktif.nidn,
            kode_kelas,
        )
        if hasil is None:
            print(f"\n[!] {pesan}")
            return

        mk_label = (
            f"{hasil['kode_mk']} - {hasil['nama_mk']}"
            if hasil["nama_mk"] != "-"
            else hasil["kode_mk"]
        )
        print(f"\nKelas : {hasil['kode_kelas']} ({mk_label})")

        baris = []
        peta_dinilai = {}
        for mhs in hasil["mahasiswa"]:
            nilai_obj = self.nilai_service.cari(mhs["nim"], hasil["kode_kelas"])
            if nilai_obj is not None:
                peta_dinilai[str(mhs["nim"]).strip().lower()] = (mhs, nilai_obj)
                baris.append(
                    [
                        len(baris) + 1,
                        mhs["nim"],
                        mhs["nama_mahasiswa"],
                        f"{nilai_obj.kehadiran:g}",
                        f"{nilai_obj.tugas:g}",
                        f"{nilai_obj.uts:g}",
                        f"{nilai_obj.uas:g}",
                        f"{nilai_obj.nilai_akhir:.2f}",
                        nilai_obj.nilai_huruf,
                    ]
                )

        if not baris:
            print(f"[i] Belum ada nilai yang dimasukkan pada kelas '{hasil['kode_kelas']}'.")
            return

        tampilkan_tabel(
            ["No", "NIM", "Nama Mahasiswa", "K", "T", "UTS", "UAS", "NA", "Huruf"],
            baris,
        )
        print()

        nim = input_teks_opsional(
            "Masukkan NIM mahasiswa (kosongkan untuk kembali): ",
            default="",
            input_fn=self.input_fn,
        )
        if not nim:
            return

        entri = peta_dinilai.get(nim.strip().lower())
        if entri is None:
            print(
                f"\n[!] Nilai untuk mahasiswa NIM '{nim}' pada kelas '{hasil['kode_kelas']}' belum ada."
            )
            return

        mhs_dipilih, nilai_lama = entri
        print(
            f"\nUbah nilai {mhs_dipilih['nama_mahasiswa']} (NIM {mhs_dipilih['nim']}) "
            "(kosongkan jika tidak ingin mengubah):"
        )
        kehadiran_baru = input_desimal_opsional(
            f"  Kehadiran (10%, [{nilai_lama.kehadiran:g}]): ",
            default=nilai_lama.kehadiran,
            min_val=NilaiService.NILAI_MIN,
            max_val=NilaiService.NILAI_MAX,
            input_fn=self.input_fn,
        )
        tugas_baru = input_desimal_opsional(
            f"  Tugas     (20%, [{nilai_lama.tugas:g}]): ",
            default=nilai_lama.tugas,
            min_val=NilaiService.NILAI_MIN,
            max_val=NilaiService.NILAI_MAX,
            input_fn=self.input_fn,
        )
        uts_baru = input_desimal_opsional(
            f"  UTS       (30%, [{nilai_lama.uts:g}]): ",
            default=nilai_lama.uts,
            min_val=NilaiService.NILAI_MIN,
            max_val=NilaiService.NILAI_MAX,
            input_fn=self.input_fn,
        )
        uas_baru = input_desimal_opsional(
            f"  UAS       (40%, [{nilai_lama.uas:g}]): ",
            default=nilai_lama.uas,
            min_val=NilaiService.NILAI_MIN,
            max_val=NilaiService.NILAI_MAX,
            input_fn=self.input_fn,
        )

        ok, pesan = self.nilai_service.ubah_nilai(
            nidn_dosen=self.pengguna_aktif.nidn,
            kode_kelas=hasil["kode_kelas"],
            nim=mhs_dipilih["nim"],
            kehadiran=kehadiran_baru,
            tugas=tugas_baru,
            uts=uts_baru,
            uas=uas_baru,
        )
        prefix = "[+]" if ok else "[!]"
        print(f"\n{prefix} {pesan}")

    def _tampilkan_rekap_nilai_kelas(self):
        tampilkan_header("REKAP NILAI PERKULIAHAN")
        daftar_kelas = self.dosen_portal_service.jadwal_mengajar(self.pengguna_aktif.nidn)
        if not daftar_kelas:
            print("[i] Belum ada kelas yang diampu oleh dosen ini.")
            return

        print("Kelas yang Anda Ampu:")
        tampilkan_tabel(
            ["No", "Kode Kelas", "Mata Kuliah", "Jadwal", "Peserta/Kapasitas"],
            [
                [
                    idx,
                    item["kode_kelas"],
                    f"{item['kode_mk']} - {item['nama_mk']}" if item["nama_mk"] != "-" else item["kode_mk"],
                    item["jadwal"],
                    f"{item['jumlah_peserta']}/{item['kapasitas']}",
                ]
                for idx, item in enumerate(daftar_kelas, start=1)
            ],
        )
        print()

        kode_kelas = input_teks_opsional(
            "Masukkan kode kelas (kosongkan untuk kembali): ",
            default="",
            input_fn=self.input_fn,
        )
        if not kode_kelas:
            return

        hasil, pesan = self.dosen_portal_service.rekap_nilai_kelas(
            self.pengguna_aktif.nidn,
            kode_kelas,
        )
        if hasil is None:
            print(f"\n[!] {pesan}")
            return

        mk_label = (
            f"{hasil['kode_mk']} - {hasil['nama_mk']}"
            if hasil["nama_mk"] != "-"
            else hasil["kode_mk"]
        )
        print(f"\nKelas         : {hasil['kode_kelas']} ({mk_label}, {hasil['sks']} SKS)")
        print(f"Jadwal        : {hasil['jadwal']}")
        print(f"Peserta       : {hasil['jumlah_peserta']}/{hasil['kapasitas']}")
        print(
            f"Sudah Dinilai : {hasil['jumlah_dinilai']} "
            f"(Belum Dinilai: {hasil['jumlah_belum_dinilai']})"
        )

        if not hasil["items"]:
            self._cetak_info_krs_kosong()

        def _fmt_komponen(val):
            return f"{val:g}" if val is not None else "-"

        baris = [
            [
                idx,
                item["nim"],
                item["nama_mahasiswa"],
                _fmt_komponen(item["kehadiran"]),
                _fmt_komponen(item["tugas"]),
                _fmt_komponen(item["uts"]),
                _fmt_komponen(item["uas"]),
                f"{item['nilai_akhir']:.2f}" if item["nilai_akhir"] is not None else "-",
                item["nilai_huruf"],
            ]
            for idx, item in enumerate(hasil["items"], start=1)
        ]
        tampilkan_tabel(
            ["No", "NIM", "Nama Mahasiswa", "K", "T", "UTS", "UAS", "NA", "Huruf"],
            baris,
        )

        if hasil["jumlah_dinilai"] > 0:
            dist = hasil["distribusi"]
            rata = f"{hasil['rata_rata']:.2f}" if hasil["rata_rata"] is not None else "-"
            tinggi = f"{hasil['nilai_tertinggi']:.2f}" if hasil["nilai_tertinggi"] is not None else "-"
            rendah = f"{hasil['nilai_terendah']:.2f}" if hasil["nilai_terendah"] is not None else "-"
            print(f"Rata-rata Nilai Akhir : {rata}")
            print(f"Tertinggi / Terendah  : {tinggi} / {rendah}")
            print(
                "Distribusi Nilai Huruf: "
                f"A={dist['A']}, B={dist['B']}, C={dist['C']}, D={dist['D']}, E={dist['E']}"
            )
        elif hasil["items"]:
            status_nilai = self.laporan_service.status_data_nilai()
            if not status_nilai["file_ada"]:
                print("[i] File data/nilai.json belum tersedia (belum ada input nilai dari Dosen).")
            else:
                print("[i] Belum ada nilai yang dimasukkan pada kelas ini.")

    # ------------------------------------------------------------------
    # MENU MAHASISWA (Tahap 4)
    # ------------------------------------------------------------------
    def _tangani_menu_mahasiswa(self, pilihan):
        if pilihan == 1:
            self._tampilkan_profil_mahasiswa()
        elif pilihan == 2:
            self._tampilkan_mata_kuliah_mahasiswa()
        elif pilihan == 3:
            self._menu_pengisian_krs()
        elif pilihan == 4:
            self._tampilkan_krs_saya()
        elif pilihan == 5:
            self._tampilkan_jadwal_mahasiswa()
        elif pilihan == 6:
            self._tampilkan_nilai_mahasiswa()
        elif pilihan == 7:
            self._tampilkan_transkrip_mahasiswa()
        elif pilihan == 8:
            self._logout_pengguna()

    def _tampilkan_profil_mahasiswa(self):
        tampilkan_header("PROFIL MAHASISWA")
        profil = self.mahasiswa_portal_service.profil_mahasiswa(
            self.pengguna_aktif.nim,
            mahasiswa_aktif=self.pengguna_aktif,
        )
        if profil is None:
            print("[!] Data profil mahasiswa tidak ditemukan.")
            return

        self.pengguna_aktif.nama = profil["nama"]
        self.pengguna_aktif.prodi = "" if profil["prodi"] == "-" else profil["prodi"]
        self.pengguna_aktif.angkatan = (
            None if profil["angkatan"] == "-" else profil["angkatan"]
        )

        print(f"NIM                 : {profil['nim']}")
        print(f"Nama                : {profil['nama']}")
        print(f"Program Studi       : {profil['prodi']}")
        print(f"Angkatan            : {profil['angkatan']}")
        print(f"Username            : {profil['username']}")
        print(f"Jumlah Kelas Diambil: {profil['jumlah_kelas_diambil']}")
        print(f"Total SKS Diambil   : {profil['total_sks']}")

    def _tampilkan_mata_kuliah_mahasiswa(self):
        tampilkan_header("DAFTAR MATA KULIAH & KELAS TERSEDIA")
        daftar_mk = self.mahasiswa_portal_service.daftar_mata_kuliah()
        daftar_kelas = self.mahasiswa_portal_service.daftar_kelas_tersedia(
            nim=self.pengguna_aktif.nim
        )

        print("1. Daftar Mata Kuliah:")
        if not daftar_mk:
            print("[i] Belum ada data mata kuliah yang tersedia.")
        baris_mk = [
            [idx, item["kode"], item["nama"], item["sks"], item["jumlah_kelas"]]
            for idx, item in enumerate(daftar_mk, start=1)
        ]
        tampilkan_tabel(
            ["No", "Kode MK", "Nama Mata Kuliah", "SKS", "Jumlah Kelas"],
            baris_mk,
        )

        print("\n2. Daftar Kelas Perkuliahan Tersedia:")
        if not daftar_kelas:
            print("[i] Belum ada kelas perkuliahan yang dibuka oleh Admin.")
        baris_kelas = [
            [
                idx,
                item["kode_kelas"],
                f"{item['kode_mk']} - {item['nama_mk']}"
                if item["nama_mk"] != "-"
                else item["kode_mk"],
                item["sks"],
                item["nama_dosen"],
                item["jadwal"],
                f"{item['jumlah_peserta']}/{item['kapasitas']}",
                item["sisa_kuota"],
                item["status"],
            ]
            for idx, item in enumerate(daftar_kelas, start=1)
        ]
        tampilkan_tabel(
            [
                "No",
                "Kode Kelas",
                "Mata Kuliah",
                "SKS",
                "Dosen Pengampu",
                "Jadwal",
                "Terisi",
                "Sisa",
                "Status",
            ],
            baris_kelas,
        )

        if daftar_mk or daftar_kelas:
            kelas_bisa_diambil = sum(
                1 for item in daftar_kelas if item["status"] == "Tersedia"
            )
            print(
                f"Ringkasan: {len(daftar_mk)} mata kuliah | "
                f"{len(daftar_kelas)} kelas dibuka ({kelas_bisa_diambil} kelas tersedia untuk diambil)"
            )
            mk_tanpa_kelas = sum(1 for item in daftar_mk if item["jumlah_kelas"] == 0)
            if mk_tanpa_kelas > 0:
                print(
                    f"[i] Terdapat {mk_tanpa_kelas} mata kuliah yang belum memiliki kelas perkuliahan."
                )
            belum_terjadwal = sum(
                1 for item in daftar_kelas if not item["sudah_dijadwalkan"]
            )
            if belum_terjadwal > 0:
                print(
                    f"[i] Terdapat {belum_terjadwal} kelas yang jadwalnya belum diatur oleh Admin."
                )

    def _cetak_ringkasan_krs_mahasiswa(self, nim):
        detail = self.laporan_service.detail_krs_mahasiswa(nim)
        items = detail["items"]
        total_sks = detail["total_sks"]

        baris = [
            [
                idx,
                item["kode_kelas"],
                f"{item['kode_mk']} - {item['nama_mk']}"
                if item["nama_mk"] != "-"
                else item["kode_mk"],
                item["sks"],
                item["semester"],
                item["status"],
            ]
            for idx, item in enumerate(items, start=1)
        ]
        tampilkan_tabel(
            ["No", "Kode Kelas", "Mata Kuliah", "SKS", "Semester", "Status"],
            baris,
        )
        print(f"Total kelas : {len(items)} | Total SKS : {total_sks}/{self.krs_service.maks_sks}")
        return detail

    def _menu_pengisian_krs(self):
        while True:
            total_sks = self.krs_service.total_sks_mahasiswa(self.pengguna_aktif.nim)
            jumlah_kelas = len(self.krs_service.ambil_by_nim(self.pengguna_aktif.nim))
            tampilkan_menu(
                "PENGISIAN KRS",
                [
                    "Ambil Mata Kuliah / Kelas",
                    "Batalkan Kelas dari KRS",
                    "Lihat KRS Sementara",
                    "Kembali ke Menu Mahasiswa",
                ],
            )
            print(
                f"Mahasiswa : {self.pengguna_aktif.nama} (NIM {self.pengguna_aktif.nim})"
            )
            print(
                f"KRS Saat Ini : {jumlah_kelas} kelas | Total SKS: {total_sks}/{self.krs_service.maks_sks}"
            )
            pilihan = input_pilihan_menu(4, input_fn=self.input_fn)
            if pilihan == 1:
                self._ambil_kelas_krs()
            elif pilihan == 2:
                self._batalkan_kelas_krs()
            elif pilihan == 3:
                tampilkan_header("KRS SEMENTARA SAYA")
                self._cetak_ringkasan_krs_mahasiswa(self.pengguna_aktif.nim)
            elif pilihan == 4:
                break

    def _ambil_kelas_krs(self):
        tampilkan_header("AMBIL MATA KULIAH / KELAS (KRS)")
        daftar_kelas = self.mahasiswa_portal_service.daftar_kelas_tersedia(
            nim=self.pengguna_aktif.nim
        )
        if not daftar_kelas:
            print("[i] Belum ada kelas perkuliahan yang dibuka oleh Admin.")
            return

        baris_kelas = [
            [
                idx,
                item["kode_kelas"],
                f"{item['kode_mk']} - {item['nama_mk']}"
                if item["nama_mk"] != "-"
                else item["kode_mk"],
                item["sks"],
                item["nama_dosen"],
                item["jadwal"],
                f"{item['jumlah_peserta']}/{item['kapasitas']}",
                item["sisa_kuota"],
                item["status"],
            ]
            for idx, item in enumerate(daftar_kelas, start=1)
        ]
        tampilkan_tabel(
            [
                "No",
                "Kode Kelas",
                "Mata Kuliah",
                "SKS",
                "Dosen Pengampu",
                "Jadwal",
                "Terisi",
                "Sisa",
                "Status",
            ],
            baris_kelas,
        )

        total_sks = self.krs_service.total_sks_mahasiswa(self.pengguna_aktif.nim)
        print(f"Total SKS saat ini: {total_sks}/{self.krs_service.maks_sks}\n")

        kode_kelas = input_teks_opsional(
            "Masukkan kode kelas yang ingin diambil (kosongkan untuk kembali): ",
            default="",
            input_fn=self.input_fn,
        )
        if not kode_kelas:
            return

        info, pesan = self.krs_service.cek_kelayakan_ambil(
            self.pengguna_aktif.nim,
            kode_kelas,
        )
        if info is None:
            print(f"\n[!] {pesan}")
            return

        kelas = info["kelas"]
        label_mk = (
            f"{kelas.kode_mk} - {info['nama_mk']}"
            if info["nama_mk"] != "-"
            else kelas.kode_mk
        )
        print("\nRingkasan Kelas yang Dipilih:")
        print(f"  Kode Kelas    : {kelas.kode_kelas}")
        print(f"  Mata Kuliah   : {label_mk} ({info['sks']} SKS)")
        print(f"  Jadwal        : {kelas.format_jadwal()}")
        print(
            f"  SKS Setelahnya: {info['total_sks_baru']}/{self.krs_service.maks_sks}"
        )

        semester = input_teks_opsional(
            f"Semester [{self.krs_service.semester_default}]: ",
            default=self.krs_service.semester_default,
            input_fn=self.input_fn,
        )
        if not konfirmasi(
            f"Ambil kelas '{kelas.kode_kelas}' ({label_mk})?",
            input_fn=self.input_fn,
        ):
            print("[i] Pengambilan kelas dibatalkan.")
            return

        ok, pesan_simpan = self.krs_service.ambil_kelas(
            self.pengguna_aktif.nim,
            kelas.kode_kelas,
            semester=semester,
        )
        prefix = "[+]" if ok else "[!]"
        print(f"\n{prefix} {pesan_simpan}")

    def _batalkan_kelas_krs(self):
        tampilkan_header("BATALKAN KELAS DARI KRS")
        detail = self._cetak_ringkasan_krs_mahasiswa(self.pengguna_aktif.nim)
        items = detail["items"]
        if not items:
            print("[i] Belum ada kelas yang diambil pada KRS.")
            return

        kode_kelas = input_teks_opsional(
            "\nMasukkan kode kelas yang ingin dibatalkan (kosongkan untuk kembali): ",
            default="",
            input_fn=self.input_fn,
        )
        if not kode_kelas:
            return

        target_lower = kode_kelas.strip().lower()
        item_cocok = next(
            (
                item
                for item in items
                if str(item["kode_kelas"]).strip().lower() == target_lower
            ),
            None,
        )
        if item_cocok is None:
            print(f"\n[!] Kelas '{kode_kelas}' tidak ditemukan dalam KRS Anda.")
            return

        if not konfirmasi(
            f"Batalkan kelas '{item_cocok['kode_kelas']}' ({item_cocok['kode_mk']}) dari KRS?",
            input_fn=self.input_fn,
        ):
            print("[i] Pembatalan kelas diurungkan.")
            return

        ok, pesan = self.krs_service.batalkan_kelas(
            self.pengguna_aktif.nim,
            item_cocok["kode_kelas"],
        )
        prefix = "[+]" if ok else "[!]"
        print(f"\n{prefix} {pesan}")

    def _tampilkan_krs_saya(self):
        tampilkan_header("KRS SAYA")
        hasil = self.mahasiswa_portal_service.krs_mahasiswa(
            self.pengguna_aktif.nim,
            maks_sks=self.krs_service.maks_sks,
        )
        print(
            f"Mahasiswa : {self.pengguna_aktif.nama} (NIM {self.pengguna_aktif.nim})"
        )
        print(
            f"Prodi     : {self.pengguna_aktif.prodi or '-'}"
        )

        if not hasil["items"]:
            if not hasil["file_krs_ada"]:
                print(
                    "[i] File data/krs.json belum tersedia "
                    "(silakan isi KRS melalui menu Pengisian KRS)."
                )
            else:
                print("[i] Belum ada mata kuliah yang diambil pada KRS Anda.")

        baris = [
            [
                idx,
                item["kode_kelas"],
                f"{item['kode_mk']} - {item['nama_mk']}"
                if item["nama_mk"] != "-"
                else item["kode_mk"],
                item["sks"],
                item["nama_dosen"],
                item["jadwal"],
                item["semester"],
                item["status"],
            ]
            for idx, item in enumerate(hasil["items"], start=1)
        ]
        tampilkan_tabel(
            [
                "No",
                "Kode Kelas",
                "Mata Kuliah",
                "SKS",
                "Dosen Pengampu",
                "Jadwal",
                "Semester",
                "Status",
            ],
            baris,
        )
        print(
            f"Total kelas : {hasil['jumlah_kelas']} | "
            f"Total SKS : {hasil['total_sks']}/{hasil['maks_sks']}"
        )

    def _tampilkan_jadwal_mahasiswa(self):
        tampilkan_header("JADWAL PERKULIAHAN SAYA")
        jadwal = self.mahasiswa_portal_service.jadwal_mahasiswa(
            self.pengguna_aktif.nim
        )
        print(
            f"Mahasiswa : {self.pengguna_aktif.nama} (NIM {self.pengguna_aktif.nim})"
        )

        if not jadwal:
            status_krs = self.laporan_service.status_data_krs()
            if not status_krs["file_ada"]:
                print(
                    "[i] File data/krs.json belum tersedia "
                    "(silakan isi KRS terlebih dahulu untuk melihat jadwal)."
                )
            else:
                print(
                    "[i] Belum ada jadwal perkuliahan karena Anda belum mengambil kelas di KRS."
                )

        baris = [
            [
                idx,
                item["hari"],
                item["jam"],
                item["ruangan"],
                item["kode_kelas"],
                f"{item['kode_mk']} - {item['nama_mk']}"
                if item["nama_mk"] != "-"
                else item["kode_mk"],
                item["sks"],
                item["nama_dosen"],
            ]
            for idx, item in enumerate(jadwal, start=1)
        ]
        tampilkan_tabel(
            [
                "No",
                "Hari",
                "Jam",
                "Ruangan",
                "Kode Kelas",
                "Mata Kuliah",
                "SKS",
                "Dosen Pengampu",
            ],
            baris,
        )

        total_sks = sum(item["sks"] for item in jadwal)
        terjadwal = sum(1 for item in jadwal if item["sudah_dijadwalkan"])
        belum_terjadwal = len(jadwal) - terjadwal
        print(
            f"Total kelas : {len(jadwal)} ({terjadwal} terjadwal) | Total SKS : {total_sks}"
        )
        if belum_terjadwal > 0:
            print(
                f"[i] Terdapat {belum_terjadwal} kelas pada KRS yang jadwalnya belum diatur oleh Admin."
            )

    def _tampilkan_nilai_mahasiswa(self):
        tampilkan_header("NILAI MATA KULIAH SAYA")
        hasil = self.mahasiswa_portal_service.nilai_mahasiswa(
            self.pengguna_aktif.nim
        )
        print(
            f"Mahasiswa : {self.pengguna_aktif.nama} (NIM {self.pengguna_aktif.nim})"
        )

        if not hasil["items"]:
            if not hasil["file_krs_ada"] and not hasil["file_nilai_ada"]:
                print(
                    "[i] Belum ada data KRS maupun nilai (silakan isi KRS terlebih dahulu)."
                )
            else:
                print("[i] Belum ada mata kuliah pada KRS atau data nilai.")

        def _fmt_komponen(val):
            return f"{val:g}" if val is not None else "-"

        baris = [
            [
                idx,
                item["kode_kelas"],
                f"{item['kode_mk']} - {item['nama_mk']}"
                if item["nama_mk"] != "-"
                else item["kode_mk"],
                item["sks"],
                _fmt_komponen(item["kehadiran"]),
                _fmt_komponen(item["tugas"]),
                _fmt_komponen(item["uts"]),
                _fmt_komponen(item["uas"]),
                f"{item['nilai_akhir']:.2f}" if item["nilai_akhir"] is not None else "-",
                item["nilai_huruf"],
                item["status"],
            ]
            for idx, item in enumerate(hasil["items"], start=1)
        ]
        tampilkan_tabel(
            [
                "No",
                "Kode Kelas",
                "Mata Kuliah",
                "SKS",
                "K",
                "T",
                "UTS",
                "UAS",
                "NA",
                "Huruf",
                "Status",
            ],
            baris,
        )
        print(
            f"Total mata kuliah : {hasil['jumlah_mk']} | "
            f"Sudah dinilai : {hasil['jumlah_dinilai']} | "
            f"Belum dinilai : {hasil['jumlah_belum_dinilai']}"
        )
        if hasil["jumlah_dinilai"] > 0 and hasil["rata_rata"] is not None:
            print(f"Rata-rata Nilai Akhir : {hasil['rata_rata']:.2f}")
        elif hasil["items"] and not hasil["file_nilai_ada"]:
            print(
                "[i] File data/nilai.json belum tersedia "
                "(belum ada nilai yang diinput oleh Dosen)."
            )

    def _tampilkan_transkrip_mahasiswa(self):
        tampilkan_header("TRANSKRIP NILAI & IPK")
        profil = self.mahasiswa_portal_service.profil_mahasiswa(
            self.pengguna_aktif.nim,
            mahasiswa_aktif=self.pengguna_aktif,
        )
        hasil = self.mahasiswa_portal_service.transkrip_mahasiswa(
            self.pengguna_aktif.nim
        )

        if profil is not None:
            print(f"NIM      : {profil['nim']}")
            print(f"Nama     : {profil['nama']}")
            print(f"Prodi    : {profil['prodi']}")
            print(f"Angkatan : {profil['angkatan']}")
        else:
            print(f"NIM      : {self.pengguna_aktif.nim}")
            print(f"Nama     : {self.pengguna_aktif.nama}")

        if not hasil["items"]:
            if not hasil["file_krs_ada"] and not hasil["file_nilai_ada"]:
                print(
                    "[i] Belum ada data KRS maupun nilai untuk menyusun transkrip."
                )
            else:
                print("[i] Belum ada mata kuliah pada KRS atau data nilai.")

        baris = [
            [
                idx,
                item["kode_mk"],
                item["nama_mk"],
                item["sks"],
                f"{item['nilai_akhir']:.2f}" if item["nilai_akhir"] is not None else "-",
                item["nilai_huruf"],
                f"{item['bobot']:.1f}" if item["bobot"] is not None else "-",
                f"{item['mutu']:.2f}" if item["mutu"] is not None else "-",
                item["status"],
            ]
            for idx, item in enumerate(hasil["items"], start=1)
        ]
        tampilkan_tabel(
            ["No", "Kode MK", "Nama Mata Kuliah", "SKS", "NA", "Huruf", "Bobot", "Mutu", "Status"],
            baris,
        )

        print(
            f"Total SKS Diambil : {hasil['total_sks_diambil']} | "
            f"Total SKS Dinilai : {hasil['total_sks_dinilai']}"
        )
        print(f"Total Mutu (SKS x Bobot) : {hasil['total_mutu']:.2f}")
        if hasil["ipk"] is not None:
            dist = hasil["distribusi"]
            print(f"IPK               : {hasil['ipk']:.2f} / 4.00")
            print(
                "Distribusi Huruf  : "
                f"A={dist['A']}, B={dist['B']}, C={dist['C']}, D={dist['D']}, E={dist['E']}"
            )
            if hasil["rata_rata_na"] is not None:
                print(f"Rata-rata NA      : {hasil['rata_rata_na']:.2f}")
        else:
            print("IPK               : - (belum ada mata kuliah yang dinilai)")
            if hasil["items"] and not hasil["file_nilai_ada"]:
                print(
                    "[i] File data/nilai.json belum tersedia "
                    "(belum ada nilai yang diinput oleh Dosen)."
                )
        print("Keterangan Bobot  : A=4.0, B=3.0, C=2.0, D=1.0, E=0.0")
