# KI-Assistent für Materialbestellungen

**Deutsch** | [English](#ai-assistant-for-material-orders)

Ein Python-Prototyp, der unstrukturierte Bestellnachrichten aus mehreren Studios in eine geprüfte, zusammengefasste Bestellliste umwandelt. Ein **Sprachmodell** versteht die Freitexte, **Python-Code** prüft und berechnet. Bei unvollständigen Angaben rät das System nicht, sondern entwirft eine Rückfrage.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Groq](https://img.shields.io/badge/LLM-Groq-orange)
![Pydantic](https://img.shields.io/badge/Validation-Pydantic%202-E92063)
![pytest](https://img.shields.io/badge/Tests-pytest-0A9EDC?logo=pytest&logoColor=white)

> Das Projekt entstand als praxisnahe Aufgabe im Rahmen einer Bewerbung bei WAXCAT. Die Nachrichten im Repository sind Beispieldaten.

## Inhaltsverzeichnis

1. [Das Problem](#das-problem)
2. [Funktionen](#funktionen)
3. [Technologien](#technologien)
4. [Architektur](#architektur)
5. [Validierungsregeln](#validierungsregeln)
6. [Projektstruktur](#projektstruktur)
7. [Installation](#installation)
8. [Ausführung](#ausführung)
9. [Beispiel](#beispiel)
10. [Tests](#tests)
11. [Designentscheidungen](#designentscheidungen)
12. [Aufgabe 2: Auswertung von Kundenfeedback](#aufgabe-2-auswertung-von-kundenfeedback)
13. [Grenzen und nächste Schritte](#grenzen-und-nächste-schritte)

## Das Problem

Studios bestellen Material oft per Chat oder E-Mail:

```text
Innenstadt – „Bitte 3 Packungen Nitrilhandschuhe M und 2 Rollen Tape bestellen.“
Eimsbüttel – „Wir brauchen 2 Packungen Nitrilhandschuhe M und noch Kochsalzlösung.“
Wandsbek – „Bitte 1 Rolle Tape und 2 Flaschen Kochsalzlösung bestellen.“
```

Diese Nachrichten von Hand zusammenzurechnen kostet Zeit und führt zu Fehlern. Im Beispiel fehlt außerdem die Menge der Kochsalzlösung für Eimsbüttel.

## Funktionen

- Erkennt Studio, Artikel, Menge und Einheit in deutschen Freitexten
- Vereinheitlicht Schreibweisen, zum Beispiel `Rollen` zu `Rolle` oder `NaCl` zu `Kochsalzlösung`
- Prüft jede Position gegen einen festen Katalog
- Summiert vollständige Bestellungen über alle Studios
- Trennt unklare Positionen ab und liefert einen Entwurf für die Rückfrage
- Gibt eine Tabelle für Menschen und JSON für andere Systeme aus

## Technologien

| Technologie | Aufgabe |
|---|---|
| Python 3.10+ | Programmiersprache |
| Groq API mit `qwen/qwen3.8-27b` | Extraktion der Daten aus Freitext |
| Pydantic 2 | Datenmodelle, JSON-Schema und Validierung |
| python-dotenv | Lädt den API-Schlüssel aus `.env` |
| pytest | Automatisierter Test der Geschäftslogik |
| setuptools | Paketierung über `pyproject.toml` |

## Architektur

```mermaid
flowchart LR
    messages([Studio-Nachrichten]) --> extractor["extractor.py<br/>LLM über Groq"]
    extractor -->|JSON| models["models.py<br/>Validierung mit Pydantic"]
    models --> processor["processor.py<br/>Aggregation in Python"]
    processor -->|vollständig| orders[Gesamtbestellung]
    processor -->|unvollständig oder ungültig| questions[Offene Rückfragen]
    orders --> output["main.py<br/>Tabelle und JSON"]
    questions --> output
    output --> team([Prüfung durch das Team])
```

### Aufgabenteilung zwischen KI und Code

| Schicht | Aufgabe | Begründung |
|---|---|---|
| Sprachmodell | Freitext verstehen und in JSON umwandeln | Sprache ist vielfältig und schwer mit festen Regeln zu erfassen |
| Pydantic-Modelle | Werte normalisieren und prüfen | Das Ergebnis des Sprachmodells wird nicht ungeprüft übernommen |
| Python-Logik | Gruppieren und addieren | Berechnungen müssen exakt und nachvollziehbar sein |
| Team | Bestellung und Rückfragen freigeben | Die Verantwortung bleibt beim Menschen |

### Ablauf

1. `extractor.py` erzeugt aus dem Pydantic-Modell ein JSON-Schema und übergibt es im System-Prompt.
2. Das Modell antwortet im JSON-Modus mit `temperature=0.0`.
3. `models.py` prüft jede Position und setzt `is_complete` selbst. Die Einschätzung des Sprachmodells wird dabei überschrieben.
4. `processor.py` gruppiert gültige Positionen nach Artikel und Einheit und summiert die Mengen.
5. `main.py` gibt die Übersicht, die offenen Rückfragen und das JSON aus.

## Validierungsregeln

| Prüfung | Beispiel für einen Fehler |
|---|---|
| Studio ist bekannt | `Altona` ist nicht im Katalog |
| Artikel ist bekannt | `Pflaster` ist nicht im Katalog |
| Menge ist vorhanden | „noch Kochsalzlösung“ |
| Menge ist eine ganze Zahl größer als 0 | `-2`, `0` oder `1,5` |
| Einheit ist vorhanden und bekannt | `Palette` |
| Einheit passt zum Artikel | `Flasche` bei `Tape` |

Katalog des Prototyps:

| Artikel | Erlaubte Einheiten |
|---|---|
| Nitrilhandschuhe M | Packung, Karton |
| Tape | Rolle, Packung |
| Kochsalzlösung | Flasche, Karton |

Studios: Innenstadt, Eimsbüttel, Wandsbek

Eine ungültige Position bricht die Verarbeitung nicht ab. Sie erscheint mit einer Begründung in den offenen Rückfragen.

## Projektstruktur

```text
src/
  extractor.py              Prompt und Aufruf der Groq API
  models.py                 Datenmodelle, Katalog und Validierung
  processor.py              Gruppierung und Summierung
  main.py                   Einstiegspunkt und Ausgabe
  sample_order_messages.py  Beispielnachrichten
tests/
  test_processor.py         Test der Geschäftslogik
images/                     Screenshots der Ausgabe
pyproject.toml              Paket- und Testkonfiguration
requirements.txt            Abhängigkeiten
```

## Installation

**Voraussetzungen:** Python 3.10 oder neuer und ein [Groq-API-Schlüssel](https://console.groq.com/keys).

```bash
git clone https://github.com/Baris000-eng/AI_Assistant_Project.git
cd AI_Assistant_Project

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

Im Projektordner eine Datei `.env` anlegen. Diese Datei darf nicht eingecheckt werden.

```env
GROQ_API_KEY=dein_api_schluessel_hier
```

## Ausführung

```bash
python -m src.main
```

## Beispiel

Ausgabe für die drei Beispielnachrichten:

```text
============================================================
STRUKTURIERTE BESTELLÜBERSICHT (GESAMTSUMME)
============================================================
Artikel                   | Einheit    | Menge  | Studios
------------------------------------------------------------
Nitrilhandschuhe M        | Packung    | 5      | Innenstadt (3 Packung), Eimsbüttel (2 Packung)
Tape                      | Rolle      | 3      | Innenstadt (2 Rolle), Wandsbek (1 Rolle)
Kochsalzlösung            | Flasche    | 2      | Wandsbek (2 Flasche)

============================================================
OFFENE RÜCKFRAGEN (NICHT IN GESAMTSUMME ENTHALTEN)
============================================================
Studio:  Eimsbüttel
Artikel: Kochsalzlösung (Unvollständige Angabe)
Entwurf: "Hallo Eimsbüttel, wie viele Flaschen Kochsalzlösung benötigt ihr bitte?"
```

Die fehlende Menge aus Eimsbüttel wird nicht geschätzt und fließt nicht in die Summe ein.

![Beispielausgabe](images/output_screenshot_1.png)

## Tests

```bash
python -m pytest
```

Der Test benötigt keinen API-Schlüssel. Er prüft, dass

- Mengen desselben Artikels über Studios hinweg addiert werden,
- unvollständige Positionen nicht in die Summe einfließen,
- offene Rückfragen dem richtigen Studio zugeordnet werden.

## Designentscheidungen

- **Das Sprachmodell rechnet nicht:** Alle Summen entstehen in Python.
- **Eine Quelle für das Schema:** Das JSON-Schema im Prompt stammt direkt aus dem Pydantic-Modell.
- **Fehler sammeln statt abbrechen:** Jede Position enthält eine Liste ihrer Validierungsfehler.
- **Ersatz für fehlende Rückfragen:** Formuliert das Sprachmodell keine Rückfrage, erzeugt der Code eine.
- **Human in the Loop:** Das System bestellt nichts und sendet nichts automatisch.

## Aufgabe 2: Auswertung von Kundenfeedback

Der zweite Teil ist ein Konzept ohne Code. Es beschreibt, wie Kundenfeedback mit einem Python-Skript, einem KI-Agenten und Prüfungen durch das Team ausgewertet werden kann. Behandelt werden Datenquellen, Anonymisierung, Aufgabenteilung und Kennzahlen.

Das vollständige Konzept steht im Repository als [PDF](Waxcat_KI_Projekt_Aufgabe_2.pdf).

## Grenzen und nächste Schritte

- Studios und Artikel sind fest im Code hinterlegt. Eine Datenbank oder Konfigurationsdatei wäre flexibler.
- Die Eingaben stammen aus einer Beispieldatei. Eine Anbindung an Chat oder E-Mail fehlt.
- Fehler der API und ungültiges JSON werden noch nicht mit Wiederholungen abgefangen.
- Weitere Tests für die Validierungsregeln und die Extraktion sind sinnvoll.

---

# AI Assistant for Material Orders

[Deutsch](#ki-assistent-für-materialbestellungen) | **English**

A Python prototype that turns unstructured order messages from several studios into a validated, combined order list. A **language model** understands the free text, and **Python code** validates and calculates. If information is missing, the system does not guess. It drafts a clarification question instead.

> The project was created as a practical task for a job application at WAXCAT. The messages in this repository are sample data. The prompt, the sample messages and the program output are in German.

## Table of Contents

1. [The Problem](#the-problem)
2. [Features](#features)
3. [Technologies](#technologies)
4. [Architecture](#architecture)
5. [Validation Rules](#validation-rules)
6. [Project Structure](#project-structure)
7. [Setup](#setup)
8. [Running the Program](#running-the-program)
9. [Example](#example)
10. [Testing](#testing)
11. [Design Decisions](#design-decisions)
12. [Task 2: Evaluation of Customer Feedback](#task-2-evaluation-of-customer-feedback)
13. [Limitations and Next Steps](#limitations-and-next-steps)

## The Problem

Studios often order material by chat or email. Translated, the sample messages say:

```text
Innenstadt: "Please order 3 packs of nitrile gloves M and 2 rolls of tape."
Eimsbüttel: "We need 2 packs of nitrile gloves M and also saline solution."
Wandsbek:   "Please order 1 roll of tape and 2 bottles of saline solution."
```

Adding up these messages by hand takes time and leads to mistakes. In this example, the quantity of saline solution for Eimsbüttel is also missing.

## Features

- Recognizes the studio, item, quantity and unit in German free text
- Standardizes different spellings, for example `Rollen` to `Rolle` or `NaCl` to `Kochsalzlösung`
- Checks every item against a fixed catalog
- Adds up complete orders across all studios
- Separates unclear items and provides a draft for the clarification question
- Prints a table for people and JSON for other systems

## Technologies

| Technology | Purpose |
|---|---|
| Python 3.10+ | Programming language |
| Groq API with `qwen/qwen3.8-27b` | Extracts data from free text |
| Pydantic 2 | Data models, JSON schema and validation |
| python-dotenv | Loads the API key from `.env` |
| pytest | Automated test of the business logic |
| setuptools | Packaging with `pyproject.toml` |

## Architecture

```mermaid
flowchart LR
    messages([Studio messages]) --> extractor["extractor.py<br/>LLM on Groq"]
    extractor -->|JSON| models["models.py<br/>Validation with Pydantic"]
    models --> processor["processor.py<br/>Aggregation in Python"]
    processor -->|Complete| orders[Combined order]
    processor -->|Incomplete or invalid| questions[Open questions]
    orders --> output["main.py<br/>Table and JSON"]
    questions --> output
    output --> team([Check by the team])
```

### Division of Work Between AI and Code

| Layer | Task | Reason |
|---|---|---|
| Language model | Understands free text and converts it to JSON | Language is varied and hard to cover with fixed rules |
| Pydantic models | Normalize and validate the values | The output of the language model is not accepted unchecked |
| Python logic | Groups and adds up | Calculations must be exact and traceable |
| Team | Approves orders and questions | People stay responsible |

### Process

1. `extractor.py` creates a JSON schema from the Pydantic model and passes it in the system prompt.
2. The model answers in JSON mode with `temperature=0.0`.
3. `models.py` checks every item and sets `is_complete` itself. This overrides the assessment of the language model.
4. `processor.py` groups valid items by product and unit and adds up the quantities.
5. `main.py` prints the overview, the open questions and the JSON.

## Validation Rules

| Check | Example of an Error |
|---|---|
| The studio is known | `Altona` is not in the catalog |
| The item is known | `Pflaster` (plasters) is not in the catalog |
| A quantity is given | "and also saline solution" |
| The quantity is a whole number greater than 0 | `-2`, `0` or `1.5` |
| A known unit is given | `Palette` (pallet) |
| The unit fits the item | `Flasche` (bottle) for `Tape` |

Catalog of the prototype:

| Item | Allowed Units |
|---|---|
| Nitrilhandschuhe M (nitrile gloves M) | Packung (pack), Karton (box) |
| Tape | Rolle (roll), Packung (pack) |
| Kochsalzlösung (saline solution) | Flasche (bottle), Karton (box) |

Studios: Innenstadt, Eimsbüttel, Wandsbek

An invalid item does not stop the processing. It appears in the open questions together with a reason.

## Project Structure

```text
src/
  extractor.py              Prompt and call to the Groq API
  models.py                 Data models, catalog and validation
  processor.py              Grouping and totals
  main.py                   Entry point and output
  sample_order_messages.py  Sample messages
tests/
  test_processor.py         Test of the business logic
images/                     Screenshots of the output
pyproject.toml              Package and test configuration
requirements.txt            Dependencies
```

## Setup

**Requirements:** Python 3.10 or newer and a [Groq API key](https://console.groq.com/keys).

```bash
git clone https://github.com/Baris000-eng/AI_Assistant_Project.git
cd AI_Assistant_Project

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

Create a file named `.env` in the project folder. Never commit this file.

```env
GROQ_API_KEY=your_api_key_here
```

## Running the Program

```bash
python -m src.main
```

## Example

Result for the three sample messages, translated into English:

| Item | Unit | Quantity | Studios |
|---|---|---|---|
| Nitrile gloves M | Pack | 5 | Innenstadt (3), Eimsbüttel (2) |
| Tape | Roll | 3 | Innenstadt (2), Wandsbek (1) |
| Saline solution | Bottle | 2 | Wandsbek (2) |

Open question, not included in the totals:

| Studio | Item | Draft |
|---|---|---|
| Eimsbüttel | Saline solution | "Hello Eimsbüttel, how many bottles of saline solution do you need, please?" |

The missing quantity from Eimsbüttel is not estimated and is not part of the total. The [German example](#beispiel) shows the original program output.

## Testing

```bash
python -m pytest
```

The test needs no API key. It checks that

- quantities of the same item are added up across studios,
- incomplete items are not included in the total,
- open questions are assigned to the right studio.

## Design Decisions

- **The language model does not calculate:** All totals are created in Python.
- **One source for the schema:** The JSON schema in the prompt comes directly from the Pydantic model.
- **Errors are collected:** Every item contains a list of its validation errors, and processing continues.
- **Fallback for missing questions:** If the language model does not write a clarification question, the code creates one.
- **Human in the loop:** The system does not order or send anything automatically.

## Task 2: Evaluation of Customer Feedback

The second part is a concept without code. It describes how customer feedback can be evaluated with a Python script, an AI agent and checks by the team. It covers data sources, anonymization, the division of work and key figures.

The full concept is available in this repository as a [PDF in German](Waxcat_KI_Projekt_Aufgabe_2.pdf).

## Limitations and Next Steps

- Studios and items are fixed in the code. A database or configuration file would be more flexible.
- The input comes from a sample file. There is no connection to chat or email yet.
- API errors and invalid JSON are not yet handled with retries.
- More tests for the validation rules and the extraction would be useful.
