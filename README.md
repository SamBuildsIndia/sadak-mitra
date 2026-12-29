# 🛣️ Sadak Mitra

**A voice-first road-problem reporting toolkit for India — Hindi, Odia and
English. Works fully offline. No account, no paid API, no server.**

Daily life in India means daily road problems: a pothole near the school
gate, waterlogging at the market, a dead street light at the bus stand,
wrong-side driving at the chowk, a signal that stopped working months ago.
People *see* these problems every day, but reporting them usually means
finding the right office, the right form, and writing a formal complaint —
so most problems are never reported at all, and the same pothole gets
complained about by ten people separately instead of once, together.

Sadak Mitra turns a spoken sentence into a structured, prioritised,
authority-ready complaint:

```
"school ke paas sadak par bahut bada gaddha hai, bacche gir sakte hain"
        │
        ▼
category: pothole · severity 67/100 (high) · near school · location hint: school
        │
        ▼
clustered with 2 other reports of the same pothole → priority boosted
        │
        ▼
GeoJSON for maps · CSV for offices · Hindi + English complaint letter · dashboard
```

## What it does

- **Report intake from text or voice-note transcripts** in Hindi
  (Devanagari + Hinglish), Odia (script + common transliteration) and
  English. Classification is transparent keyword/rule scoring — every label
  comes with the exact keywords and severity points that produced it, so a
  human can verify or correct it.
- **9 problem categories:** pothole, broken road, waterlogging, street
  light, dangerous crossing, wrong-side driving, traffic jam, broken
  signal, garbage blocking the road (plus `other`).
- **Severity scoring (0–100)** from category base risk + urgency words
  (accident, someone fell, dangerous, daily, rain, darkness) + vulnerable
  locations (school, hospital, children, elderly, bus stand) — always with
  a written explanation.
- **Location & time hints** extracted from phrases like *"school ke paas"*,
  *"ବଜାର ପାଖରେ"*, *"near the bus stand"*, *"shaam ko"*, *"7 baje"*.
- **Duplicate detection & clustering:** same category within 300 m
  (haversine) or with similar location text, within 14 days, becomes one
  cluster with a stated reason. Ten reports of one pothole become one
  strong complaint.
- **Priority queue:** unresolved reports ranked by severity, duplicate
  count, waiting time and vulnerable location — with reasons.
- **Status workflow:** `new → verified → reported → resolved`.
- **Exports:** GeoJSON (for maps), CSV (for spreadsheets/offices), and a
  **bilingual Hindi + English complaint letter** addressed generically to
  the Municipal Corporation / PWD with placeholders for your name. The
  letter is generated for *you* to review and submit — it is never sent
  automatically.
- **Static HTML dashboard** (counts, category chart, top priorities) with
  zero external dependencies — no CDN, no JavaScript, opens offline.
- **Evidence checklist** on every report: photo/video, wide shot, landmark,
  and *faces and number plates blurred*.

## Privacy & safety (built in, not bolted on)

- **Never report while driving.** Stop safely first, or let a passenger do it.
- **Blur faces and vehicle number plates** in photos/video. Sadak Mitra does
  not identify people or vehicles, and never will.
- **Exact home location is never required.** A nearby landmark ("near the
  bus stand") is enough; coordinates are optional.
- Reports need no name or phone number. Your data stays in a local JSON
  file you control.

## Install

Requires Python 3.10+. No third-party dependencies.

```bash
git clone <this-repo>
cd sadak-mitra
pip install -e .          # gives you the `sadak-mitra` command
# …or run without installing:
PYTHONPATH=src python3 -m sadak_mitra --help
```

## Quickstart

```bash
# 1. Load the clearly-labelled fictional sample dataset and look around
sadak-mitra --store demo.json sample
sadak-mitra --store demo.json list        # priority order, with reasons
sadak-mitra --store demo.json cluster     # duplicate groups
sadak-mitra --store demo.json dashboard --out dashboard.html

# 2. Classify a voice-note transcript without storing it
sadak-mitra classify --text "school ke paas sadak par bahut bada gaddha hai, bacche gir sakte hain"
sadak-mitra classify --text "ବଜାର ପାଖରେ ରାସ୍ତାରେ ପାଣି ଜମିଛି"

# 3. Add your own report (text or pasted voice-note transcript)
sadak-mitra --store reports.json add \
  --source voice_transcript \
  --text "hospital ke saamne signal kharab hai, turant dekho" \
  --location "Opposite district hospital gate" \
  --lat 19.7550 --lon 84.8550 --evidence photo

# 4. Move it through the workflow as things happen
sadak-mitra --store reports.json status --id SM-XXXXXXXX --set verified
sadak-mitra --store reports.json status --id SM-XXXXXXXX --set reported

# 5. Export and generate a complaint letter (review before submitting!)
sadak-mitra --store reports.json export --format geojson --out problems.geojson
sadak-mitra --store reports.json export --format csv --out problems.csv
sadak-mitra --store reports.json letter --id SM-XXXXXXXX --out letter.txt
```

### Sample output

```
$ sadak-mitra --store demo.json list
SM-SAMPLE03  [pothole] severity 80/100 (critical)  status=new  location=SAMPLE - School gate, Example Chowk (fictional)
  [SAMPLE] Big pothole near the school gate, dangerous for children every day
  priority 117.5 (duplicates: 3) - severity 80; +16 for 3 duplicate reports; +11 for waiting 8 day(s) unresolved; +10 near school/hospital/children/elderly
```

## Where ASR plugs in

Sadak Mitra's core takes **text**. A voice note becomes a report in one
extra step — transcribe, then classify:

```
voice note (.ogg/.mp3) ──► ASR engine ──► transcript ──► sadak-mitra add --source voice_transcript
```

Any ASR works (Whisper, a phone's built-in dictation, a cloud API you
choose). Keeping ASR outside the core means the toolkit stays offline,
free, and usable by people who prefer typing. A bundled ASR adapter is on
the roadmap.

## Architecture

```
src/sadak_mitra/
  models.py      Report / Classification / Cluster dataclasses, status workflow
  classify.py    trilingual keyword classifier, severity, location/time hints
  geo.py         haversine distance, location-text similarity
  cluster.py     duplicate detection (union-find), priority ranking
  store.py       JSON-file store (offline, human-readable)
  exporters.py   GeoJSON + CSV
  letter.py      bilingual Hindi/English complaint letter generator
  dashboard.py   static HTML dashboard (no CDN/JS)
  cli.py         add · classify · list · cluster · export · letter ·
                 dashboard · status · sample
data/sample_reports.json   12 fictional, clearly-labelled sample reports
tests/                     31 unit tests (stdlib unittest)
```

## Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
# Ran 31 tests ... OK
```

Coverage includes classification in all three languages (plus Hinglish and
Odia transliteration), severity explanations, haversine/clustering
(geo, text, time-window and category guards), priority ranking,
GeoJSON/CSV export, bilingual letter generation, dashboard HTML escaping,
the JSON store, the status workflow, and a full CLI end-to-end run on the
sample dataset.

## Limitations — please read

- **This is a new project.** It has no users, no deployment, and no measured
  real-world impact yet. The sample dataset is fictional and labelled as
  such; locations in it are invented.
- **The classifier is rule-based.** It is transparent and works offline,
  but it will miss phrasings it has no keywords for (labelled `other`) and
  can occasionally pick the wrong category when several problems are
  mentioned together. A human should review before submitting a complaint.
- **Not an official government channel.** Sadak Mitra prepares complaints;
  submitting them (municipal app/portal, CPGRAMS, ward office, PWD) is
  still done by you, through official routes.
- Severity scores are a triage aid, not an engineering assessment.

## Roadmap

- [ ] Bundled ASR adapter (offline Whisper) for direct voice-note intake
- [ ] Interactive map UI on top of the GeoJSON export
- [ ] WhatsApp intake bot — only with explicit consent, privacy notice,
      and face/plate blurring before storage
- [ ] More languages (Bengali, Marathi, Telugu, Tamil, Kannada, Malayalam)
- [ ] Photo evidence handling with automatic face/plate blur
- [ ] "Resolved?" follow-up reminders and before/after photo pairs
- [ ] Per-city authority directory (which office handles which road)

## Contributing

Issues and pull requests are welcome — especially new keyword phrases in
any Indian language, real-world phrasings the classifier misses (please
remove personal details), and translations of the complaint letter.
Please never include real people's names, phone numbers, faces, or vehicle
number plates in issues, tests, or sample data.

## License

MIT — see [LICENSE](LICENSE).
