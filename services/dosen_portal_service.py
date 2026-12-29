from services.kelas_kuliah_service import KelasKuliahService


class DosenPortalService:
    """Menyediakan data profil dan jadwal mengajar untuk role Dosen (Tahap 3)."""

    _URUTAN_HARI = {
        hari.lower(): idx for idx, hari in enumerate(KelasKuliahService.DAFTAR_HARI)
    }

    def __init__(
        self,
        storage,
        dosen_service=None,
        mata_kuliah_service=None,
        kelas_kuliah_service=None,
        laporan_service=None,
    ):
        self.storage = storage
        self.dosen_service = dosen_service
        self.mata_kuliah_service = mata_kuliah_service
        self.kelas_kuliah_service = kelas_kuliah_service
        self.laporan_service = laporan_service

    def _peta_mk(self):
        if self.mata_kuliah_service is None:
            return {}
        return {
            str(mk.kode).strip().lower(): mk
            for mk in self.mata_kuliah_service.semua()
        }

    def _jumlah_peserta_kelas(self, kode_kelas):
        if self.laporan_service is None:
            return 0
        peserta = self.laporan_service.mahasiswa_pengambil_kelas(kode_kelas)
        nim_unik = {
            str(item.get("nim", "")).strip().lower()
            for item in peserta
            if str(item.get("nim", "")).strip() and str(item.get("nim", "")).strip() != "-"
        }
        return len(nim_unik)

    @classmethod
    def _kunci_urut_jadwal(cls, item):
        if not item["sudah_dijadwalkan"]:
            return (1, 99, 9999, item["kode_kelas"].lower())
        urutan_hari = cls._URUTAN_HARI.get(item["hari"].lower(), 98)
        parsed = KelasKuliahService._parse_jam(item["jam"])
        menit_mulai = parsed[1] if parsed is not None else 9998
        return (0, urutan_hari, menit_mulai, item["kode_kelas"].lower())

    def jadwal_mengajar(self, nidn):
        if self.kelas_kuliah_service is None:
            return []

        daftar_kelas = self.kelas_kuliah_service.cari_by_dosen(nidn)
        peta_mk = self._peta_mk()

        hasil = []
        for kelas in daftar_kelas:
            mk = peta_mk.get(str(kelas.kode_mk).strip().lower())
            nama_mk = mk.nama if mk is not None else "-"
            sks = int(mk.sks) if mk is not None and mk.sks is not None else 0
            terjadwal = kelas.sudah_dijadwalkan()

            hasil.append(
                {
                    "kode_kelas": kelas.kode_kelas,
                    "kode_mk": kelas.kode_mk,
                    "nama_mk": nama_mk,
                    "sks": sks,
                    "hari": kelas.hari if terjadwal else "-",
                    "jam": kelas.jam if terjadwal else "-",
                    "ruangan": kelas.ruangan if terjadwal else "-",
                    "sudah_dijadwalkan": terjadwal,
                    "jadwal": kelas.format_jadwal(),
                    "kapasitas": kelas.kapasitas,
                    "jumlah_peserta": self._jumlah_peserta_kelas(kelas.kode_kelas),
                }
            )

        hasil.sort(key=self._kunci_urut_jadwal)
        return hasil

    def profil_dosen(self, nidn, dosen_aktif=None):
        data_master = (
            self.dosen_service.cari_by_nidn(nidn)
            if self.dosen_service is not None
            else None
        )
        if data_master is None and dosen_aktif is None:
            return None

        nidn_tampil = data_master.nidn if data_master is not None else dosen_aktif.nidn
        nama_tampil = (
            data_master.nama
            if data_master is not None and str(data_master.nama).strip()
            else (dosen_aktif.nama if dosen_aktif is not None else "-")
        )
        prodi_mentah = (
            data_master.prodi
            if data_master is not None and str(data_master.prodi).strip()
            else (dosen_aktif.prodi if dosen_aktif is not None else "")
        )
        prodi_tampil = str(prodi_mentah).strip() or "-"
        username_tampil = (
            dosen_aktif.username
            if dosen_aktif is not None and str(dosen_aktif.username).strip()
            else "-"
        )

        jadwal = self.jadwal_mengajar(nidn_tampil)
        jumlah_kelas = len(jadwal)
        jumlah_terjadwal = sum(1 for item in jadwal if item["sudah_dijadwalkan"])
        total_sks = sum(item["sks"] for item in jadwal)

        return {
            "nidn": nidn_tampil,
            "nama": nama_tampil,
            "prodi": prodi_tampil,
            "username": username_tampil,
            "jumlah_kelas": jumlah_kelas,
            "jumlah_kelas_terjadwal": jumlah_terjadwal,
            "total_sks": total_sks,
        }

    def daftar_mahasiswa_kelas(self, nidn, kode_kelas):
        """Mengembalikan daftar mahasiswa terdaftar pada kelas yang diampu dosen."""
        if self.kelas_kuliah_service is None:
            return None, "Layanan kelas perkuliahan belum tersedia."

        kelas = self.kelas_kuliah_service.cari_by_kode(kode_kelas)
        if kelas is None:
            return None, f"Kelas dengan kode '{kode_kelas}' tidak ditemukan."

        if str(kelas.nidn_dosen).strip().lower() != str(nidn).strip().lower():
            return (
                None,
                f"Akses ditolak: kelas '{kelas.kode_kelas}' bukan kelas yang Anda ampu.",
            )

        peta_mk = self._peta_mk()
        mk = peta_mk.get(str(kelas.kode_mk).strip().lower())
        nama_mk = mk.nama if mk is not None else "-"
        sks = int(mk.sks) if mk is not None and mk.sks is not None else 0

        if self.laporan_service is not None:
            mentah_peserta = self.laporan_service.mahasiswa_pengambil_kelas(kelas.kode_kelas)
            peta_mhs = self.laporan_service._peta_mahasiswa()
        else:
            mentah_peserta = []
            peta_mhs = {}

        mahasiswa = []
        for item in mentah_peserta:
            nim = str(item.get("nim", "")).strip()
            data_mhs = peta_mhs.get(nim.lower()) if nim and nim != "-" else None
            prodi = (
                str(data_mhs.prodi).strip() or "-"
                if data_mhs is not None
                else "-"
            )
            angkatan = (
                data_mhs.angkatan
                if data_mhs is not None and data_mhs.angkatan is not None
                else "-"
            )
            mahasiswa.append(
                {
                    "nim": item["nim"],
                    "nama_mahasiswa": item["nama_mahasiswa"],
                    "prodi": prodi,
                    "angkatan": angkatan,
                    "semester": item["semester"],
                    "status": item["status"],
                }
            )

        mahasiswa.sort(key=lambda x: str(x["nim"]).strip().lower())

        return (
            {
                "kode_kelas": kelas.kode_kelas,
                "kode_mk": kelas.kode_mk,
                "nama_mk": nama_mk,
                "sks": sks,
                "jadwal": kelas.format_jadwal(),
                "kapasitas": kelas.kapasitas,
                "jumlah_peserta": len(mahasiswa),
                "mahasiswa": mahasiswa,
            },
            None,
        )

    def rekap_nilai_kelas(self, nidn, kode_kelas):
        """Mengembalikan rekap seluruh nilai mahasiswa pada kelas yang diampu dosen."""
        if self.kelas_kuliah_service is None:
            return None, "Layanan kelas perkuliahan belum tersedia."

        kelas = self.kelas_kuliah_service.cari_by_kode(kode_kelas)
        if kelas is None:
            return None, f"Kelas dengan kode '{kode_kelas}' tidak ditemukan."

        if str(kelas.nidn_dosen).strip().lower() != str(nidn).strip().lower():
            return (
                None,
                f"Akses ditolak: kelas '{kelas.kode_kelas}' bukan kelas yang Anda ampu.",
            )

        peta_mk = self._peta_mk()
        mk = peta_mk.get(str(kelas.kode_mk).strip().lower())
        nama_mk = mk.nama if mk is not None else "-"
        sks = int(mk.sks) if mk is not None and mk.sks is not None else 0

        peserta_krs = (
            self.laporan_service.mahasiswa_pengambil_kelas(kelas.kode_kelas)
            if self.laporan_service is not None
            else []
        )
        semua_nilai = (
            self.laporan_service.rekap_nilai()["items"]
            if self.laporan_service is not None
            else []
        )
        kunci_kelas = str(kelas.kode_kelas).strip().lower()
        peta_nilai = {
            str(item["nim"]).strip().lower(): item
            for item in semua_nilai
            if str(item["kode_kelas"]).strip().lower() == kunci_kelas
        }

        items = []
        nim_tercatat = set()

        for peserta in peserta_krs:
            nim = str(peserta["nim"]).strip()
            kunci_nim = nim.lower()
            nim_tercatat.add(kunci_nim)
            nilai_item = peta_nilai.get(kunci_nim)
            if nilai_item is not None:
                items.append(
                    {
                        "nim": nim,
                        "nama_mahasiswa": peserta["nama_mahasiswa"],
                        "kehadiran": nilai_item["kehadiran"],
                        "tugas": nilai_item["tugas"],
                        "uts": nilai_item["uts"],
                        "uas": nilai_item["uas"],
                        "nilai_akhir": nilai_item["nilai_akhir"],
                        "nilai_huruf": nilai_item["nilai_huruf"],
                        "sudah_dinilai": True,
                    }
                )
            else:
                items.append(
                    {
                        "nim": nim,
                        "nama_mahasiswa": peserta["nama_mahasiswa"],
                        "kehadiran": None,
                        "tugas": None,
                        "uts": None,
                        "uas": None,
                        "nilai_akhir": None,
                        "nilai_huruf": "-",
                        "sudah_dinilai": False,
                    }
                )

        # Sertakan nilai yang sudah tercatat meski belum ada di KRS
        for kunci_nim, nilai_item in peta_nilai.items():
            if kunci_nim not in nim_tercatat:
                items.append(
                    {
                        "nim": nilai_item["nim"],
                        "nama_mahasiswa": nilai_item["nama_mahasiswa"],
                        "kehadiran": nilai_item["kehadiran"],
                        "tugas": nilai_item["tugas"],
                        "uts": nilai_item["uts"],
                        "uas": nilai_item["uas"],
                        "nilai_akhir": nilai_item["nilai_akhir"],
                        "nilai_huruf": nilai_item["nilai_huruf"],
                        "sudah_dinilai": True,
                    }
                )

        items.sort(key=lambda x: str(x["nim"]).strip().lower())

        daftar_na = [
            item["nilai_akhir"]
            for item in items
            if item["nilai_akhir"] is not None
        ]
        distribusi = {"A": 0, "B": 0, "C": 0, "D": 0, "E": 0}
        for item in items:
            if item["nilai_huruf"] in distribusi:
                distribusi[item["nilai_huruf"]] += 1

        jumlah_dinilai = sum(1 for item in items if item["sudah_dinilai"])
        rata_rata = round(sum(daftar_na) / len(daftar_na), 2) if daftar_na else None
        nilai_tertinggi = max(daftar_na) if daftar_na else None
        nilai_terendah = min(daftar_na) if daftar_na else None

        return (
            {
                "kode_kelas": kelas.kode_kelas,
                "kode_mk": kelas.kode_mk,
                "nama_mk": nama_mk,
                "sks": sks,
                "jadwal": kelas.format_jadwal(),
                "kapasitas": kelas.kapasitas,
                "jumlah_peserta": len(items),
                "jumlah_dinilai": jumlah_dinilai,
                "jumlah_belum_dinilai": len(items) - jumlah_dinilai,
                "rata_rata": rata_rata,
                "nilai_tertinggi": nilai_tertinggi,
                "nilai_terendah": nilai_terendah,
                "distribusi": distribusi,
                "items": items,
            },
            None,
        )
