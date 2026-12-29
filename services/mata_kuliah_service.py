from models.mata_kuliah import MataKuliah


class MataKuliahService:
    """Mengelola CRUD data mata kuliah di file JSON."""

    SKS_MIN = 1
    SKS_MAX = 6

    def __init__(
        self,
        storage,
        file_mata_kuliah="mata_kuliah.json",
        file_kelas="kelas_kuliah.json",
    ):
        self.storage = storage
        self.file_mata_kuliah = file_mata_kuliah
        self.file_kelas = file_kelas

    def _muat_mentah(self):
        data = self.storage.baca(self.file_mata_kuliah, default=[])
        return data if isinstance(data, list) else []

    @classmethod
    def _validasi_sks(cls, sks):
        if isinstance(sks, bool):
            return None
        try:
            nilai = int(str(sks).strip())
        except (ValueError, TypeError):
            return None
        if cls.SKS_MIN <= nilai <= cls.SKS_MAX:
            return nilai
        return None

    def semua(self):
        return [MataKuliah.from_dict(item) for item in self._muat_mentah()]

    def cari_by_kode(self, kode):
        target = str(kode).strip().lower()
        for mk in self.semua():
            if str(mk.kode).strip().lower() == target:
                return mk
        return None

    def tambah(self, kode, nama, sks):
        kode = str(kode).strip()
        nama = str(nama).strip()

        if not kode or not nama:
            return False, "Kode dan nama mata kuliah tidak boleh kosong."

        nilai_sks = self._validasi_sks(sks)
        if nilai_sks is None:
            return False, f"SKS harus berupa angka bulat ({self.SKS_MIN}-{self.SKS_MAX})."

        daftar_mk = self._muat_mentah()
        for item in daftar_mk:
            if str(item.get("kode", "")).strip().lower() == kode.lower():
                return False, f"Kode mata kuliah '{kode}' sudah terdaftar."

        mk_baru = MataKuliah(kode=kode, nama=nama, sks=nilai_sks)
        daftar_mk.append(mk_baru.to_dict())
        self.storage.simpan(self.file_mata_kuliah, daftar_mk)

        return True, f"Mata kuliah '{nama}' (Kode {kode}, {nilai_sks} SKS) berhasil ditambahkan."

    def ubah(self, kode, nama=None, sks=None):
        target = str(kode).strip().lower()
        daftar_mk = self._muat_mentah()

        indeks = None
        for i, item in enumerate(daftar_mk):
            if str(item.get("kode", "")).strip().lower() == target:
                indeks = i
                break

        if indeks is None:
            return False, f"Mata kuliah dengan kode '{kode}' tidak ditemukan."

        data_lama = daftar_mk[indeks]
        nama_baru = str(nama).strip() if nama is not None and str(nama).strip() else data_lama["nama"]

        if sks is not None and str(sks).strip() != "":
            sks_baru = self._validasi_sks(sks)
            if sks_baru is None:
                return False, f"SKS harus berupa angka bulat ({self.SKS_MIN}-{self.SKS_MAX})."
        else:
            sks_baru = data_lama["sks"]

        daftar_mk[indeks] = {
            "kode": data_lama["kode"],
            "nama": nama_baru,
            "sks": sks_baru,
        }
        self.storage.simpan(self.file_mata_kuliah, daftar_mk)

        return True, f"Data mata kuliah kode '{data_lama['kode']}' berhasil diperbarui."

    def hapus(self, kode):
        target = str(kode).strip().lower()
        daftar_mk = self._muat_mentah()

        mk_terhapus = None
        daftar_mk_baru = []
        for item in daftar_mk:
            if str(item.get("kode", "")).strip().lower() == target:
                mk_terhapus = item
            else:
                daftar_mk_baru.append(item)

        if mk_terhapus is None:
            return False, f"Mata kuliah dengan kode '{kode}' tidak ditemukan."

        daftar_kelas = self.storage.baca(self.file_kelas, default=[])
        if isinstance(daftar_kelas, list):
            kelas_terkait = [
                str(k.get("kode_kelas", "")).strip()
                for k in daftar_kelas
                if isinstance(k, dict)
                and str(k.get("kode_mk", "")).strip().lower() == target
            ]
            if kelas_terkait:
                daftar_kode = ", ".join(kelas_terkait)
                return (
                    False,
                    f"Mata kuliah '{mk_terhapus['nama']}' (Kode {mk_terhapus['kode']}) "
                    f"tidak dapat dihapus karena masih digunakan pada kelas: {daftar_kode}.",
                )

        self.storage.simpan(self.file_mata_kuliah, daftar_mk_baru)

        return (
            True,
            f"Mata kuliah '{mk_terhapus['nama']}' (Kode {mk_terhapus['kode']}) berhasil dihapus.",
        )
