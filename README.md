# Zamknięcie miesiąca JDG (skill dla agentów AI: Claude, GPT, Gemini i inne)

Skill w otwartym formacie [Agent Skills](https://agentskills.io) (`SKILL.md`) prowadzi agenta AI, niezależnie od modelu, przez miesięczne rozliczenie polskiej jednoosobowej działalności:
kontrolę VAT i stawek ryczałtu dokument po dokumencie, zaliczkę PIT lub ryczałt, ZUS DRA, JPK_V7, VAT-UE i przelewy.

Z [Autopilotem](https://autopilot.kalkulatorb2b.pl) dane i pliki przychodzą przez MCP. Bez Autopilota pliki JPK_V7K albo JPK_V7M, VAT-UE i KEDU (DRA)
składa dołączony skrypt `skills/zamkniecie-miesiaca-autopilot/scripts/deklaracje.py` i sprawdza je oficjalnymi schematami XSD. Program księgowy nie jest potrzebny.
Liczy Autopilot albo skrypt, nie model.

## Jak pracuje

| Tryb | Co trzeba mieć | Co robi agent |
|---|---|---|
| 0. Bez Autopilota | Python 3.9+ z `lxml` | dokumenty od Ciebie, pliki ze skryptu, instrukcja wysyłki |
| A. Z Autopilotem | Autopilot MCP | kontrola, kwoty i pliki z Autopilota |
| B. Z programem księgowym | + przeglądarka, zalogowany program | księguje w programie i porównuje z Autopilotem |
| C. Wysyłka | + Twoje „tak” za dany miesiąc | prowadzi wysyłkę (Klient JPK WEB, ePłatnik), podpis i przelewy zostają po Twojej stronie |

Dwie bramki: najpierw tabela wszystkich dokumentów i kwoty do akceptacji, potem wysyłka. Poczta i pamięć projektu są opcjonalne.

## Najprościej: wklej do czatu

Skopiuj tekst poniżej do swojego czatu AI (Claude, ChatGPT, Gemini, Copilot i inne). Asystent sam ustali, czego używasz, i przeprowadzi Cię przez instalację krok po kroku.

```text
Chcę zainstalować skill „zamkniecie-miesiaca-autopilot” z repozytorium
https://github.com/michal-majer/ksiegowosc-ai (folder skills/zamkniecie-miesiaca-autopilot).
Skill zamyka miesiąc polskiej JDG: kontrola VAT i stawek ryczałtu, pliki JPK_V7, VAT-UE i ZUS DRA.

Przeprowadź mnie przez instalację, po jednym kroku naraz:
1. Zapytaj, z jakiej aplikacji korzystam (np. Claude.ai, Claude Code, ChatGPT, Codex, Cursor, Gemini)
   i czy mam Autopilota (autopilot.kalkulatorb2b.pl).
2. Jeśli moja aplikacja obsługuje skille w formacie SKILL.md, podaj dokładne kroki instalacji
   folderu skilla w tej aplikacji. Ścieżki w menu sprawdź w jej aktualnej dokumentacji, nie zgaduj.
3. Jeśli nie obsługuje, pokaż, jak dodać treść pliku SKILL.md jako instrukcje projektu
   albo własnego asystenta i dołączyć pliki z folderu references.
4. Jeśli mam Autopilota, pokaż, jak podłączyć jego serwer MCP w mojej aplikacji.
   Jeśli nie mam, powiedz, jak uruchomić skrypt scripts/deklaracje.py (Python 3.9+ i pip install lxml).
5. Na koniec sprawdź ze mną, że działa: poproś, żebym napisał „Zamknij poprzedni miesiąc, tylko raport”.

Nie proś mnie o hasła, PESEL ani dane do podpisu.
```

Jeśli Twój czat umie czytać strony, możesz też od razu pracować bez instalacji:

```text
Przeczytaj instrukcję https://raw.githubusercontent.com/michal-majer/ksiegowosc-ai/main/skills/zamkniecie-miesiaca-autopilot/SKILL.md
i postępuj według niej. Zamknij poprzedni miesiąc, na razie tylko raport.
```

## Instalacja

Skill nie zależy od modelu ani od aplikacji agenta. Autopilot MCP działa w każdym kliencie MCP, a skrypt to zwykły Python.

- **Agent z obsługą skilli (Claude, Codex CLI, Cursor, Gemini CLI i inne):** skopiuj folder `skills/zamkniecie-miesiaca-autopilot` do katalogu skilli swojego agenta
  (globalnie albo w projekcie, ścieżka według dokumentacji agenta) albo zainstaluj z repo narzędziem `npx skills add michal-majer/ksiegowosc-ai`.
- **Claude.ai / Claude Desktop:** wgraj plik `.skill` z Releases w Ustawieniach → Skills (albo spakuj folder skilla do ZIP).
- **Czat bez skilli (np. ChatGPT, własny agent):** wklej `skills/zamkniecie-miesiaca-autopilot/SKILL.md` jako instrukcje projektu albo prompt systemowy i dołącz pliki z `references/`.
  Skrypt `scripts/deklaracje.py` uruchamiasz wtedy sam i wklejasz wynik.
- Z Autopilotem: podłącz Autopilot MCP w swoim kliencie. Bez niego: `pip install lxml` dla walidacji plików.

## Użycie

> Zamknij listopad.

> Rozlicz 2026-11, bez przeglądarki, tylko raport.

## Zawartość

Repo zbiera skille do finansów polskiej JDG. Na start jeden: `skills/zamkniecie-miesiaca-autopilot/`.


- `SKILL.md`: zasady, tryby, kontrola VAT i stawek, 10 kroków, kiedy się zatrzymać.
- `scripts/deklaracje.py`: generator plików bez Autopilota, `scripts/przyklad-wejscia.json` (dane fikcyjne), `scripts/xsd/` (oficjalne schematy ze źródłami).
- `references/generator-plikow.md`: format wejścia skryptu i jego zakres.
- `references/autopilot-deklaracje.md`: generatory JPK_V7, VAT-UE i KEDU w Autopilocie (argumenty, zakres).
- `references/adaptery/`: ścieżki w programach księgowych (na start ING Księgowość). Dopisz swój program w tym samym układzie.
- `references/przyklad-bramki-1.md`: wzór raportu do akceptacji (dane fikcyjne).

## Zakres plików (12.2026)

JPK_V7K i JPK_V7M, VAT-UE tylko usługi, DRA dla właściciela płacącego tylko za siebie: ryczałt, skala i liniowy, składki społeczne z Funduszem Pracy i roczne rozliczenie zdrowotnej w kwietniu. Tak samo w Autopilocie i w skrypcie, poza Małym ZUS Plus (tylko skrypt). Skrypt składa też korekty: JPK_V7 (ewidencja, deklaracja albo obie), VAT-UEK i DRA pod kolejnym numerem. JPK_V7 od rozliczenia za luty 2026. Reszta (WDT, odwrotne obciążenie, import usług, pracownicy w DRA) zatrzymuje się z opisem.

## Bezpieczeństwo

- Agent nie wpisuje haseł, kodów, PESEL-u ani danych autoryzujących i nie podpisuje za Ciebie.
- Wysyłka deklaracji i przelewy tylko po wyraźnym „tak”, osobno za każdy miesiąc. Przelewy autoryzujesz w banku.
- Faktury odrzucone w Autopilocie nigdy nie są księgowane.
- Skrypt niczego nie wysyła. Agent wysyła deklarację (tryb C) dopiero po Twoim „tak” za dany miesiąc: klika „Wyślij” albo „Podpisz” w programie lub bramce państwowej, a podpis (Profil Zaufany, kwota przychodu) składasz Ty. Pustego pola z danymi autoryzującymi agent nie wypełnia.

## Zastrzeżenie

To narzędzie wspomagające, nie doradztwo podatkowe. Za deklaracje odpowiada podatnik. Przepisy, formularze i interfejsy programów się zmieniają:
sprawdzaj wynik przed zatwierdzeniem, a w nietypowych sprawach skonsultuj się z księgowym.

## Licencja

MIT, patrz `LICENSE`.
