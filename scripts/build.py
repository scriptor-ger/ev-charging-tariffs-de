#!/usr/bin/env python3
"""Prüft data/tariffs.json und erzeugt die veröffentlichte Datei dist/tariffs-v2.json.

Aufruf:
    python3 scripts/build.py          # prüfen und dist/ neu schreiben
    python3 scripts/build.py --check  # nur prüfen; Fehler, wenn dist/ nicht aktuell ist

Nur Python-Standardbibliothek, damit es überall ohne Installation läuft.
"""

import datetime as dt
import json
import re
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "data" / "tariffs.json"
OUTPUT = ROOT / "dist" / "tariffs-v2.json"

SCHEMA_VERSION = 2  # Version des veröffentlichten Formats, siehe README
STALE_AFTER_DAYS = 30
# Das veröffentlichte Format verlangt bei Aktionen ein Startdatum. Unbekannt = „seit jeher gültig“.
UNKNOWN_PROMOTION_START = "2000-01-01"

DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def parse_date(value, field, errors):
    if value is None:
        return None
    if not isinstance(value, str) or not DATE.match(value):
        errors.append(f"{field}: Datum im Format JJJJ-MM-TT erwartet, gefunden: {value!r}")
        return None
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        errors.append(f"{field}: ungültiges Datum {value!r}")
        return None


def check_money(value, field, errors, *, maximum, allow_none=False):
    if value is None and allow_none:
        return
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= maximum:
        errors.append(f"{field}: Zahl zwischen 0 und {maximum} erwartet, gefunden: {value!r}")


def check_url(value, field, errors):
    if value is not None and not (isinstance(value, str) and value.startswith("https://")):
        errors.append(f"{field}: https-Adresse oder null erwartet, gefunden: {value!r}")


def check_range(prices, where, errors):
    """Preisspanne: price_per_kwh ist der niedrigste, price_per_kwh_max der höchste Preis."""
    high = prices.get("price_per_kwh_max")
    if high is None:
        return
    check_money(high, f"{where}.price_per_kwh_max", errors, maximum=10)
    low = prices.get("price_per_kwh")
    if not isinstance(low, (int, float)) or not isinstance(high, (int, float)) or high <= low:
        errors.append(f"{where}.price_per_kwh_max: muss größer als price_per_kwh sein")
    if not prices.get("minimum_price"):
        errors.append(f"{where}: bei einer Preisspanne minimum_price auf true setzen")


def validate(data, today):
    errors, warnings = [], []

    updated_at = parse_date(data.get("updated_at"), "updated_at", errors)
    if updated_at is None:
        errors.append("updated_at fehlt")

    providers = {}
    for index, provider in enumerate(data.get("providers", [])):
        where = f"providers[{index}] ({provider.get('slug', '?')})"
        for key in ("id", "slug", "name"):
            if not provider.get(key):
                errors.append(f"{where}: Feld {key!r} fehlt")
        try:
            uuid.UUID(str(provider.get("id")))
        except ValueError:
            errors.append(f"{where}: id ist keine UUID")
        slug = provider.get("slug", "")
        if not SLUG.match(slug):
            errors.append(f"{where}: slug nur aus Kleinbuchstaben, Ziffern und Bindestrichen")
        if slug in providers:
            errors.append(f"{where}: slug doppelt vergeben")
        check_url(provider.get("pricing_url"), f"{where}.pricing_url", errors)
        providers[slug] = provider

    ids = set()
    names = set()
    for index, tariff in enumerate(data.get("tariffs", [])):
        where = f"tariffs[{index}] ({tariff.get('provider', '?')} / {tariff.get('name', '?')})"
        try:
            tariff_id = str(uuid.UUID(str(tariff.get("id"))))
        except ValueError:
            errors.append(f"{where}: id ist keine UUID")
            tariff_id = None
        if tariff_id in ids:
            errors.append(f"{where}: id doppelt vergeben")
        ids.add(tariff_id)

        if tariff.get("provider") not in providers:
            errors.append(f"{where}: unbekannter Anbieter {tariff.get('provider')!r}")
        if not tariff.get("name"):
            errors.append(f"{where}: name fehlt")
        if "bookable" in tariff and not isinstance(tariff["bookable"], bool):
            errors.append(f"{where}.bookable: true oder false erwartet")
        key = (tariff.get("provider"), tariff.get("name"), tariff.get("max_power_kw"))
        if key in names:
            errors.append(f"{where}: Tarif mit gleichem Namen und gleicher Leistungsgrenze doppelt")
        names.add(key)

        if tariff.get("pricing_model") != "simple_kwh_v1":
            warnings.append(f"{where}: pricing_model {tariff.get('pricing_model')!r} ist kein einfaches Modell aus Grundgebühr und kWh-Preis")
        check_money(tariff.get("monthly_fee"), f"{where}.monthly_fee", errors, maximum=1000)
        check_money(tariff.get("price_per_kwh"), f"{where}.price_per_kwh", errors, maximum=10)
        check_range(tariff, where, errors)
        check_money(tariff.get("transaction_fee"), f"{where}.transaction_fee", errors, maximum=100, allow_none=True)
        max_power = tariff.get("max_power_kw")
        if max_power is not None and (isinstance(max_power, bool) or not isinstance(max_power, (int, float)) or max_power <= 0):
            errors.append(f"{where}.max_power_kw: positive Zahl oder null erwartet")
        if not isinstance(tariff.get("minimum_price"), bool):
            errors.append(f"{where}.minimum_price: true oder false erwartet")

        ac = tariff.get("ac")
        if ac is not None:
            if not isinstance(ac, dict) or not isinstance(ac.get("available"), bool):
                errors.append(f"{where}.ac: Objekt mit available (true/false) oder null erwartet")
            else:
                check_money(ac.get("price_per_kwh"), f"{where}.ac.price_per_kwh", errors, maximum=10, allow_none=True)
                check_range(ac, f"{where}.ac", errors)
                if not isinstance(ac.get("minimum_price"), bool):
                    errors.append(f"{where}.ac.minimum_price: true oder false erwartet")
                if ac.get("note") is not None and not (isinstance(ac["note"], str) and ac["note"]):
                    errors.append(f"{where}.ac.note: Text oder null erwartet")
                if not ac["available"] and (ac.get("price_per_kwh") is not None or ac.get("minimum_price")):
                    errors.append(f"{where}.ac: ohne AC (available false) weder Preis noch minimum_price")
                if ac["available"] and ac.get("price_per_kwh") is None and not ac.get("note"):
                    errors.append(f"{where}.ac: ohne festen AC-Preis einen Hinweis (note) angeben")

        note = tariff.get("note")
        if note is not None and (not note.get("text") or note.get("target") not in ("tariff_name", "price", "monthly")):
            errors.append(f"{where}.note: text und target (tariff_name, price, monthly) erwartet")

        promotion = tariff.get("promotion")
        if promotion is not None:
            if not promotion.get("name"):
                errors.append(f"{where}.promotion: name fehlt")
            start = parse_date(promotion.get("valid_from"), f"{where}.promotion.valid_from", errors)
            end = parse_date(promotion.get("valid_until"), f"{where}.promotion.valid_until", errors)
            if end is None:
                errors.append(f"{where}.promotion: valid_until fehlt")
            elif end < today:
                warnings.append(f"{where}: Aktion seit {end.isoformat()} abgelaufen – entfernen?")
            if start and end and start > end:
                errors.append(f"{where}.promotion: valid_from liegt nach valid_until")
            if all(promotion.get(k) is None for k in ("monthly_fee", "price_per_kwh", "price_per_kwh_ac")):
                errors.append(f"{where}.promotion: monthly_fee, price_per_kwh oder price_per_kwh_ac angeben")
            if promotion.get("price_per_kwh") is not None and tariff.get("price_per_kwh_max") is not None:
                errors.append(f"{where}.promotion.price_per_kwh: nicht zusammen mit einer Preisspanne")
            if promotion.get("price_per_kwh_ac") is not None and (ac or {}).get("price_per_kwh_max") is not None:
                errors.append(f"{where}.promotion.price_per_kwh_ac: nicht zusammen mit einer AC-Preisspanne")
            if promotion.get("price_per_kwh_ac") is not None and not (ac or {}).get("price_per_kwh"):
                errors.append(f"{where}.promotion.price_per_kwh_ac: nur mit regulärem AC-Preis (ac.price_per_kwh)")
            check_money(promotion.get("monthly_fee"), f"{where}.promotion.monthly_fee", errors, maximum=1000, allow_none=True)
            check_money(promotion.get("price_per_kwh"), f"{where}.promotion.price_per_kwh", errors, maximum=10, allow_none=True)
            check_money(promotion.get("price_per_kwh_ac"), f"{where}.promotion.price_per_kwh_ac", errors, maximum=10, allow_none=True)

        check_url(tariff.get("source_url"), f"{where}.source_url", errors)
        checked_at = parse_date(tariff.get("checked_at"), f"{where}.checked_at", errors)
        if checked_at is None:
            warnings.append(f"{where}: noch nicht anhand einer offiziellen Quelle geprüft")
        elif (today - checked_at).days > STALE_AFTER_DAYS:
            warnings.append(f"{where}: zuletzt am {checked_at.isoformat()} geprüft")
        if checked_at is not None and not tariff.get("source_url"):
            errors.append(f"{where}: checked_at ohne source_url – jede Prüfung braucht eine Quelle")

    return errors, warnings


def export(data):
    """Wandelt die Quelldaten in das veröffentlichte Format um (schema_version 2)."""
    providers = {p["slug"]: p for p in data["providers"]}
    updated_at = dt.date.fromisoformat(data["updated_at"])
    tariffs = []
    for tariff in data["tariffs"]:
        provider = providers[tariff["provider"]]
        promotion = tariff.get("promotion")
        monthly = tariff["monthly_fee"]
        price = tariff["price_per_kwh"]
        ac = tariff.get("ac")
        entry = {
            "id": tariff["id"],
            "provider_id": provider["id"],
            "provider": provider["name"],
            "tariff": tariff["name"],
            # false: nicht mehr buchbar, gilt aber weiter für Bestandskunden.
            "bookable": tariff.get("bookable", True),
            "url": tariff.get("source_url") or provider.get("pricing_url"),
            "max_power_kw": tariff.get("max_power_kw"),
            "pricing_model": tariff["pricing_model"],
            # Während einer Aktion stehen in monthly/price die Aktionspreise, in normal_* die
            # regulären Preise. Anhand der Aktionsdaten lässt sich entscheiden, was gilt.
            "monthly": monthly,
            "normal_monthly": None,
            "price": price,
            "price_max": tariff.get("price_per_kwh_max"),
            "normal_price": None,
            "transaction_fee": tariff.get("transaction_fee"),
            "minimum_price": tariff["minimum_price"],
            "promotion": None,
            "footnote": tariff.get("note"),
            # AC-Laden: ac_available ist null, wenn dazu nichts bekannt ist. Ist AC möglich,
            # aber price_ac null, hängt der Preis von der Ladesäule ab (siehe ac_footnote).
            "ac_available": ac["available"] if ac else None,
            "price_ac": ac.get("price_per_kwh") if ac else None,
            "price_ac_max": ac.get("price_per_kwh_max") if ac else None,
            "normal_price_ac": None,
            "ac_minimum_price": bool(ac and ac.get("minimum_price")),
            "ac_footnote": ac.get("note") if ac else None,
        }
        if promotion:
            if promotion.get("monthly_fee") is not None:
                entry["monthly"], entry["normal_monthly"] = promotion["monthly_fee"], monthly
            if promotion.get("price_per_kwh") is not None:
                entry["price"], entry["normal_price"] = promotion["price_per_kwh"], price
            if promotion.get("price_per_kwh_ac") is not None:
                entry["price_ac"], entry["normal_price_ac"] = promotion["price_per_kwh_ac"], ac["price_per_kwh"]
            entry["promotion"] = {
                "name": promotion["name"],
                "valid_from": promotion.get("valid_from") or UNKNOWN_PROMOTION_START,
                "valid_until": promotion["valid_until"],
            }
        tariffs.append(entry)

    tariffs.sort(key=lambda t: (t["provider"].casefold(), t["tariff"].casefold(), t["max_power_kw"] or 0))
    return {
        "schema_version": SCHEMA_VERSION,
        "revision": int(updated_at.strftime("%Y%m%d")),
        "generated_at": f"{updated_at.isoformat()}T00:00:00Z",
        "data": tariffs,
    }


def main():
    check_only = "--check" in sys.argv[1:]
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    errors, warnings = validate(data, dt.date.today())

    for warning in warnings:
        print(f"Hinweis: {warning}")
    for error in errors:
        print(f"FEHLER: {error}")
    if errors:
        print(f"\n{len(errors)} Fehler – nichts erzeugt.")
        return 1

    output = json.dumps(export(data), ensure_ascii=False, indent=2) + "\n"
    if check_only:
        current = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
        if current != output:
            print("FEHLER: dist/tariffs-v2.json ist nicht aktuell. Bitte scripts/build.py ausführen.")
            return 1
        print(f"OK: {len(data['tariffs'])} Tarife, {len(warnings)} Hinweise.")
        return 0

    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(output, encoding="utf-8")
    print(f"Geschrieben: {OUTPUT.relative_to(ROOT)} ({len(data['tariffs'])} Tarife, {len(warnings)} Hinweise)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
