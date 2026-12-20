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
https://ev-tariffs.moritzclauss.de/tariffs-v3.json
```

Die Datei unterstützt `ETag` bzw. `If-None-Match`. Bitte nicht öfter als einmal pro Stunde
abrufen, die Liste ändert sich selten.

Lesbar als Webseite, mit heutigen Preisen, angekündigten Änderungen, Quelle und Prüfstand:
[ev-tariffs.moritzclauss.de](https://ev-tariffs.moritzclauss.de/). Oben stehen die Tarife,
die als Nächstes geprüft werden sollten.

### Aufbau

| Pfad | Inhalt |
|---|---|
| `data/tariffs.json` | **Die Liste.** Nur diese Datei wird von Hand bzw. per Pull Request geändert. |
| `dist/tariffs-v3.json` | Daraus erzeugt und veröffentlicht. Nicht von Hand ändern. |
| `dist/index.html` | Webseite der Liste. Liest `tariffs-v3.json` im Browser; kein eigener Datenstand. |
| `scripts/build.py` | Prüft die Liste und erzeugt `dist/tariffs-v3.json`. |
| `scripts/apply_check.py` | Trägt eine gemeldete Prüfung ein (siehe „Prüfen“). |
| `.github/ISSUE_TEMPLATE/` | Formulare für Änderungsvorschläge und Prüfungen. |
| `.github/workflows/` | Prüft jede Änderung, veröffentlicht `dist/` nach jeder Änderung auf `main` und trägt Prüfungen ein. |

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
| `max_power_kw` | Der Tarif begrenzt die Ladeleistung auf diesen Wert (z. B. `50`), sonst `null`. Kostet nur die langsamere Säule weniger, gehört das in `dc_low_power`. |
| `pricing_model` | Derzeit immer `simple_kwh_v1` (Grundgebühr + Preis pro kWh). |
| `prices` | Preisabschnitte, aufsteigend nach `valid_from` (siehe unten). Mindestens einer. |
| `promotion` | Zeitlich begrenzte Aktion mit `name`, `valid_from` (oder `null`), `valid_until` und den Aktionspreisen `monthly_fee` / `price_per_kwh` / `price_per_kwh_ac` (fehlt oder `null` = unverändert). Sonst `null`. |
| `note` | Hinweis mit `text` und `target` (`tariff_name`, `price` oder `monthly`), sonst `null`. |
| `ended_at` | Optional. Letzter Tag, an dem der Tarif gilt – auch für Bestandskunden. Fehlt das Feld, läuft er. |
| `successor_id` | Optional. `id` des Tarifs, der diesen ablöst. |

**Preisabschnitte (`prices`)**

Jeder Abschnitt gilt ab `valid_from` bis zum Beginn des nächsten. Ändert ein Anbieter seine
Preise, kommt ein neuer Abschnitt hinzu; die bisherigen bleiben stehen. So entsteht ein
Preisverlauf, und Apps wissen, welcher Preis in welchem Monat galt.

| Feld | Bedeutung |
|---|---|
| `valid_from` | Erster Tag, ab dem die Preise gelten (JJJJ-MM-TT). Nur beim ersten Abschnitt darf `null` stehen: gilt seit unbekannt. Ein Datum in der Zukunft ist erlaubt, etwa für angekündigte Preise. |
| `new_contracts_only` | Optional, nicht beim ersten Abschnitt. `true`, wenn die neuen Preise nur für Verträge ab `valid_from` gelten und Bestandskunden die bisherigen behalten. |
| `monthly_fee` | Reguläre Grundgebühr pro Monat in €, `0` wenn keine. Bei einem Jahresabo der Monatsanteil von `yearly_fee`, auf Cent gerundet. |
| `yearly_fee` | Optional. Grundgebühr pro Jahr in € bei einem Jahresabo, sonst weglassen oder `null`. |
| `price_per_kwh` | Regulärer Preis pro kWh in € (DC). Bei einer Preisspanne der niedrigste Preis. |
| `price_per_kwh_max` | Höchster Preis bei einer Preisspanne (z. B. dynamische Preise), sonst `null`. Dann ist `minimum_price` `true`. |
| `transaction_fee` | Gebühr pro Ladevorgang in €, sonst `null`. |
| `minimum_price` | `true`, wenn der Preis ein „ab“-Preis ist und an der Säule höher sein kann. |
| `dc_low_power` | Optional. Günstigerer DC-Preis an langsameren Säulen: Objekt mit `max_power_kw` (Säulenleistung bis einschließlich) und `price_per_kwh`. `price_per_kwh` oben gilt dann an schnelleren Säulen. Sonst `null` oder weglassen. |
| `ac` | AC-Laden (Normalladen), `null` wenn dazu nichts bekannt ist. Objekt mit `available` (`false` = kein AC-Laden möglich), `price_per_kwh` (AC-Preis pro kWh in €, `null` wenn der Preis von der Ladesäule abhängt), `price_per_kwh_max` (höchster AC-Preis bei einer Spanne, sonst `null`), `minimum_price` („ab“-Preis wie oben) und `note` (Hinweis oder `null`). Ohne festen AC-Preis ist `note` Pflicht. |
| `source_url` | Offizielle Quelle, die die Preise dieses Abschnitts belegt. |
| `checked_at` | Datum der letzten Prüfung anhand von `source_url` (JJJJ-MM-TT). |
| `checked_by` | Wer den Abschnitt zuletzt erfasst oder geprüft hat: `"ai"` (per KI erfasst) oder `"human"` (von einem Menschen geprüft, nur mit `checked_at`). Apps zeigen das an. |

Oben in der Datei steht `updated_at`. Es wird bei jeder Änderung auf das aktuelle Datum
gesetzt und bestimmt die Revision der veröffentlichten Datei.

### Veröffentlichtes Format (`tariffs-v3.json`)

| Feld | Bedeutung |
|---|---|
| `schema_version` | Version des Formats, derzeit `3`. |
| `revision` | Stand der Liste als Zahl (JJJJMMTT). |
| `generated_at` | Zeitpunkt des Stands (ISO 8601). |
| `data[]` | Ein Eintrag pro Tarif mit `id`, `provider_id`, `provider`, `tariff`, `bookable`, `ended_at`, `successor_id`, `url`, `max_power_kw`, `pricing_model`, `footnote` (`text`, `target`), `promotion` und `prices`. |

`prices[]` enthält alle Preisabschnitte, aufsteigend nach `valid_from`, je mit `valid_from`
(`null` = seit unbekannt), `new_contracts_only`, `monthly`, `yearly` (Grundgebühr pro Jahr bei einem Jahresabo, `monthly` ist dann der Monatsanteil; sonst `null`), `price`, `price_max`,
`transaction_fee`, `minimum_price`, `price_low_power` und `low_power_max_kw` (günstigerer DC-Preis an Säulen bis zu dieser Leistung, sonst `null`) sowie für AC `ac_available`, `price_ac`, `price_ac_max`,
`ac_minimum_price` und `ac_footnote`, außerdem `source_url`, `checked_at` und `checked_by`
(siehe oben). Es gilt der letzte Abschnitt, dessen `valid_from`
erreicht ist. Die Datei enthält keinen „aktuellen“ Preis; Leser bestimmen ihn selbst, damit
angekündigte Preise ohne neue Veröffentlichung gültig werden.

`promotion` hat `name`, `valid_from`, `valid_until` und die Aktionspreise `monthly`, `price`
und `price_ac` (`null` = unverändert). Sie gelten nur zwischen `valid_from` und `valid_until`.

`price` gilt für DC (Schnellladen). AC-Angaben: `ac_available` ist `true`, `false` (kein
AC-Laden) oder `null` (unbekannt). Ist AC möglich, aber `price_ac` `null`, hängt der Preis
von der Ladesäule ab; `ac_footnote` erklärt das. `price_max` / `price_ac_max` sind bei einer
Preisspanne der höchste Preis, sonst `null`.

### Was in die Liste gehört

Die Liste bildet bewusst nur ab, was für alle Kunden eines Tarifs gleich ist. Sonderfälle
deckt die App ab: Wer einen abweichenden Vertrag hat, trägt dort eigene Preise ab einem Monat
ein. Gezahlte Ladevorgänge speichert die App ohnehin mit ihren tatsächlichen Kosten.

- **Ja:** der reguläre Preis, der im ganzen Netz des Anbieters gilt (Grundgebühr, DC, AC,
  Transaktionsgebühr, Mindestpreis).
- **Ja:** eine Preisänderung ab einem festen Tag, die für alle Kunden gilt – oder nur für
  Verträge ab diesem Tag (`new_contracts_only`).
- **Ja:** eine Aktion, die im ganzen Netz des Anbieters gilt, mit Beginn und Ende.
- **Nein:** Preise nur an einzelnen Standorten oder in fremden Netzen, Cashback, Guthaben,
  Prämien für Neukunden, Stichtage für ältere Verträge, die vom Tag der Änderung abweichen.
  Ist so etwas wichtig, reicht ein kurzer Satz in `note`.
- **Kein Hinweis zum eigenen Netz:** Alle Preise gelten im Netz des Anbieters, „kein AC“
  heißt kein AC im eigenen Netz. Das wird nicht bei einzelnen Tarifen erklärt.
- **Keine Nachrecherche:** Änderungen werden eingetragen, sobald sie angekündigt sind. Frühere
  Preise werden nur nachgetragen, wenn eine offizielle Quelle sie mit Datum nennt.
- **Im Zweifel nicht eintragen.** Ein fehlender Abschnitt ist besser als ein geratener.

### Regeln

1. **Jede Preisänderung braucht eine offizielle Quelle.** `checked_at` darf nur gesetzt
   werden, wenn `source_url` auf die Preisseite oder das Preisblatt des Anbieters zeigt und
   der Preis dort tatsächlich steht.
2. **Ehrlich angeben, wer geprüft hat.** Ändert oder recherchiert eine KI einen Abschnitt,
   steht `checked_by` auf `"ai"`. Erst wenn ein Mensch den Preis selbst auf der offiziellen
   Seite nachgesehen hat, wird es `"human"` – mit dem Datum in `checked_at`.
3. **IDs nie ändern oder wiederverwenden.** Ein umbenannter Tarif behält seine ID. Ein
   nicht mehr buchbarer Tarif, der für Bestandskunden weiter gilt, bekommt `bookable: false`.
4. **Nichts löschen.** Endet ein Tarif ganz, bekommt er `ended_at` (und, falls es ihn gibt,
   `successor_id`) und bleibt in der Liste. Seine ID wird nicht neu vergeben.
5. **Preisänderung = neuer Abschnitt.** Ändert der Anbieter Preise, kommt ein neuer Abschnitt
   mit `valid_from` (Tag, ab dem die Preise gelten) und Quelle hinzu. Bisherige Abschnitte
   bleiben unverändert.
6. **Fehlerkorrektur = Abschnitt berichtigen.** War ein Wert falsch, wird er im betroffenen
   Abschnitt korrigiert, ohne neuen Abschnitt.
7. **Reguläre Preise in `prices`, Aktionspreise nur in `promotion`.** Abgelaufene Aktionen
   entfernen.
8. **Nach jeder Änderung** `updated_at` setzen und `python3 scripts/build.py` ausführen.

### Änderung vorschlagen

Über **Issues → Neues Issue → „Tarifänderung melden“**. Bitte immer einen Link zur
offiziellen Preisseite angeben, sonst kann die Änderung nicht übernommen werden.

Beiträge werden unter derselben Lizenz wie die Daten eingebracht (CC BY 4.0, siehe unten).

### Prüfen

Regelmäßiges Abgleichen mit den Preisseiten der Anbieter, direkt im Browser:

1. Bei GitHub als Eigentümer des Repositorys anmelden.
2. Die Webseite mit `?pruefen` öffnen: <https://ev-tariffs.moritzclauss.de/?pruefen>.
   „Zu prüfen“ ist dann aufgeklappt, älteste Prüfung zuerst.
3. Preise mit der offiziellen Seite vergleichen (Link „Quelle“).
4. **Stimmt:** öffnet ein vorausgefülltes Issue. Quelle kontrollieren – es muss die offizielle
   Preisseite sein, auf der die Preise stehen – und absenden. Der Workflow „Prüfung eintragen“
   setzt beim heutigen und bei angekündigten Preisabschnitten `checked_by` auf `human`, `checked_at` auf heute und die
   Quelle, veröffentlicht die Liste und schließt das Issue.
5. **Weicht ab:** öffnet ein Issue „Abweichung“. Das wird von Hand übernommen.
6. **Quelle falsch eingetragen?** Das Issue bearbeiten und den Link korrigieren; der Workflow trägt die neue Quelle ein.

Automatisch eingetragen werden nur Issues des Repository-Eigentümers. Meldungen anderer
bleiben normale Issues und werden von Hand geprüft. `?pruefen` blendet nur die Knöpfe ein und
ist kein Schutz.

### Lokal prüfen

```bash
python3 scripts/build.py          # prüfen und dist/ neu erzeugen
python3 scripts/build.py --check  # nur prüfen (so läuft es auch automatisch auf GitHub)
```

Benötigt nur Python 3, keine weiteren Pakete. Hinweise (z. B. „noch nicht geprüft“) sind
keine Fehler, sie zeigen offene Arbeit.

### Stand

Die Liste beruht auf einer älteren Übersicht und wurde per KI recherchiert. Noch kein Tarif
ist von einem Menschen anhand einer offiziellen Quelle geprüft. Das ist die erste Aufgabe;
die Webseite zeigt, wo es noch fehlt.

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
https://ev-tariffs.moritzclauss.de/tariffs-v3.json
```

The file supports `ETag` / `If-None-Match`. Please fetch it no more than once an hour; the
list changes rarely.

Readable as a web page with today's prices, announced changes, source and review status:
[ev-tariffs.moritzclauss.de](https://ev-tariffs.moritzclauss.de/). Tariffs that should be
reviewed next are listed at the top.

### Structure

| Path | Content |
|---|---|
| `data/tariffs.json` | **The list.** The only file edited by hand or via pull request. |
| `dist/tariffs-v3.json` | Generated from it and published. Do not edit by hand. |
| `dist/index.html` | Web page of the list. Reads `tariffs-v3.json` in the browser; holds no data of its own. |
| `scripts/build.py` | Validates the list and generates `dist/tariffs-v3.json`. |
| `scripts/apply_check.py` | Records a reported review (see “Reviewing”). |
| `.github/ISSUE_TEMPLATE/` | Forms for suggesting changes and reporting reviews. |
| `.github/workflows/` | Validates every change and publishes `dist/` after every change on `main`, and records reviews. |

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
| `max_power_kw` | The tariff limits charging power to this value (e.g. `50`), otherwise `null`. If only slower chargers cost less, use `dc_low_power`. |
| `pricing_model` | Currently always `simple_kwh_v1` (monthly fee + price per kWh). |
| `prices` | Price periods in ascending order of `valid_from` (see below). At least one. |
| `promotion` | Limited-time offer with `name`, `valid_from` (or `null`), `valid_until` and the promotional prices `monthly_fee` / `price_per_kwh` / `price_per_kwh_ac` (missing or `null` = unchanged). Otherwise `null`. |
| `note` | Note with `text` and `target` (`tariff_name`, `price` or `monthly`), otherwise `null`. |
| `ended_at` | Optional. Last day the tariff applies, also for existing customers. If missing, it is running. |
| `successor_id` | Optional. `id` of the tariff that replaces this one. |

**Price periods (`prices`)**

Each period applies from `valid_from` until the next one starts. When a provider changes its
prices, a new period is added and earlier ones stay. This builds a price history, so apps know
which price applied in which month.

| Field | Meaning |
|---|---|
| `valid_from` | First day the prices apply (YYYY-MM-DD). Only the first period may be `null`: applies since an unknown date. A future date is allowed, e.g. for announced prices. |
| `new_contracts_only` | Optional, not on the first period. `true` if the new prices apply only to contracts from `valid_from` on and existing customers keep the previous ones. |
| `monthly_fee` | Regular monthly fee in €, `0` if none. For an annual plan, the monthly share of `yearly_fee`, rounded to the cent. |
| `yearly_fee` | Optional. Fee per year in € for an annual plan, otherwise omitted or `null`. |
| `price_per_kwh` | Regular price per kWh in € (DC). For a price range, the lowest price. |
| `price_per_kwh_max` | Highest price of a price range (e.g. dynamic pricing), otherwise `null`. `minimum_price` is then `true`. |
| `transaction_fee` | Fee per charging session in €, otherwise `null`. |
| `minimum_price` | `true` if the price is a “from” price and can be higher at the charger. |
| `dc_low_power` | Optional. Cheaper DC price at slower chargers: object with `max_power_kw` (charger power up to and including) and `price_per_kwh`. The `price_per_kwh` above then applies at faster chargers. Otherwise `null` or omitted. |
| `ac` | AC (normal) charging, `null` if unknown. Object with `available` (`false` = no AC charging), `price_per_kwh` (AC price per kWh in €, `null` if the price depends on the charger), `price_per_kwh_max` (highest AC price of a range, otherwise `null`), `minimum_price` (“from” price as above) and `note` (note or `null`). Without a fixed AC price, `note` is required. |
| `source_url` | Official source that confirms the prices of this period. |
| `checked_at` | Date of the last check against `source_url` (YYYY-MM-DD). |
| `checked_by` | Who last entered or checked the period: `"ai"` (researched by AI) or `"human"` (checked by a person, only with `checked_at`). Apps show this. |

`updated_at` at the top of the file is set to the current date with every change and
determines the revision of the published file.

### Published format (`tariffs-v3.json`)

| Field | Meaning |
|---|---|
| `schema_version` | Format version, currently `3`. |
| `revision` | Version of the list as a number (YYYYMMDD). |
| `generated_at` | Timestamp of the version (ISO 8601). |
| `data[]` | One entry per tariff with `id`, `provider_id`, `provider`, `tariff`, `bookable`, `ended_at`, `successor_id`, `url`, `max_power_kw`, `pricing_model`, `footnote` (`text`, `target`), `promotion` and `prices`. |

`prices[]` holds all price periods in ascending order of `valid_from`, each with `valid_from`
(`null` = since an unknown date), `new_contracts_only`, `monthly`, `yearly` (fee per year for an annual plan, `monthly` is then the monthly share; otherwise `null`), `price`, `price_max`,
`transaction_fee`, `minimum_price`, `price_low_power` and `low_power_max_kw` (cheaper DC price at chargers up to that power, otherwise `null`) and, for AC, `ac_available`, `price_ac`, `price_ac_max`,
`ac_minimum_price` and `ac_footnote`, plus `source_url`, `checked_at` and `checked_by` (see
above). The last period whose `valid_from` has been reached
applies. The file holds no “current” price; readers determine it themselves, so announced
prices take effect without a new release.

`promotion` has `name`, `valid_from`, `valid_until` and the promotional prices `monthly`,
`price` and `price_ac` (`null` = unchanged). They apply only between `valid_from` and
`valid_until`.

`price` is the DC (fast charging) price. AC fields: `ac_available` is `true`, `false` (no AC
charging) or `null` (unknown). If AC is possible but `price_ac` is `null`, the price depends on
the charger; `ac_footnote` explains this. `price_max` / `price_ac_max` hold the highest price
of a price range, otherwise `null`.

### What belongs in the list

The list deliberately covers only what is the same for all customers of a tariff. The app
handles special cases: anyone with a different contract enters their own prices from a
month there. The app stores charging sessions with their actual cost anyway.

- **Yes:** the regular price that applies across the provider's whole network (monthly fee,
  DC, AC, transaction fee, minimum price).
- **Yes:** a price change from a fixed day that applies to all customers – or only to
  contracts from that day (`new_contracts_only`).
- **Yes:** a promotion that applies across the provider's whole network, with start and end.
- **No:** prices only at individual sites or in other networks, cashback, credit, bonuses for
  new customers, cut-off dates for older contracts that differ from the day of the change.
  If such a rule matters, a short sentence in `note` is enough.
- **No note about the own network:** all prices apply in the provider's network, and “no AC”
  means no AC in the own network. This is not explained for individual tariffs.
- **No back-filling research:** changes are added once they are announced. Earlier prices are
  only added if an official source names them with a date.
- **When in doubt, leave it out.** A missing period is better than a guessed one.

### Rules

1. **Every price change needs an official source.** Only set `checked_at` if `source_url`
   points to the provider's pricing page or price sheet and the price actually appears there.
2. **Say honestly who checked.** If an AI changes or researches a period, `checked_by` is
   `"ai"`. Only when a person has looked up the price on the official page themselves does it
   become `"human"` – with the date in `checked_at`.
3. **Never change or reuse IDs.** A renamed tariff keeps its ID. A tariff that can no longer
   be booked but still applies to existing customers gets `bookable: false`.
4. **Delete nothing.** When a tariff ends completely, it gets `ended_at` (and `successor_id`,
   if there is one) and stays in the list. Its ID is never reassigned.
5. **Price change = new period.** When a provider changes prices, add a new period with
   `valid_from` (the day the prices apply) and a source. Earlier periods stay unchanged.
6. **Correction = fix the period.** If a value was wrong, correct it in the affected period
   without adding a new one.
7. **Regular prices go in `prices`, promotional prices only in `promotion`.** Remove expired
   promotions.
8. **After every change**, set `updated_at` and run `python3 scripts/build.py`.

### Suggesting a change

Use **Issues → New issue → “Tarifänderung melden”** (report a tariff change). Always include
a link to the provider's official pricing page, otherwise the change cannot be accepted.

Contributions are made under the same license as the data (CC BY 4.0, see below).

### Reviewing

Regular comparison with the providers' pricing pages, right in the browser:

1. Sign in to GitHub as the owner of the repository.
2. Open the web page with `?pruefen`: <https://ev-tariffs.moritzclauss.de/?pruefen>.
   “Zu prüfen” (to review) is then expanded, oldest review first.
3. Compare the prices with the official page (link “Quelle”).
4. **Stimmt** (correct): opens a prefilled issue. Check the source – it must be the official
   pricing page showing the prices – and submit. The workflow “Prüfung eintragen” sets
   `checked_by` to `human`, `checked_at` to today and the source on the current and any announced price periods,
   publishes the list and closes the issue.
5. **Weicht ab** (differs): opens an issue “Abweichung”, which is handled by hand.
6. **Wrong source?** Edit the issue and correct the link; the workflow records the new source.

Only issues opened by the repository owner are recorded automatically. Reports by others stay
ordinary issues and are reviewed by hand. `?pruefen` only shows the buttons and is not a
safeguard.

### Validating locally

```bash
python3 scripts/build.py          # validate and regenerate dist/
python3 scripts/build.py --check  # validate only (this also runs automatically on GitHub)
```

Requires only Python 3, no additional packages. Notices (e.g. “not yet checked”) are not
errors; they show open work.

### Status

The list is based on an older overview and was researched by AI. No tariff has been checked
by a person against an official source yet. That is the first task; the web page shows where
checks are missing.

### License

The data in `data/` and `dist/` is licensed under
[Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/).
You may share and adapt it, including commercially, as long as you give credit, for example:

> Ladetarife Deutschland (github.com/scriptor-ger/ev-charging-tariffs-de), CC BY 4.0

The full license text is in [`LICENSE`](LICENSE). The scripts and GitHub configuration
files are not covered by this license.
