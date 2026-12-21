#!/usr/bin/env python3
"""
Generator plików deklaracji JDG bez Autopilota: JPK_V7K(3) albo JPK_V7M(3), VAT-UE(5) i ZUS DRA w pliku KEDU 5.7.

Wejście: jeden plik JSON z danymi miesiąca (opis pól: ../references/generator-plikow.md,
przykład: przyklad-wejscia.json). Wyjście: pliki XML w folderze --out i podsumowanie JSON
na standardowym wyjściu (sumy, uwagi, wynik walidacji XSD).

Zasady:
- Skrypt liczy wszystko, co liczy się z dokumentów: pola K_ ewidencji, sumy kontrolne, pozycje
  VAT-7K albo VAT-7, VAT do odliczenia z procentu, VAT-UE na kontrahenta, składki ZUS z podstawy
  i dochodu, roczne rozliczenie zdrowotnej w DRA za kwiecień.
  Model, który go woła, nie wpisuje żadnej z tych kwot sam.
- Czego nie da się policzyć bez zgadywania, to uwaga blokująca: pliku nie ma (zły plik jest gorszy niż żaden).
- Każdy plik jest sprawdzany oficjalnym schematem XSD z folderu xsd/ (wymaga lxml). Bez lxml
  plik powstaje, ale podsumowanie mówi "xsd": "niesprawdzony" i kod wyjścia to 3.
- Niczego nie wysyła.

Zakres (stan 12.2026): JPK_V7K (VAT kwartalny) i JPK_V7M (VAT miesięczny), VAT-UE tylko usługi
(część E/Grupa 3), DRA osoby opłacającej składki tylko za siebie: ryczałt, skala i liniowy, ze składkami
społecznymi albo bez, z rocznym rozliczeniem zdrowotnej w kwietniu. Korekty: JPK_V7 (ewidencja, deklaracja
albo obie), VAT-UEK(5) i DRA pod kolejnym numerem. Reszta zatrzymuje się z uwagą.

Układ plików przeniesiony z generatorów Autopilota (te same schematy, ta sama kolejność pól).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
XSD = HERE / "xsd"

# K: VAT kwartalny (JPK_V7K z VAT-7K w 3. miesiącu kwartału), M: VAT miesięczny (JPK_V7M z VAT-7 co miesiąc).
# Wzory 2025/12/19/14089 i 14090 różnią się tylko przestrzenią nazw, kodami systemowymi i kwartałem.
JPK_VARIANTS = {
    "K": {"ns": "http://crd.gov.pl/wzor/2025/12/19/14089/", "plik": "JPK_V7K (3)", "dekl": "VAT-7K",
          "dekl_kod": "VAT-7K (17)", "dekl_wariant": "17", "xsd": "jpk-v7k-3", "nazwa": "JPK_V7K"},
    "M": {"ns": "http://crd.gov.pl/wzor/2025/12/19/14090/", "plik": "JPK_V7M (3)", "dekl": "VAT-7",
          "dekl_kod": "VAT-7 (23)", "dekl_wariant": "23", "xsd": "jpk-v7m-3", "nazwa": "JPK_V7M"},
}
JPK_ETD_NS = "http://crd.gov.pl/xml/schematy/dziedzinowe/mf/2022/09/13/eD/DefinicjeTypy/"
VATUE_NS = "http://crd.gov.pl/wzor/2021/01/12/10293/"
VATUEK_NS = "http://crd.gov.pl/wzor/2021/01/12/10294/"
VATUE_ETD_NS = "http://crd.gov.pl/xml/schematy/dziedzinowe/mf/2020/03/11/eD/DefinicjeTypy/"
KEDU_NS = "http://www.zus.pl/2026/KEDU_5_7"

ZERO = Decimal("0")


class InputError(Exception):
    pass


# ---------- helpers ----------

def money(value) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def whole(value: Decimal) -> Decimal:
    return value.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def upper(text: str) -> str:
    return text.upper()


def tax_id(raw: str | None) -> tuple[str | None, str | None]:
    """'DE123456789' -> ('DE', '123456789'); '123-456-32-18' -> (None, '1234563218'); PL prefix dropped."""
    if not raw:
        return None, None
    compact = re.sub(r"[^0-9A-Za-z]", "", raw).upper()
    if not compact:
        return None, None
    m = re.match(r"^([A-Z]{2})([0-9A-Z]+)$", compact)
    if m:
        return (None, m.group(2)) if m.group(1) == "PL" else (m.group(1), m.group(2))
    return None, compact


def ksef_date(number: str) -> str | None:
    m = re.match(r"^[0-9A-Z]+-(\d{4})(\d{2})(\d{2})-", number)
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else None


def period_of(text: str) -> tuple[int, int]:
    m = re.match(r"^(\d{4})-(\d{2})$", text or "")
    if not m or not 1 <= int(m.group(2)) <= 12:
        raise InputError(f"Okres ma format RRRR-MM, dostałem: {text!r}")
    return int(m.group(1)), int(m.group(2))


def req(obj: dict, key: str, where: str):
    value = obj.get(key)
    if value is None or value == "":
        raise InputError(f"Brak pola „{key}” w {where}.")
    return value


class X:
    """Tiny XML tree: X(name, children|text, attrs). None children are skipped."""

    def __init__(self, name, children=None, attrs=None):
        self.name, self.children, self.attrs = name, children, attrs or {}

    def write(self, depth, out):
        ind = "  " * depth
        attrs = "".join(f' {k}="{escape(v, {chr(34): "&quot;"})}"' for k, v in self.attrs.items())
        if isinstance(self.children, str):
            out.append(f"{ind}<{self.name}{attrs}>{escape(self.children)}</{self.name}>")
            return
        kids = [c for c in (self.children or []) if c is not None]
        if not kids:
            out.append(f"{ind}<{self.name}{attrs}/>")
            return
        out.append(f"{ind}<{self.name}{attrs}>")
        for c in kids:
            c.write(depth + 1, out)
        out.append(f"{ind}</{self.name}>")


def T(name, value, attrs=None):
    return None if value is None else X(name, str(value), attrs)


def document(root: X) -> str:
    out = ['<?xml version="1.0" encoding="UTF-8"?>']
    root.write(0, out)
    return "\n".join(out) + "\n"


class Issues(list):
    def add(self, code, document_no, blocking, detail):
        self.append({"kod": code, "dokument": document_no, "blokuje": blocking, "opis": detail})

    @property
    def blocked(self):
        return any(i["blokuje"] for i in self)


# ---------- JPK_V7K ewidencja ----------

SALE_RATES = {
    "23": ("K_19", "K_20", None), "22": ("K_19", "K_20", None),
    "8": ("K_17", "K_18", None), "7": ("K_17", "K_18", None),
    "5": ("K_15", "K_16", None),
    "0": ("K_13", None, None),
    "0-wdt": ("K_21", None, None),
    "0-eksport": ("K_22", None, None),
    "zw": ("K_10", None, None),
    "np": ("K_11", None, None),
    "np-28b": ("K_11", None, "K_12"),
}
SALE_ORDER = ["K_10", "K_11", "K_12", "K_13", "K_15", "K_16", "K_17", "K_18", "K_19", "K_20", "K_21", "K_22"]
OUTPUT_VAT = ["K_16", "K_18", "K_20"]
GTU = [f"GTU_{i:02d}" for i in range(1, 14)]
KSEF_MARKS = {"BFK", "OFF", "DI"}


def ksef_mark(doc):
    if doc.get("nr_ksef"):
        return ("NrKSeF", doc["nr_ksef"])
    mark = doc.get("oznaczenie", "BFK")
    if mark not in KSEF_MARKS:
        raise InputError(f"Dokument {doc.get('numer')}: oznaczenie musi być jednym z {sorted(KSEF_MARKS)}.")
    return (mark, "1")


def sale_row(doc, issues: Issues):
    no = req(doc, "numer", "sprzedaży")
    amounts: dict[str, Decimal] = {}
    for item in req(doc, "pozycje", f"sprzedaży {no}"):
        rate = str(req(item, "stawka", f"pozycji faktury {no}"))
        if rate not in SALE_RATES:
            issues.add("nieobslugiwana_stawka", no, True, f"Stawka „{rate}” nie ma miejsca w generatorze (dozwolone: {', '.join(SALE_RATES)}).")
            continue
        net_f, vat_f, also_f = SALE_RATES[rate]
        net = money(req(item, "netto", f"pozycji faktury {no}"))
        amounts[net_f] = amounts.get(net_f, ZERO) + net
        if also_f:
            amounts[also_f] = amounts.get(also_f, ZERO) + net
        if vat_f:
            amounts[vat_f] = amounts.get(vat_f, ZERO) + money(req(item, "vat", f"pozycji {rate}% faktury {no}"))
    buyer = req(doc, "kontrahent", f"sprzedaży {no}")
    country, cid = tax_id(buyer.get("nip"))
    if buyer.get("kraj"):
        country = buyer["kraj"].upper()
    abroad = any(f in amounts for f in ("K_11", "K_12", "K_21", "K_22"))
    if abroad and not cid:
        issues.add("brak_numeru_nabywcy", no, True, "Sprzedaż poza kraj bez numeru VAT nabywcy: uzupełnij nip kontrahenta.")
    if "K_12" in amounts and not country:
        issues.add("brak_kraju_nabywcy", no, True, "Usługa dla podatnika z UE (np-28b) bez kodu kraju nabywcy.")
    if "K_13" in amounts and country:
        issues.add("zero_dla_zagranicy", no, False, "Stawka 0% dla nabywcy z zagranicy stoi w K_13 (kraj). Sprawdź, czy to nie WDT albo eksport.")
    if "vat" in doc:
        vat = sum((amounts.get(f, ZERO) for f in OUTPUT_VAT), ZERO)
        if vat != money(doc["vat"]):
            issues.add("vat_niezgodny", no, False, f"VAT z pozycji ({vat}) różni się od VAT faktury ({money(doc['vat'])}).")
    if not doc.get("nr_ksef"):
        issues.add("poza_ksef", no, False, f"Faktura bez numeru KSeF: w ewidencji ze znacznikiem {doc.get('oznaczenie', 'BFK')}.")
    if not amounts:
        issues.add("brak_kwot", no, True, "Faktura nie ma kwot do ewidencji.")
    issue_date = req(doc, "data_wystawienia", f"sprzedaży {no}")
    sale_date = doc.get("data_sprzedazy")
    return {
        "numer": no, "kraj": country, "nr": cid or "brak", "nazwa": req(buyer, "nazwa", f"kontrahencie {no}"),
        "data_wystawienia": issue_date, "data_sprzedazy": sale_date if sale_date and sale_date != issue_date else None,
        "ksef": ksef_mark(doc), "gtu": sorted(doc.get("gtu", [])), "kwoty": amounts,
        "_sort": (sale_date or issue_date, no),
    }


def purchase_row(doc, year, month, issues: Issues):
    no = req(doc, "numer", "zakupów")
    pct = Decimal(str(req(doc, "procent_odliczenia", f"zakupie {no}")))
    if pct < 0 or pct > 100:
        raise InputError(f"Zakup {no}: procent_odliczenia 0–100.")
    vat = money(doc.get("vat_opodatkowane", req(doc, "vat", f"zakupie {no}")))
    net = money(req(doc, "netto_opodatkowane", f"zakupie {no}"))
    vat_ded = money(vat * pct / 100)
    if vat_ded == 0:
        issues.add("bez_odliczenia", no, False, "Z faktury nie odliczasz VAT, więc nie stoi w ewidencji zakupu.")
        return None
    net_ded = money(net * pct / 100)
    amounts = {"K_40": net_ded, "K_41": vat_ded} if doc.get("srodek_trwaly") else {"K_42": net_ded, "K_43": vat_ded}
    supplier = req(doc, "dostawca", f"zakupie {no}")
    country, sid = tax_id(supplier.get("nip"))
    received = ksef_date(doc["nr_ksef"]) if doc.get("nr_ksef") else doc.get("data_wplywu")
    if received:
        ry, rm = int(received[:4]), int(received[5:7])
        if ry * 12 + rm > year * 12 + month:
            issues.add("wplyw_po_miesiacu", no, False, f"Faktura wpłynęła {received}, po końcu miesiąca: odliczenie najwcześniej w miesiącu otrzymania.")
    if not doc.get("nr_ksef"):
        issues.add("poza_ksef", no, False, f"Faktura bez numeru KSeF: w ewidencji ze znacznikiem {doc.get('oznaczenie', 'BFK')}.")
    issue_date = req(doc, "data_wystawienia", f"zakupie {no}")
    return {
        "numer": no, "kraj": country, "nr": sid or "brak", "nazwa": req(supplier, "nazwa", f"dostawcy {no}"),
        "data_wystawienia": issue_date, "data_wplywu": received, "ksef": ksef_mark(doc), "kwoty": amounts,
        "_sort": (issue_date, no),
    }


def rows_of(data, year, month, issues: Issues):
    key = f"{year}-{month:02d}"
    sales = [sale_row(d, issues) for d in data.get("sprzedaz", []) if d.get("okres") == key]
    purchases = [r for r in (purchase_row(d, year, month, issues) for d in data.get("zakupy", []) if d.get("okres") == key) if r]
    sales.sort(key=lambda r: r["_sort"])
    purchases.sort(key=lambda r: r["_sort"])
    return sales, purchases


def vat7k(sales, purchases, surplus: Decimal):
    pos: dict[str, Decimal] = {}
    for p, k in [(f"P_{n}", f"K_{n}") for n in (10, 11, 12, 13, 15, 16, 17, 18, 19, 20, 21, 22)]:
        rows = [r for r in sales if k in r["kwoty"]]
        if rows:
            pos[p] = whole(sum((r["kwoty"][k] for r in rows), ZERO))
    for p, k in [("P_40", "K_40"), ("P_41", "K_41"), ("P_42", "K_42"), ("P_43", "K_43")]:
        rows = [r for r in purchases if k in r["kwoty"]]
        if rows:
            pos[p] = whole(sum((r["kwoty"][k] for r in rows), ZERO))
    s = lambda fields: sum((pos.get(f, ZERO) for f in fields), ZERO)
    pos["P_37"] = s(["P_10", "P_11", "P_13", "P_15", "P_17", "P_19", "P_21", "P_22"])
    pos["P_38"] = s(["P_16", "P_18", "P_20"])
    if surplus != 0:
        pos["P_39"] = whole(surplus)
    pos["P_48"] = s(["P_39", "P_41", "P_43"])
    bal = pos["P_38"] - pos["P_48"]
    if bal >= 0:
        pos["P_51"] = bal
    else:
        pos["P_51"] = ZERO
        pos["P_53"] = -bal
        pos["P_62"] = -bal
    return pos


DECL_ORDER = ["P_10", "P_11", "P_12", "P_13", "P_15", "P_16", "P_17", "P_18", "P_19", "P_20", "P_21", "P_22",
              "P_37", "P_38", "P_39", "P_40", "P_41", "P_42", "P_43", "P_48", "P_51", "P_53", "P_62"]


def jpk_xml(variant, year, month, purpose, taxpayer, declaration, sales, purchases, created: dt.datetime,
            records=True, reason=None):
    t = lambda n: f"tns:{n}"
    codes = JPK_VARIANTS[variant]

    def ksef_el(mark):
        return X(t(mark[0]), mark[1])

    def sale_el(r, lp):
        return X(t("SprzedazWiersz"), [
            T(t("LpSprzedazy"), lp), T(t("KodKrajuNadaniaTIN"), r["kraj"]), T(t("NrKontrahenta"), r["nr"]),
            T(t("NazwaKontrahenta"), r["nazwa"]), T(t("DowodSprzedazy"), r["numer"]),
            T(t("DataWystawienia"), r["data_wystawienia"]), T(t("DataSprzedazy"), r["data_sprzedazy"]),
            ksef_el(r["ksef"]),
            *[T(t(g), "1") if g in r["gtu"] else None for g in GTU],
            *[T(t(f), f"{r['kwoty'][f]:.2f}") if f in r["kwoty"] else None for f in SALE_ORDER],
        ])

    def purchase_el(r, lp):
        return X(t("ZakupWiersz"), [
            T(t("LpZakupu"), lp), T(t("KodKrajuNadaniaTIN"), r["kraj"]), T(t("NrDostawcy"), r["nr"]),
            T(t("NazwaDostawcy"), r["nazwa"]), T(t("DowodZakupu"), r["numer"]),
            T(t("DataZakupu"), r["data_wystawienia"]), T(t("DataWplywu"), r["data_wplywu"]),
            ksef_el(r["ksef"]),
            *[T(t(f), f"{r['kwoty'][f]:.2f}") if f in r["kwoty"] else None for f in ("K_40", "K_41", "K_42", "K_43")],
        ])

    out_vat = sum((r["kwoty"].get(f, ZERO) for r in sales for f in OUTPUT_VAT), ZERO)
    in_vat = sum((r["kwoty"].get("K_41", ZERO) + r["kwoty"].get("K_43", ZERO) for r in purchases), ZERO)
    decl = None
    if declaration:
        q, pos = declaration
        decl = X(t("Deklaracja"), [
            X(t("Naglowek"), [
                T(t("KodFormularzaDekl"), codes["dekl"], {"kodSystemowy": codes["dekl_kod"], "kodPodatku": "VAT", "rodzajZobowiazania": "Z", "wersjaSchemy": "1-0E"}),
                T(t("WariantFormularzaDekl"), codes["dekl_wariant"]), T(t("Kwartal"), q) if q is not None else None,
            ]),
            # P_ORDZU (uzasadnienie korekty) zamyka PozycjeSzczegolowe w schemacie.
            X(t("PozycjeSzczegolowe"), [*[T(t(f), f"{pos[f]:.0f}") if f in pos else None for f in DECL_ORDER],
                                        T(t("P_ORDZU"), reason) if reason else None]),
            T(t("Pouczenia"), "1"),
        ])
    root = X(t("JPK"), [
        X(t("Naglowek"), [
            T(t("KodFormularza"), "JPK_VAT", {"kodSystemowy": codes["plik"], "wersjaSchemy": "1-0E"}),
            T(t("WariantFormularza"), "3"),
            T(t("DataWytworzeniaJPK"), created.strftime("%Y-%m-%dT%H:%M:%SZ")),
            T(t("NazwaSystemu"), "zamkniecie-miesiaca-autopilot"),
            T(t("CelZlozenia"), purpose, {"poz": "P_7"}),
            T(t("KodUrzedu"), taxpayer["kod_urzedu"]), T(t("Rok"), year), T(t("Miesiac"), month),
        ]),
        X(t("Podmiot1"), [X(t("OsobaFizyczna"), [
            T("etd:NIP", taxpayer["nip"]), T("etd:ImiePierwsze", upper(taxpayer["imie"])),
            T("etd:Nazwisko", upper(taxpayer["nazwisko"])), T("etd:DataUrodzenia", taxpayer["data_urodzenia"]),
            T(t("Email"), taxpayer["email"]),
        ])], {"rola": "Podatnik"}),
        decl,
        None if not records else X(t("Ewidencja"), [
            *[sale_el(r, i + 1) for i, r in enumerate(sales)],
            X(t("SprzedazCtrl"), [T(t("LiczbaWierszySprzedazy"), len(sales)), T(t("PodatekNalezny"), f"{out_vat:.2f}")]),
            *[purchase_el(r, i + 1) for i, r in enumerate(purchases)],
            X(t("ZakupCtrl"), [T(t("LiczbaWierszyZakupow"), len(purchases)), T(t("PodatekNaliczony"), f"{in_vat:.2f}")]),
        ]),
    ], {"xmlns:tns": codes["ns"], "xmlns:etd": JPK_ETD_NS})
    return document(root), out_vat, in_vat


CORRECTION_SCOPES = {"oba": (True, True), "ewidencja": (True, False), "deklaracja": (False, True)}


def jpk_parts(variant, month, purpose, scope, reason):
    """Części pliku (ewidencja, deklaracja) według broszury MF „JPK_VAT z deklaracją”.

    Korekta samej ewidencji ma Naglowek, Podmiot1 i Ewidencję, samej deklaracji Naglowek, Podmiot1 i Deklarację,
    obu części wszystkie cztery; poprawiona część jest zawsze cała. P_ORDZU należy do części deklaracyjnej.
    """
    due = variant == "M" or month % 3 == 0
    if purpose == 1:
        if scope is not None or reason:
            raise InputError("jpk.zakres_korekty i jpk.uzasadnienie_korekty podaje się tylko przy korekcie (jpk.cel 2).")
        return True, due
    if scope is not None and scope not in CORRECTION_SCOPES:
        raise InputError("jpk.zakres_korekty: oba, ewidencja albo deklaracja.")
    if not due:
        if scope in ("oba", "deklaracja"):
            raise InputError("Plik za ten miesiąc nie ma deklaracji (VAT-7K składa się w ostatnim miesiącu kwartału), "
                             "więc korekta obejmuje tylko ewidencję: jpk.zakres_korekty „ewidencja” albo bez niego.")
        if reason:
            raise InputError("jpk.uzasadnienie_korekty (P_ORDZU) należy do deklaracji, a plik za ten miesiąc jej nie ma.")
        return True, False
    if scope is None:
        raise InputError("Plik za ten miesiąc ma ewidencję i deklarację: podaj jpk.zakres_korekty "
                         "(ewidencja, deklaracja albo oba), czyli co korygujesz.")
    if scope == "ewidencja" and reason:
        raise InputError("jpk.uzasadnienie_korekty (P_ORDZU) należy do deklaracji, a korekta samej ewidencji jej nie ma.")
    return CORRECTION_SCOPES[scope]


def jpk_correction_last_day(variant, year, month) -> dt.date:
    """Zobowiązanie przedawnia się 5 lat od końca roku, w którym minął termin płatności (art. 70 § 1 Ordynacji
    podatkowej); VAT za grudzień albo IV kwartał jest płatny w styczniu następnego roku."""
    period_end = -(-month // 3) * 3 if variant == "K" else month
    due_year = year + 1 if period_end == 12 else year
    return dt.date(due_year + 5, 12, 31)


def build_jpk(data, year, month, created):
    issues = Issues()
    jpk = data.get("jpk", {})
    purpose = int(jpk.get("cel", 1))
    if purpose not in (1, 2):
        raise InputError("jpk.cel: 1 złożenie albo 2 korekta.")
    variant = jpk.get("wariant")
    if variant not in JPK_VARIANTS:
        raise InputError("jpk.wariant: K (VAT kwartalny, JPK_V7K) albo M (VAT miesięczny, JPK_V7M).")
    reason = (jpk.get("uzasadnienie_korekty") or "").strip() or None
    if reason and len(reason) > 3500:
        raise InputError("jpk.uzasadnienie_korekty: najwyżej 3500 znaków (P_ORDZU).")
    with_records, with_declaration = jpk_parts(variant, month, purpose, jpk.get("zakres_korekty"), reason)
    if purpose == 2:
        last_day = jpk_correction_last_day(variant, year, month)
        if created.date() > last_day:
            issues.add("korekta_po_przedawnieniu", None, True,
                       f"VAT za ten okres przedawnił się z końcem {last_day.year} r. (5 lat od końca roku, w którym minął "
                       "termin płatności), więc korekta nie zmieni już zobowiązania.")
        issues.add("korekta_warunki", None, False,
                   "Korekty nie składa się w czasie kontroli podatkowej ani postępowania w tej sprawie (art. 81b Ordynacji). "
                   "Gdy korekta podnosi VAT do zapłaty, dopłać różnicę z odsetkami. Zmieniona sprzedaż usług do UE "
                   "wymaga też korekty VAT-UE (VAT-UEK).")
    if (year, month) < (2026, 2):
        # Broszura MF: wersja (2) za okresy od stycznia 2022 do stycznia 2026, wersja (3) od lutego 2026, także przy
        # korektach. Schemat (3) sprawdza sam rok, więc styczeń 2026 przeszedłby go na złym wzorze.
        issues.add("starszy_wzor", None, True,
                   "Skrypt składa JPK_V7 w wersji (3), od rozliczenia za luty 2026. Wcześniejszy miesiąc, także jego korektę, "
                   "składa się na starszym wzorze, np. programem, z którego wyszedł pierwszy plik.")
    month_issues = Issues()
    sales, purchases = rows_of(data, year, month, month_issues)
    issues.extend(i for i in month_issues if with_records or i["blokuje"])
    declaration = None
    if with_declaration:
        if jpk.get("nadwyzka_z_poprzedniej") is None:
            where = "W każdym JPK_V7M" if variant == "M" else "W ostatnim miesiącu kwartału"
            raise InputError(f"{where} podaj jpk.nadwyzka_z_poprzedniej (P_39 z poprzedniej deklaracji, 0 gdy jej nie było).")
        q_sales, q_purchases = [], []
        for m in ((month - 2, month - 1) if variant == "K" else ()):
            extra = Issues()
            s, p = rows_of(data, year, m, extra)
            issues.extend(i for i in extra if i["blokuje"])
            q_sales += s
            q_purchases += p
        quarter = month // 3 if variant == "K" else None
        declaration = (quarter, vat7k(q_sales + sales, q_purchases + purchases, money(jpk["nadwyzka_z_poprzedniej"])))
    taxpayer = data.get("podatnik", {})
    for key in ("nip", "imie", "nazwisko", "data_urodzenia", "email", "kod_urzedu"):
        req(taxpayer, key, "podatniku (JPK)")
    xml, out_vat, in_vat = jpk_xml(variant, year, month, purpose, taxpayer, declaration, sales, purchases, created,
                                   records=with_records, reason=reason if with_declaration else None)
    summary = {
        "formularz": JPK_VARIANTS[variant]["nazwa"],
        "cel": purpose,
        "czesci": "ewidencja i deklaracja" if with_records and with_declaration else ("ewidencja" if with_records else "deklaracja"),
        "wiersze_sprzedazy": len(sales), "wiersze_zakupu": len(purchases),
        "vat_nalezny": f"{out_vat:.2f}", "vat_naliczony": f"{in_vat:.2f}",
        "deklaracja": {k: f"{v:.0f}" for k, v in declaration[1].items()} if declaration else None,
    }
    return (None if issues.blocked else xml), summary, issues, sales, variant


# ---------- VAT-UE ----------

def build_vat_ue(data, year, month, sales):
    issues = Issues()
    by_buyer: dict[str, dict] = {}
    for r in sales:
        if "K_21" in r["kwoty"]:
            issues.add("dostawa_towarow", r["numer"], True, "WDT (część C informacji) nie ma jeszcze miejsca w generatorze VAT-UE.")
        if "K_12" not in r["kwoty"]:
            continue
        if not r["kraj"] or r["nr"] == "brak" or not re.match(r"^(\d|[A-Z]|\+|\*){1,12}$", r["nr"]):
            issues.add("brak_numeru_vat_ue", r["numer"], True, "Usługa dla podatnika z UE bez kodu kraju albo numeru VAT nabywcy.")
            continue
        key = r["kraj"] + r["nr"]
        e = by_buyer.setdefault(key, {"kraj": r["kraj"], "nr": r["nr"], "netto": ZERO, "faktury": []})
        e["netto"] += r["kwoty"]["K_12"]
        e["faktury"].append(r["numer"])
    services = sorted(by_buyer.values(), key=lambda e: (e["kraj"], e["nr"]))
    for e in services:
        e["deklarowane"] = whole(e["netto"])
    summary = {"kontrahenci": [{"kraj": e["kraj"], "nr_vat": e["nr"], "kwota_zl": f"{e['deklarowane']:.0f}", "faktury": e["faktury"]} for e in services]}
    filed = (data.get("vat_ue") or {}).get("zlozone")
    if filed is not None:
        return build_vat_uek(data, year, month, services, filed, summary, issues)
    if issues.blocked or not services:
        return None, summary, issues
    tp = data["podatnik"]
    t = lambda n: f"tns:{n}"
    e_ = lambda n: f"etd:{n}"
    root = X(t("Deklaracja"), [
        X(t("Naglowek"), [
            T(t("KodFormularza"), "VAT-UE", {"kodSystemowy": "VAT-UE (5)", "wersjaSchemy": "2-0E"}),
            T(t("WariantFormularza"), "5"), T(t("Rok"), year), T(t("Miesiac"), month),
            T(t("CelZlozenia"), "1"), T(t("KodUrzedu"), tp["kod_urzedu"]),
        ]),
        X(t("Podmiot1"), [X(e_("OsobaFizyczna"), [
            T(e_("NIP"), tp["nip"]), T(e_("ImiePierwsze"), upper(tp["imie"])),
            T(e_("Nazwisko"), upper(tp["nazwisko"])), T(e_("DataUrodzenia"), tp["data_urodzenia"]),
        ])], {"rola": "Podatnik"}),
        X(t("PozycjeSzczegolowe"), [X(t("Grupa3"), [T(t("P_Ua"), e["kraj"]), T(t("P_Ub"), e["nr"]), T(t("P_Uc"), f"{e['deklarowane']:.0f}")]) for e in services]),
        T(t("Pouczenie"), "1"),
    ], {"xmlns:tns": VATUE_NS, "xmlns:etd": VATUE_ETD_NS})
    return document(root), summary, issues


def filed_line(raw, n):
    """Wiersz złożonej informacji VAT-UE: {kraj, nr_vat, kwota w pełnych złotych}, jak w pliku albo UPO."""
    where = f"vat_ue.zlozone[{n}]"
    country = str(req(raw, "kraj", where)).strip().upper()
    if not re.match(r"^[A-Z]{2}$", country):
        raise InputError(f"{where}.kraj: dwie litery kodu kraju UE, np. IE.")
    number = re.sub(r"\s", "", str(req(raw, "nr_vat", where))).upper()
    if number.startswith(country):
        number = number[len(country):]
    if not re.match(r"^(\d|[A-Z]|\+|\*){1,12}$", number):
        raise InputError(f"{where}.nr_vat: numer VAT nabywcy bez kodu kraju (do 12 znaków).")
    amount = str(req(raw, "kwota", where)).strip()
    if not re.match(r"^-?\d{1,12}$", amount):
        raise InputError(f"{where}.kwota: pełne złote, jak w złożonej informacji (bez groszy).")
    return country, number, Decimal(amount)


def build_vat_uek(data, year, month, services, filed_raw, summary, issues):
    """VAT-UEK(5): tylko nabywcy, których wiersz się zmienia. BYŁO = wiersz złożonej informacji (podaje użytkownik,
    nigdy z dzisiejszych faktur), JEST = wiersz z faktur; nowy nabywca tylko JEST, nabywca do usunięcia tylko BYŁO."""
    if not isinstance(filed_raw, list) or not filed_raw:
        raise InputError("vat_ue.zlozone: lista wierszy złożonej informacji. Bez złożonej informacji składa się VAT-UE, nie korektę.")
    filed: dict[tuple, Decimal] = {}
    for n, raw in enumerate(filed_raw):
        country, number, amount = filed_line(raw, n)
        if (country, number) in filed:
            raise InputError(f"vat_ue.zlozone: nabywca {country}{number} stoi dwa razy; złożona informacja ma jeden wiersz na nabywcę.")
        filed[(country, number)] = amount
    now = {(e["kraj"], e["nr"]): e["deklarowane"] for e in services}
    lines = []
    for key in sorted(set(filed) | set(now)):
        was, is_ = filed.get(key), now.get(key)
        if was is not None and is_ is not None and was == is_:
            continue
        lines.append((key, was, is_))
    summary = {**summary, "korekta": [{"kraj": k[0], "nr_vat": k[1], "bylo_zl": None if b is None else f"{b:.0f}",
                                       "jest_zl": None if j is None else f"{j:.0f}"} for k, b, j in lines]}
    if issues.blocked:
        return None, summary, issues
    if not lines:
        issues.add("korekta_niepotrzebna", None, False, "Wiersze złożonej informacji zgadzają się z fakturami: VAT-UEK nie jest potrzebna.")
        return None, summary, issues
    issues.add("korekta_warunki", None, False,
               "VAT-UEK składasz niezwłocznie po znalezieniu błędu, do tego samego urzędu i tylko elektronicznie. "
               "Gdy ta sama sprzedaż jest w JPK_V7, popraw też JPK (jpk.cel 2).")
    tp = data["podatnik"]
    t = lambda n: f"tns:{n}"
    e_ = lambda n: f"etd:{n}"

    def line_el(key, was, is_):
        return X(t("Grupa3"), [
            *([] if was is None else [T(t("P_UBa"), key[0]), T(t("P_UBb"), key[1]), T(t("P_UBc"), f"{was:.0f}")]),
            *([] if is_ is None else [T(t("P_UJa"), key[0]), T(t("P_UJb"), key[1]), T(t("P_UJc"), f"{is_:.0f}")]),
        ])

    root = X(t("Deklaracja"), [
        X(t("Naglowek"), [
            T(t("KodFormularza"), "VAT-UEK", {"kodSystemowy": "VATUEK (5)", "wersjaSchemy": "2-0E"}),
            T(t("WariantFormularza"), "5"), T(t("Rok"), year), T(t("Miesiac"), month),
            # Formularz ma tu jedną wartość: VAT-UEK jest korektą z samej natury.
            T(t("CelZlozenia"), "1"), T(t("KodUrzedu"), tp["kod_urzedu"]),
        ]),
        X(t("Podmiot1"), [X(e_("OsobaFizyczna"), [
            T(e_("NIP"), tp["nip"]), T(e_("ImiePierwsze"), upper(tp["imie"])),
            T(e_("Nazwisko"), upper(tp["nazwisko"])), T(e_("DataUrodzenia"), tp["data_urodzenia"]),
        ])], {"rola": "Podatnik"}),
        X(t("PozycjeSzczegolowe"), [line_el(*line) for line in lines]),
        T(t("Pouczenie"), "1"),
    ], {"xmlns:tns": VATUEK_NS, "xmlns:etd": VATUE_ETD_NS})
    return document(root), summary, issues


# ---------- ZUS DRA (KEDU) ----------

# Ryczałt: health contribution base as a share of the average wage in Q4 of the previous year (art. 81 ust. 2h).
RYCZALT_TIERS = [(Decimal("60000"), Decimal("0.60")), (Decimal("300000"), Decimal("1.00")), (None, Decimal("1.80"))]
# Stawki ustawowe. Zdrowotna: art. 79 ust. 1 i art. 81 ust. 2 u.ś.o.z. (skala i ryczałt 9%, liniowy 4,9%).
# Społeczne: art. 22 ust. 1 u.s.u.s. (emerytalna 19,52%, rentowa 8%, chorobowa 2,45%); wypadkowa podaje płatnik.
# Fundusz Pracy z Funduszem Solidarnościowym 2,45%: art. 104 ustawy o promocji zatrudnienia, tylko od podstawy
# co najmniej równej minimalnemu wynagrodzeniu i nigdy przy preferencyjnych składkach ani Małym ZUS Plus.
HEALTH_RATE = {"ryczalt": Decimal("0.09"), "skala": Decimal("0.09"), "liniowy": Decimal("0.049")}
SOCIAL_RATES = {"emerytalna": Decimal("0.1952"), "rentowa": Decimal("0.08"), "chorobowa": Decimal("0.0245"),
                "fundusz_pracy": Decimal("0.0245")}
SOCIAL_VARIANTS = {"pelny": "0510", "preferencyjny": "0570", "maly_zus_plus": "0590"}


def ryczalt_share(revenue: Decimal) -> Decimal:
    return next(s for limit, s in RYCZALT_TIERS if limit is None or revenue <= limit)


def social_of(z, issues: Issues, code: str):
    """Składki społeczne miesiąca z podstawy podanej przez użytkownika (z komunikatu ZUS albo eZUS)."""
    soc = z.get("spoleczne", "brak")
    if soc == "brak":
        raise InputError("zus.spoleczne: obiekt ze składkami społecznymi albo null, gdy w miesiącu ich nie ma (ulga na start, etat).")
    if soc is None:
        return None
    variant = req(soc, "wariant", "zus.spoleczne (pelny, preferencyjny albo maly_zus_plus)")
    if variant not in SOCIAL_VARIANTS:
        raise InputError("zus.spoleczne.wariant: pelny, preferencyjny albo maly_zus_plus.")
    base = money(req(soc, "podstawa", "zus.spoleczne (podstawa wymiaru składek społecznych miesiąca)"))
    sickness = req(soc, "chorobowe", "zus.spoleczne (true, gdy płacisz dobrowolną chorobową)")
    if not isinstance(sickness, bool):
        raise InputError("zus.spoleczne.chorobowe: true albo false.")
    accident_pct = money(req(soc, "stopa_wypadkowa", "zus.spoleczne (stopa w procentach, np. 1.67)"))
    min_wage = money(req(z, "minimalne_wynagrodzenie", "zus (minimalne wynagrodzenie w miesiącu deklaracji)"))
    labor_fund_due = variant == "pelny" and base >= min_wage
    item = lambda rate: money(base * rate)
    if not code.startswith(SOCIAL_VARIANTS[variant]):
        issues.add("kod_tytulu", "DRA", False, f"Kod tytułu {code} nie pasuje do wariantu {variant} (zwykle {SOCIAL_VARIANTS[variant]}xx). Sprawdź go z ZUS ZZA.")
    return {
        "emerytalna": item(SOCIAL_RATES["emerytalna"]),
        "rentowa": item(SOCIAL_RATES["rentowa"]),
        "chorobowa": item(SOCIAL_RATES["chorobowa"]) if sickness else ZERO,
        "wypadkowa": item(accident_pct / 100),
        "fundusz_pracy": item(SOCIAL_RATES["fundusz_pracy"]) if labor_fund_due else ZERO,
        "podstawa": base,
        "stopa_wypadkowa": accident_pct,
    }


def health_of(z, form, year, month):
    """Zdrowotna miesiąca: ryczałt z progu przychodu, skala i liniowy z dochodu poprzedniego miesiąca."""
    a = lambda v: f"{v:.2f}"
    if form == "ryczalt":
        wage = money(req(z, "przecietne_wynagrodzenie", "zus (przeciętne wynagrodzenie z IV kw. poprzedniego roku z komunikatu GUS)"))
        method = req(z, "metoda", "zus (od_stycznia albo uproszczona)")
        if method == "od_stycznia":
            revenue = money(req(z, "przychod_od_stycznia", "zus (przychód od stycznia minus składki społeczne)"))
            tier = [T("p13", a(revenue))]
        elif method == "uproszczona":
            revenue = money(req(z, "przychod_poprzedni_rok", "zus (przychód z poprzedniego roku minus składki społeczne)"))
            tier = [T("p14", "true"), T("p15", a(revenue))]
        else:
            raise InputError("zus.metoda: od_stycznia albo uproszczona.")
        share = ryczalt_share(revenue)
        base = money(wage * share)
        amount = money(wage * share * HEALTH_RATE["ryczalt"])
        fields = [T("p12", "true"), *tier, T("p16", a(base)), T("p17", a(amount))]
        return amount, base, fields, {"metoda": method, "udzial_przecietnego": str(share)}
    income = money(req(z, "dochod_poprzedni_miesiac", "zus (dochód z poprzedniego miesiąca po składkach społecznych; za styczeń z grudnia)"))
    floor_base = money(req(z, "minimalna_podstawa_zdrowotnej", "zus (minimalne wynagrodzenie z pierwszego dnia roku składkowego luty–styczeń)"))
    minimum = money(floor_base * HEALTH_RATE["skala"])
    on_income = money(max(income, ZERO) * HEALTH_RATE[form])
    at_minimum = on_income <= minimum
    amount = minimum if at_minimum else on_income
    base = floor_base if at_minimum else money(max(income, ZERO))
    flag, inc, b, c = ("p1", "p2", "p3", "p4") if form == "skala" else ("p5", "p6", "p7", "p8")
    fields = [T(flag, "true"), T(inc, a(max(income, ZERO))), T(b, a(base)), T(c, a(amount))]
    return amount, base, fields, {"skladka_minimalna": at_minimum}


def annual_of(z, issues: Issues):
    """Blok XII w DRA za kwiecień: roczne rozliczenie zdrowotnej poprzedniego roku."""
    if "rozliczenie_roczne" not in z:
        raise InputError("DRA za kwiecień: podaj zus.rozliczenie_roczne (obiekt) albo null, gdy rozliczenia nie ma "
                         "(ryczałt metodą uproszczoną, brak ubezpieczenia zdrowotnego w poprzednim roku).")
    r = z["rozliczenie_roczne"]
    if r is None:
        return None, None
    form = req(r, "forma", "zus.rozliczenie_roczne (forma w rozliczanym roku: ryczalt, skala, liniowy)")
    if form not in HEALTH_RATE:
        raise InputError("zus.rozliczenie_roczne.forma: ryczalt, skala albo liniowy.")
    year = int(req(r, "rok", "zus.rozliczenie_roczne"))
    months = req(r, "miesiace_ubezpieczenia", "zus.rozliczenie_roczne (lista miesięcy 1–12 z ubezpieczeniem zdrowotnym)")
    if not isinstance(months, list) or not months or any(m not in range(1, 13) for m in months) or len(set(months)) != len(months):
        raise InputError("zus.rozliczenie_roczne.miesiace_ubezpieczenia: lista różnych miesięcy 1–12.")
    filed = money(req(r, "suma_wykazana", "zus.rozliczenie_roczne (suma składek zdrowotnych z DRA za rok, z eZUS)"))
    per_month = lambda key_jan, key, where: (money(req(r, key_jan, where)), money(req(r, key, where)))
    if form == "ryczalt":
        income = money(req(r, "przychod_roku", "zus.rozliczenie_roczne (przychód roku minus składki społeczne)"))
        w_jan, w = per_month("przecietne_wynagrodzenie_styczen", "przecietne_wynagrodzenie",
                             "zus.rozliczenie_roczne (przeciętne wynagrodzenie roku składkowego; styczeń ma z poprzedniego)")
        share = ryczalt_share(max(income, ZERO))
        wage = lambda m: w_jan if m == 1 else w
        base = sum((money(share * wage(m)) for m in months), ZERO)
        contribution = sum((money(share * wage(m) * HEALTH_RATE["ryczalt"]) for m in months), ZERO)
    else:
        income = money(req(r, "dochod_roku", "zus.rozliczenie_roczne (dochód roku po składkach społecznych)"))
        f_jan, f = per_month("minimalna_podstawa_zdrowotnej_styczen", "minimalna_podstawa_zdrowotnej",
                             "zus.rozliczenie_roczne (minimalna podstawa zdrowotnej roku składkowego; styczeń ma z poprzedniego)")
        floor = lambda m: f_jan if m == 1 else f
        minimum = sum((money(floor(m) * HEALTH_RATE["skala"]) for m in months), ZERO)
        on_income = money(max(income, ZERO) * HEALTH_RATE[form])
        contribution = max(on_income, minimum)
        base = sum((floor(m) for m in months), ZERO) if minimum > on_income else money(max(income, ZERO))
        if minimum > on_income:
            issues.add("podstawa_roczna_minimum", "DRA", False,
                       "Roczna podstawa przy składce minimalnej to suma minimalnych podstaw miesięcy (do sprawdzenia w podglądzie ePłatnika).")
    income = money(max(income, ZERO))
    layout = {"skala": ("p4", "p5", "p8", "p9", "p10", "p11", "p12"),
              "liniowy": ("p13", "p14", "p16", "p17", "p18", "p19", "p20"),
              "ryczalt": ("p21", "p22", "p23", "p24", "p25", "p26", "p27")}[form]
    flag, inc, b, c, fl, due_f, ref_f = layout
    diff = contribution - filed
    a = lambda v: f"{v:.2f}"
    fields = [T("p1", year), T(flag, "true"), T(inc, a(income)), T(b, a(base)), T(c, a(contribution)), T(fl, a(filed)),
              T(due_f, a(diff)) if diff > 0 else None, T(ref_f, a(-diff)) if diff < 0 else None,
              T("p28", a(diff)) if diff > 0 else None, T("p29", a(-diff)) if diff < 0 else None]
    summary = {"rok": year, "forma": form, "podstawa_roczna": a(base), "skladka_roczna": a(contribution),
               "suma_wykazana": a(filed), "doplata": a(diff) if diff > 0 else "0.00", "zwrot": a(-diff) if diff < 0 else "0.00"}
    return (fields, max(diff, ZERO)), summary


DRA_LAST_CORRECTION_NUMBER = 39  # 02–39 to korekty; od 40 numery na inne cele (np. drugi komplet dokumentów)


def dra_correction_last_day(year, month) -> dt.date:
    """Korektę DRA za styczeń 2022 i później składa się najpóźniej 5 lat od terminu składek (20. dnia następnego
    miesiąca, kod terminu 6); za lata 1999–2021 tylko do 31.12.2023 (zus.pl, „Korekta dokumentów”)."""
    if year < 2022:
        return dt.date(2023, 12, 31)
    due_year, due_month = (year + 1, 1) if month == 12 else (year, month + 1)
    return dt.date(due_year + 5, due_month, 20)


def dra_number(z) -> int:
    raw = str(z.get("numer_deklaracji", 1)).strip()
    if not re.match(r"^\d{1,2}$", raw) or not 1 <= int(raw) <= DRA_LAST_CORRECTION_NUMBER:
        raise InputError(f"zus.numer_deklaracji: 1 dla pierwszej DRA za miesiąc, przy korekcie kolejny numer od 2 do "
                         f"{DRA_LAST_CORRECTION_NUMBER} (ostatni numer za miesiąc widać w ePłatniku).")
    return int(raw)


def build_dra(data, year, month, filled_on):
    issues = Issues()
    z = data.get("zus", {})
    number = dra_number(z)
    if number > 1:
        last_day = dra_correction_last_day(year, month)
        if dt.date.fromisoformat(filled_on) > last_day:
            issues.add("korekta_po_terminie", None, True,
                       f"Korektę DRA za ten miesiąc można było złożyć do {last_day.strftime('%d.%m.%Y')}.")
        issues.add("korekta_dra", None, False,
                   f"To korekta: cała DRA z prawidłowymi kwotami pod numerem {number:02d}, kolejnym po ostatniej DRA za ten miesiąc "
                   "w ePłatniku. Płacąc tylko za siebie, nie dołączasz raportu imiennego. ZUS prosi o korektę w ciągu 7 dni od "
                   "znalezienia błędu; zaległość dopłacasz z odsetkami, nadpłatę ZUS zwraca na wniosek."
                   + (" Korekta za kwiecień zawiera całe roczne rozliczenie zdrowotnej, zgodne z zeznaniem rocznym." if month == 4 else ""))
    form = z.get("forma")
    if form == "ryczalt_tylko_zdrowotna":  # zapis sprzed 12.2026: ryczałt bez składek społecznych
        form, z = "ryczalt", {**z, "spoleczne": z.get("spoleczne")}
    if form not in HEALTH_RATE:
        raise InputError("zus.forma: ryczalt, skala albo liniowy (forma opodatkowania w miesiącu deklaracji).")
    p = data["podatnik"]
    for key in ("pesel", "kod_tytulu_zus"):
        req(p, key, "podatniku (DRA)")
    code = re.sub(r"\D", "", str(p["kod_tytulu_zus"]))
    if len(code) != 6:
        raise InputError("podatnik.kod_tytulu_zus: 6 cyfr, np. 051000.")
    social = social_of(z, issues, code)
    health, health_base, health_fields, health_note = health_of(z, form, year, month)
    annual_fields, annual_summary, surcharge = None, None, ZERO
    if month == 4:
        annual, annual_summary = annual_of(z, issues)
        if annual:
            annual_fields, surcharge = annual
    a = lambda v: f"{v:.2f}"
    g = lambda k: social[k] if social else ZERO
    pension = g("emerytalna") + g("rentowa")
    sick_acc = g("chorobowa") + g("wypadkowa")
    social_total = pension + sick_acc
    health_due = health + surcharge  # dopłata z rozliczenia rocznego podnosi składkę kwietnia, zwrot jej nie obniża
    to_pay = social_total + health_due + g("fundusz_pracy")
    sbase = social["podstawa"] if social else ZERO
    period = f"{year}-{month:02d}"
    F = lambda pairs: [T(k, a(v)) for k, v in pairs]
    dra = X("ZUSDRA", [
        X("I", [T("p1", "6"), X("p2", [T("p1", f"{number:02d}"), T("p2", period)])]),
        X("II", [T("p1", p["nip"]), T("p2", p.get("regon")), T("p3", p["pesel"]),
                 T("p6", f"{upper(p['imie'])} {upper(p['nazwisko'])}"), T("p7", upper(p["nazwisko"])),
                 T("p8", upper(p["imie"])), T("p9", p["data_urodzenia"])]),
        X("III", [T("p1", "1"), *([T("p3", f"{social['stopa_wypadkowa']:.2f}")] if social else [])]),
        # Sumy (p1–p3, p19–p21), część ubezpieczonego (p4–p6, p22–p24) i płatnika (p7–p9, p25–p27, zero).
        X("IV", F([("p1", g("emerytalna")), ("p2", g("rentowa")), ("p3", pension),
                   ("p4", g("emerytalna")), ("p5", g("rentowa")), ("p6", pension),
                   ("p7", ZERO), ("p8", ZERO), ("p9", ZERO),
                   ("p19", g("chorobowa")), ("p20", g("wypadkowa")), ("p21", sick_acc),
                   ("p22", g("chorobowa")), ("p23", g("wypadkowa")), ("p24", sick_acc),
                   ("p25", ZERO), ("p26", ZERO), ("p27", ZERO), ("p37", social_total)])),
        X("V", F([("p1", ZERO), ("p5", ZERO)])),
        X("VI", [T("p1", "0.00"), T("p2", a(health_due)), T("p5", a(health_due)), T("p7", a(health_due))]),
        X("VII", F([("p1", g("fundusz_pracy")), ("p2", ZERO), ("p3", g("fundusz_pracy"))])),
        X("VIII", [T("p1", "0"), T("p3", "0.00")]),
        X("IX", [T("p2", a(to_pay))]),
        X("X", [X("p1", [T("p1", code[:4]), T("p2", code[4]), T("p3", code[5])]),
                T("p2", a(sbase)), T("p3", a(sbase if g("chorobowa") else ZERO)), T("p4", a(sbase)), T("p5", a(health_base))]),
        X("XI", health_fields),
        X("XII", annual_fields) if annual_fields else None,
        X("XIII", [T("p1", filled_on)]),
    ], {"id_dokumentu": "1"})
    root = X("KEDU", [
        X("naglowek.KEDU", [X("program", [T("producent", "zamkniecie-miesiaca-autopilot"), T("symbol", "SKILL"), T("wersja", "2")]),
                            T("data_utworzenia_KEDU", filled_on)]),
        dra,
    ], {"xmlns": KEDU_NS, "wersja_schematu": "1"})
    summary = {"numer_deklaracji": f"{number:02d}", "forma": form, **health_note, "podstawa_zdrowotnej": a(health_base), "skladka_zdrowotna": a(health),
               "spoleczne": ({k: a(v) for k, v in social.items() if k != "stopa_wypadkowa"} if social else None),
               "fundusz_pracy": a(g("fundusz_pracy")), "rozliczenie_roczne": annual_summary,
               "do_zaplaty": a(to_pay)}
    return (None if issues.blocked else document(root)), summary, issues


# ---------- XSD ----------

def validate(xml: str, folder: str):
    try:
        from lxml import etree
    except ImportError:
        return "niesprawdzony", ["Brak biblioteki lxml (pip install lxml): plik niesprawdzony schematem."]
    schema = etree.XMLSchema(etree.parse(str(XSD / folder / "schemat.xsd")))
    doc = etree.fromstring(xml.encode("utf-8"))
    if schema.validate(doc):
        return "poprawny", []
    return "bledny", [str(e) for e in schema.error_log]


# ---------- main ----------

def main(argv=None):
    ap = argparse.ArgumentParser(description="JPK_V7K albo JPK_V7M, VAT-UE i DRA (KEDU) z pliku JSON. Niczego nie wysyła.")
    ap.add_argument("wejscie", help="plik JSON z danymi miesiąca")
    ap.add_argument("--out", default=".", help="folder na pliki XML")
    ap.add_argument("--tylko", choices=["jpk", "vat-ue", "dra"], action="append", help="które pliki (domyślnie wszystkie)")
    args = ap.parse_args(argv)
    data = json.loads(Path(args.wejscie).read_text(encoding="utf-8"))
    which = set(args.tylko or ["jpk", "vat-ue", "dra"])
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    result = {"okres": data.get("okres"), "pliki": {}}
    worst = 0
    try:
        year, month = period_of(data.get("okres"))
        now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
        filled = dt.date.today().isoformat()
        sales = None
        if "jpk" in which or "vat-ue" in which:
            xml, summary, issues, sales, variant = build_jpk(data, year, month, now)
            if "jpk" in which:
                codes = JPK_VARIANTS[variant]
                result["pliki"][codes["nazwa"].lower()] = finish(xml, summary, issues, out / f"{codes['nazwa']}_{year}-{month:02d}.xml", codes["xsd"])
        if "vat-ue" in which:
            xml, summary, issues = build_vat_ue(data, year, month, sales)
            if (data.get("vat_ue") or {}).get("zlozone") is not None:
                result["pliki"]["vat_uek"] = finish(xml, summary, issues, out / f"VAT-UEK_{year}-{month:02d}.xml", "vat-uek-5")
            else:
                result["pliki"]["vat_ue"] = finish(xml, summary, issues, out / f"VAT-UE_{year}-{month:02d}.xml", "vat-ue-5",
                                                   empty_note="Brak usług dla podatników z UE w miesiącu: VAT-UE nie jest potrzebny.")
        if "dra" in which:
            xml, summary, issues = build_dra(data, year, month, filled)
            number = dra_number(data.get("zus") or {})
            name = f"DRA{year}{month:02d}" + (f"_korekta{number:02d}" if number > 1 else "")
            result["pliki"]["dra"] = finish(xml, summary, issues, out / f"{name}.xml", "kedu-5-7")
    except InputError as e:
        result["blad"] = str(e)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2
    for f in result["pliki"].values():
        worst = max(worst, {"poprawny": 0, "brak": 0, "niesprawdzony": 3, "bledny": 4, "zablokowany": 1}[f["xsd"]])
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return worst


def finish(xml, summary, issues, path: Path, xsd_folder, empty_note=None):
    entry = {"podsumowanie": summary, "uwagi": list(issues)}
    if xml is None:
        entry["xsd"] = "zablokowany" if issues.blocked else "brak"
        entry["plik"] = None
        if not issues.blocked and empty_note:
            entry["uwagi"].append({"kod": "brak_pliku", "dokument": None, "blokuje": False, "opis": empty_note})
        return entry
    status, errors = validate(xml, xsd_folder)
    entry["xsd"] = status
    if errors:
        entry["bledy_xsd"] = errors[:20]
    if status == "bledny":
        entry["plik"] = None
        return entry
    path.write_text(xml, encoding="utf-8")
    entry["plik"] = str(path)
    return entry


if __name__ == "__main__":
    sys.exit(main())
