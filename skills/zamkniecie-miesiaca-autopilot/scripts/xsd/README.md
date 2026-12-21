# Schematy XSD deklaracji

Kopie oficjalnych schematów, którymi `deklaracje.py` sprawdza każdy plik. Jedyna zmiana wobec oryginału:
`schemaLocation` w `schemat.xsd` wskazuje sąsiedni plik zamiast adresu w sieci,
żeby walidacja nie pobierała niczego z internetu. W `kedu-5-7/xmldsig-core-schema.xsd` usunięty jest też import
`xmldsig-more-2026.xsd` dopisany przez pakiet signxml (KEDU go nie używa). Sumy SHA-256 dotyczą plików
PRZED tą zmianą (pobranych 21.12.2026).

## `jpk-v7k-3/` — JPK_V7K(3), wersja schemy 1-0E (od rozliczenia za luty 2026)

| Plik | Źródło | SHA-256 oryginału |
|---|---|---|
| `schemat.xsd` | http://crd.gov.pl/wzor/2025/12/19/14089/schemat.xsd | `3e7b70f30debf7ffe35127ac694b465004a45c0786b3267a92d91c7c29595d34` |
| `KodyKrajow_v13-0E.xsd` | http://crd.gov.pl/xml/schematy/dziedzinowe/mf/2023/09/06/eD/KodyKrajow/KodyKrajow_v13-0E.xsd | `447efc6e1a84de71d433666c60635856b8e01f090e5eedb3410b1afe545f8117` |
| `KodyUrzedowSkarbowych_v8-0E.xsd` | http://crd.gov.pl/xml/schematy/dziedzinowe/mf/2022/01/05/eD/KodyUrzedowSkarbowych/KodyUrzedowSkarbowych_v8-0E.xsd | `af27f583ea1ceb44ed37e0ec0d9bfdf2bfda74aadd5841ccbf0fc241175c2e91` |
| `StrukturyDanych_v12-0E.xsd` | http://crd.gov.pl/xml/schematy/dziedzinowe/mf/2022/09/13/eD/DefinicjeTypy/StrukturyDanych_v12-0E.xsd | `01c45f7515f46cfa9bec843feef1409c126af3bee4d4e25f0325ae6323a9d512` |

Uwaga: przestrzeń nazw `http://crd.gov.pl/wzor/2025/06/18/06182/` z części opisów w sieci
nie istnieje w repozytorium wzorów (crd.gov.pl odpowiada „Wzór nr: 2025/06/18/06182 nie istnieje”).
Obowiązujący JPK_V7K(3) to wzór 2025/12/19/14089, a typy `etd` są w wersji 2022/09/13.

Nowa wersja schematu = nowy katalog obok (stary zostaje dla korekt starszych okresów).

## `jpk-v7m-3/` — JPK_V7M(3), wersja schemy 1-0E (od rozliczenia za luty 2026)

| Plik | Źródło | SHA-256 oryginału |
|---|---|---|
| `schemat.xsd` | http://crd.gov.pl/wzor/2025/12/19/14090/schemat.xsd | `1870324001ba1318f0535841b963571e970b45ef32ba5ca3d433f0dc5da412df` |

Trzy pozostałe pliki są te same co w `jpk-v7k-3/` (te same źródła i sumy). Wobec JPK_V7K(3) schemat różni się
przestrzenią nazw, kodem systemowym pliku (`JPK_V7M (3)`), nagłówkiem deklaracji (`VAT-7`, `VAT-7 (23)`, wariant 23)
i brakiem elementu `Kwartal`. Wiersze ewidencji, pozycje deklaracji i sumy kontrolne są takie same.

## `vat-ue-5/` — VAT-UE(5), wersja schemy 2-0E (od 1.01.2021)

Tu zmienione są `schemaLocation` we wszystkich plikach (każdy wskazuje sąsiada). To ten sam wzór,
który ING Księgowość złożył za 11/2026. Starszy wzór 2020/07/03/9690 (wersja 1-0E) przyjmuje lata
do 2020 i kody krajów sprzed brexitu, więc nie ma już kopii.

| Plik | Źródło | SHA-256 oryginału |
|---|---|---|
| `schemat.xsd` | http://crd.gov.pl/wzor/2021/01/12/10293/schemat.xsd | `26ef2a26f17754f522531521d483a0a6644e6e97b58ab71a21d217ceaba5b2f7` |
| `StrukturyDanych_v6-0E.xsd` | http://crd.gov.pl/xml/schematy/dziedzinowe/mf/2020/03/11/eD/DefinicjeTypy/StrukturyDanych_v6-0E.xsd | `9102df97681d999091dcc2ae523497de9b65a6933078552192e92fd8d5ab2a08` |
| `ElementarneTypyDanych_v6-0E.xsd` | http://crd.gov.pl/xml/schematy/dziedzinowe/mf/2020/03/11/eD/DefinicjeTypy/ElementarneTypyDanych_v6-0E.xsd | `6dde449a89e2515d622ae23c0804d08d5e1c1fcd2b51ef5c342314744e7e9886` |
| `KodyUrzedowSkarbowych_v6-0E.xsd` | http://crd.gov.pl/xml/schematy/dziedzinowe/mf/2020/03/11/eD/DefinicjeTypy/KodyUrzedowSkarbowych_v6-0E.xsd | `e6c8f205620ae9f84a468f5f61bd78c332e0a37f8af462d2bab6cf6eb06b8e48` |
| `KodyKrajow_v6-0E.xsd` | http://crd.gov.pl/xml/schematy/dziedzinowe/mf/2020/03/11/eD/DefinicjeTypy/KodyKrajow_v6-0E.xsd | `ab0be78e7874d819e42ce2c28ac8c46f6eef68110dff3644bb0d8c3fae7d85f8` |
| `KodyKrajowUE_v3-0E.xsd` | http://crd.gov.pl/xml/schematy/dziedzinowe/mf/2021/01/04/eD/KodyUE/KodyKrajowUE_v3-0E.xsd | `443b082a889f9569beaef52219e8021366f86989b1b79ca57b5adc08a1d2fd25` |

VAT-UE(5) przyjmuje tylko `CelZlozenia` 1; korekta to osobny formularz VAT-UEK(5) (katalog niżej).
VAT-UE składa się za miesiąc także przy kwartalnym VAT.

## `vat-uek-5/` — VAT-UEK(5), wersja schemy 2-0E (korekta VAT-UE od 1.01.2021)

| Plik | Źródło | SHA-256 oryginału |
|---|---|---|
| `schemat.xsd` | http://crd.gov.pl/wzor/2021/01/12/10294/schemat.xsd (pobrany 21.12.2026) | `481f6bee679c00e4e7e5041989809859f80d419c54ae777245244f42f3da7326` |

Pozostałe pięć plików to te same kopie co w `vat-ue-5/` (te same źródła i sumy, `schemaLocation` na sąsiada).
Wiersz korekty ma część BYŁO (`P_UBa`–`P_UBc`, jak w złożonej informacji) i część JEST (`P_UJa`–`P_UJc`):
nowy nabywca tylko JEST, nabywca do usunięcia tylko BYŁO, zmieniona kwota obie. `CelZlozenia` ma jedną
wartość, 1. Starszy wzór 2020/07/03/9689 przyjmuje lata do 2020.

## `kedu-5-7/` — KEDU 5.7 (specyfikacja EWD 2.27, od 25.04.2026), dokument ZUS DRA

| Plik | Źródło | SHA-256 oryginału |
|---|---|---|
| `schemat.xsd` | zus.pl, Biuletyn Informacji Publicznej → Wymagania dla oprogramowania interfejsowego: „Wersja elektroniczna schematu KEDU dla specyfikacji w wersji 2.27” (ten sam plik co `kedu_5_7.xsd` w zestawie danych testowych ZUS 2.27) | `7f853a09c26a5a5d35f03e2eaa310de70a0a21efa7740d9be27e718741bbbaf5` |
| `xmldsig-core-schema.xsd` | schemat podpisu W3C `http://www.w3.org/TR/xmldsig-core/xmldsig-core-schema.xsd` (import w KEDU); kopia z pakietu PyPI `signxml` 5.6.1, bo w3.org jest poza siecią środowiska | `34f085ca8ade079a448cb550d40c4bab389d00afb9a2378a2819f2e4ef84059c` |

Znaczenie pól `pN` dokumentu DRA: Załącznik 1 do specyfikacji EWD 2.27 (zus.pl, ta sama strona).
Układ pliku (kod terminu 6 w bloku I, II.p6, bloki IV, V, VII i VIII z zerami, metoda uproszczona w XI.p14
i p15) jest porównany z DRA z ING Księgowość za 11/2026 (21.12.2026). Bloki składek społecznych (III.p3, IV, VII, X),
skali i liniowego (XI.p1–p8) i rozliczenia rocznego (XII) dają te same pola co generator Autopilota na jego przykładach.
