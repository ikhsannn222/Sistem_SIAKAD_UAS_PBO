class LaporanService:
    """Menyediakan pembacaan data KRS dan penyusunan laporan akademik (read-only) untuk Admin."""

    BATAS_NILAI_HURUF = (
        (85, "A"),
        (70, "B"),
        (55, "C"),
        (40, "D"),
        (0, "E"),
    )

    def __init__(
        self,
        storage,
        mahasiswa_service=None,
        dosen_service=None,
        mata_kuliah_service=None,
        kelas_kuliah_service=None,
        file_krs="krs.json",
        file_nilai="nilai.json",
    ):
        self.storage = storage
        self.mahasiswa_service = mahasiswa_service
        self.dosen_service = dosen_service
        self.mata_kuliah_service = mata_kuliah_service
        self.kelas_kuliah_service = kelas_kuliah_service
        self.file_krs = file_krs
        self.file_nilai = file_nilai

    def _file_ada(self, nama_file):
        return self.storage._resolve_path(nama_file).exists()

    def _muat_list_dict(self, nama_file):
        data = self.storage.baca(nama_file, default=[])
        if not isinstance(data, list):
            return []
        return [item for item in data if isinstance(item, dict)]

    def _semua_mahasiswa(self):
        return self.mahasiswa_service.semua() if self.mahasiswa_service is not None else []

    def _semua_dosen(self):
        return self.dosen_service.semua() if self.dosen_service is not None else []

    def _semua_mk(self):
        return self.mata_kuliah_service.semua() if self.mata_kuliah_service is not None else []

    def _semua_kelas(self):
        return self.kelas_kuliah_service.semua() if self.kelas_kuliah_service is not None else []

    def _peta_mahasiswa(self):
        return {
            str(mhs.nim).strip().lower(): mhs
            for mhs in self._semua_mahasiswa()
        }

    def _peta_dosen(self):
        return {
            str(dosen.nidn).strip().lower(): dosen
            for dosen in self._semua_dosen()
        }

    def _peta_mk(self):
        return {
            str(mk.kode).strip().lower(): mk
            for mk in self._semua_mk()
        }

    def _peta_kelas(self):
        return {
            str(kelas.kode_kelas).strip().lower(): kelas
            for kelas in self._semua_kelas()
        }

    @staticmethod
    def _ke_angka(nilai):
        if isinstance(nilai, bool) or nilai is None:
            return None
        try:
            return float(str(nilai).strip())
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _ke_int_aman(nilai, default=0):
        angka = LaporanService._ke_angka(nilai)
        return int(angka) if angka is not None else default

    @classmethod
    def hitung_nilai_akhir(cls, kehadiran, tugas, uts, uas):
        """Menghitung NA = (0.1 * K) + (0.2 * T) + (0.3 * U) + (0.4 * A)."""
        k = cls._ke_angka(kehadiran)
        t = cls._ke_angka(tugas)
        u = cls._ke_angka(uts)
        a = cls._ke_angka(uas)
        if None in (k, t, u, a):
            return None
        return round((0.1 * k) + (0.2 * t) + (0.3 * u) + (0.4 * a), 2)

    @classmethod
    def konversi_nilai_huruf(cls, nilai_akhir):
        angka = cls._ke_angka(nilai_akhir)
        if angka is None:
            return "-"
        for batas, huruf in cls.BATAS_NILAI_HURUF:
            if angka >= batas:
                return huruf
        return "E"

    def status_data_krs(self):
        data = self._muat_list_dict(self.file_krs)
        return {
            "file_ada": self._file_ada(self.file_krs),
            "jumlah": len(data),
        }

    def status_data_nilai(self):
        data = self._muat_list_dict(self.file_nilai)
        return {
            "file_ada": self._file_ada(self.file_nilai),
            "jumlah": len(data),
        }

    def _perkaya_item_krs(self, item, peta_mhs, peta_mk, peta_kelas):
        nim = str(item.get("nim", "")).strip()
        kode_kelas = str(item.get("kode_kelas", "")).strip()
        kode_mk = str(item.get("kode_mk", "")).strip()

        kelas = peta_kelas.get(kode_kelas.lower()) if kode_kelas else None
        if not kode_mk and kelas is not None:
            kode_mk = str(kelas.kode_mk).strip()

        mhs = peta_mhs.get(nim.lower()) if nim else None
        mk = peta_mk.get(kode_mk.lower()) if kode_mk else None

        nama_mhs = mhs.nama if mhs is not None else str(item.get("nama", "")).strip() or "-"
        nama_mk = mk.nama if mk is not None else str(item.get("nama_mk", "")).strip() or "-"
        if mk is not None:
            sks = self._ke_int_aman(mk.sks, default=0)
        else:
            sks = self._ke_int_aman(item.get("sks"), default=0)

        semester = str(item.get("semester", "")).strip() or "-"
        status = str(item.get("status", "")).strip() or "Aktif"

        return {
            "nim": nim or "-",
            "nama_mahasiswa": nama_mhs,
            "kode_kelas": kode_kelas or "-",
            "kode_mk": kode_mk or "-",
            "nama_mk": nama_mk,
            "sks": sks,
            "semester": semester,
            "status": status,
        }

    def semua_krs(self):
        mentah = self._muat_list_dict(self.file_krs)
        peta_mhs = self._peta_mahasiswa()
        peta_mk = self._peta_mk()
        peta_kelas = self._peta_kelas()
        return [
            self._perkaya_item_krs(item, peta_mhs, peta_mk, peta_kelas)
            for item in mentah
        ]

    def mahasiswa_pengambil_mk(self, kode_mk):
        target = str(kode_mk).strip().lower()
        return [
            item
            for item in self.semua_krs()
            if item["kode_mk"].strip().lower() == target
        ]

    def mahasiswa_pengambil_kelas(self, kode_kelas):
        target = str(kode_kelas).strip().lower()
        return [
            item
            for item in self.semua_krs()
            if item["kode_kelas"].strip().lower() == target
        ]

    def detail_krs_mahasiswa(self, nim):
        target = str(nim).strip().lower()
        mhs = self._peta_mahasiswa().get(target)
        items = [
            item
            for item in self.semua_krs()
            if item["nim"].strip().lower() == target
        ]
        total_sks = sum(item["sks"] for item in items)
        return {
            "mahasiswa": mhs,
            "items": items,
            "total_sks": total_sks,
        }

    def rekap_nilai(self):
        mentah = self._muat_list_dict(self.file_nilai)
        peta_mhs = self._peta_mahasiswa()
        peta_mk = self._peta_mk()
        peta_kelas = self._peta_kelas()

        items = []
        total_na = 0.0
        jumlah_na_valid = 0
        distribusi = {"A": 0, "B": 0, "C": 0, "D": 0, "E": 0}

        for item in mentah:
            nim = str(item.get("nim", "")).strip()
            kode_kelas = str(item.get("kode_kelas", "")).strip()
            kode_mk = str(item.get("kode_mk", "")).strip()

            kelas = peta_kelas.get(kode_kelas.lower()) if kode_kelas else None
            if not kode_mk and kelas is not None:
                kode_mk = str(kelas.kode_mk).strip()

            mhs = peta_mhs.get(nim.lower()) if nim else None
            mk = peta_mk.get(kode_mk.lower()) if kode_mk else None

            kehadiran = self._ke_angka(item.get("kehadiran"))
            tugas = self._ke_angka(item.get("tugas"))
            uts = self._ke_angka(item.get("uts"))
            uas = self._ke_angka(item.get("uas"))

            nilai_akhir = self._ke_angka(item.get("nilai_akhir"))
            if nilai_akhir is None:
                nilai_akhir = self.hitung_nilai_akhir(kehadiran, tugas, uts, uas)
            else:
                nilai_akhir = round(nilai_akhir, 2)

            huruf_tersimpan = str(item.get("nilai_huruf", "")).strip().upper()
            if huruf_tersimpan in distribusi:
                nilai_huruf = huruf_tersimpan
            else:
                nilai_huruf = self.konversi_nilai_huruf(nilai_akhir)

            if nilai_akhir is not None:
                total_na += nilai_akhir
                jumlah_na_valid += 1
            if nilai_huruf in distribusi:
                distribusi[nilai_huruf] += 1

            items.append(
                {
                    "nim": nim or "-",
                    "nama_mahasiswa": mhs.nama if mhs is not None else "-",
                    "kode_kelas": kode_kelas or "-",
                    "kode_mk": kode_mk or "-",
                    "nama_mk": mk.nama if mk is not None else "-",
                    "kehadiran": kehadiran,
                    "tugas": tugas,
                    "uts": uts,
                    "uas": uas,
                    "nilai_akhir": nilai_akhir,
                    "nilai_huruf": nilai_huruf,
                }
            )

        rata_rata = round(total_na / jumlah_na_valid, 2) if jumlah_na_valid > 0 else None
        return {
            "items": items,
            "rata_rata": rata_rata,
            "distribusi": distribusi,
        }

    def rekap_mahasiswa_per_prodi(self):
        hitung = {}
        for mhs in self._semua_mahasiswa():
            prodi = str(mhs.prodi).strip() or "Tidak Diketahui"
            hitung[prodi] = hitung.get(prodi, 0) + 1
        return [
            {"prodi": prodi, "jumlah": jumlah}
            for prodi, jumlah in sorted(hitung.items(), key=lambda x: x[0].lower())
        ]

    def rekap_mahasiswa_per_angkatan(self):
        hitung = {}
        for mhs in self._semua_mahasiswa():
            angkatan = mhs.angkatan if mhs.angkatan is not None else "Tidak Diketahui"
            hitung[angkatan] = hitung.get(angkatan, 0) + 1
        return [
            {"angkatan": angkatan, "jumlah": jumlah}
            for angkatan, jumlah in sorted(hitung.items(), key=lambda x: str(x[0]))
        ]

    def rekap_kelas(self):
        peta_mk = self._peta_mk()
        peta_dosen = self._peta_dosen()
        daftar_krs = self.semua_krs()
        daftar_nilai = self.rekap_nilai()["items"]

        peserta_per_kelas = {}
        for item in daftar_krs:
            kunci = item["kode_kelas"].strip().lower()
            if kunci and kunci != "-":
                peserta_per_kelas.setdefault(kunci, set()).add(item["nim"].strip().lower())

        nilai_per_kelas = {}
        for item in daftar_nilai:
            kunci = item["kode_kelas"].strip().lower()
            if kunci and kunci != "-":
                nilai_per_kelas[kunci] = nilai_per_kelas.get(kunci, 0) + 1

        hasil = []
        for kelas in self._semua_kelas():
            kunci_kelas = str(kelas.kode_kelas).strip().lower()
            mk = peta_mk.get(str(kelas.kode_mk).strip().lower())
            dosen = peta_dosen.get(str(kelas.nidn_dosen).strip().lower())
            kapasitas = self._ke_int_aman(kelas.kapasitas, default=0)
            jumlah_peserta = len(peserta_per_kelas.get(kunci_kelas, set()))
            sisa_kuota = max(kapasitas - jumlah_peserta, 0)

            hasil.append(
                {
                    "kode_kelas": kelas.kode_kelas,
                    "kode_mk": kelas.kode_mk,
                    "nama_mk": mk.nama if mk is not None else "-",
                    "nidn_dosen": kelas.nidn_dosen,
                    "nama_dosen": dosen.nama if dosen is not None else "-",
                    "kapasitas": kapasitas,
                    "jadwal": kelas.format_jadwal(),
                    "sudah_dijadwalkan": kelas.sudah_dijadwalkan(),
                    "jumlah_peserta": jumlah_peserta,
                    "sisa_kuota": sisa_kuota,
                    "jumlah_nilai": nilai_per_kelas.get(kunci_kelas, 0),
                }
            )
        return hasil

    def rekap_krs_per_mk(self):
        ringkasan = {}
        for item in self.semua_krs():
            kunci = item["kode_mk"].strip().lower()
            if kunci not in ringkasan:
                ringkasan[kunci] = {
                    "kode_mk": item["kode_mk"],
                    "nama_mk": item["nama_mk"],
                    "sks": item["sks"],
                    "mahasiswa_set": set(),
                    "total_sks": 0,
                }
            ringkasan[kunci]["mahasiswa_set"].add(item["nim"].strip().lower())
            ringkasan[kunci]["total_sks"] += item["sks"]

        hasil = []
        for data in sorted(ringkasan.values(), key=lambda x: x["kode_mk"].lower()):
            hasil.append(
                {
                    "kode_mk": data["kode_mk"],
                    "nama_mk": data["nama_mk"],
                    "sks": data["sks"],
                    "jumlah_mahasiswa": len(data["mahasiswa_set"]),
                    "total_sks": data["total_sks"],
                }
            )
        return hasil

    def ringkasan_akademik(self):
        daftar_mhs = self._semua_mahasiswa()
        daftar_dosen = self._semua_dosen()
        daftar_mk = self._semua_mk()
        daftar_kelas = self._semua_kelas()
        daftar_krs = self.semua_krs()
        hasil_nilai = self.rekap_nilai()

        kelas_terjadwal = sum(1 for k in daftar_kelas if k.sudah_dijadwalkan())
        mhs_sudah_krs = {
            item["nim"].strip().lower()
            for item in daftar_krs
            if item["nim"] and item["nim"] != "-"
        }

        return {
            "total_mahasiswa": len(daftar_mhs),
            "total_dosen": len(daftar_dosen),
            "total_mata_kuliah": len(daftar_mk),
            "total_kelas": len(daftar_kelas),
            "kelas_terjadwal": kelas_terjadwal,
            "kelas_belum_terjadwal": len(daftar_kelas) - kelas_terjadwal,
            "total_krs": len(daftar_krs),
            "total_mahasiswa_sudah_krs": len(mhs_sudah_krs),
            "total_nilai": len(hasil_nilai["items"]),
            "rata_rata_nilai": hasil_nilai["rata_rata"],
            "status_krs": self.status_data_krs(),
            "status_nilai": self.status_data_nilai(),
        }
