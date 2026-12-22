class Pengguna:
    def __init__(self, username, password, role, ref_id=None):
        self.username = username
        self._password = password
        self.role = role
        self.ref_id = ref_id

    def cek_password(self, password_input):
        return self._password == password_input

    def tampilkan_profil(self):
        print(f"Username : {self.username}")
        print(f"Role     : {self.role.capitalize()}")
        if self.ref_id:
            print(f"ID Ref   : {self.ref_id}")

    def daftar_menu(self):
        return []

    def to_dict(self):
        return {
            "username": self.username,
            "password": self._password,
            "role": self.role,
            "ref_id": self.ref_id,
        }


class Admin(Pengguna):
    def __init__(self, username, password, ref_id=None):
        super().__init__(username, password, "admin", ref_id)

    def daftar_menu(self):
        return [
            "CRUD Mahasiswa",
            "CRUD Dosen",
            "CRUD Mata Kuliah",
            "Kelola Kelas & Dosen Pengampu",
            "Atur Jadwal Kelas",
            "Lihat Peserta Kelas",
            "Laporan Akademik",
            "Logout",
        ]


class Dosen(Pengguna):
    def __init__(self, username, password, ref_id):
        super().__init__(username, password, "dosen", ref_id)

    def tampilkan_profil(self):
        print("=== Profil Dosen ===")
        print(f"Username : {self.username}")
        print(f"NIDN     : {self.ref_id}")

    def daftar_menu(self):
        return [
            "Profil Dosen",
            "Jadwal Mengajar",
            "Daftar Mahasiswa per Kelas",
            "Input Nilai",
            "Ubah Nilai",
            "Rekap Nilai Kelas",
            "Logout",
        ]


class Mahasiswa(Pengguna):
    def __init__(self, username, password, ref_id):
        super().__init__(username, password, "mahasiswa", ref_id)

    def tampilkan_profil(self):
        print("=== Profil Mahasiswa ===")
        print(f"Username : {self.username}")
        print(f"NIM      : {self.ref_id}")

    def daftar_menu(self):
        return [
            "Profil Mahasiswa",
            "Lihat Mata Kuliah & Kelas Tersedia",
            "Pengisian KRS",
            "Lihat KRS & Total SKS",
            "Lihat Jadwal KRS",
            "Lihat Nilai per Mata Kuliah",
            "Transkrip Nilai & IPK",
            "Logout",
        ]