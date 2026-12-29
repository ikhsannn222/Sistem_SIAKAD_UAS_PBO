from services.auth_service import login

kasus_uji = [
    ("admin1", "admin123"),
    ("admin2", "admin456"),
    ("dosen_erryck", "erryck123"),
    ("mhs_ikhsan", "ikhsan2025"),
    ("mhs_budi", "salah"),
    ("tidak_ada", "admin123"),
    ("", "admin123"),
]

for user, pw in kasus_uji:
    pengguna, pesan = login(user, pw)
    print(f"[{user!r} / {pw!r}] -> {pesan}")
    if pengguna:
        pengguna.tampilkan_profil()
        print("Menu:", pengguna.daftar_menu())
    print()
