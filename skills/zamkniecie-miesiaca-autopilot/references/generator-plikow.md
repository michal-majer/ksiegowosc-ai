# Skrypt `scripts/deklaracje.py`: pliki bez Autopilota

Składa JPK_V7K(3) albo JPK_V7M(3), VAT-UE(5) i ZUS DRA w pliku KEDU 5.7 z jednego pliku JSON i sprawdza każdy oficjalnym schematem XSD (`scripts/xsd/`).
Niczego nie wysyła. Wymaga Pythona 3.9+ i `lxml` (`pip install lxml`); bez `lxml` plik powstaje jako „niesprawdzony” (kod wyjścia 3) i nie idzie dalej.

```
python3 scripts/deklaracje.py dane.json --out 2026-11/          # wszystkie pliki
python3 scripts/deklaracje.py dane.json --out 2026-11/ --tylko dra
```

Na wyjściu JSON: dla każdego pliku `podsumowanie` (sumy, pozycje deklaracji, składka), `uwagi` (z `blokuje`), `xsd` i `plik`.
Kod wyjścia: 0 dobrze, 1 uwaga blokująca, 2 błąd danych wejściowych, 3 bez walidacji, 4 plik niezgodny ze schematem.

## Zakres (stan 12.2026)

- JPK_V7K: VAT kwartalny. W 3. miesiącu kwartału z deklaracją VAT-7K(17) z dokumentów całego kwartału.
- JPK_V7M: VAT miesięczny. Co miesiąc ewidencja i deklaracja VAT-7(23) z dokumentów miesiąca.
- VAT-UE: tylko usługi dla podatników z UE (Grupa 3), w pełnych złotych na kontrahenta. WDT zatrzymuje plik.
- DRA: właściciel płacący składki tylko za siebie. Ryczałt, skala i liniowy; składki społeczne (ulga na start bez nich, preferencyjny, Mały ZUS Plus, pełny) z chorobową albo bez i Fundusz Pracy; w kwietniu roczne rozliczenie zdrowotnej za poprzedni rok (blok XII). Pracownicy i zleceniobiorcy w DRA: poza zakresem.
- Korekty: JPK_V7 (ewidencja, deklaracja albo obie), VAT-UEK(5) i DRA pod kolejnym numerem. Zasady: „Korekty” niżej.
- JPK_V7 od rozliczenia za luty 2026 (wersja 3). Wcześniejsze miesiące, także ich korekty, mają starszy wzór: poza zakresem.
- Odwrotne obciążenie, import usług, marża, OSS: poza zakresem.

## Plik wejściowy

Przykład: `scripts/przyklad-wejscia.json` (dane fikcyjne). Kwoty jako tekst z kropką („1234.56”).

| Pole | Co to |
|---|---|
| `okres` | RRRR-MM |
| `podatnik` | `nip`, `imie`, `nazwisko`, `data_urodzenia`, `email`, `kod_urzedu` (4 cyfry); do DRA także `pesel`, `kod_tytulu_zus` (6 cyfr, np. 051000), `regon` (albo null). Wpisuje użytkownik |
| `jpk.wariant` | `K` (VAT kwartalny, JPK_V7K) albo `M` (VAT miesięczny, JPK_V7M); wymagane |
| `jpk.cel` | 1 złożenie, 2 korekta |
| `jpk.zakres_korekty` | Tylko przy `cel` 2: `ewidencja`, `deklaracja` albo `oba`. Wymagane w miesiącu z deklaracją; w 1. i 2. miesiącu kwartału (K) korekta obejmuje tylko ewidencję |
| `jpk.uzasadnienie_korekty` | Nieobowiązkowa przyczyna korekty deklaracji (P_ORDZU, do 3500 znaków) |
| `vat_ue.zlozone[]` | Tylko do korekty VAT-UE: wszystkie wiersze informacji, którą urząd ma za ten miesiąc, {`kraj`, `nr_vat`, `kwota` w pełnych złotych}. Z tym polem powstaje VAT-UEK zamiast VAT-UE |
| `jpk.nadwyzka_z_poprzedniej` | P_39 z poprzedniej deklaracji (0, gdy jej nie było); wymagane w każdym pliku z deklaracją: K w 3. miesiącu kwartału, M co miesiąc |
| `sprzedaz[]` | `okres`, `numer`, `data_wystawienia`, `data_sprzedazy` (gdy inna), `nr_ksef` albo `oznaczenie` (BFK, OFF, DI), `kontrahent` {`nazwa`, `nip` z prefiksem kraju dla UE, `kraj`}, `gtu` [], `pozycje` [{`stawka`, `netto`, `vat`}], `vat` (VAT faktury do kontroli) |
| `zakupy[]` | `okres`, `numer`, `data_wystawienia`, `nr_ksef` albo `oznaczenie` i `data_wplywu`, `dostawca` {`nazwa`, `nip`}, `netto_opodatkowane` (netto pozycji z VAT), `vat`, `procent_odliczenia` (0–100), `srodek_trwaly` |
| `zus.numer_deklaracji` | 1 (domyślnie) pierwsza DRA za miesiąc; korekta: kolejny numer 2–39 po ostatniej DRA w ePłatniku |
| `zus.forma` | `ryczalt`, `skala` albo `liniowy` (forma w miesiącu deklaracji) |
| `zus` przy ryczałcie | `przecietne_wynagrodzenie` (IV kw. poprzedniego roku, z komunikatu GUS); `metoda`: `od_stycznia` z `przychod_od_stycznia` albo `uproszczona` z `przychod_poprzedni_rok` (przychód minus składki społeczne) |
| `zus` przy skali i liniowym | `dochod_poprzedni_miesiac` (po składkach społecznych; za styczeń z grudnia; w 1. miesiącu firmy i w styczniu po zmianie formy podaj 0, wtedy składka jest minimalna), `minimalna_podstawa_zdrowotnej` (minimalne wynagrodzenie z 1. dnia roku składkowego luty–styczeń) |
| `zus.spoleczne` | `null`, gdy składek społecznych w miesiącu nie ma (ulga na start, etat). Inaczej {`wariant`: `pelny`, `preferencyjny` albo `maly_zus_plus`; `podstawa` miesiąca (z komunikatu ZUS albo eZUS); `chorobowe`: true/false; `stopa_wypadkowa` w procentach}. Wtedy też `zus.minimalne_wynagrodzenie` w miesiącu deklaracji (decyduje o Funduszu Pracy) |
| `zus.rozliczenie_roczne` | Tylko w DRA za kwiecień, wymagane: `null`, gdy rozliczenia nie ma (ryczałt metodą uproszczoną, brak ubezpieczenia w poprzednim roku). Inaczej {`forma`, `rok`, `miesiace_ubezpieczenia` [1–12], `suma_wykazana` (suma zdrowotnych z DRA za rok, z eZUS)}; ryczałt: `przychod_roku`, `przecietne_wynagrodzenie_styczen`, `przecietne_wynagrodzenie`; skala i liniowy: `dochod_roku`, `minimalna_podstawa_zdrowotnej_styczen`, `minimalna_podstawa_zdrowotnej` |

Zapis sprzed 12.2026 (`forma`: `ryczalt_tylko_zdrowotna`) działa dalej jako ryczałt bez składek społecznych.

Stawki pozycji sprzedaży: `23`, `8`, `5`, `0` (kraj), `0-wdt`, `0-eksport`, `zw`, `np` (poza krajem), `np-28b` (usługa dla podatnika z UE, art. 100 ust. 1 pkt 4: K_11 i K_12, VAT-UE).

## Co liczy skrypt (model tego nie liczy)

- Pola K_ ewidencji z pozycji, sumy kontrolne, kolejność wierszy.
- Zakup: VAT do odliczenia = VAT × procent, netto w tym samym udziale; zakup bez odliczenia nie stoi w ewidencji (uwaga, nie błąd).
- VAT-7K i VAT-7: pozycje zaokrąglone do pełnych złotych, P_37, P_38, P_48, P_51 albo P_53 i P_62.
- DRA, ryczałt: podstawa = 60%, 100% albo 180% przeciętnego wynagrodzenia według progu przychodu 60 000 i 300 000 zł, składka 9%.
- DRA, skala i liniowy: 9% albo 4,9% dochodu z poprzedniego miesiąca, nie mniej niż 9% minimalnej podstawy (wtedy podstawa = minimalna).
- DRA, społeczne: emerytalna 19,52%, rentowa 8%, chorobowa 2,45% (dobrowolna), wypadkowa ze stopy, każda do grosza. Fundusz Pracy 2,45% tylko przy pełnym ZUS i podstawie co najmniej równej minimalnemu wynagrodzeniu.
- DRA za kwiecień: składka roczna (ryczałt z progu przychodu roku, skala i liniowy z dochodu roku, nie mniej niż suma minimów miesięcy) minus suma wykazana; dopłata podnosi zdrowotną kwietnia, zwrot jej nie obniża.

## Korekty

Plik wejściowy ma zawsze pełne, poprawione dane miesiąca, nie samą różnicę.

- JPK_V7: poprawiona część (ewidencja albo deklaracja) jest zawsze cała. Zapytaj użytkownika, co koryguje. Korekty nie składa się w czasie kontroli podatkowej ani postępowania w tej sprawie (art. 81b Ordynacji podatkowej), a po przedawnieniu (5 lat od końca roku, w którym minął termin płatności) skrypt jej nie zbuduje. Gdy VAT do zapłaty rośnie, użytkownik dopłaca różnicę z odsetkami.
- VAT-UEK: w pliku stoją tylko nabywcy, których wiersz się zmienia, w częściach „było” i „jest”. „Było” podaje użytkownik ze złożonego pliku albo UPO; nie odtwarzaj go z dzisiejszych faktur. Podaj wszystkie wiersze, bo brakujący skrypt uzna za nowego nabywcę. Gdy wiersze się zgadzają, pliku nie ma. Składa się ją niezwłocznie po znalezieniu błędu, do tego samego urzędu, tylko elektronicznie.
- DRA: cała deklaracja z prawidłowymi kwotami pod kolejnym numerem. Płacący tylko za siebie nie dołącza raportu imiennego. ZUS prosi o korektę w 7 dni od znalezienia błędu. DRA za styczeń 2022 i później można poprawić do 5 lat od terminu składek, za lata 1999–2021 tylko do końca 2023. Zaległość z odsetkami, nadpłata na wniosek. Korekta za kwiecień ma też całe rozliczenie roczne.
- Każda korekta to osobna wysyłka i osobne „tak” użytkownika.

Źródła: broszura MF „JPK_VAT z deklaracją od 1 lutego 2026 r.” (podatki.gov.pl), wzór VAT-UEK(5) (crd.gov.pl/wzor/2021/01/12/10294), zus.pl „Korekta dokumentów”.

## Na co uważać

- `przecietne_wynagrodzenie`, `minimalna_podstawa_zdrowotnej`, `minimalne_wynagrodzenie` i podstawę społecznych bierz z komunikatu GUS albo ZUS na dany rok, nigdy z pamięci. Brak = zapytaj.
- Kod tytułu ubezpieczenia musi pasować do wariantu (0510 pełny, 0570 preferencyjny, 0590 Mały ZUS Plus); niezgodność to uwaga.
- Przy składce rocznej z minimów podstawa roczna to suma minimalnych podstaw: sprawdź ją w podglądzie ePłatnika (uwaga bez blokady).
- Dane podatnika nie wracają do rozmowy ani raportu.
- Uwagi bez blokady (np. faktura poza KSeF, wpływ po końcu miesiąca) pokaż w bramce 1.
