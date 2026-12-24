import math


def tampilkan_header(judul, lebar=55):
    print("\n" + "=" * lebar)
    print(judul.center(lebar))
    print("=" * lebar)


def tampilkan_menu(judul, daftar_opsi, lebar=55):
    tampilkan_header(judul, lebar=lebar)
    for nomor, opsi in enumerate(daftar_opsi, start=1):
        print(f"{nomor}. {opsi}")
    print("=" * lebar)


def input_teks_wajib(prompt, input_fn=input):
    while True:
        nilai = str(input_fn(prompt)).strip()
        if nilai:
            return nilai
        print("[!] Input tidak boleh kosong. Silakan coba lagi.")


def input_teks_opsional(prompt, default="", input_fn=input):
    nilai = str(input_fn(prompt)).strip()
    return nilai if nilai else default


def input_angka(prompt, min_val=None, max_val=None, input_fn=input):
    while True:
        mentah = str(input_fn(prompt)).strip()
        try:
            angka = int(mentah)
        except ValueError:
            print("[!] Input harus berupa angka bulat. Silakan coba lagi.")
            continue

        if min_val is not None and angka < min_val:
            print(f"[!] Angka minimal adalah {min_val}. Silakan coba lagi.")
            continue
        if max_val is not None and angka > max_val:
            print(f"[!] Angka maksimal adalah {max_val}. Silakan coba lagi.")
            continue
        return angka


def input_angka_opsional(prompt, default, min_val=None, max_val=None, input_fn=input):
    while True:
        mentah = str(input_fn(prompt)).strip()
        if not mentah:
            return default
        try:
            angka = int(mentah)
        except ValueError:
            print("[!] Input harus berupa angka bulat (atau kosongkan untuk tetap). Silakan coba lagi.")
            continue

        if min_val is not None and angka < min_val:
            print(f"[!] Angka minimal adalah {min_val}. Silakan coba lagi.")
            continue
        if max_val is not None and angka > max_val:
            print(f"[!] Angka maksimal adalah {max_val}. Silakan coba lagi.")
            continue
        return angka


def input_pilihan_menu(jumlah_menu, prompt="Pilih menu: ", input_fn=input):
    return input_angka(prompt, min_val=1, max_val=jumlah_menu, input_fn=input_fn)


def input_desimal(prompt, min_val=None, max_val=None, input_fn=input):
    while True:
        mentah = str(input_fn(prompt)).strip().replace(",", ".")
        try:
            angka = float(mentah)
        except ValueError:
            print("[!] Input harus berupa angka. Silakan coba lagi.")
            continue

        if not math.isfinite(angka):
            print("[!] Input harus berupa angka yang valid. Silakan coba lagi.")
            continue
        if min_val is not None and angka < min_val:
            print(f"[!] Nilai minimal adalah {min_val:g}. Silakan coba lagi.")
            continue
        if max_val is not None and angka > max_val:
            print(f"[!] Nilai maksimal adalah {max_val:g}. Silakan coba lagi.")
            continue
        return angka


def input_desimal_opsional(prompt, default, min_val=None, max_val=None, input_fn=input):
    while True:
        mentah = str(input_fn(prompt)).strip()
        if not mentah:
            return default
        try:
            angka = float(mentah.replace(",", "."))
        except ValueError:
            print("[!] Input harus berupa angka (atau kosongkan untuk tetap). Silakan coba lagi.")
            continue

        if not math.isfinite(angka):
            print("[!] Input harus berupa angka yang valid (atau kosongkan untuk tetap). Silakan coba lagi.")
            continue
        if min_val is not None and angka < min_val:
            print(f"[!] Nilai minimal adalah {min_val:g}. Silakan coba lagi.")
            continue
        if max_val is not None and angka > max_val:
            print(f"[!] Nilai maksimal adalah {max_val:g}. Silakan coba lagi.")
            continue
        return angka


def konfirmasi(prompt, input_fn=input):
    while True:
        jawaban = str(input_fn(f"{prompt} (y/n): ")).strip().lower()
        if jawaban in ("y", "ya"):
            return True
        if jawaban in ("n", "t", "tidak"):
            return False
        print("[!] Masukkan 'y' untuk ya atau 'n' untuk tidak.")


def tampilkan_tabel(headers, rows):
    str_headers = [str(h) for h in headers]
    str_rows = [[str(cell) for cell in row] for row in rows]

    lebar_kolom = [len(h) for h in str_headers]
    for row in str_rows:
        for i, cell in enumerate(row):
            if i < len(lebar_kolom):
                lebar_kolom[i] = max(lebar_kolom[i], len(cell))

    garis = "+-" + "-+-".join("-" * w for w in lebar_kolom) + "-+"
    header_line = "| " + " | ".join(str_headers[i].ljust(lebar_kolom[i]) for i in range(len(str_headers))) + " |"

    print(garis)
    print(header_line)
    print(garis)
    if not str_rows:
        lebar_isi = len(garis) - 4
        print("| " + "Belum ada data.".center(lebar_isi) + " |")
    else:
        for row in str_rows:
            baris = "| " + " | ".join(row[i].ljust(lebar_kolom[i]) for i in range(len(lebar_kolom))) + " |"
            print(baris)
    print(garis)
