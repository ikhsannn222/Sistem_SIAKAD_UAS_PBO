import re


class KRS:
    """Menangani data pengambilan mata kuliah (KRS) mahasiswa dan validasinya."""

    MAKS_SKS = 24
    SEMESTER_DEFAULT = "2026/2027 Ganjil"
    STATUS_AKTIF = "Aktif"
    _POLA_JAM = re.compile(r"^(\d{2}):(\d{2})\s*-\s*(\d{2}):(\d{2})$")

    def __init__(
        self,
        nim,
        kode_kelas,
        kode_mk="",
        semester=SEMESTER_DEFAULT,
        status=STATUS_AKTIF,
        tanggal_ambil="",
    ):
        self.nim = str(nim).strip()
        self.kode_kelas = str(kode_kelas).strip()
        self.kode_mk = str(kode_mk).strip()
        self.semester = str(semester).strip() or self.SEMESTER_DEFAULT
        self.status = str(status).strip() or self.STATUS_AKTIF
        self.tanggal_ambil = str(tanggal_ambil).strip()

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
        return total_mulai, total_selesai

    @classmethod
    def cek_bentrok_jadwal(cls, kelas_baru, daftar_kelas_diambil):
        """Memeriksa apakah jadwal kelas baru bentrok dengan kelas yang sudah diambil."""
        if kelas_baru is None or not kelas_baru.sudah_dijadwalkan():
            return False, None

        parsed_baru = cls._parse_jam(kelas_baru.jam)
        if parsed_baru is None:
            return False, None
        mulai_baru, selesai_baru = parsed_baru
        hari_baru = str(kelas_baru.hari).strip().lower()

        for kelas_lain in daftar_kelas_diambil:
            if kelas_lain is None or not kelas_lain.sudah_dijadwalkan():
                continue
            if str(kelas_lain.kode_kelas).strip().lower() == str(kelas_baru.kode_kelas).strip().lower():
                continue
            if str(kelas_lain.hari).strip().lower() != hari_baru:
                continue

            parsed_lain = cls._parse_jam(kelas_lain.jam)
            if parsed_lain is None:
                continue
            mulai_lain, selesai_lain = parsed_lain
            if mulai_baru < selesai_lain and mulai_lain < selesai_baru:
                return (
                    True,
                    f"Jadwal bentrok dengan kelas '{kelas_lain.kode_kelas}' "
                    f"({kelas_lain.hari}, {kelas_lain.jam}).",
                )

        return False, None

    @classmethod
    def validasi_pengambilan(
        cls,
        nim,
        kelas_baru,
        sks_baru,
        daftar_krs_mahasiswa,
        daftar_kelas_diambil,
        jumlah_peserta_kelas,
        total_sks_saat_ini=0,
        maks_sks=MAKS_SKS,
    ):
        """Memvalidasi aturan bisnis pengambilan kelas pada KRS mahasiswa."""
        nim_bersih = str(nim).strip()
        if not nim_bersih:
            return False, "NIM mahasiswa tidak boleh kosong."
        if kelas_baru is None or not str(kelas_baru.kode_kelas).strip():
            return False, "Kelas perkuliahan tidak boleh kosong."

        kode_kelas_baru = str(kelas_baru.kode_kelas).strip()
        kode_mk_baru = str(kelas_baru.kode_mk).strip()
        kode_kelas_lower = kode_kelas_baru.lower()
        kode_mk_lower = kode_mk_baru.lower()

        peta_kelas_diambil = {
            str(kelas.kode_kelas).strip().lower(): kelas
            for kelas in daftar_kelas_diambil
            if kelas is not None
        }

        for item in daftar_krs_mahasiswa:
            kode_kelas_lama = str(item.kode_kelas).strip()
            if kode_kelas_lama.lower() == kode_kelas_lower:
                return False, f"Kelas '{kode_kelas_baru}' sudah Anda ambil sebelumnya."

            kode_mk_lama = str(item.kode_mk).strip()
            if not kode_mk_lama:
                kelas_lama = peta_kelas_diambil.get(kode_kelas_lama.lower())
                if kelas_lama is not None:
                    kode_mk_lama = str(kelas_lama.kode_mk).strip()

            if kode_mk_baru and kode_mk_lama and kode_mk_lama.lower() == kode_mk_lower:
                return (
                    False,
                    f"Mata kuliah '{kode_mk_baru}' sudah Anda ambil pada kelas '{kode_kelas_lama}'.",
                )

        kapasitas = int(kelas_baru.kapasitas) if kelas_baru.kapasitas is not None else 0
        if kapasitas > 0 and jumlah_peserta_kelas >= kapasitas:
            return (
                False,
                f"Kuota kelas '{kode_kelas_baru}' sudah penuh ({jumlah_peserta_kelas}/{kapasitas}).",
            )

        sks_int = int(sks_baru) if sks_baru is not None else 0
        if total_sks_saat_ini + sks_int > maks_sks:
            return (
                False,
                f"Total SKS melebihi batas maksimal ({total_sks_saat_ini} + {sks_int} = "
                f"{total_sks_saat_ini + sks_int} > {maks_sks} SKS).",
            )

        bentrok, pesan_bentrok = cls.cek_bentrok_jadwal(kelas_baru, daftar_kelas_diambil)
        if bentrok:
            return False, pesan_bentrok

        return True, None

    def to_dict(self):
        data = {
            "nim": self.nim,
            "kode_kelas": self.kode_kelas,
            "kode_mk": self.kode_mk,
            "semester": self.semester,
            "status": self.status,
        }
        if self.tanggal_ambil:
            data["tanggal_ambil"] = self.tanggal_ambil
        return data

    @classmethod
    def from_dict(cls, data):
        return cls(
            nim=data.get("nim", ""),
            kode_kelas=data.get("kode_kelas", ""),
            kode_mk=data.get("kode_mk", ""),
            semester=data.get("semester", cls.SEMESTER_DEFAULT),
            status=data.get("status", cls.STATUS_AKTIF),
            tanggal_ambil=data.get("tanggal_ambil", ""),
        )
