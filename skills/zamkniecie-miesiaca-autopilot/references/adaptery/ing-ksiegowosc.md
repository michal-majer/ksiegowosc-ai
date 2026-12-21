# Adapter: ING Księgowość

Stan 12.2026. Interfejs może się zmienić: gdy strona wygląda inaczej, zatrzymaj się i zapytaj.

- Odliczenie VAT ustawia „Kategoria księgowa” w buforze kosztów (kategorie samochodowe 50%, pozostałe 100%). „Odliczenie VAT” w „Zaawansowane” to typ odwrotnego obciążenia.
- Stawka ryczałtu: „Zaawansowane”, pola stawek. Kategoria przychodu jej nie zmienia, import z KSeF bywa błędny.
- Kolejność: zaliczka (Deklaracje i rozliczenia → Utwórz) → „Utwórz ZUS DRA” → JPK („Utwórz ponownie” po zmianach) → VAT-UE.
- Zdrowotną do odliczenia ING bierze z DRA oznaczonych jako opłacone w miesiącu („Dodaj płatność” → „Zapisz płatność”).
- JPK: „Wyślij” → „Podpis kwotą przychodu” → formularz wypełniony przez ING → „Podpisz”. DRA z ING wymaga podpisu kwalifikowanego, inaczej ePłatnik.
- Podgląd i PDF otwierają się w pustej karcie, której agent może nie przeczytać.
