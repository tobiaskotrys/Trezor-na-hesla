# Trezor-na-hesla

Program v příkazové řádce, který ukládá hesla do jednoho zašifrovaného souboru.
Bez hlavního hesla se z něj nic nepřečte. K otevření je navíc potřeba kód z e-mailu.

 ## JAK SPUSTIT

Je potřeba Python 3.9+ a knihovna cryptography:

    pip install -r requirements.txt

## PŘÍKAZY:

    python trezor.py vytvor tym.vault --email jana@example.com
    python trezor.py pridej tym.vault
    python trezor.py pridej-kolegu tym.vault --email petr@example.com
    python trezor.py otevri tym.vault --email petr@example.com

Test: python -m unittest -v test_trezor

## JAK TO FUNGUJE

Uživatel vytvoří trezor pomocí hlavního hesla a svého e-mailu. Heslo se nikam
neukládá. Vygeneruje se náhodná "sůl" a z hesla a soli se spočítá klíč. Podle
toho klíče se obsah trezoru (seznam e-mailů a hesla) zašifruje pomocí AES-GCM
z knihovny cryptography. Vlastní šifru jsem nevymýšlel.

Soubor trezoru obsahuje sůl, nonce a zašifrovaná data. Nonce je náhodné číslo,
které se mění při každém uložení, aby se stejná data nezašifrovala dvakrát stejně.
Pokud někdo změní byť jeden bajt v souboru, šifrování to pozná a trezor se
nepodaří otevřít.

Když chce někdo něco přidat, program trezor dešifruje, změní data v paměti
a zašifruje je znovu.

Při otevření se zadá hlavní heslo, program zkontroluje, jestli je e-mail mezi
členy, a pošle náhodný šestimístný kód. Kód platí 10 minut, jsou na něj tři
pokusy a jde použít jen jednou. Skutečný e-mail se neodesílá, kód se jen vypíše
do konzole. Až po správném kódu se ukážou záznamy.

## CO CHYBÍ

- oprava vypsání počtu záznamů ("1 záznamů")
- skutečné posílání kódu e-mailem
- zálohování trezoru (když se soubor poškodí, jsou data pryč)
- zápis dvou lidí současně (druhý přepíše změny prvního)
- vlastní heslo pro každého člena, odebrání člena
- úprava a mazání záznamů
- grafické rozhraní, teď je to jen konzole
- Přidání obsahu zabezpečené kódem z e-mailu
- kdokoliv může přidat kohokoliv
- vypsání seznamu povolených e-mailů

## OTÁZKA: CO KDYŽ NĚKDO UPRAVÍ PROGRAM A PŘESKOČÍ KONTROLU KÓDEM?

Kód z e-mailu kontroluje jen můj program. Kdokoliv by mohl napsat vlastní script, kde obejde ověření kódem. Pořád ale potřebuje hlavní heslo, protože bez něj
data nejdou dešifrovat. Skutečnou ochranu by potřeboval server, který kód ověří.

## DÉLKA PRÁCE

Zhruba 5 až 6 hodin i s učením a zkoušením, nepočítal jsem přesně.

## AI

Použil jsem Claude jako průvodce při učení. Vysvětloval mi, jak věci fungují,
a kód jsem psal, spouštěl a kontroloval sám krok za krokem.
