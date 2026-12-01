import os
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag

import argparse
import json
from getpass import getpass

import secrets
import time

SUL_DELKA = 16
KOD_PLATNOST = 10 * 60
KOD_POKUSY = 3

def odvod_klic(heslo: str, sul: bytes) -> bytes:
    kdf = Scrypt(salt=sul, length=32, n=2**15, r=8, p=1)
    return kdf.derive(heslo.encode("utf-8"))


def zasifruj(klic: bytes, data: bytes) -> bytes:
    nonce = os.urandom(12)
    zasifrovano = AESGCM(klic).encrypt(nonce, data, None)
    return nonce + zasifrovano


def desifruj(klic: bytes, blob: bytes) -> bytes:
    nonce = blob[:12]
    zasifrovano = blob[12:]
    return AESGCM(klic).decrypt(nonce, zasifrovano, None)


def uloz_trezor(cesta: str, sul: bytes, klic: bytes, obsah: dict) -> None:
    data = json.dumps(obsah).encode("utf-8")
    blob = zasifruj(klic, data)
    docasny = cesta + ".tmp"
    with open(docasny, "wb") as soubor:
        soubor.write(sul + blob)
    os.replace(docasny, cesta)


def nacti_trezor(cesta: str, heslo: str) -> tuple[dict, bytes, bytes]:
    with open(cesta, "rb") as soubor:
        data = soubor.read()

    sul = data[:SUL_DELKA]
    blob = data[SUL_DELKA:]
    klic = odvod_klic(heslo, sul)
    obsah = json.loads(desifruj(klic, blob).decode("utf-8"))
    return obsah, sul, klic


def over_kod(email: str) -> bool:
    kod = f"{secrets.randbelow(1_000_000):06d}"
    vyprsi = time.time() + KOD_PLATNOST
    print(f"[e-mail pro {email}] Tvůj kód: {kod}  (tady by se odeslal e-mail)")

    for zbyva in range(KOD_POKUSY - 1, -1, -1):
        zadany = input("Zadej kód z e-mailu: ").strip()
        if time.time() > vyprsi:
            print("Kód vypršel.")
            return False
        if secrets.compare_digest(zadany.encode("utf-8"), kod.encode("utf-8")):
            return True
        if zbyva > 0:
            print(f"Špatný kód, zbývá pokusů: {zbyva}.")

    print("Příliš mnoho špatných pokusů, kód přestal platit.")
    return False


def otevri(cesta: str, email: str) -> None:
    if not os.path.exists(cesta):
        print(f"Soubor {cesta} neexistuje.")
        return

    heslo = getpass("Hlavní heslo: ")
    try:
        obsah, _, _ = nacti_trezor(cesta, heslo)
    except InvalidTag:
        print("Špatné heslo, nebo je trezor poškozený.")
        return

    if email.strip().lower() not in obsah["clenove"]:
        print("Tento e-mail není v trezoru uvedený.")
        return

    if not over_kod(email):
        return

    zaznamy = obsah["zaznamy"]
    print(f"Trezor je otevřený, obsahuje {len(zaznamy)} záznamů.")
    for cislo, zaznam in enumerate(zaznamy, start=1):
        print(f"\n{cislo}. {zaznam['nazev']}")
        print(f"   uživatel: {zaznam['uzivatel']}")
        print(f"   heslo:    {zaznam['heslo']}")
        print(f"   poznámka: {zaznam['poznamka']}")


def pridej(cesta: str) -> None:
    if not os.path.exists(cesta):
        print(f"Soubor {cesta} neexistuje.")
        return

    hlavni_heslo = getpass("Hlavní heslo: ")
    try:
        obsah, sul, klic = nacti_trezor(cesta, hlavni_heslo)
    except InvalidTag:
        print("Špatné heslo, nebo je trezor poškozený.")
        return

    nazev = input("Název: ").strip()
    if not nazev:
        print("Název nesmí být prázdný.")
        return
    uzivatel = input("Uživatelské jméno: ").strip()
    heslo_zaznamu = getpass("Heslo: ")
    poznamka = input("Poznámka: ").strip()

    obsah["zaznamy"].append(
        {
            "nazev": nazev,
            "uzivatel": uzivatel,
            "heslo": heslo_zaznamu,
            "poznamka": poznamka,
        }
    )
    uloz_trezor(cesta, sul, klic, obsah)
    print(f"Záznam „{nazev}“ je uložený.")


def pridej_kolegu(cesta: str, email: str) -> None:
    email = email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        print("To nevypadá jako e-mail.")
        return

    if not os.path.exists(cesta):
        print(f"Soubor {cesta} neexistuje.")
        return

    heslo = getpass("Hlavní heslo: ")
    try:
        obsah, sul, klic = nacti_trezor(cesta, heslo)
    except InvalidTag:
        print("Špatné heslo, nebo je trezor poškozený.")
        return

    if email in obsah["clenove"]:
        print("Tenhle e-mail už v trezoru je.")
        return

    obsah["clenove"].append(email)
    uloz_trezor(cesta, sul, klic, obsah)
    print(f"Kolega {email} je přidaný.")


def vytvor(cesta: str, email: str) -> None:
    if os.path.exists(cesta):
        print(f"Soubor {cesta} už existuje, nic nepřepisuju.")
        return

    heslo = getpass("Hlavní heslo: ")
    if not heslo:
        print("Heslo nesmí být prázdné.")
        return
    if heslo != getpass("Heslo znovu: "):
        print("Hesla se neshodují.")
        return

    sul = os.urandom(SUL_DELKA)
    klic = odvod_klic(heslo, sul)
    obsah = {"clenove": [email.strip().lower()], "zaznamy": []}
    uloz_trezor(cesta, sul, klic, obsah)
    print(f"Trezor {cesta} je vytvořený.")


def main() -> None:
    parser = argparse.ArgumentParser(prog="trezor", description="Trezor na hesla")
    podprikazy = parser.add_subparsers(dest="prikaz", required=True)

    p_vytvor = podprikazy.add_parser("vytvor", help="vytvoří nový trezor")
    p_vytvor.add_argument("soubor")
    p_vytvor.add_argument("--email", required=True)

    p_otevri = podprikazy.add_parser("otevri", help="otevře trezor")
    p_otevri.add_argument("soubor")
    p_otevri.add_argument("--email", required=True)

    p_pridej = podprikazy.add_parser("pridej", help="přidá záznam do trezoru")
    p_pridej.add_argument("soubor")

    p_kolega = podprikazy.add_parser("pridej-kolegu", help="přidá e-mail člena")
    p_kolega.add_argument("soubor")
    p_kolega.add_argument("--email", required=True)

    args = parser.parse_args()
    if args.prikaz == "vytvor":
        vytvor(args.soubor, args.email)

    elif args.prikaz == "otevri":
        otevri(args.soubor, args.email)

    elif args.prikaz == "pridej":
        pridej(args.soubor)

    elif args.prikaz == "pridej-kolegu":
        pridej_kolegu(args.soubor, args.email)    

if __name__ == "__main__":
    main()
