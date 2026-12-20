#!/usr/bin/env python3
"""Trägt eine Prüfung aus einem Issue „Prüfung: Preise stimmen“ ein.

Der heute geltende Preisabschnitt des Tarifs und alle angekündigten (die die Prüfseite mit
anzeigt) bekommen checked_by "human", checked_at = heute und die angegebene Quelle. Danach wird dist/ neu erzeugt. Aufgerufen vom Workflow
„Prüfung eintragen“, der vorher sicherstellt, dass die Meldung vom Eigentümer stammt.

Eingabe: Text des Issues in der Umgebungsvariable ISSUE_BODY.
"""

import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

NO_RESPONSE = "_No response_"


def fields(body):
    """Felder eines Issue-Formulars: Überschrift „### Label“, darunter der Wert."""
    result = {}
    for block in re.split(r"^### ", body, flags=re.MULTILINE)[1:]:
        label, _, value = block.partition("\n")
        value = value.strip()
        result[label.strip()] = "" if value == NO_RESPONSE else value
    return result


def fail(message):
    print(f"FEHLER: {message}")
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as file:
            file.write(f"message={message}\n")
    sys.exit(1)


def main():
    form = fields(os.environ.get("ISSUE_BODY", ""))
    tariff_id = form.get("Tarif-ID", "").strip()
    source = form.get("Offizielle Quelle (Link)", "").strip()

    data = json.loads(build.SOURCE.read_text(encoding="utf-8"))
    tariff = next((t for t in data["tariffs"] if t["id"] == tariff_id), None)
    if tariff is None:
        fail(f"Kein Tarif mit der ID {tariff_id!r}.")
    if not source.startswith("https://"):
        fail("Die Quelle muss eine https-Adresse sein.")

    today = dt.date.today()
    current = build.current_period(tariff["prices"], today)
    for period in tariff["prices"]:
        announced = period.get("valid_from") and dt.date.fromisoformat(period["valid_from"]) > today
        if period is current or announced:
            period["source_url"] = source
            period["checked_at"] = today.isoformat()
            period["checked_by"] = "human"
    data["updated_at"] = today.isoformat()

    errors, _ = build.validate(data, today)
    if errors:
        fail("Die Liste wäre ungültig: " + "; ".join(errors))

    build.SOURCE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    build.OUTPUT.write_text(json.dumps(build.export(data), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    name = f"{tariff['provider']} / {tariff['name']}"
    message = f"Eingetragen: {name} am {today.isoformat()} von einem Menschen geprüft."
    print(message)
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as file:
            file.write(f"message={message}\n")
            file.write(f"source={source}\n")


if __name__ == "__main__":
    main()
