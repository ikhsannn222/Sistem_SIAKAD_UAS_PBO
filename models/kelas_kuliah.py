class KelasKuliah:
    """Menyimpan informasi kelas perkuliahan, dosen pengampu, kapasitas, dan jadwal."""

    def __init__(
        self,
        kode_kelas,
        kode_mk,
        nidn_dosen,
        kapasitas,
        hari="",
        jam="",
        ruangan="",
    ):
        self.kode_kelas = kode_kelas
        self.kode_mk = kode_mk
        self.nidn_dosen = nidn_dosen
        self.kapasitas = kapasitas
        self.hari = hari
        self.jam = jam
        self.ruangan = ruangan

    def sudah_dijadwalkan(self):
        return bool(self.hari and self.jam and self.ruangan)

    def format_jadwal(self):
        if self.sudah_dijadwalkan():
            return f"{self.hari}, {self.jam} ({self.ruangan})"
        return "Belum diatur"

    def to_dict(self):
        return {
            "kode_kelas": self.kode_kelas,
            "kode_mk": self.kode_mk,
            "nidn_dosen": self.nidn_dosen,
            "kapasitas": self.kapasitas,
            "hari": self.hari,
            "jam": self.jam,
            "ruangan": self.ruangan,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            kode_kelas=data.get("kode_kelas", ""),
            kode_mk=data.get("kode_mk", ""),
            nidn_dosen=data.get("nidn_dosen", ""),
            kapasitas=data.get("kapasitas"),
            hari=data.get("hari", ""),
            jam=data.get("jam", ""),
            ruangan=data.get("ruangan", ""),
        )
