# Multi-Agent Industrial Order Assistant

**[Try the product catalog](https://jkustaa.github.io/multi-agent-industrial-order-assistant/)** · [Explore 36 recorded trials](https://jkustaa.github.io/multi-agent-industrial-order-assistant/benchmarks.html)

Kokeile tuoteluetteloa ja lataa oma tarjouspyyntö ilman asennuksia.
Selainversio käyttää esimerkkitietoja. Se ei lähetä tilausta tai aja agentteja.
Live agent processing requires the local application.

[Architecture and measured examples](docs/architecture.md) · [Continuous integration](docs/ci.md) · [Telemetry](docs/telemetry.md)

A local quotation and order demo for Westbay Industrial Supplies Oy, a fictional
Finnish supplier. Enter a Finnish or English request, review the extracted items,
watch agent and tool events, then explicitly confirm or reject the draft.
The demo uses Python 3.12, Strands Agents, Ollama, SQLite, FastAPI and Streamlit.

## Mistä tässä on kyse?

Mietin, kuinka pitkälle tekoäly pääsisi ihan tavallisen tarjouspyynnön kanssa.
Jos asiakas pyytää sähköpostilla kymmenen paineanturia Tampereelle, mistä
sovellus tietää, mitä anturia hän tarkoittaa? Entä jos varastossa on vain viisi?

Rakensin tätä varten kuvitteelliselle teollisuustarvikkeiden myyjälle oman
tilaussovelluksen. Se pyörii MacBookillani paikallisesti. Kokeilin samalla,
mitkä hommat kannattaa antaa tekoälyagenteille ja missä riittää muutama rivi Pythonia.

**Mitä kokeista selvisi?** Kahden agentin ja Pythonin yhdistelmä oli nopein
kaikissa neljässä testitapauksessa. Sen käsittelyajan mediaani oli 13,25 s.
Kahdeksan agenttiroolin toteutuksessa mediaani oli 92,06 s.

[Mittaustulokset ja rajoitukset](#mittaustulokset) · [Agenttien työnjako](#architecture) · [Asennus](#setup-on-macos-or-linux)

## Try a quote

Use `purchasing@example.com` with the seeded catalog.

> Hei! Pyydän tarjouksen 10 kpl PS-100 ja 2 kpl EM-150 Tampereelle.

Expected with the original seed data and adequate stock: EUR 1,517.15 in goods
after discount, EUR 39 freight and EUR 396.82 VAT, totaling **EUR 1,952.97**.
Open **Agent activity** to inspect tool calls. Download the draft PDF or
reject the draft. Approving a customer order reserves real units in the local
demo database. **Orders** lists committed orders and confirmation PDFs.

> **Mistä tuo 1 952,97 € tulee?** Alennusten jälkeen tuotteet maksavat
> 1 517,15 €. Rahti Vaasasta Tampereelle on 39 € ja arvonlisävero 396,82 €.
> Python laskee summat sentteinä. Voit siis tarkistaa laskun itsekin.

## Sovellus kuvina

<img src="docs/images/quote.png" alt="Quote draft with two products, shipping and VAT" width="620">

<details>
<summary>Katso, mitä kukin agentti teki · Agent activity</summary>

![Agent activity](docs/images/activity.png)

</details>

## Setup on macOS or Linux

Install Git, uv and native Ollama. Run the following in a fresh checkout with
Ollama running. On Linux, start the Ollama service or run `ollama serve`.
Initial dependency and model downloads require network access.

```sh
uv python install 3.12
uv sync --locked
ollama pull qwen2.5:3b
ollama pull qwen3-embedding:0.6b
PYTHONPATH=src uv run python scripts/init_db.py
PYTHONPATH=src uv run python scripts/seed_db.py
PYTHONPATH=src uv run python -m order_assistant.rag build
```

Initialize and seed once on an empty database. Rebuild the index after editing
knowledge documents. Keep runtime data under data/runtime out of Git.
Intel macOS may require Rust and OpenSSL development files for cryptography.

Start each process in a separate terminal at the project root.

```sh
PYTHONPATH=src uv run python -m uvicorn order_assistant.api:app \
    --host 127.0.0.1 --port 8000 --workers 1 --no-access-log
```

```sh
PYTHONPATH=src uv run streamlit run ui/quotes.py \
    --server.address 127.0.0.1 --server.port 8501 \
    --browser.gatherUsageStats false --theme.base light
```

Open [the workspace](http://127.0.0.1:8501) or [API documentation](http://127.0.0.1:8000/docs).
For Docker Desktop on macOS, follow [the Compose guide](docs/docker.md) after
preparing the data. Keep Ollama on the host. Stop native API and UI processes
before starting containers.

## Architecture

```mermaid
flowchart TD
    UI[Streamlit] --> API[FastAPI]
    API --> R[Orchestrator]
    R -->|tool delegation| D[Document]
    D --> V[Python source verification]
    V --> P[Product] --> C[Customer]
    C -->|unique SKU matches| I[Inventory per SKU] --> B[Pricing]
    C -->|unresolved| L[Delivery]
    B --> L --> Q[Quality assurance]
    K[Markdown and SQLite embeddings] --> L
    Q --> H[Human review]
    H -->|explicit confirmation| T[Recheck and reserve in SQLite]
```

The orchestrator delegates extraction. Python controls subsequent specialist
calls. Product tools resolve aliases, customer tools retrieve discount eligibility,
and inventory tools check availability. Pricing uses integer cents and basis
points. Delivery combines fixed demo freight rates with retrieved policy evidence.
QA checks consistency. A single API worker handles one quotation at a time.
[Activity](docs/activity.md) describes the NDJSON stream.
[Decisions](docs/decisions.md) explains transaction boundaries.

<details>
<summary><strong>Suomeksi · Kuka tekee mitä ja missä kohtaa ihminen päättää?</strong></summary>

Yksi agentti ohjaa viestin dokumenttiagentille, joka poimii siitä tuotteet,
määrät ja toimituspaikan. Sen jälkeen Python määrää, missä järjestyksessä
muut agentit pääsevät töihin. Jokaisella on käytössään oma rajattu työkalunsa.

Jos viestissä lukee vain ”paineanturi”, tuoteluettelosta voi löytyä monta
sopivaa vaihtoehtoa. Silloin käyttäjä näkee, että tuotetta pitää tarkentaa.
Tuotekoodilla `PS-100` päästään suoraan oikeaan tuotteeseen.

Toimitusehtoja varten sovellus hakee yrityksen ohjeista asiaan liittyvät
kohdat. Tätä kutsutaan RAGiksi. Käyttäjä näkee myös tekstin, josta tieto löytyi.

Tarjouksen teko ei vielä varaa tavaraa. Kun asiakas on hyväksynyt tarjouksen,
käyttäjä vahvistaa tilauksen. Sovellus tarkistaa saatavuuden uudelleen ja
tallentaa tilauksen sekä varauksen samalla kertaa. Jos jompikumpi vaihe
epäonnistuu, molemmat muutokset perutaan.

</details>

## Verification

```sh
PYTHONPATH=src uv run python -m pytest -q tests
PYTHONPATH=src uv run python -m pytest -q tests/test_quotation.py -k live --live
```

The first command skips the model test. The second requires both models,
a populated database, a matching index and sufficient stock.
See [observations and limitations](docs/evaluations.md) and
[engineering notes](docs/learning-log.md).

## Scope and limits

Use synthetic data on loopback. Local callers are trusted. A sender match
does not authenticate a customer. Pending decisions expire or disappear on
restart. Input checks cover a limited quotation vocabulary and three cities.
Text-based PDF, EML and TXT uploads are supported within [document limits](docs/uploads.md).
Generated documents use [stored amounts and current labels](docs/exports.md).
Model responses may vary. CPU inference can take several minutes.

## Local benchmark

The hybrid workflow had the lowest median latency in all four cases.
All 36 trials passed application checks, including six that used source-based recovery.

![Local workflow latency](docs/images/benchmark.svg)

[Results, limitations and trial data](docs/benchmark-results.md)

### Mittaustulokset

**Tarvitaanko tähän oikeasti kahdeksan agenttia?** Kokeilin samaa työtä
kolmella eri tavalla. Ajoin jokaisella versiolla neljä tapausta kolme kertaa.
Mukana oli tavallinen tarjouspyyntö suomeksi ja englanniksi, epäselvä tuote
sekä tilanne, jossa tavara olisi loppunut kesken.

| Toteutus | Käsittelyajan mediaani | Hyväksytyt ajot |
| --- | ---: | ---: |
| Yksi agentti | 18,88 s | 12/12 |
| Kaksi agenttia ja Python | 13,25 s | 12/12 |
| Kahdeksan agenttiroolia | 92,06 s | 12/12 |

Näissä kokeissa nopein oli yhdistelmä, jossa yksi agentti tulkitsi viestin
ja toinen tarkisti luonnoksen. Python hoiti välissä muun muassa tuotehaun,
varastosaldon tarkistuksen ja laskennan.

Yksi yllätys löytyi itse testistä. Asiakas kirjoitti ”Tampereelle”, ja
sovellus ymmärsi kaupungin oikein. Ensimmäinen vertailuohjelmani kelpuutti
vain muodon ”Tampere”. Korjasin tarkistuksen ennen varsinaista mittausta.

Kaikki 36 ajoa läpäisivät tarkistukset. Kuudessa ajossa Python joutui
poimimaan epäselvän tuoterivin uudelleen alkuperäisestä viestistä. Oikean
tuotteen valinta jäi silloin ihmiselle. Neljä esimerkkiä on pieni otos,
joten seuraavaksi kokeilisin tätä pidemmillä ja vapaamuotoisemmilla viesteillä.

## Roadmap

Future work includes broader evaluation, authentication,
durable review history and an optional AWS deployment.

<!-- demo-images -->
