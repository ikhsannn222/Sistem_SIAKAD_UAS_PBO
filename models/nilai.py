class Nilai:
    """Menyimpan komponen nilai mahasiswa dan menghitung nilai akhir serta huruf."""

    BATAS_NILAI_HURUF = (
        (85, "A"),
        (70, "B"),
        (55, "C"),
        (40, "D"),
        (0, "E"),
    )

    BOBOT_NILAI_HURUF = {
        "A": 4.0,
        "B": 3.0,
        "C": 2.0,
        "D": 1.0,
        "E": 0.0,
    }

    def __init__(
        self,
        nim,
        kode_kelas,
        kode_mk,
        kehadiran,
        tugas,
        uts,
        uas,
        nilai_akhir=None,
        nilai_huruf=None,
    ):
        self.nim = nim
        self.kode_kelas = kode_kelas
        self.kode_mk = kode_mk
        self.kehadiran = float(kehadiran)
        self.tugas = float(tugas)
        self.uts = float(uts)
        self.uas = float(uas)
        if nilai_akhir is None:
            self.nilai_akhir = self.hitung_nilai_akhir()
        else:
            self.nilai_akhir = round(float(nilai_akhir), 2)
        if nilai_huruf is None or not str(nilai_huruf).strip():
            self.nilai_huruf = self.konversi_huruf(self.nilai_akhir)
        else:
            self.nilai_huruf = str(nilai_huruf).strip().upper()

    def hitung_nilai_akhir(self):
        """Menghitung NA = (0.1 * K) + (0.2 * T) + (0.3 * U) + (0.4 * A)."""
        return round(
            (0.1 * self.kehadiran)
            + (0.2 * self.tugas)
            + (0.3 * self.uts)
            + (0.4 * self.uas),
            2,
        )

    @classmethod
    def konversi_huruf(cls, nilai_akhir):
        for batas, huruf in cls.BATAS_NILAI_HURUF:
            if nilai_akhir >= batas:
                return huruf
        return "E"

    @classmethod
    def bobot_huruf(cls, nilai_huruf):
        huruf = str(nilai_huruf).strip().upper()
        return cls.BOBOT_NILAI_HURUF.get(huruf)

    def perbarui_komponen(self, kehadiran=None, tugas=None, uts=None, uas=None):
        if kehadiran is not None:
            self.kehadiran = float(kehadiran)
        if tugas is not None:
            self.tugas = float(tugas)
        if uts is not None:
            self.uts = float(uts)
        if uas is not None:
            self.uas = float(uas)
        self.nilai_akhir = self.hitung_nilai_akhir()
        self.nilai_huruf = self.konversi_huruf(self.nilai_akhir)

    def to_dict(self):
        return {
            "nim": self.nim,
            "kode_kelas": self.kode_kelas,
            "kode_mk": self.kode_mk,
            "kehadiran": self.kehadiran,
            "tugas": self.tugas,
            "uts": self.uts,
            "uas": self.uas,
            "nilai_akhir": self.nilai_akhir,
            "nilai_huruf": self.nilai_huruf,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            nim=data.get("nim", ""),
            kode_kelas=data.get("kode_kelas", ""),
            kode_mk=data.get("kode_mk", ""),
            kehadiran=data.get("kehadiran", 0),
            tugas=data.get("tugas", 0),
            uts=data.get("uts", 0),
            uas=data.get("uas", 0),
            nilai_akhir=data.get("nilai_akhir"),
            nilai_huruf=data.get("nilai_huruf"),
        )
