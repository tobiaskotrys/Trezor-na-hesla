import os
import tempfile
import unittest

from cryptography.exceptions import InvalidTag

import trezor

HESLO = "Kocka123"


class TestTrezor(unittest.TestCase):
    def setUp(self):
        self.slozka = tempfile.TemporaryDirectory()
        self.cesta = os.path.join(self.slozka.name, "test.vault")
        self.obsah = {"clenove": ["jana@example.com"], "zaznamy": []}

        sul = os.urandom(trezor.SUL_DELKA)
        klic = trezor.odvod_klic(HESLO, sul)
        trezor.uloz_trezor(self.cesta, sul, klic, self.obsah)

    def tearDown(self):
        self.slozka.cleanup()

    def test_spravne_heslo_vrati_obsah(self):
        obsah, _, _ = trezor.nacti_trezor(self.cesta, HESLO)
        self.assertEqual(obsah, self.obsah)

    def test_spatne_heslo_selze(self):
        with self.assertRaises(InvalidTag):
            trezor.nacti_trezor(self.cesta, "JineHeslo")

    def test_pozmeneny_soubor_neprojde(self):
        with open(self.cesta, "rb") as soubor:
            puvodni = soubor.read()

        # změníme jeden bajt: v soli, v nonce, uprostřed dat a v tagu na konci
        pozice = [0, trezor.SUL_DELKA + 2, len(puvodni) // 2, len(puvodni) - 1]
        for i in pozice:
            pozmeneny = bytearray(puvodni)
            pozmeneny[i] ^= 1
            with open(self.cesta, "wb") as soubor:
                soubor.write(bytes(pozmeneny))
            with self.subTest(pozice=i):
                with self.assertRaises(InvalidTag):
                    trezor.nacti_trezor(self.cesta, HESLO)


if __name__ == "__main__":
    unittest.main()
