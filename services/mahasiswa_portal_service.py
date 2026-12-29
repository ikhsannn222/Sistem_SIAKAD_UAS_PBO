from models.krs import KRS
from models.nilai import Nilai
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

    def _peta_kelas(self):
        if self.kelas_kuliah_service is None:
            return {}
        return {
            str(kelas.kode_kelas).strip().lower(): kelas
            for kelas in self.kelas_kuliah_service.semua()
        }

    @classmethod
    def _kunci_urut_jadwal(cls, item):
        if not item["sudah_dijadwalkan"]:
            return (1, 99, 9999, str(item["kode_kelas"]).strip().lower())
        urutan_hari = cls._URUTAN_HARI.get(str(item["hari"]).strip().lower(), 98)
        parsed = KelasKuliahService._parse_jam(item["jam"])
        menit_mulai = parsed[1] if parsed is not None else 9998
        return (0, urutan_hari, menit_mulai, str(item["kode_kelas"]).strip().lower())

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

    def krs_mahasiswa(self, nim, maks_sks=KRS.MAKS_SKS):
        """Mengembalikan daftar KRS milik mahasiswa beserta total SKS (Tahap 4 poin 4)."""
        nim_bersih = str(nim).strip()
        if self.laporan_service is None or not nim_bersih:
            return {
                "nim": nim_bersih,
                "items": [],
                "jumlah_kelas": 0,
                "total_sks": 0,
                "maks_sks": maks_sks,
                "file_krs_ada": False,
            }

        status_krs = self.laporan_service.status_data_krs()
        detail = self.laporan_service.detail_krs_mahasiswa(nim_bersih)
        peta_kelas = self._peta_kelas()
        peta_dosen = self._peta_dosen()

        items = []
        for item in detail["items"]:
            kode_kelas = str(item.get("kode_kelas", "")).strip()
            kelas = peta_kelas.get(kode_kelas.lower())
            dosen = (
                peta_dosen.get(str(kelas.nidn_dosen).strip().lower())
                if kelas is not None
                else None
            )
            nama_dosen = dosen.nama if dosen is not None else "-"
            terjadwal = kelas.sudah_dijadwalkan() if kelas is not None else False
            jadwal = kelas.format_jadwal() if kelas is not None else "Belum diatur"

            items.append(
                {
                    "kode_kelas": kode_kelas or "-",
                    "kode_mk": item["kode_mk"],
                    "nama_mk": item["nama_mk"],
                    "sks": item["sks"],
                    "nama_dosen": nama_dosen,
                    "jadwal": jadwal,
                    "sudah_dijadwalkan": terjadwal,
                    "semester": item["semester"],
                    "status": item["status"],
                }
            )

        items.sort(
            key=lambda x: (
                str(x["kode_mk"]).strip().lower(),
                str(x["kode_kelas"]).strip().lower(),
            )
        )

        return {
            "nim": nim_bersih,
            "items": items,
            "jumlah_kelas": len(items),
            "total_sks": detail["total_sks"],
            "maks_sks": maks_sks,
            "file_krs_ada": status_krs["file_ada"],
        }

    def jadwal_mahasiswa(self, nim):
        """Mengembalikan jadwal perkuliahan mahasiswa berdasarkan KRS (Tahap 4 poin 5)."""
        nim_bersih = str(nim).strip()
        if self.laporan_service is None or not nim_bersih:
            return []

        detail = self.laporan_service.detail_krs_mahasiswa(nim_bersih)
        peta_kelas = self._peta_kelas()
        peta_dosen = self._peta_dosen()

        hasil = []
        for item in detail["items"]:
            kode_kelas = str(item.get("kode_kelas", "")).strip()
            kelas = peta_kelas.get(kode_kelas.lower())
            dosen = (
                peta_dosen.get(str(kelas.nidn_dosen).strip().lower())
                if kelas is not None
                else None
            )
            terjadwal = kelas.sudah_dijadwalkan() if kelas is not None else False
            hasil.append(
                {
                    "kode_kelas": kode_kelas or "-",
                    "kode_mk": item["kode_mk"],
                    "nama_mk": item["nama_mk"],
                    "sks": item["sks"],
                    "nidn_dosen": kelas.nidn_dosen if kelas is not None else "-",
                    "nama_dosen": dosen.nama if dosen is not None else "-",
                    "hari": kelas.hari if terjadwal else "-",
                    "jam": kelas.jam if terjadwal else "-",
                    "ruangan": kelas.ruangan if terjadwal else "-",
                    "jadwal": kelas.format_jadwal() if kelas is not None else "Belum diatur",
                    "sudah_dijadwalkan": terjadwal,
                    "semester": item["semester"],
                    "status": item["status"],
                }
            )

        hasil.sort(key=self._kunci_urut_jadwal)
        return hasil

    def nilai_mahasiswa(self, nim):
        """Mengembalikan daftar nilai setiap mata kuliah milik mahasiswa (Tahap 4 poin 6)."""
        nim_bersih = str(nim).strip()
        if self.laporan_service is None or not nim_bersih:
            return {
                "nim": nim_bersih,
                "items": [],
                "jumlah_mk": 0,
                "jumlah_dinilai": 0,
                "jumlah_belum_dinilai": 0,
                "rata_rata": None,
                "file_krs_ada": False,
                "file_nilai_ada": False,
            }

        status_krs = self.laporan_service.status_data_krs()
        status_nilai = self.laporan_service.status_data_nilai()
        detail_krs = self.laporan_service.detail_krs_mahasiswa(nim_bersih)
        peta_mk = self._peta_mk()

        target_nim = nim_bersih.lower()
        peta_nilai = {
            str(item["kode_kelas"]).strip().lower(): item
            for item in self.laporan_service.rekap_nilai()["items"]
            if str(item["nim"]).strip().lower() == target_nim
        }

        items = []
        kelas_tercatat = set()

        for krs_item in detail_krs["items"]:
            kode_kelas = str(krs_item.get("kode_kelas", "")).strip()
            kunci_kelas = kode_kelas.lower()
            kelas_tercatat.add(kunci_kelas)
            nilai_item = peta_nilai.get(kunci_kelas)

            if nilai_item is not None:
                items.append(
                    {
                        "kode_kelas": kode_kelas or "-",
                        "kode_mk": krs_item["kode_mk"],
                        "nama_mk": krs_item["nama_mk"],
                        "sks": krs_item["sks"],
                        "kehadiran": nilai_item["kehadiran"],
                        "tugas": nilai_item["tugas"],
                        "uts": nilai_item["uts"],
                        "uas": nilai_item["uas"],
                        "nilai_akhir": nilai_item["nilai_akhir"],
                        "nilai_huruf": nilai_item["nilai_huruf"],
                        "sudah_dinilai": True,
                        "status": "Sudah Dinilai",
                    }
                )
            else:
                items.append(
                    {
                        "kode_kelas": kode_kelas or "-",
                        "kode_mk": krs_item["kode_mk"],
                        "nama_mk": krs_item["nama_mk"],
                        "sks": krs_item["sks"],
                        "kehadiran": None,
                        "tugas": None,
                        "uts": None,
                        "uas": None,
                        "nilai_akhir": None,
                        "nilai_huruf": "-",
                        "sudah_dinilai": False,
                        "status": "Belum Dinilai",
                    }
                )

        # Sertakan nilai yang tercatat di nilai.json meski tidak ada di KRS
        for kunci_kelas, nilai_item in peta_nilai.items():
            if kunci_kelas not in kelas_tercatat:
                mk = peta_mk.get(str(nilai_item["kode_mk"]).strip().lower())
                sks = int(mk.sks) if mk is not None and mk.sks is not None else 0
                items.append(
                    {
                        "kode_kelas": nilai_item["kode_kelas"],
                        "kode_mk": nilai_item["kode_mk"],
                        "nama_mk": nilai_item["nama_mk"],
                        "sks": sks,
                        "kehadiran": nilai_item["kehadiran"],
                        "tugas": nilai_item["tugas"],
                        "uts": nilai_item["uts"],
                        "uas": nilai_item["uas"],
                        "nilai_akhir": nilai_item["nilai_akhir"],
                        "nilai_huruf": nilai_item["nilai_huruf"],
                        "sudah_dinilai": True,
                        "status": "Sudah Dinilai",
                    }
                )

        items.sort(
            key=lambda x: (
                str(x["kode_mk"]).strip().lower(),
                str(x["kode_kelas"]).strip().lower(),
            )
        )

        daftar_na = [
            item["nilai_akhir"]
            for item in items
            if item["nilai_akhir"] is not None
        ]
        jumlah_dinilai = sum(1 for item in items if item["sudah_dinilai"])
        rata_rata = round(sum(daftar_na) / len(daftar_na), 2) if daftar_na else None

        return {
            "nim": nim_bersih,
            "items": items,
            "jumlah_mk": len(items),
            "jumlah_dinilai": jumlah_dinilai,
            "jumlah_belum_dinilai": len(items) - jumlah_dinilai,
            "rata_rata": rata_rata,
            "file_krs_ada": status_krs["file_ada"],
            "file_nilai_ada": status_nilai["file_ada"],
        }

    def transkrip_mahasiswa(self, nim):
        """Mengembalikan rekap nilai lengkap dan perhitungan IPK mahasiswa (Tahap 4 poin 7)."""
        data_nilai = self.nilai_mahasiswa(nim)
        items = []
        total_sks_krs = 0
        total_sks_dinilai = 0
        total_mutu = 0.0
        distribusi = {"A": 0, "B": 0, "C": 0, "D": 0, "E": 0}

        for item in data_nilai["items"]:
            sks = int(item["sks"]) if item["sks"] is not None else 0
            total_sks_krs += sks

            if item["sudah_dinilai"]:
                bobot = Nilai.bobot_huruf(item["nilai_huruf"])
                if bobot is not None:
                    mutu = round(sks * bobot, 2)
                    if sks > 0:
                        total_sks_dinilai += sks
                        total_mutu += mutu
                else:
                    mutu = None
                if item["nilai_huruf"] in distribusi:
                    distribusi[item["nilai_huruf"]] += 1
            else:
                bobot = None
                mutu = None

            items.append(
                {
                    "kode_kelas": item["kode_kelas"],
                    "kode_mk": item["kode_mk"],
                    "nama_mk": item["nama_mk"],
                    "sks": sks,
                    "nilai_akhir": item["nilai_akhir"],
                    "nilai_huruf": item["nilai_huruf"],
                    "bobot": bobot,
                    "mutu": mutu,
                    "sudah_dinilai": item["sudah_dinilai"],
                    "status": item["status"],
                }
            )

        total_mutu = round(total_mutu, 2)
        ipk = round(total_mutu / total_sks_dinilai, 2) if total_sks_dinilai > 0 else None

        return {
            "nim": data_nilai["nim"],
            "items": items,
            "jumlah_mk": data_nilai["jumlah_mk"],
            "jumlah_dinilai": data_nilai["jumlah_dinilai"],
            "jumlah_belum_dinilai": data_nilai["jumlah_belum_dinilai"],
            "total_sks_diambil": total_sks_krs,
            "total_sks_dinilai": total_sks_dinilai,
            "total_mutu": total_mutu,
            "ipk": ipk,
            "distribusi": distribusi,
            "rata_rata_na": data_nilai["rata_rata"],
            "file_krs_ada": data_nilai["file_krs_ada"],
            "file_nilai_ada": data_nilai["file_nilai_ada"],
        }
