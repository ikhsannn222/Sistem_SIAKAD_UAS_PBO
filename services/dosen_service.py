from models.pengguna import Dosen


class DosenService:
    """Mengelola CRUD data dosen dan sinkronisasi akun login di users.json."""

    PASSWORD_DEFAULT = "123"

    def __init__(
        self,
        storage,
        file_dosen="dosen.json",
        file_users="users.json",
        file_kelas="kelas_kuliah.json",
    ):
        self.storage = storage
        self.file_dosen = file_dosen
        self.file_users = file_users
        self.file_kelas = file_kelas

    def _muat_mentah_dosen(self):
        data = self.storage.baca(self.file_dosen, default=[])
        return data if isinstance(data, list) else []

    def _muat_mentah_users(self):
        data = self.storage.baca(self.file_users, default=[])
        return data if isinstance(data, list) else []

    def semua(self):
        return [Dosen.from_dosen_dict(item) for item in self._muat_mentah_dosen()]

    def cari_by_nidn(self, nidn):
        target = str(nidn).strip().lower()
        for dosen in self.semua():
            if str(dosen.nidn).strip().lower() == target:
                return dosen
        return None

    def tambah(self, nidn, nama, prodi, username=None, password=None):
        nidn = str(nidn).strip()
        nama = str(nama).strip()
        prodi = str(prodi).strip()

        if not nidn or not nama or not prodi:
            return False, "NIDN, nama, dan program studi tidak boleh kosong."

        daftar_dosen = self._muat_mentah_dosen()
        for item in daftar_dosen:
            if str(item.get("nidn", "")).strip().lower() == nidn.lower():
                return False, f"NIDN '{nidn}' sudah terdaftar."

        username_akun = str(username).strip() if username is not None else ""
        if not username_akun:
            username_akun = nidn
        password_akun = str(password).strip() if password is not None else ""
        if not password_akun:
            password_akun = self.PASSWORD_DEFAULT

        daftar_users = self._muat_mentah_users()
        for user in daftar_users:
            if str(user.get("username", "")).strip().lower() == username_akun.lower():
                return False, f"Username '{username_akun}' sudah digunakan."

        dosen_baru = Dosen(
            username=username_akun,
            password=password_akun,
            ref_id=nidn,
            nama=nama,
            prodi=prodi,
            nidn=nidn,
        )

        daftar_dosen.append(dosen_baru.to_dosen_dict())
        daftar_users.append(dosen_baru.to_dict())

        self.storage.simpan(self.file_dosen, daftar_dosen)
        self.storage.simpan(self.file_users, daftar_users)

        return (
            True,
            f"Dosen '{nama}' (NIDN {nidn}) berhasil ditambahkan. "
            f"Akun login: username='{username_akun}', password='{password_akun}'.",
        )

    def ubah(self, nidn, nama=None, prodi=None):
        target = str(nidn).strip().lower()
        daftar_dosen = self._muat_mentah_dosen()

        indeks = None
        for i, item in enumerate(daftar_dosen):
            if str(item.get("nidn", "")).strip().lower() == target:
                indeks = i
                break

        if indeks is None:
            return False, f"Dosen dengan NIDN '{nidn}' tidak ditemukan."

        data_lama = daftar_dosen[indeks]
        nama_baru = str(nama).strip() if nama is not None and str(nama).strip() else data_lama["nama"]
        prodi_baru = str(prodi).strip() if prodi is not None and str(prodi).strip() else data_lama["prodi"]

        daftar_dosen[indeks] = {
            "nidn": data_lama["nidn"],
            "nama": nama_baru,
            "prodi": prodi_baru,
        }
        self.storage.simpan(self.file_dosen, daftar_dosen)

        daftar_users = self._muat_mentah_users()
        ada_perubahan_user = False
        for user in daftar_users:
            if (
                str(user.get("role", "")).lower() == "dosen"
                and str(user.get("ref_id", "")).strip().lower() == target
            ):
                user["nama"] = nama_baru
                ada_perubahan_user = True
        if ada_perubahan_user:
            self.storage.simpan(self.file_users, daftar_users)

        return True, f"Data dosen NIDN '{data_lama['nidn']}' berhasil diperbarui."

    def hapus(self, nidn):
        target = str(nidn).strip().lower()
        daftar_dosen = self._muat_mentah_dosen()

        dosen_terhapus = None
        daftar_dosen_baru = []
        for item in daftar_dosen:
            if str(item.get("nidn", "")).strip().lower() == target:
                dosen_terhapus = item
            else:
                daftar_dosen_baru.append(item)

        if dosen_terhapus is None:
            return False, f"Dosen dengan NIDN '{nidn}' tidak ditemukan."

        daftar_kelas = self.storage.baca(self.file_kelas, default=[])
        if isinstance(daftar_kelas, list):
            kelas_terkait = [
                str(k.get("kode_kelas", "")).strip()
                for k in daftar_kelas
                if isinstance(k, dict)
                and str(k.get("nidn_dosen", "")).strip().lower() == target
            ]
            if kelas_terkait:
                daftar_kode = ", ".join(kelas_terkait)
                return (
                    False,
                    f"Dosen '{dosen_terhapus['nama']}' (NIDN {dosen_terhapus['nidn']}) "
                    f"tidak dapat dihapus karena masih mengampu kelas: {daftar_kode}.",
                )

        self.storage.simpan(self.file_dosen, daftar_dosen_baru)

        daftar_users = self._muat_mentah_users()
        daftar_users_baru = [
            user
            for user in daftar_users
            if not (
                str(user.get("role", "")).lower() == "dosen"
                and str(user.get("ref_id", "")).strip().lower() == target
            )
        ]
        self.storage.simpan(self.file_users, daftar_users_baru)

        return (
            True,
            f"Dosen '{dosen_terhapus['nama']}' (NIDN {dosen_terhapus['nidn']}) "
            f"beserta akun loginnya berhasil dihapus.",
        )
