---
name: zamkniecie-miesiaca-autopilot
license: MIT
description: Zamyka miesiąc polskiej JDG z Autopilotem albo bez niego, także bez programu księgowego: kontrola VAT i stawek ryczałtu, zaliczka PIT, pliki JPK_V7, VAT-UE i KEDU, wysyłka, przelewy. Przy „zamknij miesiąc”, „rozlicz listopad”.
---

# Zamknięcie miesiąca JDG (Autopilot albo sam skill)

Skill nie zakłada niczego o firmie ani o narzędziach użytkownika. Czego brakuje, o to pyta.
Z Autopilotem dane firmy, kontrola, kwoty i pliki deklaracji przychodzą z Autopilot MCP. Bez Autopilota dokumenty daje użytkownik,
a pliki JPK_V7K albo JPK_V7M, VAT-UE i KEDU składa skrypt skilla `scripts/deklaracje.py` (walidacja oficjalnym schematem XSD).
Program księgowy nie jest potrzebny. Przeglądarka, poczta i pamięć są opcjonalne i zmieniają tylko tryb pracy.

Skill nie zależy od modelu ani od aplikacji agenta (Claude, GPT, Gemini i inne). Nazwy narzędzi Autopilota podaję tak, jak definiuje je serwer MCP;
Twój klient może dodawać do nich przedrostek. Bez możliwości uruchamiania poleceń skrypt uruchamia użytkownik i wkleja wynik.
Pytania zadawaj zwykłą wiadomością, a pliki i raport dawaj w odpowiedzi albo w folderze, do którego masz dostęp.

## 0. Start: narzędzia i tryb pracy

Sprawdź, co masz, i powiedz użytkownikowi jednym zdaniem, w jakim trybie pracujesz:

| Tryb | Kiedy | Co robisz |
|---|---|---|
| 0. Bez Autopilota | brak Autopilot MCP | tabela dokumentów od użytkownika, kontrola stawek i % VAT z nim, pliki ze skryptu ([references/generator-plikow.md](references/generator-plikow.md)), instrukcja wysyłki |
| A. Sam Autopilot (domyślny) | Autopilot MCP | kontrola i kwoty w Autopilocie, pliki JPK_V7, VAT-UE i KEDU z generatorów Autopilota, instrukcja wysyłki i dane do przelewów |
| B. Z programem księgowym | użytkownik ma program i chce go dalej używać, jest przeglądarka i sesja | dodatkowo księgujesz w programie i porównujesz jego kwoty i pliki z Autopilotem |
| C. Wysyłka | przeglądarka i wyraźne „tak” za ten miesiąc | prowadzisz wysyłkę w bramce państwowej albo w programie; podpis składa użytkownik (krok 8) |

- Poczta podłączona: szukasz w niej dokumentów spoza KSeF. Brak poczty: prosisz o listę albo pliki.
- Pamięć projektu dostępna: zapisujesz w niej decyzje użytkownika. Brak: na końcu raportu dajesz sekcję „Decyzje do zapamiętania”.
- Nie loguj się za użytkownika i nie proś o hasła. Brak sesji w programie = tryb A (albo 0 bez Autopilota).
- Bez programu księgowego Autopilot jest jedyną ewidencją firmy: wszystkie dokumenty miesiąca muszą w nim być, z kategorią i stawką.

## Zasady nadrzędne

- Kwot nie licz sam. Liczą Autopilot, program księgowy albo skrypt skilla. Podawaj je dokładnie tak, jak zwróciły.
- Profil firmy z `autopilot_profile`. Brakujące pole: zapytaj i zapisz `autopilot_setup` tylko wartością podaną wprost.
- Nieodwracalne kroki (wysyłka deklaracji, przelew, usunięcie danych) tylko po wyraźnym „tak” w rozmowie, osobno za każdy miesiąc.
- Hasła, kody, podpisy i dane autoryzujące wpisuje użytkownik. Nie kopiuj ich do raportów ani rozmowy.
- Przelewy tylko przygotowujesz. Autoryzuje je użytkownik w banku.
- Odróżniaj fakt z narzędzia, wyliczenie i hipotezę. Niepewną zasadę podatkową oznacz „do potwierdzenia” i zapytaj, a przy złożonej sprawie zaproponuj konsultację z księgowym.
- Nowa decyzja użytkownika (stawka dla nowego rodzaju sprzedaży, czy koszt jest firmowy, procent VAT) obowiązuje w kolejnych miesiącach: zapisz ją (patrz krok 0).

## Profil firmy decyduje o krokach

- **Forma opodatkowania.** Ryczałt: stawka ryczałtu dla każdej pozycji sprzedaży. Skala i liniowy: koszty PIT i ich procent zaliczenia.
- **VAT.** Czynny miesięczny: JPK_V7M z deklaracją co miesiąc. Czynny kwartalny: JPK_V7K, ewidencja co miesiąc, deklaracja w 3. miesiącu kwartału.
  Zwolniony: JPK_V7 pomiń; przy imporcie usług lub nabyciu z UE sprawdź obowiązek VAT-9M albo VAT-8 („do potwierdzenia”).
- **Transakcje z UE.** Usługi dla podatnika z UE (art. 28b) i nabycia: VAT-UE za miesiąc transakcji.
- **ZUS.** Wariant z profilu (np. ulga na start, preferencyjny, Mały ZUS Plus, pełny, tylko zdrowotna). Ulga na start: nadal DRA ze zdrowotną.
  Czy składać DRA co miesiąc, zależy od sytuacji płatnika: gdy profil tego nie mówi, zapytaj.

## Kontrola VAT, kosztów i stawek (obowiązkowa, dokument po dokumencie)

Najważniejsza część. Błąd tu zmienia podatek, a program księgowy go nie wyłapie.

**Koszty: procent odliczenia VAT (VAT czynny).**
- Dla każdej faktury kosztowej `invoice_read`: dostawca, netto, VAT, „odliczasz X% VAT”, „VAT, który wraca”. To jest wzorzec.
- Pojazdy (paliwo, leasing, rata, serwis, opony, myjnia, opłaty drogowe, parking): zwykle 50% (art. 86a). 100% tylko gdy Autopilot tak pokazuje (np. pojazd wyłącznie firmowy z VAT-26); przy aucie ze 100% zapytaj przed księgowaniem.
- W programie ustaw kategorię lub pole odliczenia na ten sam procent i porównaj kwotę z „VAT, który wraca”: różnica > 0,01 zł = stop.
- Faktura bez VAT = 0 zł odliczenia. Zagraniczna faktura na NIP firmy bez polskiego VAT = import usług (krok 3).

**Koszty PIT (skala, liniowy).** Procent zaliczenia w koszty bierz z Autopilota (np. pojazd w użytku mieszanym). Brak danych: zapytaj.

**Przychody: stawka ryczałtu.**
- Dla każdej pozycji sprzedaży stawkę bierz z pola „Ryczałt” faktury w Autopilocie (`invoice_read`), nie z kategorii i nie z importu KSeF.
- Gdy faktura ma domyślną stawkę firmy, a opis usługi wskazuje inną grupę (dostęp do aplikacji, reklama, towar, najem): nie zgaduj, zapytaj i zapisz decyzję.
- Ta sama stawka musi być w programie księgowym.

**Wynik:** tabela wszystkich dokumentów miesiąca: numer, kontrahent, netto, VAT, % odliczenia albo stawka ryczałtu, zgodność program = Autopilot.
Bez kompletnej tabeli nie przechodź do zaliczki, DRA ani JPK.

## Wejście

Miesiąc RRRR-MM. Bez niego: ostatni pełny miesiąc.

## Kroki

W trybie 0 narzędzia Autopilota z kroków 1–4, 6 i 9 zastępuje rozmowa: profil firmy, terminy, lista dokumentów, stawki i % VAT podaje użytkownik,
a każdą jego decyzję zapisujesz (krok 0). Skrypt składa pliki i liczy składkę zdrowotną, ale nie liczy ryczałtu ani zaliczki PIT: tę kwotę podaje program
albo użytkownik, a w bramce 1 stoi z dopiskiem „poza skryptem”.

1. **Profil i terminy.** `autopilot_profile`, `tax_deadlines` (częstotliwości z profilu). Terminy z przesunięciem na dzień roboczy.
   Zaległości z poprzednich miesięcy (deklaracja niewysłana, podatek niezapłacony) zgłoś w bramce 1.
2. **Kompletność danych.** `month_review(month)`: wyciągi do końca miesiąca (import po „tak”), duplikaty (usunięcie po „tak” dla każdej pary),
   dokumenty bez kategorii. Sprawy prywatne pomiń jednym zdaniem.
3. **Dokumenty spoza KSeF.** Subskrypcje, paragony, faktury zagraniczne: z poczty albo od użytkownika. Zapytaj, czy koszt jest firmowy.
   Import usług: VAT należny i naliczony w JPK, nie przychód. Kurs `nbp_rate` z dnia roboczego przed powstaniem obowiązku.
   Sprzedaż usług do UE bez faktury: zaproponuj jej wystawienie.
4. **Sumy kontrolne.** `invoices_analysis` za miesiąc. Faktury odrzucone w Autopilocie (`invoices_list(status=REJECTED)`) nigdy nie są księgowane: wymień je w raporcie.
   Brak świeżej faktury z KSeF: poproś o synchronizację KSeF w Autopilocie (Ustawienia → Integracja KSeF) i ponów.
5. **Pliki deklaracji z Autopilota (JPK_V7, VAT-UE, KEDU z DRA).** Wygeneruj je za miesiąc narzędziami `jpk_v7_generate`, `vat_ue_generate`, `kedu_dra_generate`.
   Po każdej zmianie dokumentów wygeneruj pliki ponownie. Przed bramką 2 niczego nie wysyłaj.
   Tryb B: dodatkowo zaksięguj dokumenty w programie (dokumenty → zaliczka PIT lub ryczałt → DRA → JPK → VAT-UE) i porównaj pliki programu z plikami Autopilota (sumy kontrolne, liczba wierszy, kwoty).
   Ścieżki kliknięć programu opisz przy pierwszym zamknięciu i zapisz (krok 0); w kolejnych miesiącach porównuj z opisem.
   Argumenty, zakres i pułapki narzędzi Autopilota: [references/autopilot-deklaracje.md](references/autopilot-deklaracje.md).
   **Tryb 0 (bez Autopilota):** przepisz dokumenty miesiąca do pliku JSON skryptu ([references/generator-plikow.md](references/generator-plikow.md)), z kwotami z dokumentów, stawką VAT pozycji
   i procentem odliczenia, które ustalił użytkownik. Dane podatnika (PESEL, data urodzenia) wpisuje w pliku użytkownik. Uruchom `python3 scripts/deklaracje.py dane.json --out RRRR-MM/`.
   Pokaż w bramce 1 jego podsumowanie i uwagi. Kod wyjścia inny niż 0 albo „xsd” inne niż „poprawny” = plik nie idzie dalej.
   Plików XML nie pisz ręcznie i nie poprawiaj wygenerowanych: tylko narzędzie Autopilota, skrypt skilla albo program księgowy, każde z walidacją schematu.
   Gdy żadne nie zbuduje pliku, mówisz o tym w bramce 1.
6. **Kontrola krzyżowa.** `tax_check(through=month, months=1)`. Różnica > 1 zł: szukaj przyczyny (dokument, data sprzedaży, kurs, stawka, % VAT) i wróć do kroku 5.
   Kwoty zgodne z programem zapisz `tax_amount_set`.
7. **Bramka 1.** Jedna wiadomość: podatek dochodowy, składki ZUS, VAT (sprzedaż netto, należny, naliczony, do zapłaty), tabela kontroli,
   zmiana wobec poprzedniego miesiąca, terminy, otwarte sprawy. Pytanie: „Zatwierdzasz kwoty i wysyłkę?”. Czekaj.
8. **Bramka 2 (po „tak”).**
   - JPK_V7 bez programu: aplikacja MF Klient JPK WEB → dodaj plik XML z Autopilota → podpis kwotą przychodu albo Profilem Zaufanym (dane i podpis wprowadza użytkownik) →
     numer referencyjny → „Sprawdź status” → przy statusie 200 pobierz UPO. W trybie C agent może dodać plik i prowadzić kroki, podpis zostaje po stronie użytkownika.
   - VAT-UE bez programu: Klient JPK WEB go nie obsługuje, idzie przez e-Deklaracje MF. Ścieżkę opisz przy pierwszym użyciu i zapisz („do potwierdzenia”).
   - Z programem (tryb B): wysyłka z programu. Agent może kliknąć „Podpisz” tylko gdy program sam wypełnił dane autoryzujące; pustego pola nie uzupełnia. Potem UPO.
   - DRA: plik KEDU z Autopilota (albo z programu) → eZUS → ePłatnik → Import KEDU → weryfikacja → podgląd kwoty →
     wysyłka i podpis użytkownika (Profil Zaufany, podpis osobisty albo kwalifikowany). Sprawdź listę dokumentów wysłanych.
   - Przelewy: dane do przelewu (mikrorachunek podatkowy z NIP, symbol formularza i okres; rachunek składkowy z eZUS). Autoryzuje użytkownik.
9. **Potwierdzenia.** Po zapłacie: `tax_mark_paid` w Autopilocie; w trybie B także zapis płatności w programie (zapis, nie nowe zlecenie przelewu).
10. **Raport.** Co wysłano, kiedy, kwoty, numery UPO, co otwarte, decyzje do zapamiętania. Pliki (XML, KEDU, UPO) do folderu RRRR-MM, jeśli masz dostęp do plików i zgodę na pobranie.

## Korekta złożonej deklaracji

Poprawiasz miesiąc, który już poszedł do urzędu albo ZUS? Najpierw ustal z użytkownikiem, co jest złożone (UPO, lista dokumentów w ePłatniku), potem zbuduj korektę z pełnych, poprawionych danych miesiąca.

- JPK_V7: zapytaj, co koryguje (ewidencję, deklarację czy obie części).
- VAT-UE: korekta to osobny formularz VAT-UEK. Wiersze, które urząd już ma, podaje użytkownik ze złożonego pliku.
- DRA: cała deklaracja pod kolejnym numerem (02, 03…). Ostatni numer za miesiąc podaje użytkownik z ePłatnika.
- Zmiana sprzedaży do UE dotyczy zwykle i JPK_V7, i VAT-UE. Sprawdź oba pliki.
- Każda korekta to osobna bramka 1 i osobne „tak”.

W trybie 0 korekty buduje skrypt (pola i terminy: [references/generator-plikow.md](references/generator-plikow.md), „Korekty”).
W Autopilocie użyj pól korekty narzędzi, gdy je mają: [references/autopilot-deklaracje.md](references/autopilot-deklaracje.md).

## Adaptery programów księgowych

Ścieżki kliknięć w konkretnym programie są w `references/adaptery/`. Gotowy: [ING Księgowość](references/adaptery/ing-ksiegowosc.md).
Inny program: przy pierwszym zamknięciu opisz go w tym samym układzie (gdzie % VAT, gdzie stawka, kolejność, wysyłka, zapis płatności) i zapisz.
Wzór raportu bramki 1: [references/przyklad-bramki-1.md](references/przyklad-bramki-1.md).

## Zatrzymaj się i zapytaj, gdy

- kwoty programu i Autopilota się różnią i nie znasz przyczyny;
- nie umiesz przypisać stawki ryczałtu, procentu VAT albo procentu kosztu;
- brakuje wyciągu albo dokumentu;
- strona programu, bramki MF albo eZUS wygląda inaczej niż w zapisanym opisie;
- do terminu zostały mniej niż 2 dni robocze, a bramka 1 jest otwarta.
