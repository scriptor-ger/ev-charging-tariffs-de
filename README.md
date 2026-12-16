# Ladetarife Deutschland · EV charging tariffs Germany

[Deutsch](#deutsch) · [English](#english)

---

## Deutsch

Öffentliche, gemeinschaftlich gepflegte Liste von Ladetarifen für E-Autos in Deutschland
(Schnellladen, Ladekarten und Lade-Apps), frei nutzbar unter CC BY 4.0.

Alle Angaben ohne Gewähr. Maßgeblich sind immer die Preise des jeweiligen Anbieters.

### Abruf

Die aktuelle Liste wird nach jeder Änderung automatisch veröffentlicht:

```
https://ev-tariffs.moritzclauss.de/tariffs-v2.json
```

Die Datei unterstützt `ETag` bzw. `If-None-Match`. Bitte nicht öfter als einmal pro Stunde
abrufen, die Liste ändert sich selten.

### Aufbau

| Pfad | Inhalt |
|---|---|
| `data/tariffs.json` | **Die Liste.** Nur diese Datei wird von Hand bzw. per Pull Request geändert. |
| `dist/tariffs-v2.json` | Daraus erzeugt und veröffentlicht. Nicht von Hand ändern. |
| `scripts/build.py` | Prüft die Liste und erzeugt `dist/`. |
| `.github/ISSUE_TEMPLATE/` | Formular für Änderungsvorschläge. |
| `.github/workflows/` | Prüft jede Änderung und veröffentlicht `dist/` nach jeder Änderung auf `main`. |

### Felder in `data/tariffs.json`

**Anbieter (`providers`)**

| Feld | Bedeutung |
|---|---|
| `id` | Feste UUID. Nie ändern, Nutzer der Liste erkennen Anbieter daran wieder. |
| `slug` | Kurzname, z. B. `enbw`. Tarife verweisen darüber auf ihren Anbieter. |
| `name` | Anzeigename. |
| `pricing_url` | Offizielle Preisseite des Anbieters, sonst `null`. |
| `contact` | Wie der Anbieter Änderungen mitteilt (Feed, API, Mail), sonst `null`. |

**Tarife (`tariffs`)**

| Feld | Bedeutung |
|---|---|
| `id` | Feste UUID. Nie ändern, Nutzer der Liste erkennen Tarife daran wieder. Neue Tarife bekommen eine neue UUID. |
| `provider` | `slug` des Anbieters. |
| `name` | Tarifname ohne Leistungsgrenze. |
| `bookable` | Optional. `false`, wenn der Tarif nicht mehr buchbar ist, für Bestandskunden aber weiter gilt. Fehlt das Feld, ist der Tarif buchbar. |
| `max_power_kw` | Gilt nur bis zu dieser Ladeleistung (z. B. `50`), sonst `null`. |
| `pricing_model` | Derzeit immer `simple_kwh_v1` (Grundgebühr + Preis pro kWh). |
| `monthly_fee` | Reguläre Grundgebühr pro Monat in €, `0` wenn keine. |
| `price_per_kwh` | Regulärer Preis pro kWh in € (DC). Bei einer Preisspanne der niedrigste Preis. |
| `price_per_kwh_max` | Höchster Preis bei einer Preisspanne (z. B. dynamische Preise), sonst `null`. Dann ist `minimum_price` `true`. |
| `transaction_fee` | Gebühr pro Ladevorgang in €, sonst `null`. |
| `minimum_price` | `true`, wenn der Preis ein „ab“-Preis ist und an der Säule höher sein kann. |
| `ac` | AC-Laden (Normalladen), `null` wenn dazu nichts bekannt ist. Objekt mit `available` (`false` = kein AC-Laden möglich), `price_per_kwh` (AC-Preis pro kWh in €, `null` wenn der Preis von der Ladesäule abhängt), `price_per_kwh_max` (höchster AC-Preis bei einer Spanne, sonst `null`), `minimum_price` („ab“-Preis wie oben) und `note` (Hinweis oder `null`). Ohne festen AC-Preis ist `note` Pflicht. |
| `promotion` | Zeitlich begrenzte Aktion mit `name`, `valid_from` (oder `null`), `valid_until` und den Aktionspreisen `monthly_fee` / `price_per_kwh` / `price_per_kwh_ac` (fehlt oder `null` = unverändert). Sonst `null`. |
| `note` | Hinweis mit `text` und `target` (`tariff_name`, `price` oder `monthly`), sonst `null`. |
| `source_url` | Offizielle Quelle, die den Preis belegt. |
| `checked_at` | Datum der letzten Prüfung anhand von `source_url` (JJJJ-MM-TT). |

Oben in der Datei steht `updated_at`. Es wird bei jeder Änderung auf das aktuelle Datum
gesetzt und bestimmt die Revision der veröffentlichten Datei.

### Veröffentlichtes Format (`tariffs-v2.json`)

| Feld | Bedeutung |
|---|---|
| `schema_version` | Version des Formats, derzeit `2`. |
| `revision` | Stand der Liste als Zahl (JJJJMMTT). |
| `generated_at` | Zeitpunkt des Stands (ISO 8601). |
| `data[]` | Ein Eintrag pro Tarif mit `id`, `provider_id`, `provider`, `tariff`, `bookable`, `url`, `max_power_kw`, `pricing_model`, `monthly`, `normal_monthly`, `price`, `price_max`, `normal_price`, `transaction_fee`, `minimum_price`, `promotion` (`name`, `valid_from`, `valid_until`), `footnote` (`text`, `target`) sowie für AC `ac_available`, `price_ac`, `price_ac_max`, `normal_price_ac`, `ac_minimum_price` und `ac_footnote`. |

Läuft eine Aktion, stehen in `monthly` / `price` die Aktionspreise und in
`normal_monthly` / `normal_price` die regulären Preise. Ob die Aktion gerade gilt, ergibt
sich aus `valid_from` und `valid_until`. Für AC gilt dasselbe mit `price_ac` / `normal_price_ac`.

`price` gilt für DC (Schnellladen). AC-Angaben: `ac_available` ist `true`, `false` (kein
AC-Laden) oder `null` (unbekannt). Ist AC möglich, aber `price_ac` `null`, hängt der Preis
von der Ladesäule ab; `ac_footnote` erklärt das. `price_max` / `price_ac_max` sind bei einer
Preisspanne der höchste Preis, sonst `null`. Die AC-Felder sind neu und optional, ältere
Leser der Datei können sie ignorieren.

### Regeln

1. **Jede Preisänderung braucht eine offizielle Quelle.** `checked_at` darf nur gesetzt
   werden, wenn `source_url` auf die Preisseite oder das Preisblatt des Anbieters zeigt und
   der Preis dort tatsächlich steht.
2. **IDs nie ändern oder wiederverwenden.** Ein umbenannter Tarif behält seine ID. Ein
   nicht mehr buchbarer Tarif, der für Bestandskunden weiter gilt, bekommt `bookable: false`
   und bleibt in der Liste. Erst wenn er ganz endet, wird er gelöscht; seine ID wird nicht
   neu vergeben.
3. **Reguläre Preise in `monthly_fee` / `price_per_kwh`, Aktionspreise nur in
   `promotion`.** Abgelaufene Aktionen entfernen.
4. **Nach jeder Änderung** `updated_at` setzen und `python3 scripts/build.py` ausführen.

### Änderung vorschlagen

Über **Issues → Neues Issue → „Tarifänderung melden“**. Bitte immer einen Link zur
offiziellen Preisseite angeben, sonst kann die Änderung nicht übernommen werden.

Beiträge werden unter derselben Lizenz wie die Daten eingebracht (CC BY 4.0, siehe unten).

### Lokal prüfen

```bash
python3 scripts/build.py          # prüfen und dist/ neu erzeugen
python3 scripts/build.py --check  # nur prüfen (so läuft es auch automatisch auf GitHub)
```

Benötigt nur Python 3, keine weiteren Pakete. Hinweise (z. B. „noch nicht geprüft“) sind
keine Fehler, sie zeigen offene Arbeit.

### Stand

Die Liste beruht auf einer älteren Übersicht (Stand unbekannt, teilweise nicht mehr
aktuell). Noch kein Tarif ist anhand einer offiziellen Quelle geprüft. Das ist die erste
Aufgabe.

### Lizenz

Die Daten in `data/` und `dist/` stehen unter der Lizenz
[Creative Commons Namensnennung 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/deed.de).
Du darfst sie teilen und bearbeiten, auch kommerziell, solange du die Quelle nennst, zum
Beispiel:

> Ladetarife Deutschland (github.com/scriptor-ger/ev-charging-tariffs-de), CC BY 4.0

Der vollständige Lizenztext steht in [`LICENSE`](LICENSE). Die Skripte und
GitHub-Konfigurationsdateien sind von dieser Lizenz nicht erfasst.

---

## English

A public, community-maintained list of EV charging tariffs in Germany (fast charging,
charging cards and charging apps), free to use under CC BY 4.0.

All information without guarantee. The provider's own prices always prevail.

### Access

The current list is published automatically after every change:

```
https://ev-tariffs.moritzclauss.de/tariffs-v2.json
```

The file supports `ETag` / `If-None-Match`. Please fetch it no more than once an hour; the
list changes rarely.

### Structure

| Path | Content |
|---|---|
| `data/tariffs.json` | **The list.** The only file edited by hand or via pull request. |
| `dist/tariffs-v2.json` | Generated from it and published. Do not edit by hand. |
| `scripts/build.py` | Validates the list and generates `dist/`. |
| `.github/ISSUE_TEMPLATE/` | Form for suggesting changes. |
| `.github/workflows/` | Validates every change and publishes `dist/` after every change on `main`. |

### Fields in `data/tariffs.json`

**Providers (`providers`)**

| Field | Meaning |
|---|---|
| `id` | Fixed UUID. Never change it; users of the list rely on it to recognise providers. |
| `slug` | Short name, e.g. `enbw`. Tariffs refer to their provider by it. |
| `name` | Display name. |
| `pricing_url` | The provider's official pricing page, otherwise `null`. |
| `contact` | How the provider announces changes (feed, API, email), otherwise `null`. |

**Tariffs (`tariffs`)**

| Field | Meaning |
|---|---|
| `id` | Fixed UUID. Never change it; users of the list rely on it to recognise tariffs. New tariffs get a new UUID. |
| `provider` | The provider's `slug`. |
| `name` | Tariff name without the power limit. |
| `bookable` | Optional. `false` if the tariff can no longer be booked but still applies to existing customers. If missing, the tariff is bookable. |
| `max_power_kw` | Applies only up to this charging power (e.g. `50`), otherwise `null`. |
| `pricing_model` | Currently always `simple_kwh_v1` (monthly fee + price per kWh). |
| `monthly_fee` | Regular monthly fee in €, `0` if none. |
| `price_per_kwh` | Regular price per kWh in € (DC). For a price range, the lowest price. |
| `price_per_kwh_max` | Highest price of a price range (e.g. dynamic pricing), otherwise `null`. `minimum_price` is then `true`. |
| `transaction_fee` | Fee per charging session in €, otherwise `null`. |
| `minimum_price` | `true` if the price is a “from” price and can be higher at the charger. |
| `ac` | AC (normal) charging, `null` if unknown. Object with `available` (`false` = no AC charging), `price_per_kwh` (AC price per kWh in €, `null` if the price depends on the charger), `price_per_kwh_max` (highest AC price of a range, otherwise `null`), `minimum_price` (“from” price as above) and `note` (note or `null`). Without a fixed AC price, `note` is required. |
| `promotion` | Limited-time offer with `name`, `valid_from` (or `null`), `valid_until` and the promotional prices `monthly_fee` / `price_per_kwh` / `price_per_kwh_ac` (missing or `null` = unchanged). Otherwise `null`. |
| `note` | Note with `text` and `target` (`tariff_name`, `price` or `monthly`), otherwise `null`. |
| `source_url` | Official source that confirms the price. |
| `checked_at` | Date of the last check against `source_url` (YYYY-MM-DD). |

`updated_at` at the top of the file is set to the current date with every change and
determines the revision of the published file.

### Published format (`tariffs-v2.json`)

| Field | Meaning |
|---|---|
| `schema_version` | Format version, currently `2`. |
| `revision` | Version of the list as a number (YYYYMMDD). |
| `generated_at` | Timestamp of the version (ISO 8601). |
| `data[]` | One entry per tariff with `id`, `provider_id`, `provider`, `tariff`, `bookable`, `url`, `max_power_kw`, `pricing_model`, `monthly`, `normal_monthly`, `price`, `price_max`, `normal_price`, `transaction_fee`, `minimum_price`, `promotion` (`name`, `valid_from`, `valid_until`), `footnote` (`text`, `target`) and, for AC, `ac_available`, `price_ac`, `price_ac_max`, `normal_price_ac`, `ac_minimum_price` and `ac_footnote`. |

During a promotion, `monthly` / `price` hold the promotional prices and `normal_monthly` /
`normal_price` the regular ones. Whether the promotion currently applies follows from
`valid_from` and `valid_until`. The same applies to AC with `price_ac` / `normal_price_ac`.

`price` is the DC (fast charging) price. AC fields: `ac_available` is `true`, `false` (no AC
charging) or `null` (unknown). If AC is possible but `price_ac` is `null`, the price depends on
the charger; `ac_footnote` explains this. `price_max` / `price_ac_max` hold the highest price
of a price range, otherwise `null`. The AC fields are new and optional; older readers of
the file can ignore them.

### Rules

1. **Every price change needs an official source.** Only set `checked_at` if `source_url`
   points to the provider's pricing page or price sheet and the price actually appears there.
2. **Never change or reuse IDs.** A renamed tariff keeps its ID. A tariff that can no longer
   be booked but still applies to existing customers gets `bookable: false` and stays in the
   list. Only once it ends completely is it removed; its ID is never reassigned.
3. **Regular prices go in `monthly_fee` / `price_per_kwh`, promotional prices only in
   `promotion`.** Remove expired promotions.
4. **After every change**, set `updated_at` and run `python3 scripts/build.py`.

### Suggesting a change

Use **Issues → New issue → “Tarifänderung melden”** (report a tariff change). Always include
a link to the provider's official pricing page, otherwise the change cannot be accepted.

Contributions are made under the same license as the data (CC BY 4.0, see below).

### Validating locally

```bash
python3 scripts/build.py          # validate and regenerate dist/
python3 scripts/build.py --check  # validate only (this also runs automatically on GitHub)
```

Requires only Python 3, no additional packages. Notices (e.g. “not yet checked”) are not
errors; they show open work.

### Status

The list is based on an older overview (date unknown, partly outdated). No tariff has been
checked against an official source yet. That is the first task.

### License

The data in `data/` and `dist/` is licensed under
[Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/).
You may share and adapt it, including commercially, as long as you give credit, for example:

> Ladetarife Deutschland (github.com/scriptor-ger/ev-charging-tariffs-de), CC BY 4.0

The full license text is in [`LICENSE`](LICENSE). The scripts and GitHub configuration
files are not covered by this license.
