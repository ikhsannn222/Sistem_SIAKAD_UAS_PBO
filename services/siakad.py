from models.pengguna import Admin, Dosen, Mahasiswa
from services.auth_service import login
from services.dosen_service import DosenService
from services.mahasiswa_service import MahasiswaService
from services.mata_kuliah_service import MataKuliahService
from storage.penyimpanan_json import PenyimpananJSON
from utils.cli_helper import (
    input_angka,
    input_angka_opsional,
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
        self.mahasiswa_service = MahasiswaService(self.storage)
        self.dosen_service = DosenService(self.storage)
        self.mata_kuliah_service = MataKuliahService(self.storage)
        self.pengguna_aktif = None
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
            print("\n[i] Fitur Kelola Kelas Perkuliahan sedang dalam tahap pengerjaan (Tahap 2).")
        elif pilihan == 5:
            print("\n[i] Fitur Kelola Jadwal Perkuliahan sedang dalam tahap pengerjaan (Tahap 2).")
        elif pilihan == 6:
            print("\n[i] Fitur Lihat Data KRS Mahasiswa sedang dalam tahap pengerjaan (Tahap 2).")
        elif pilihan == 7:
            print("\n[i] Fitur Laporan Akademik sedang dalam tahap pengerjaan (Tahap 2).")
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

    # ------------------------------------------------------------------
    # MENU DOSEN (Tahap 3)
    # ------------------------------------------------------------------
    def _tangani_menu_dosen(self, pilihan):
        if pilihan == 1:
            print()
            self.pengguna_aktif.tampilkan_profil()
        elif pilihan in (2, 3, 4, 5, 6):
            print("\n[i] Fitur ini akan dikerjakan pada Tahap 3 (Role Dosen).")
        elif pilihan == 7:
            self._logout_pengguna()

    # ------------------------------------------------------------------
    # MENU MAHASISWA (Tahap 4)
    # ------------------------------------------------------------------
    def _tangani_menu_mahasiswa(self, pilihan):
        if pilihan == 1:
            print()
            self.pengguna_aktif.tampilkan_profil()
        elif pilihan in (2, 3, 4, 5, 6, 7):
            print("\n[i] Fitur ini akan dikerjakan pada Tahap 4 (Role Mahasiswa).")
        elif pilihan == 8:
            self._logout_pengguna()
