from services.auth_service import login

kasus_uji = [
    ("admin1", "123"),
    ("dosen1", "123"),
    ("mhs1", "123"),
    ("mhs1", "salah"),
    ("tidak_ada", "123"),
    ("", "123"),
]

for user, pw in kasus_uji:
    pengguna, pesan = login(user, pw)
    print(f"[{user!r} / {pw!r}] -> {pesan}")
    if pengguna:
        pengguna.tampilkan_profil()
        print("Menu:", pengguna.daftar_menu())
    print()