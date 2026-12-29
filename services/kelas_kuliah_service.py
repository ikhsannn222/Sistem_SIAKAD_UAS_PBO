import re

from models.kelas_kuliah import KelasKuliah


class KelasKuliahService:
    """Mengelola data kelas perkuliahan, dosen pengampu, kapasitas, dan jadwal."""

    KAPASITAS_MIN = 1
    KAPASITAS_MAX = 200
    DAFTAR_HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu")
    _POLA_JAM = re.compile(r"^(\d{2}):(\d{2})\s*-\s*(\d{2}):(\d{2})$")

    def __init__(
        self,
        storage,
        mata_kuliah_service=None,
        dosen_service=None,
        file_kelas="kelas_kuliah.json",
        file_krs="krs.json",
        file_nilai="nilai.json",
    ):
        self.storage = storage
        self.mata_kuliah_service = mata_kuliah_service
        self.dosen_service = dosen_service
        self.file_kelas = file_kelas
        self.file_krs = file_krs
        self.file_nilai = file_nilai

    def _muat_mentah(self):
        data = self.storage.baca(self.file_kelas, default=[])
        return data if isinstance(data, list) else []

    @classmethod
    def _validasi_kapasitas(cls, kapasitas):
        if isinstance(kapasitas, bool):
            return None
        try:
            nilai = int(str(kapasitas).strip())
        except (ValueError, TypeError):
            return None
        if cls.KAPASITAS_MIN <= nilai <= cls.KAPASITAS_MAX:
            return nilai
        return None

    @classmethod
    def _normalisasi_hari(cls, hari):
        target = str(hari).strip().lower()
        for nama_hari in cls.DAFTAR_HARI:
            if nama_hari.lower() == target:
                return nama_hari
        return None

    @classmethod
    def _parse_jam(cls, jam):
        teks = str(jam).strip()
        match = cls._POLA_JAM.match(teks)
        if not match:
            return None
        jam_mulai, mnt_mulai, jam_selesai, mnt_selesai = (int(g) for g in match.groups())
        if not (0 <= jam_mulai <= 23 and 0 <= mnt_mulai <= 59):
            return None
        if not (0 <= jam_selesai <= 23 and 0 <= mnt_selesai <= 59):
            return None
        total_mulai = jam_mulai * 60 + mnt_mulai
        total_selesai = jam_selesai * 60 + mnt_selesai
        if total_mulai >= total_selesai:
            return None
        normal = f"{jam_mulai:02d}:{mnt_mulai:02d}-{jam_selesai:02d}:{mnt_selesai:02d}"
        return normal, total_mulai, total_selesai

    def _cek_bentrok_jadwal(self, kode_kelas_target, nidn_dosen, hari, jam_normal, ruangan, daftar_kelas):
        parsed_baru = self._parse_jam(jam_normal)
        if parsed_baru is None:
            return None
        _, mulai_baru, selesai_baru = parsed_baru
        target_lower = str(kode_kelas_target).strip().lower()
        hari_lower = str(hari).strip().lower()
        ruangan_lower = str(ruangan).strip().lower()
        nidn_lower = str(nidn_dosen).strip().lower()

        for item in daftar_kelas:
            kode_lain = str(item.get("kode_kelas", "")).strip()
            if kode_lain.lower() == target_lower:
                continue
            hari_lain = str(item.get("hari", "")).strip()
            jam_lain = str(item.get("jam", "")).strip()
            ruangan_lain = str(item.get("ruangan", "")).strip()
            if not (hari_lain and jam_lain and ruangan_lain):
                continue
            if hari_lain.lower() != hari_lower:
                continue

            parsed_lain = self._parse_jam(jam_lain)
            if parsed_lain is None:
                continue
            _, mulai_lain, selesai_lain = parsed_lain
            if not (mulai_baru < selesai_lain and mulai_lain < selesai_baru):
                continue

            if ruangan_lain.lower() == ruangan_lower:
                return (
                    f"Jadwal bentrok: ruangan '{ruangan}' sudah dipakai oleh kelas "
                    f"'{kode_lain}' pada {hari} {jam_lain}."
                )
            if str(item.get("nidn_dosen", "")).strip().lower() == nidn_lower:
                return (
                    f"Jadwal bentrok: dosen NIDN '{nidn_dosen}' sudah mengajar kelas "
                    f"'{kode_lain}' pada {hari} {jam_lain}."
                )
        return None

    def semua(self):
        return [KelasKuliah.from_dict(item) for item in self._muat_mentah()]

    def cari_by_kode(self, kode_kelas):
        target = str(kode_kelas).strip().lower()
        for kelas in self.semua():
            if str(kelas.kode_kelas).strip().lower() == target:
                return kelas
        return None

    def cari_by_dosen(self, nidn_dosen):
        target = str(nidn_dosen).strip().lower()
        return [
            kelas
            for kelas in self.semua()
            if str(kelas.nidn_dosen).strip().lower() == target
        ]

    def tambah(self, kode_kelas, kode_mk, nidn_dosen, kapasitas):
        kode_kelas = str(kode_kelas).strip()
        kode_mk = str(kode_mk).strip()
        nidn_dosen = str(nidn_dosen).strip()

        if not kode_kelas or not kode_mk or not nidn_dosen:
            return False, "Kode kelas, kode mata kuliah, dan NIDN dosen tidak boleh kosong."

        nilai_kapasitas = self._validasi_kapasitas(kapasitas)
        if nilai_kapasitas is None:
            return (
                False,
                f"Kapasitas harus berupa angka bulat ({self.KAPASITAS_MIN}-{self.KAPASITAS_MAX}).",
            )

        if self.mata_kuliah_service is not None:
            mk = self.mata_kuliah_service.cari_by_kode(kode_mk)
            if mk is None:
                return False, f"Mata kuliah dengan kode '{kode_mk}' tidak ditemukan."
            kode_mk = mk.kode

        if self.dosen_service is not None:
            dosen = self.dosen_service.cari_by_nidn(nidn_dosen)
            if dosen is None:
                return False, f"Dosen dengan NIDN '{nidn_dosen}' tidak ditemukan."
            nidn_dosen = dosen.nidn

        daftar_kelas = self._muat_mentah()
        for item in daftar_kelas:
            if str(item.get("kode_kelas", "")).strip().lower() == kode_kelas.lower():
                return False, f"Kode kelas '{kode_kelas}' sudah terdaftar."

        kelas_baru = KelasKuliah(
            kode_kelas=kode_kelas,
            kode_mk=kode_mk,
            nidn_dosen=nidn_dosen,
            kapasitas=nilai_kapasitas,
        )
        daftar_kelas.append(kelas_baru.to_dict())
        self.storage.simpan(self.file_kelas, daftar_kelas)

        return (
            True,
            f"Kelas '{kode_kelas}' (MK {kode_mk}, Dosen NIDN {nidn_dosen}, "
            f"Kapasitas {nilai_kapasitas}) berhasil dibuat.",
        )

    def ubah(self, kode_kelas, kode_mk=None, nidn_dosen=None, kapasitas=None):
        target = str(kode_kelas).strip().lower()
        daftar_kelas = self._muat_mentah()

        indeks = None
        for i, item in enumerate(daftar_kelas):
            if str(item.get("kode_kelas", "")).strip().lower() == target:
                indeks = i
                break

        if indeks is None:
            return False, f"Kelas dengan kode '{kode_kelas}' tidak ditemukan."

        data_lama = daftar_kelas[indeks]

        if kode_mk is not None and str(kode_mk).strip():
            kode_mk_baru = str(kode_mk).strip()
            if self.mata_kuliah_service is not None:
                mk = self.mata_kuliah_service.cari_by_kode(kode_mk_baru)
                if mk is None:
                    return False, f"Mata kuliah dengan kode '{kode_mk_baru}' tidak ditemukan."
                kode_mk_baru = mk.kode
        else:
            kode_mk_baru = data_lama["kode_mk"]

        if nidn_dosen is not None and str(nidn_dosen).strip():
            nidn_baru = str(nidn_dosen).strip()
            if self.dosen_service is not None:
                dosen = self.dosen_service.cari_by_nidn(nidn_baru)
                if dosen is None:
                    return False, f"Dosen dengan NIDN '{nidn_baru}' tidak ditemukan."
                nidn_baru = dosen.nidn
        else:
            nidn_baru = data_lama["nidn_dosen"]

        if kapasitas is not None and str(kapasitas).strip() != "":
            kapasitas_baru = self._validasi_kapasitas(kapasitas)
            if kapasitas_baru is None:
                return (
                    False,
                    f"Kapasitas harus berupa angka bulat ({self.KAPASITAS_MIN}-{self.KAPASITAS_MAX}).",
                )
        else:
            kapasitas_baru = data_lama["kapasitas"]

        hari = data_lama.get("hari", "")
        jam = data_lama.get("jam", "")
        ruangan = data_lama.get("ruangan", "")
        if hari and jam and ruangan:
            pesan_bentrok = self._cek_bentrok_jadwal(
                data_lama["kode_kelas"],
                nidn_baru,
                hari,
                jam,
                ruangan,
                daftar_kelas,
            )
            if pesan_bentrok:
                return False, pesan_bentrok

        daftar_kelas[indeks] = {
            "kode_kelas": data_lama["kode_kelas"],
            "kode_mk": kode_mk_baru,
            "nidn_dosen": nidn_baru,
            "kapasitas": kapasitas_baru,
            "hari": hari,
            "jam": jam,
            "ruangan": ruangan,
        }
        self.storage.simpan(self.file_kelas, daftar_kelas)

        return True, f"Data kelas '{data_lama['kode_kelas']}' berhasil diperbarui."

    def hapus(self, kode_kelas):
        target = str(kode_kelas).strip().lower()
        daftar_kelas = self._muat_mentah()

        kelas_terhapus = None
        daftar_baru = []
        for item in daftar_kelas:
            if str(item.get("kode_kelas", "")).strip().lower() == target:
                kelas_terhapus = item
            else:
                daftar_baru.append(item)

        if kelas_terhapus is None:
            return False, f"Kelas dengan kode '{kode_kelas}' tidak ditemukan."

        daftar_krs = self.storage.baca(self.file_krs, default=[])
        if isinstance(daftar_krs, list):
            peserta_terkait = [
                item
                for item in daftar_krs
                if isinstance(item, dict)
                and str(item.get("kode_kelas", "")).strip().lower() == target
            ]
            if peserta_terkait:
                return (
                    False,
                    f"Kelas '{kelas_terhapus['kode_kelas']}' tidak dapat dihapus karena masih "
                    f"memiliki {len(peserta_terkait)} data pengambilan KRS.",
                )

        daftar_nilai = self.storage.baca(self.file_nilai, default=[])
        if isinstance(daftar_nilai, list):
            nilai_terkait = [
                item
                for item in daftar_nilai
                if isinstance(item, dict)
                and str(item.get("kode_kelas", "")).strip().lower() == target
            ]
            if nilai_terkait:
                return (
                    False,
                    f"Kelas '{kelas_terhapus['kode_kelas']}' tidak dapat dihapus karena masih "
                    f"memiliki {len(nilai_terkait)} data nilai mahasiswa.",
                )

        self.storage.simpan(self.file_kelas, daftar_baru)
        return True, f"Kelas '{kelas_terhapus['kode_kelas']}' berhasil dihapus."

    def atur_jadwal(self, kode_kelas, hari, jam, ruangan):
        target = str(kode_kelas).strip().lower()
        daftar_kelas = self._muat_mentah()

        indeks = None
        for i, item in enumerate(daftar_kelas):
            if str(item.get("kode_kelas", "")).strip().lower() == target:
                indeks = i
                break

        if indeks is None:
            return False, f"Kelas dengan kode '{kode_kelas}' tidak ditemukan."

        hari_valid = self._normalisasi_hari(hari)
        if hari_valid is None:
            daftar = ", ".join(self.DAFTAR_HARI)
            return False, f"Hari tidak valid. Gunakan salah satu: {daftar}."

        parsed_jam = self._parse_jam(jam)
        if parsed_jam is None:
            return False, "Format jam tidak valid. Gunakan format HH:MM-HH:MM (contoh: 08:00-10:30)."
        jam_valid, _, _ = parsed_jam

        ruangan_valid = str(ruangan).strip()
        if not ruangan_valid:
            return False, "Ruangan tidak boleh kosong."

        data_kelas = daftar_kelas[indeks]
        pesan_bentrok = self._cek_bentrok_jadwal(
            data_kelas["kode_kelas"],
            data_kelas["nidn_dosen"],
            hari_valid,
            jam_valid,
            ruangan_valid,
            daftar_kelas,
        )
        if pesan_bentrok:
            return False, pesan_bentrok

        data_kelas["hari"] = hari_valid
        data_kelas["jam"] = jam_valid
        data_kelas["ruangan"] = ruangan_valid
        daftar_kelas[indeks] = data_kelas
        self.storage.simpan(self.file_kelas, daftar_kelas)

        return (
            True,
            f"Jadwal kelas '{data_kelas['kode_kelas']}' berhasil diatur: "
            f"{hari_valid}, {jam_valid} ({ruangan_valid}).",
        )

    def hapus_jadwal(self, kode_kelas):
        target = str(kode_kelas).strip().lower()
        daftar_kelas = self._muat_mentah()

        indeks = None
        for i, item in enumerate(daftar_kelas):
            if str(item.get("kode_kelas", "")).strip().lower() == target:
                indeks = i
                break

        if indeks is None:
            return False, f"Kelas dengan kode '{kode_kelas}' tidak ditemukan."

        data_kelas = daftar_kelas[indeks]
        data_kelas["hari"] = ""
        data_kelas["jam"] = ""
        data_kelas["ruangan"] = ""
        daftar_kelas[indeks] = data_kelas
        self.storage.simpan(self.file_kelas, daftar_kelas)

        return True, f"Jadwal kelas '{data_kelas['kode_kelas']}' berhasil dikosongkan."
