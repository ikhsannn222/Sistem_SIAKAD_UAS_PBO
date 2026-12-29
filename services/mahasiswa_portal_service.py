from services.kelas_kuliah_service import KelasKuliahService


class MahasiswaPortalService:
    """Menyediakan data profil dan daftar mata kuliah/kelas untuk role Mahasiswa (Tahap 4)."""

    _URUTAN_HARI = {
        hari.lower(): idx for idx, hari in enumerate(KelasKuliahService.DAFTAR_HARI)
    }

    def __init__(
        self,
        storage,
        mahasiswa_service=None,
        dosen_service=None,
        mata_kuliah_service=None,
        kelas_kuliah_service=None,
        laporan_service=None,
    ):
        self.storage = storage
        self.mahasiswa_service = mahasiswa_service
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

    def _peta_dosen(self):
        if self.dosen_service is None:
            return {}
        return {
            str(dosen.nidn).strip().lower(): dosen
            for dosen in self.dosen_service.semua()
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

    def _kelas_diambil_mahasiswa(self, nim):
        if not nim or self.laporan_service is None:
            return set()
        detail = self.laporan_service.detail_krs_mahasiswa(nim)
        return {
            str(item.get("kode_kelas", "")).strip().lower()
            for item in detail.get("items", [])
            if str(item.get("kode_kelas", "")).strip() and str(item.get("kode_kelas", "")).strip() != "-"
        }

    def profil_mahasiswa(self, nim, mahasiswa_aktif=None):
        """Mengembalikan data profil mahasiswa lengkap beserta ringkasan KRS."""
        data_master = (
            self.mahasiswa_service.cari_by_nim(nim)
            if self.mahasiswa_service is not None
            else None
        )
        if data_master is None and mahasiswa_aktif is None:
            return None

        nim_tampil = data_master.nim if data_master is not None else mahasiswa_aktif.nim
        nama_tampil = (
            data_master.nama
            if data_master is not None and str(data_master.nama).strip()
            else (mahasiswa_aktif.nama if mahasiswa_aktif is not None else "-")
        )
        prodi_mentah = (
            data_master.prodi
            if data_master is not None and str(data_master.prodi).strip()
            else (mahasiswa_aktif.prodi if mahasiswa_aktif is not None else "")
        )
        prodi_tampil = str(prodi_mentah).strip() or "-"

        if data_master is not None and data_master.angkatan is not None:
            angkatan_tampil = data_master.angkatan
        elif mahasiswa_aktif is not None and mahasiswa_aktif.angkatan is not None:
            angkatan_tampil = mahasiswa_aktif.angkatan
        else:
            angkatan_tampil = "-"

        username_tampil = (
            mahasiswa_aktif.username
            if mahasiswa_aktif is not None and str(mahasiswa_aktif.username).strip()
            else "-"
        )

        if self.laporan_service is not None and nim_tampil:
            detail_krs = self.laporan_service.detail_krs_mahasiswa(nim_tampil)
            jumlah_krs = len(detail_krs["items"])
            total_sks = detail_krs["total_sks"]
        else:
            jumlah_krs = 0
            total_sks = 0

        return {
            "nim": nim_tampil,
            "nama": nama_tampil,
            "prodi": prodi_tampil,
            "angkatan": angkatan_tampil,
            "username": username_tampil,
            "jumlah_kelas_diambil": jumlah_krs,
            "total_sks": total_sks,
        }

    def daftar_mata_kuliah(self):
        """Mengembalikan daftar seluruh mata kuliah beserta jumlah kelas yang dibuka."""
        if self.mata_kuliah_service is None:
            return []

        semua_kelas = (
            self.kelas_kuliah_service.semua()
            if self.kelas_kuliah_service is not None
            else []
        )
        kelas_per_mk = {}
        for kelas in semua_kelas:
            kunci_mk = str(kelas.kode_mk).strip().lower()
            kelas_per_mk[kunci_mk] = kelas_per_mk.get(kunci_mk, 0) + 1

        hasil = []
        for mk in self.mata_kuliah_service.semua():
            kunci_mk = str(mk.kode).strip().lower()
            hasil.append(
                {
                    "kode": mk.kode,
                    "nama": mk.nama,
                    "sks": int(mk.sks) if mk.sks is not None else 0,
                    "jumlah_kelas": kelas_per_mk.get(kunci_mk, 0),
                }
            )

        hasil.sort(key=lambda item: str(item["kode"]).strip().lower())
        return hasil

    def daftar_kelas_tersedia(self, nim=None, kode_mk=None):
        """Mengembalikan daftar kelas perkuliahan yang tersedia beserta kuota dan status."""
        if self.kelas_kuliah_service is None:
            return []

        peta_mk = self._peta_mk()
        peta_dosen = self._peta_dosen()
        kelas_diambil = self._kelas_diambil_mahasiswa(nim)
        filter_mk = str(kode_mk).strip().lower() if kode_mk is not None and str(kode_mk).strip() else None

        hasil = []
        for kelas in self.kelas_kuliah_service.semua():
            kunci_mk = str(kelas.kode_mk).strip().lower()
            if filter_mk is not None and kunci_mk != filter_mk:
                continue

            mk = peta_mk.get(kunci_mk)
            dosen = peta_dosen.get(str(kelas.nidn_dosen).strip().lower())

            nama_mk = mk.nama if mk is not None else "-"
            sks = int(mk.sks) if mk is not None and mk.sks is not None else 0
            nama_dosen = dosen.nama if dosen is not None else "-"

            kapasitas = int(kelas.kapasitas) if kelas.kapasitas is not None else 0
            jumlah_peserta = self._jumlah_peserta_kelas(kelas.kode_kelas)
            sisa_kuota = max(kapasitas - jumlah_peserta, 0)
            penuh = kapasitas > 0 and sisa_kuota == 0
            sudah_diambil = str(kelas.kode_kelas).strip().lower() in kelas_diambil
            terjadwal = kelas.sudah_dijadwalkan()

            if sudah_diambil:
                status = "Sudah Diambil"
            elif penuh:
                status = "Penuh"
            else:
                status = "Tersedia"

            hasil.append(
                {
                    "kode_kelas": kelas.kode_kelas,
                    "kode_mk": kelas.kode_mk,
                    "nama_mk": nama_mk,
                    "sks": sks,
                    "nidn_dosen": kelas.nidn_dosen,
                    "nama_dosen": nama_dosen,
                    "hari": kelas.hari if terjadwal else "-",
                    "jam": kelas.jam if terjadwal else "-",
                    "ruangan": kelas.ruangan if terjadwal else "-",
                    "jadwal": kelas.format_jadwal(),
                    "sudah_dijadwalkan": terjadwal,
                    "kapasitas": kapasitas,
                    "jumlah_peserta": jumlah_peserta,
                    "sisa_kuota": sisa_kuota,
                    "penuh": penuh,
                    "sudah_diambil": sudah_diambil,
                    "status": status,
                }
            )

        hasil.sort(
            key=lambda item: (
                str(item["kode_mk"]).strip().lower(),
                str(item["kode_kelas"]).strip().lower(),
            )
        )
        return hasil
