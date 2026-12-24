from models.pengguna import Admin, Dosen, Mahasiswa
from storage.penyimpanan_json import PenyimpananJSON


def buat_objek_pengguna(data):
    role = str(data.get("role", "")).lower()
    username = data.get("username", "")
    password = data.get("password", "")
    ref_id = data.get("ref_id")
    nama = data.get("nama", "")

    if role == "admin":
        return Admin(username, password, ref_id, nama=nama)
    if role == "dosen":
        return Dosen(username, password, ref_id, nama=nama)
    if role == "mahasiswa":
        return Mahasiswa(username, password, ref_id, nama=nama)
    return None


def muat_data_users(path_file="data/users.json"):
    storage = PenyimpananJSON()
    data = storage.baca(path_file, default=[])
    return data if isinstance(data, list) else []


def login_dari_data(username, password, daftar_users):
    username = str(username).strip()
    password = str(password).strip()

    if not username or not password:
        return None, "Username dan password tidak boleh kosong."

    for data in daftar_users:
        if data.get("username") == username:
            pengguna = buat_objek_pengguna(data)
            if pengguna is None:
                return None, f"Role '{data.get('role')}' tidak dikenali."
            if pengguna.login(password):
                return pengguna, f"Login berhasil sebagai {pengguna.role}."
            return None, "Password salah."

    return None, "Username tidak ditemukan."


def login(username, password, path_file="data/users.json"):
    daftar_users = muat_data_users(path_file)
    if not daftar_users:
        return None, "Data akun belum tersedia atau format JSON bermasalah."
    return login_dari_data(username, password, daftar_users)
