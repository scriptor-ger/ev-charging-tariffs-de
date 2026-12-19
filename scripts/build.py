#!/usr/bin/env python3
"""Prüft data/tariffs.json und erzeugt die veröffentlichte Datei dist/tariffs-v3.json.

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
OUTPUT = ROOT / "dist" / "tariffs-v3.json"

SCHEMA_VERSION = 3  # Version des veröffentlichten Formats, siehe README
STALE_AFTER_DAYS = 30
# Wer einen Preisabschnitt zuletzt erfasst oder geprüft hat. Apps zeigen das an.
CHECKED_BY = ("ai", "human")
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


def current_period(prices, today):
    """Der Preisabschnitt, der heute gilt: der letzte, der begonnen hat. Beginnen alle erst
    künftig, der erste."""
    current = prices[0]
    for period in prices:
        start = period.get("valid_from")
        if start is None or dt.date.fromisoformat(start) <= today:
            current = period
    return current


def check_prices(period, where, errors):
    """Ein Preisabschnitt: Grundgebühr, Preis pro kWh (DC), Gebühr pro Ladevorgang und AC."""
    check_money(period.get("monthly_fee"), f"{where}.monthly_fee", errors, maximum=1000)
    # Jahresabo: Grundgebühr pro Jahr. monthly_fee ist dann der auf den Monat umgerechnete Wert,
    # damit Leser ohne yearly_fee weiter richtig vergleichen.
    yearly_fee = period.get("yearly_fee")
    if yearly_fee is not None:
        check_money(yearly_fee, f"{where}.yearly_fee", errors, maximum=10000)
        monthly = period.get("monthly_fee")
        if isinstance(yearly_fee, (int, float)) and isinstance(monthly, (int, float)) \
                and abs(round(yearly_fee / 12, 2) - monthly) > 0.001:
            errors.append(f"{where}.monthly_fee: bei yearly_fee {yearly_fee} muss sie {round(yearly_fee / 12, 2)} sein")
    check_money(period.get("price_per_kwh"), f"{where}.price_per_kwh", errors, maximum=10)
    check_range(period, where, errors)
    check_money(period.get("transaction_fee"), f"{where}.transaction_fee", errors, maximum=100, allow_none=True)
    if not isinstance(period.get("minimum_price"), bool):
        errors.append(f"{where}.minimum_price: true oder false erwartet")

    # Günstigerer DC-Preis an langsameren Säulen, z. B. bis 50 kW. price_per_kwh gilt darüber.
    low_power = period.get("dc_low_power")
    if low_power is not None:
        if not isinstance(low_power, dict):
            errors.append(f"{where}.dc_low_power: Objekt mit max_power_kw und price_per_kwh oder null erwartet")
        else:
            max_power = low_power.get("max_power_kw")
            if isinstance(max_power, bool) or not isinstance(max_power, (int, float)) or max_power <= 0:
                errors.append(f"{where}.dc_low_power.max_power_kw: positive Zahl erwartet")
            check_money(low_power.get("price_per_kwh"), f"{where}.dc_low_power.price_per_kwh", errors, maximum=10)
            if period.get("price_per_kwh_max") is not None:
                errors.append(f"{where}.dc_low_power: nicht zusammen mit einer Preisspanne")

    ac = period.get("ac")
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

    check_url(period.get("source_url"), f"{where}.source_url", errors)
    if period.get("checked_at") is not None and not period.get("source_url"):
        errors.append(f"{where}: checked_at ohne source_url – jede Prüfung braucht eine Quelle")
    checked_by = period.get("checked_by")
    if checked_by not in CHECKED_BY:
        errors.append(f"{where}.checked_by: \"ai\" oder \"human\" erwartet, gefunden: {checked_by!r}")
    elif checked_by == "human" and period.get("checked_at") is None:
        errors.append(f"{where}: checked_by human nur mit checked_at – wann hast du geprüft?")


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
        # Ein beendeter Tarif darf denselben Namen tragen wie sein Nachfolger.
        if tariff.get("ended_at") is not None:
            key = None
        if key is not None and key in names:
            errors.append(f"{where}: Tarif mit gleichem Namen und gleicher Leistungsgrenze doppelt")
        names.add(key)

        if tariff.get("pricing_model") != "simple_kwh_v1":
            warnings.append(f"{where}: pricing_model {tariff.get('pricing_model')!r} ist kein einfaches Modell aus Grundgebühr und kWh-Preis")
        max_power = tariff.get("max_power_kw")
        if max_power is not None and (isinstance(max_power, bool) or not isinstance(max_power, (int, float)) or max_power <= 0):
            errors.append(f"{where}.max_power_kw: positive Zahl oder null erwartet")

        ended_at = parse_date(tariff.get("ended_at"), f"{where}.ended_at", errors)

        # Preisabschnitte: aufsteigend nach valid_from, nur der erste darf ohne Datum sein
        # („seit unbekannt“). Abschnitte werden nie gelöscht.
        prices = tariff.get("prices")
        current = None
        if not isinstance(prices, list) or not prices:
            errors.append(f"{where}.prices: Liste mit mindestens einem Preisabschnitt erwartet")
        else:
            previous_start = None
            starts_valid = True
            for position, period in enumerate(prices):
                period_where = f"{where}.prices[{position}]"
                if not isinstance(period, dict):
                    errors.append(f"{period_where}: Objekt erwartet")
                    starts_valid = False
                    continue
                start = parse_date(period.get("valid_from"), f"{period_where}.valid_from", errors)
                if start is None and period.get("valid_from") is not None:
                    starts_valid = False
                if start is None and position > 0:
                    errors.append(f"{period_where}.valid_from: nur der erste Abschnitt darf ohne Datum sein")
                    starts_valid = False
                if start is not None and previous_start is not None and start <= previous_start:
                    errors.append(f"{period_where}.valid_from: muss nach dem vorigen Abschnitt liegen")
                if start is not None and ended_at is not None and start > ended_at:
                    errors.append(f"{period_where}.valid_from: liegt nach ended_at")
                previous_start = start or previous_start
                if "new_contracts_only" in period:
                    if not isinstance(period["new_contracts_only"], bool):
                        errors.append(f"{period_where}.new_contracts_only: true oder false erwartet")
                    elif period["new_contracts_only"] and position == 0:
                        errors.append(f"{period_where}.new_contracts_only: nicht beim ersten Abschnitt")
                check_prices(period, period_where, errors)
            if starts_valid and all(isinstance(p, dict) for p in prices):
                current = current_period(prices, today)
            # Beendete Tarife müssen nicht mehr geprüft werden.
            has_ended = ended_at is not None and ended_at < today
            if current is not None and not has_ended:
                checked_at = parse_date(current.get("checked_at"), f"{where}.checked_at", errors)
                if checked_at is None:
                    warnings.append(f"{where}: noch nicht anhand einer offiziellen Quelle geprüft")
                elif (today - checked_at).days > STALE_AFTER_DAYS:
                    warnings.append(f"{where}: zuletzt am {checked_at.isoformat()} geprüft")
                if current.get("checked_by") != "human":
                    warnings.append(f"{where}: noch nicht von einem Menschen geprüft")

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
            current_prices = current or {}
            ac = current_prices.get("ac")
            if promotion.get("price_per_kwh") is not None and current_prices.get("price_per_kwh_max") is not None:
                errors.append(f"{where}.promotion.price_per_kwh: nicht zusammen mit einer Preisspanne")
            if promotion.get("price_per_kwh_ac") is not None and (ac or {}).get("price_per_kwh_max") is not None:
                errors.append(f"{where}.promotion.price_per_kwh_ac: nicht zusammen mit einer AC-Preisspanne")
            if promotion.get("price_per_kwh_ac") is not None and not (ac or {}).get("price_per_kwh"):
                errors.append(f"{where}.promotion.price_per_kwh_ac: nur mit regulärem AC-Preis (ac.price_per_kwh)")
            check_money(promotion.get("monthly_fee"), f"{where}.promotion.monthly_fee", errors, maximum=1000, allow_none=True)
            check_money(promotion.get("price_per_kwh"), f"{where}.promotion.price_per_kwh", errors, maximum=10, allow_none=True)
            check_money(promotion.get("price_per_kwh_ac"), f"{where}.promotion.price_per_kwh_ac", errors, maximum=10, allow_none=True)

    # Nachfolger müssen existieren; erst hier, wenn alle IDs bekannt sind.
    for index, tariff in enumerate(data.get("tariffs", [])):
        successor = tariff.get("successor_id")
        if successor is None:
            continue
        where = f"tariffs[{index}] ({tariff.get('provider', '?')} / {tariff.get('name', '?')})"
        try:
            successor = str(uuid.UUID(str(successor)))
        except ValueError:
            errors.append(f"{where}.successor_id: keine UUID")
            continue
        if successor not in ids or successor == tariff.get("id"):
            errors.append(f"{where}.successor_id: kein anderer Tarif der Liste")

    return errors, warnings


def export_period(period):
    ac = period.get("ac")
    return {
        "valid_from": period.get("valid_from"),
        # true: gilt nur für Verträge, die ab valid_from abgeschlossen werden.
        "new_contracts_only": period.get("new_contracts_only", False),
        "monthly": period["monthly_fee"],
        # Jahresabo: Grundgebühr pro Jahr, monthly ist dann der Monatsanteil. Sonst null.
        "yearly": period.get("yearly_fee"),
        "price": period["price_per_kwh"],
        "price_max": period.get("price_per_kwh_max"),
        "transaction_fee": period.get("transaction_fee"),
        "minimum_price": period["minimum_price"],
        # Günstigerer DC-Preis an Säulen bis low_power_max_kw; price gilt an schnelleren.
        "price_low_power": (period.get("dc_low_power") or {}).get("price_per_kwh"),
        "low_power_max_kw": (period.get("dc_low_power") or {}).get("max_power_kw"),
        # AC-Laden: ac_available ist null, wenn dazu nichts bekannt ist. Ist AC möglich,
        # aber price_ac null, hängt der Preis von der Ladesäule ab (siehe ac_footnote).
        "ac_available": ac["available"] if ac else None,
        "price_ac": ac.get("price_per_kwh") if ac else None,
        "price_ac_max": ac.get("price_per_kwh_max") if ac else None,
        "ac_minimum_price": bool(ac and ac.get("minimum_price")),
        "ac_footnote": ac.get("note") if ac else None,
        # Herkunft: offizielle Quelle, Tag der letzten Prüfung und wer sie gemacht hat
        # ("ai" = per KI recherchiert, "human" = von einem Menschen geprüft).
        "source_url": period.get("source_url"),
        "checked_at": period.get("checked_at"),
        "checked_by": period["checked_by"],
    }


def export(data):
    """Wandelt die Quelldaten in das veröffentlichte Format um (schema_version 3).

    Jeder Tarif trägt alle Preisabschnitte; welcher gilt, entscheiden die Leser anhand von
    valid_from. So hängt die Datei nicht vom Tag ab, an dem sie erzeugt wurde.
    """
    providers = {p["slug"]: p for p in data["providers"]}
    updated_at = dt.date.fromisoformat(data["updated_at"])
    tariffs = []
    for tariff in data["tariffs"]:
        provider = providers[tariff["provider"]]
        promotion = tariff.get("promotion")
        latest_source = next((p.get("source_url") for p in reversed(tariff["prices"]) if p.get("source_url")), None)
        entry = {
            "id": tariff["id"],
            "provider_id": provider["id"],
            "provider": provider["name"],
            "tariff": tariff["name"],
            # false: nicht mehr buchbar, gilt aber weiter für Bestandskunden.
            "bookable": tariff.get("bookable", True),
            # Letzter Monat des Tarifs; danach gilt er für niemanden mehr.
            "ended_at": tariff.get("ended_at"),
            "successor_id": tariff.get("successor_id"),
            # Offizielle Preisseite des Anbieters; ohne sie die zuletzt genannte Quelle.
            "url": provider.get("pricing_url") or latest_source,
            "max_power_kw": tariff.get("max_power_kw"),
            "pricing_model": tariff["pricing_model"],
            "footnote": tariff.get("note"),
            "promotion": None,
            "prices": [export_period(period) for period in tariff["prices"]],
        }
        if promotion:
            # Aktionspreise; null = unverändert gegenüber dem geltenden Preisabschnitt.
            entry["promotion"] = {
                "name": promotion["name"],
                "valid_from": promotion.get("valid_from") or UNKNOWN_PROMOTION_START,
                "valid_until": promotion["valid_until"],
                "monthly": promotion.get("monthly_fee"),
                "price": promotion.get("price_per_kwh"),
                "price_ac": promotion.get("price_per_kwh_ac"),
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
            print("FEHLER: dist/tariffs-v3.json ist nicht aktuell. Bitte scripts/build.py ausführen.")
            return 1
        print(f"OK: {len(data['tariffs'])} Tarife, {len(warnings)} Hinweise.")
        return 0

    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(output, encoding="utf-8")
    print(f"Geschrieben: {OUTPUT.relative_to(ROOT)} ({len(data['tariffs'])} Tarife, {len(warnings)} Hinweise)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
