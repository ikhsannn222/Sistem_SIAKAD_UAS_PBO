from datetime import datetime

from models.krs import KRS


class KRSService:
    """Mengelola penyimpanan dan proses pengisian/pembatalan KRS mahasiswa."""

    def __init__(
        self,
        storage,
        mahasiswa_service=None,
        mata_kuliah_service=None,
        kelas_kuliah_service=None,
        file_krs="krs.json",
        file_nilai="nilai.json",
        maks_sks=KRS.MAKS_SKS,
        semester_default=KRS.SEMESTER_DEFAULT,
    ):
        self.storage = storage
        self.mahasiswa_service = mahasiswa_service
        self.mata_kuliah_service = mata_kuliah_service
        self.kelas_kuliah_service = kelas_kuliah_service
        self.file_krs = file_krs
        self.file_nilai = file_nilai
        self.maks_sks = maks_sks
        self.semester_default = semester_default

    def _muat_mentah(self):
        data = self.storage.baca(self.file_krs, default=[])
        if not isinstance(data, list):
            return []
        return [item for item in data if isinstance(item, dict)]

    def _peta_mk(self):
        if self.mata_kuliah_service is None:
            return {}
        return {
            str(mk.kode).strip().lower(): mk
            for mk in self.mata_kuliah_service.semua()
        }

    def _peta_kelas(self):
        if self.kelas_kuliah_service is None:
            return {}
        return {
            str(kelas.kode_kelas).strip().lower(): kelas
            for kelas in self.kelas_kuliah_service.semua()
        }

    def semua(self):
        return [KRS.from_dict(item) for item in self._muat_mentah()]

    def ambil_by_nim(self, nim):
        target = str(nim).strip().lower()
        return [
            item
            for item in self.semua()
            if str(item.nim).strip().lower() == target
        ]

    def ambil_by_kelas(self, kode_kelas):
        target = str(kode_kelas).strip().lower()
        return [
            item
            for item in self.semua()
            if str(item.kode_kelas).strip().lower() == target
        ]

    def hitung_peserta_kelas(self, kode_kelas):
        nim_unik = {
            str(item.nim).strip().lower()
            for item in self.ambil_by_kelas(kode_kelas)
            if str(item.nim).strip()
        }
        return len(nim_unik)

    def total_sks_mahasiswa(self, nim):
        peta_mk = self._peta_mk()
        peta_kelas = self._peta_kelas()
        total = 0
        for item in self.ambil_by_nim(nim):
            kode_mk = str(item.kode_mk).strip()
            if not kode_mk:
                kelas = peta_kelas.get(str(item.kode_kelas).strip().lower())
                if kelas is not None:
                    kode_mk = str(kelas.kode_mk).strip()
            mk = peta_mk.get(kode_mk.lower()) if kode_mk else None
            if mk is not None and mk.sks is not None:
                total += int(mk.sks)
        return total

    def _siapkan_validasi(self, nim, kode_kelas):
        nim_bersih = str(nim).strip()
        kode_kelas_bersih = str(kode_kelas).strip()
        if not nim_bersih or not kode_kelas_bersih:
            return None, "NIM mahasiswa dan kode kelas tidak boleh kosong."

        if self.mahasiswa_service is not None:
            mhs = self.mahasiswa_service.cari_by_nim(nim_bersih)
            if mhs is None:
                return None, f"Mahasiswa dengan NIM '{nim_bersih}' tidak ditemukan."
            nim_bersih = mhs.nim

        if self.kelas_kuliah_service is None:
            return None, "Layanan kelas perkuliahan belum tersedia."

        kelas = self.kelas_kuliah_service.cari_by_kode(kode_kelas_bersih)
        if kelas is None:
            return None, f"Kelas dengan kode '{kode_kelas_bersih}' tidak ditemukan."

        peta_mk = self._peta_mk()
        mk = peta_mk.get(str(kelas.kode_mk).strip().lower())
        if self.mata_kuliah_service is not None and mk is None:
            return None, f"Mata kuliah dengan kode '{kelas.kode_mk}' tidak ditemukan."

        nama_mk = mk.nama if mk is not None else "-"
        sks_baru = int(mk.sks) if mk is not None and mk.sks is not None else 0

        daftar_krs_mhs = self.ambil_by_nim(nim_bersih)
        peta_kelas = self._peta_kelas()
        daftar_kelas_diambil = [
            peta_kelas.get(str(item.kode_kelas).strip().lower())
            for item in daftar_krs_mhs
        ]
        total_sks_saat_ini = self.total_sks_mahasiswa(nim_bersih)
        jumlah_peserta = self.hitung_peserta_kelas(kelas.kode_kelas)

        valid, pesan = KRS.validasi_pengambilan(
            nim=nim_bersih,
            kelas_baru=kelas,
            sks_baru=sks_baru,
            daftar_krs_mahasiswa=daftar_krs_mhs,
            daftar_kelas_diambil=daftar_kelas_diambil,
            jumlah_peserta_kelas=jumlah_peserta,
            total_sks_saat_ini=total_sks_saat_ini,
            maks_sks=self.maks_sks,
        )
        if not valid:
            return None, pesan

        return {
            "nim": nim_bersih,
            "kelas": kelas,
            "nama_mk": nama_mk,
            "sks": sks_baru,
            "total_sks_saat_ini": total_sks_saat_ini,
            "total_sks_baru": total_sks_saat_ini + sks_baru,
        }, None

    def cek_kelayakan_ambil(self, nim, kode_kelas):
        """Memeriksa apakah mahasiswa boleh mengambil kelas tertentu tanpa menyimpan."""
        return self._siapkan_validasi(nim, kode_kelas)

    def ambil_kelas(self, nim, kode_kelas, semester=None):
        info, pesan = self._siapkan_validasi(nim, kode_kelas)
        if info is None:
            return False, pesan

        kelas = info["kelas"]
        semester_bersih = str(semester).strip() if semester is not None else ""
        if not semester_bersih:
            semester_bersih = self.semester_default

        krs_baru = KRS(
            nim=info["nim"],
            kode_kelas=kelas.kode_kelas,
            kode_mk=kelas.kode_mk,
            semester=semester_bersih,
            status=KRS.STATUS_AKTIF,
            tanggal_ambil=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )

        daftar = self._muat_mentah()
        daftar.append(krs_baru.to_dict())
        self.storage.simpan(self.file_krs, daftar)

        label_mk = (
            f"{kelas.kode_mk} - {info['nama_mk']}"
            if info["nama_mk"] != "-"
            else kelas.kode_mk
        )
        return (
            True,
            f"Kelas '{kelas.kode_kelas}' ({label_mk}, {info['sks']} SKS) berhasil diambil "
            f"pada semester {semester_bersih}. Total SKS: {info['total_sks_baru']}/{self.maks_sks}.",
        )

    def batalkan_kelas(self, nim, kode_kelas):
        nim_bersih = str(nim).strip()
        kode_kelas_bersih = str(kode_kelas).strip()
        if not nim_bersih or not kode_kelas_bersih:
            return False, "NIM mahasiswa dan kode kelas tidak boleh kosong."

        target_nim = nim_bersih.lower()
        target_kelas = kode_kelas_bersih.lower()

        daftar = self._muat_mentah()
        indeks = None
        for i, item in enumerate(daftar):
            if (
                str(item.get("nim", "")).strip().lower() == target_nim
                and str(item.get("kode_kelas", "")).strip().lower() == target_kelas
            ):
                indeks = i
                break

        if indeks is None:
            return (
                False,
                f"Kelas '{kode_kelas_bersih}' tidak ditemukan dalam KRS Anda.",
            )

        data_dihapus = daftar[indeks]
        kode_kelas_asli = str(data_dihapus.get("kode_kelas", kode_kelas_bersih)).strip()

        daftar_nilai = self.storage.baca(self.file_nilai, default=[])
        if isinstance(daftar_nilai, list):
            sudah_dinilai = any(
                isinstance(n, dict)
                and str(n.get("nim", "")).strip().lower() == target_nim
                and str(n.get("kode_kelas", "")).strip().lower() == target_kelas
                for n in daftar_nilai
            )
            if sudah_dinilai:
                return (
                    False,
                    f"Kelas '{kode_kelas_asli}' tidak dapat dibatalkan karena sudah memiliki nilai.",
                )

        daftar.pop(indeks)
        self.storage.simpan(self.file_krs, daftar)

        total_sks = self.total_sks_mahasiswa(nim_bersih)
        return (
            True,
            f"Kelas '{kode_kelas_asli}' berhasil dibatalkan dari KRS. "
            f"Total SKS sekarang: {total_sks}/{self.maks_sks}.",
        )
