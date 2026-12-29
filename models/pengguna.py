class Pengguna:
    """Class induk (parent) untuk semua pengguna SIAKAD."""

    def __init__(self, username, password, role, ref_id=None, nama=""):
        self.username = username
        self._password = password
        self.role = role
        self.ref_id = ref_id
        self.nama = nama or username
        self._is_logged_in = False

    @property
    def is_logged_in(self):
        return self._is_logged_in

    def cek_password(self, password_input):
        return self._password == password_input

    def login(self, password_input):
        if self.cek_password(password_input):
            self._is_logged_in = True
            return True
        return False

    def logout(self):
        self._is_logged_in = False

    def tampilkan_profil(self):
        print(f"Nama     : {self.nama}")
        print(f"Username : {self.username}")
        print(f"Role     : {self.role.capitalize()}")
        if self.ref_id:
            print(f"ID Ref   : {self.ref_id}")

    def daftar_menu(self):
        return []

    def tampilkan_menu(self):
        print("=" * 45)
        print(f"MENU {self.role.upper()} - {self.nama}")
        print("=" * 45)
        for nomor, item in enumerate(self.daftar_menu(), start=1):
            print(f"{nomor}. {item}")
        print("=" * 45)

    def to_dict(self):
        return {
            "username": self.username,
            "password": self._password,
            "nama": self.nama,
            "role": self.role,
            "ref_id": self.ref_id,
        }


class Admin(Pengguna):
    """Pengguna administrator (BAAK/Akademik), mewarisi Pengguna."""

    def __init__(self, username, password, ref_id=None, nama=""):
        super().__init__(username, password, "admin", ref_id, nama=nama)

    def daftar_menu(self):
        return [
            "Kelola Data Mahasiswa",
            "Kelola Data Dosen",
            "Kelola Mata Kuliah",
            "Kelola Kelas Perkuliahan",
            "Kelola Jadwal Perkuliahan",
            "Lihat Data KRS Mahasiswa",
            "Laporan Akademik",
            "Logout",
        ]


class Dosen(Pengguna):
    """Data dan fungsi dosen, mewarisi Pengguna."""

    def __init__(
        self,
        username="",
        password="",
        ref_id=None,
        nama="",
        prodi="",
        nidn=None,
    ):
        nidn_aktual = nidn if nidn is not None else ref_id
        super().__init__(username, password, "dosen", nidn_aktual, nama=nama)
        self.nidn = nidn_aktual
        self.prodi = prodi

    def tampilkan_profil(self):
        print("=== Profil Dosen ===")
        print(f"NIDN          : {self.nidn}")
        print(f"Nama          : {self.nama}")
        print(f"Program Studi : {self.prodi or '-'}")
        if self.username:
            print(f"Username      : {self.username}")

    def daftar_menu(self):
        return [
            "Profil Dosen",
            "Lihat Jadwal Mengajar",
            "Lihat Daftar Mahasiswa",
            "Input Nilai Mahasiswa",
            "Ubah Nilai Mahasiswa",
            "Rekap Nilai Perkuliahan",
            "Logout",
        ]

    def to_dosen_dict(self):
        return {
            "nidn": self.nidn,
            "nama": self.nama,
            "prodi": self.prodi,
        }

    @classmethod
    def from_dosen_dict(cls, data, username="", password=""):
        return cls(
            username=username,
            password=password,
            ref_id=data.get("nidn"),
            nama=data.get("nama", ""),
            prodi=data.get("prodi", ""),
            nidn=data.get("nidn"),
        )


class Mahasiswa(Pengguna):
    """Data dan fungsi mahasiswa, mewarisi Pengguna."""

    def __init__(
        self,
        username="",
        password="",
        ref_id=None,
        nama="",
        nim=None,
        prodi="",
        angkatan=None,
    ):
        nim_aktual = nim if nim is not None else ref_id
        super().__init__(username, password, "mahasiswa", nim_aktual, nama=nama)
        self.nim = nim_aktual
        self.prodi = prodi
        self.angkatan = angkatan

    def tampilkan_profil(self):
        print("=== Profil Mahasiswa ===")
        print(f"NIM           : {self.nim}")
        print(f"Nama          : {self.nama}")
        print(f"Program Studi : {self.prodi or '-'}")
        print(f"Angkatan      : {self.angkatan if self.angkatan is not None else '-'}")
        if self.username:
            print(f"Username      : {self.username}")

    def daftar_menu(self):
        return [
            "Profil Mahasiswa",
            "Lihat Mata Kuliah",
            "Pengisian KRS",
            "Lihat KRS Saya",
            "Jadwal Perkuliahan",
            "Lihat Nilai",
            "Transkrip Nilai",
            "Logout",
        ]

    def to_mahasiswa_dict(self):
        return {
            "nim": self.nim,
            "nama": self.nama,
            "prodi": self.prodi,
            "angkatan": self.angkatan,
        }

    @classmethod
    def from_mahasiswa_dict(cls, data, username="", password=""):
        return cls(
            username=username,
            password=password,
            ref_id=data.get("nim"),
            nama=data.get("nama", ""),
            nim=data.get("nim"),
            prodi=data.get("prodi", ""),
            angkatan=data.get("angkatan"),
        )
