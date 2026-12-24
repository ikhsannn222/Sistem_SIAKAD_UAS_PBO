import math

from models.nilai import Nilai


class NilaiService:
    """Mengelola penyimpanan dan validasi input nilai mahasiswa."""

    NILAI_MIN = 0.0
    NILAI_MAX = 100.0

    def __init__(
        self,
        storage,
        kelas_kuliah_service=None,
        laporan_service=None,
        file_nilai="nilai.json",
    ):
        self.storage = storage
        self.kelas_kuliah_service = kelas_kuliah_service
        self.laporan_service = laporan_service
        self.file_nilai = file_nilai

    def _muat_mentah(self):
        data = self.storage.baca(self.file_nilai, default=[])
        if not isinstance(data, list):
            return []
        return [item for item in data if isinstance(item, dict)]

    @classmethod
    def _validasi_komponen(cls, nilai, nama_komponen):
        if isinstance(nilai, bool) or nilai is None:
            return None, f"Nilai {nama_komponen} harus berupa angka ({cls.NILAI_MIN:g}-{cls.NILAI_MAX:g})."
        teks = str(nilai).strip().replace(",", ".")
        try:
            angka = float(teks)
        except (ValueError, TypeError):
            return None, f"Nilai {nama_komponen} harus berupa angka ({cls.NILAI_MIN:g}-{cls.NILAI_MAX:g})."
        if not math.isfinite(angka):
            return None, f"Nilai {nama_komponen} harus berupa angka yang valid."
        if angka < cls.NILAI_MIN or angka > cls.NILAI_MAX:
            return None, f"Nilai {nama_komponen} harus berada di rentang {cls.NILAI_MIN:g}-{cls.NILAI_MAX:g}."
        return angka, None

    def semua(self):
        return [Nilai.from_dict(item) for item in self._muat_mentah()]

    def cari(self, nim, kode_kelas):
        target_nim = str(nim).strip().lower()
        target_kelas = str(kode_kelas).strip().lower()
        for item in self.semua():
            if (
                str(item.nim).strip().lower() == target_nim
                and str(item.kode_kelas).strip().lower() == target_kelas
            ):
                return item
        return None

    def input_nilai(self, nidn_dosen, kode_kelas, nim, kehadiran, tugas, uts, uas):
        kode_kelas = str(kode_kelas).strip()
        nim = str(nim).strip()
        if not kode_kelas or not nim:
            return False, "Kode kelas dan NIM mahasiswa tidak boleh kosong."

        kode_mk = ""
        if self.kelas_kuliah_service is not None:
            kelas = self.kelas_kuliah_service.cari_by_kode(kode_kelas)
            if kelas is None:
                return False, f"Kelas dengan kode '{kode_kelas}' tidak ditemukan."
            if str(kelas.nidn_dosen).strip().lower() != str(nidn_dosen).strip().lower():
                return (
                    False,
                    f"Akses ditolak: kelas '{kelas.kode_kelas}' bukan kelas yang Anda ampu.",
                )
            kode_kelas = kelas.kode_kelas
            kode_mk = kelas.kode_mk

        if self.laporan_service is not None:
            peserta = self.laporan_service.mahasiswa_pengambil_kelas(kode_kelas)
            nim_cocok = None
            for item in peserta:
                if str(item.get("nim", "")).strip().lower() == nim.lower():
                    nim_cocok = str(item.get("nim", "")).strip()
                    break
            if nim_cocok is None:
                return (
                    False,
                    f"Mahasiswa dengan NIM '{nim}' tidak terdaftar pada kelas '{kode_kelas}'.",
                )
            nim = nim_cocok

        komponen_tervalidasi = {}
        for nama, mentah in (
            ("kehadiran", kehadiran),
            ("tugas", tugas),
            ("UTS", uts),
            ("UAS", uas),
        ):
            angka, err = self._validasi_komponen(mentah, nama)
            if err is not None:
                return False, err
            komponen_tervalidasi[nama] = angka

        if self.cari(nim, kode_kelas) is not None:
            return (
                False,
                f"Nilai untuk mahasiswa NIM '{nim}' pada kelas '{kode_kelas}' sudah ada. "
                "Gunakan menu Ubah Nilai Mahasiswa untuk memperbarui.",
            )

        nilai_baru = Nilai(
            nim=nim,
            kode_kelas=kode_kelas,
            kode_mk=kode_mk,
            kehadiran=komponen_tervalidasi["kehadiran"],
            tugas=komponen_tervalidasi["tugas"],
            uts=komponen_tervalidasi["UTS"],
            uas=komponen_tervalidasi["UAS"],
        )

        daftar = self._muat_mentah()
        daftar.append(nilai_baru.to_dict())
        self.storage.simpan(self.file_nilai, daftar)

        return (
            True,
            f"Nilai mahasiswa NIM '{nim}' pada kelas '{kode_kelas}' berhasil disimpan. "
            f"NA: {nilai_baru.nilai_akhir:.2f} (Huruf: {nilai_baru.nilai_huruf}).",
        )
