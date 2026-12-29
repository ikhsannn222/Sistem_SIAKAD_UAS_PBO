from models.pengguna import Mahasiswa


class MahasiswaService:
    """Mengelola CRUD data mahasiswa dan sinkronisasi akun login di users.json."""

    TAHUN_MIN = 1900
    TAHUN_MAX = 2100
    PASSWORD_DEFAULT = "123"

    def __init__(
        self,
        storage,
        file_mahasiswa="mahasiswa.json",
        file_users="users.json",
        file_krs="krs.json",
        file_nilai="nilai.json",
    ):
        self.storage = storage
        self.file_mahasiswa = file_mahasiswa
        self.file_users = file_users
        self.file_krs = file_krs
        self.file_nilai = file_nilai

    def _muat_mentah_mahasiswa(self):
        data = self.storage.baca(self.file_mahasiswa, default=[])
        return data if isinstance(data, list) else []

    def _muat_mentah_users(self):
        data = self.storage.baca(self.file_users, default=[])
        return data if isinstance(data, list) else []

    @classmethod
    def _validasi_angkatan(cls, angkatan):
        if isinstance(angkatan, bool):
            return None
        try:
            tahun = int(str(angkatan).strip())
        except (ValueError, TypeError):
            return None
        if cls.TAHUN_MIN <= tahun <= cls.TAHUN_MAX:
            return tahun
        return None

    def semua(self):
        return [Mahasiswa.from_mahasiswa_dict(item) for item in self._muat_mentah_mahasiswa()]

    def cari_by_nim(self, nim):
        target = str(nim).strip().lower()
        for mhs in self.semua():
            if str(mhs.nim).strip().lower() == target:
                return mhs
        return None

    def tambah(self, nim, nama, prodi, angkatan, username=None, password=None):
        nim = str(nim).strip()
        nama = str(nama).strip()
        prodi = str(prodi).strip()

        if not nim or not nama or not prodi:
            return False, "NIM, nama, dan prodi tidak boleh kosong."

        tahun_angkatan = self._validasi_angkatan(angkatan)
        if tahun_angkatan is None:
            return False, f"Angkatan harus berupa tahun angka ({self.TAHUN_MIN}-{self.TAHUN_MAX})."

        daftar_mhs = self._muat_mentah_mahasiswa()
        for item in daftar_mhs:
            if str(item.get("nim", "")).strip().lower() == nim.lower():
                return False, f"NIM '{nim}' sudah terdaftar."

        username_akun = str(username).strip() if username is not None else ""
        if not username_akun:
            username_akun = nim
        password_akun = str(password).strip() if password is not None else ""
        if not password_akun:
            password_akun = self.PASSWORD_DEFAULT

        daftar_users = self._muat_mentah_users()
        for user in daftar_users:
            if str(user.get("username", "")).strip().lower() == username_akun.lower():
                return False, f"Username '{username_akun}' sudah digunakan."

        mhs_baru = Mahasiswa(
            username=username_akun,
            password=password_akun,
            ref_id=nim,
            nama=nama,
            nim=nim,
            prodi=prodi,
            angkatan=tahun_angkatan,
        )

        daftar_mhs.append(mhs_baru.to_mahasiswa_dict())
        daftar_users.append(mhs_baru.to_dict())

        self.storage.simpan(self.file_mahasiswa, daftar_mhs)
        self.storage.simpan(self.file_users, daftar_users)

        return (
            True,
            f"Mahasiswa '{nama}' (NIM {nim}) berhasil ditambahkan. "
            f"Akun login: username='{username_akun}', password='{password_akun}'.",
        )

    def ubah(self, nim, nama=None, prodi=None, angkatan=None):
        target = str(nim).strip().lower()
        daftar_mhs = self._muat_mentah_mahasiswa()

        indeks = None
        for i, item in enumerate(daftar_mhs):
            if str(item.get("nim", "")).strip().lower() == target:
                indeks = i
                break

        if indeks is None:
            return False, f"Mahasiswa dengan NIM '{nim}' tidak ditemukan."

        data_lama = daftar_mhs[indeks]
        nama_baru = str(nama).strip() if nama is not None and str(nama).strip() else data_lama["nama"]
        prodi_baru = str(prodi).strip() if prodi is not None and str(prodi).strip() else data_lama["prodi"]

        if angkatan is not None and str(angkatan).strip() != "":
            tahun_baru = self._validasi_angkatan(angkatan)
            if tahun_baru is None:
                return False, f"Angkatan harus berupa tahun angka ({self.TAHUN_MIN}-{self.TAHUN_MAX})."
        else:
            tahun_baru = data_lama["angkatan"]

        daftar_mhs[indeks] = {
            "nim": data_lama["nim"],
            "nama": nama_baru,
            "prodi": prodi_baru,
            "angkatan": tahun_baru,
        }
        self.storage.simpan(self.file_mahasiswa, daftar_mhs)

        daftar_users = self._muat_mentah_users()
        ada_perubahan_user = False
        for user in daftar_users:
            if (
                str(user.get("role", "")).lower() == "mahasiswa"
                and str(user.get("ref_id", "")).strip().lower() == target
            ):
                user["nama"] = nama_baru
                ada_perubahan_user = True
        if ada_perubahan_user:
            self.storage.simpan(self.file_users, daftar_users)

        return True, f"Data mahasiswa NIM '{data_lama['nim']}' berhasil diperbarui."

    def hapus(self, nim):
        target = str(nim).strip().lower()
        daftar_mhs = self._muat_mentah_mahasiswa()

        mhs_terhapus = None
        daftar_mhs_baru = []
        for item in daftar_mhs:
            if str(item.get("nim", "")).strip().lower() == target:
                mhs_terhapus = item
            else:
                daftar_mhs_baru.append(item)

        if mhs_terhapus is None:
            return False, f"Mahasiswa dengan NIM '{nim}' tidak ditemukan."

        daftar_krs = self.storage.baca(self.file_krs, default=[])
        if isinstance(daftar_krs, list):
            krs_terkait = [
                item
                for item in daftar_krs
                if isinstance(item, dict)
                and str(item.get("nim", "")).strip().lower() == target
            ]
            if krs_terkait:
                return (
                    False,
                    f"Mahasiswa '{mhs_terhapus['nama']}' (NIM {mhs_terhapus['nim']}) "
                    f"tidak dapat dihapus karena masih memiliki {len(krs_terkait)} data KRS.",
                )

        daftar_nilai = self.storage.baca(self.file_nilai, default=[])
        if isinstance(daftar_nilai, list):
            nilai_terkait = [
                item
                for item in daftar_nilai
                if isinstance(item, dict)
                and str(item.get("nim", "")).strip().lower() == target
            ]
            if nilai_terkait:
                return (
                    False,
                    f"Mahasiswa '{mhs_terhapus['nama']}' (NIM {mhs_terhapus['nim']}) "
                    f"tidak dapat dihapus karena masih memiliki {len(nilai_terkait)} data nilai.",
                )

        self.storage.simpan(self.file_mahasiswa, daftar_mhs_baru)

        daftar_users = self._muat_mentah_users()
        daftar_users_baru = [
            user
            for user in daftar_users
            if not (
                str(user.get("role", "")).lower() == "mahasiswa"
                and str(user.get("ref_id", "")).strip().lower() == target
            )
        ]
        self.storage.simpan(self.file_users, daftar_users_baru)

        return (
            True,
            f"Mahasiswa '{mhs_terhapus['nama']}' (NIM {mhs_terhapus['nim']}) "
            f"beserta akun loginnya berhasil dihapus.",
        )
