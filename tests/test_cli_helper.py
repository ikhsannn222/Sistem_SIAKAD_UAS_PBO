import io
import unittest
from contextlib import redirect_stdout

from utils.cli_helper import (
    input_angka,
    input_angka_opsional,
    input_desimal,
    input_desimal_opsional,
    input_pilihan_menu,
    input_teks_opsional,
    input_teks_wajib,
    konfirmasi,
    tampilkan_tabel,
)


class TestCLIHelper(unittest.TestCase):
    def test_input_teks_wajib_menolak_kosong_lalu_menerima_teks_valid(self):
        inputs = iter(["", "   ", "  Teknik Informatika  "])
        buf = io.StringIO()
        with redirect_stdout(buf):
            hasil = input_teks_wajib("Prodi: ", input_fn=lambda _: next(inputs))
        self.assertEqual(hasil, "Teknik Informatika")
        self.assertIn("tidak boleh kosong", buf.getvalue().lower())

    def test_input_teks_opsional_pakai_default_jika_kosong(self):
        self.assertEqual(input_teks_opsional("Nama: ", default="Budi", input_fn=lambda _: "  "), "Budi")
        self.assertEqual(input_teks_opsional("Nama: ", default="Budi", input_fn=lambda _: "Andi"), "Andi")

    def test_input_angka_menolak_bukan_angka_dan_di_luar_rentang(self):
        inputs = iter(["abc", "1990", "2200", "2025"])
        buf = io.StringIO()
        with redirect_stdout(buf):
            hasil = input_angka("Angkatan: ", min_val=2000, max_val=2100, input_fn=lambda _: next(inputs))
        self.assertEqual(hasil, 2025)
        output = buf.getvalue().lower()
        self.assertIn("angka", output)

    def test_input_angka_opsional_mengembalikan_default_atau_nilai_baru_valid(self):
        self.assertEqual(
            input_angka_opsional("Angkatan: ", default=2025, min_val=2000, max_val=2100, input_fn=lambda _: ""),
            2025,
        )
        inputs = iter(["salah", "2026"])
        buf = io.StringIO()
        with redirect_stdout(buf):
            hasil = input_angka_opsional(
                "Angkatan: ", default=2025, min_val=2000, max_val=2100, input_fn=lambda _: next(inputs)
            )
        self.assertEqual(hasil, 2026)

    def test_input_pilihan_menu_hanya_menerima_nomor_valid(self):
        inputs = iter(["0", "9", "x", "2"])
        buf = io.StringIO()
        with redirect_stdout(buf):
            hasil = input_pilihan_menu(5, input_fn=lambda _: next(inputs))
        self.assertEqual(hasil, 2)

    def test_input_desimal_menolak_invalid_dan_menerima_koma_atau_titik(self):
        inputs = iter(["abc", "nan", "-5", "105", "87,5"])
        buf = io.StringIO()
        with redirect_stdout(buf):
            hasil = input_desimal("Nilai: ", min_val=0, max_val=100, input_fn=lambda _: next(inputs))
        self.assertEqual(hasil, 87.5)

    def test_input_desimal_opsional_mengembalikan_default_atau_nilai_baru_valid(self):
        self.assertEqual(
            input_desimal_opsional("Nilai: ", default=80.0, min_val=0, max_val=100, input_fn=lambda _: "  "),
            80.0,
        )
        inputs = iter(["salah", "120", "92,5"])
        buf = io.StringIO()
        with redirect_stdout(buf):
            hasil = input_desimal_opsional(
                "Nilai: ", default=80.0, min_val=0, max_val=100, input_fn=lambda _: next(inputs)
            )
        self.assertEqual(hasil, 92.5)

    def test_konfirmasi_hanya_menerima_y_atau_n(self):
        inputs = iter(["maybe", "Y"])
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertTrue(konfirmasi("Hapus?", input_fn=lambda _: next(inputs)))

        self.assertFalse(konfirmasi("Hapus?", input_fn=lambda _: "n"))

    def test_tampilkan_tabel_menampilkan_header_dan_baris(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            tampilkan_tabel(
                ["No", "NIM", "Nama"],
                [["1", "2501001", "Budi Santoso"]],
            )
        output = buf.getvalue()
        self.assertIn("NIM", output)
        self.assertIn("2501001", output)
        self.assertIn("Budi Santoso", output)


if __name__ == "__main__":
    unittest.main()
