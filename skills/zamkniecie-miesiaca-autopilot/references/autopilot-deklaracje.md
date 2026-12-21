# Narzędzia deklaracji w Autopilocie

To, co skill wie o generatorach plików w Autopilot MCP. Żadne z nich niczego nie wysyła.

- `jpk_v7_generate(period, purpose, carriedSurplus)`: purpose 1 złożenie, 2 korekta. Wariant (JPK_V7K albo JPK_V7M) bierze z ustawień firmy. carriedSurplus (nadwyżka z poprzedniej deklaracji, P_39, zł) w każdym pliku z deklaracją: przy VAT kwartalnym w ostatnim miesiącu kwartału, przy miesięcznym co miesiąc. Weź ją z poprzedniej deklaracji albo zapytaj, nie zgaduj.
  Zwraca VAT należny i naliczony, wiersze ewidencji, pozycje deklaracji, uwagi i link do XML. Uwagi pokaż w bramce 1. Niczego nie wysyła.
- Dane do nagłówka deklaracji (`declaration_data_set`: PESEL, data urodzenia, urząd skarbowy, GTU) zapisuje tylko użytkownik. Agent ich nie wpisuje i nie powtarza.
- Faktury bez odliczenia VAT (np. zwolnione) nie stoją w ewidencji zakupu, więc wierszy zakupu w JPK może być mniej niż dokumentów kosztowych. To nie błąd.
- `vat_ue_generate(period)`, `kedu_dra_generate(period)`: tak samo, zwracają link do XML i niczego nie wysyłają. DRA wymaga kodu tytułu ubezpieczenia (`zusTitleCode` w `declaration_data_set`, wpisuje użytkownik), na ryczałcie metody liczenia zdrowotnej na rok (`draHealthMethod`), a w kwietniu sumy składek zdrowotnych z DRA za poprzedni rok (`draFiledHealthSum`, z eZUS, wpisuje użytkownik).
- Korekty (nowsze wersje Autopilota; sprawdź, czy narzędzie ma te pola): `jpk_v7_generate` z `purpose` 2, `correctionScope` (`records`, `declaration`, `both`) i `correctionReason`; `vat_ue_generate` z `filed` (wiersze, które urząd ma, od użytkownika) buduje VAT-UEK; `kedu_dra_generate` z `declarationNumber` (kolejny numer z ePłatnika). Bez tych pól korektę VAT-UE i DRA zrób skryptem albo programem księgowym.
- Zakres narzędzi (stan 12.2026): JPK_V7K i JPK_V7M, VAT-UE tylko usługi (część E), DRA dla właściciela płacącego tylko za siebie: ryczałt, skala i liniowy, składki społeczne (ulga na start, Mały ZUS, pełny, z chorobową albo bez), Fundusz Pracy i roczne rozliczenie zdrowotnej w DRA za kwiecień. Mały ZUS Plus: tylko skrypt w trybie 0, z podstawą od użytkownika.
  Gdy narzędzie odmówi albo go brak: plik z programu księgowego, a bez programu powiedz w bramce 1, której deklaracji nie przygotujesz.
