class MataKuliah:
    """Menyimpan informasi mata kuliah."""

    def __init__(self, kode, nama, sks):
        self.kode = kode
        self.nama = nama
        self.sks = sks

    def to_dict(self):
        return {
            "kode": self.kode,
            "nama": self.nama,
            "sks": self.sks,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            kode=data.get("kode", ""),
            nama=data.get("nama", ""),
            sks=data.get("sks"),
        )
