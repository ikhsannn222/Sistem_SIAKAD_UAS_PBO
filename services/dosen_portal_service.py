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
        return len(self.laporan_service.mahasiswa_pengambil_kelas(kode_kelas))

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
