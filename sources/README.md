# De fontibus: the source catalogue

The catalogue of Latin texts that exist online outside Wikisource — CAMENA, Perseus, The Latin Library, Bibliotheca Augustana and (not yet) Corpus Corporum — with the digitised scans found for each work. Latin Wikisource publishes it as JSON pages under `Modulus:De fontibus/` (la.wikisource.org), where templates and modules read it with `mw.loadJsonData`; the page `Vicifons:Fontes` shows it as a table. This folder is the master copy. The background, the data structure and the plan are in the tools repository, [wikisource-transcription-tools](https://github.com/JimKillock/wikisource-transcription-tools): `docs/data-roadmap.md` and `docs/data-roadmap/README.md`.

## Files

| File | la.ws page | Contents |
| --- | --- | --- |
| `Camena.json` | `Modulus:De fontibus/Camena.json` | CAMENA, from the TEI mirror `nevenjovanovic/camena-neolatinlit` (CC BY-SA) |
| `Perseus.json` | `Modulus:De fontibus/Perseus.json` | the Latin texts of PerseusDL/canonical-latinLit (CC BY-SA) |
| `Bibliotheca_Latina.json` | `Modulus:De fontibus/Bibliotheca_Latina.json` | The Latin Library (thelatinlibrary.com) |
| `Augustana.json` | `Modulus:De fontibus/Augustana.json` | Bibliotheca Augustana (hs-augsburg.de/~harsch) |
| `Auctores.json` | `Modulus:De fontibus/Auctores.json` | the authors of all collections, by QID or `name:` |
| `local.json` | not published | hand data: Wikidata QIDs, la.ws links, scans known by hand, notes |
| `mirrors/` (not in Git) | — | the git clones the build reads: `camena-neolatinlit`, `canonical-latinLit` |

Every record is one line inside its file, so that a changed work is one changed line in a diff. The JSON Schemas are in the tools repository: `audit/source-collection.schema.json`, `source-auctores.schema.json`, `source-local.schema.json`, `source-find-log.schema.json`.

Each work being transcribed has its own folder here (`Ars_historica/`, `Vossius_Imitatione/`, `ratio-studiorum-1616/` …). A folder may hold `sources.json`, the find log of the scans searched for its work: what was searched, when, and what came back. The build copies the hits of the same edition into the record's `scans` and leaves the log itself unpublished.

`Camena_catalogue/catalogue.tsv` is the CAMENA part of the catalogue as a table, for `grep`; the build writes it too.

## Editing local.json

`local.json` is where an editor records what only an editor knows. One item per line. Edit it by hand, then rebuild (below) and commit `local.json` with the rebuilt files.

```json
{"schema": 1, "authors": [{"qid": "Q785925", "name": "Gerardus Vossius", "collections": {"camena": ["Vossius, Gerardus Joannes", "Vossius, Gerardus Johannes"]}}], "records": [{"id": "camena:SJ_ratio_studiorum", "author_qid": "Q36380", "work_qid": "Q2538569", "wikisource": {"index": "Liber:Ratio atque institutio studiorum SI 1616.pdf", "mainspace": "Ratio atque institutio studiorum Societatis Iesu"}}]}
```

- `authors[]`: a person and their Wikidata QID, with the author keys the collections use for them (`camena` header names, Perseus `phi0474`-style ids, the Augustana folder, The Latin Library author page). The build writes the QID into every record of that author and joins the keys in `Auctores.json`.
- `records[]`: by record `id` (see `sources/*.json`), any of `title`, `work_qid`, `author_qid`, `edition_qid`, `edition` (fields to set), `wikisource` (`index` is the `Liber:` page, `mainspace` the transcribed text), `scans` (same fields as a record's scans, `provider`, `id`, `checked` required), `notes`.

An `id` that no collection produces stops the build, so that a renamed record is noticed.

## Rebuilding

The build is in the tools repository (clone [wikisource-transcription-tools](https://github.com/JimKillock/wikisource-transcription-tools) beside this one):

```bash
python3 wstools.py books sources build --sources ../wikisource-transcription-sources   # mirrors -> sources/*.json
python3 wstools.py books sources check --sources ../wikisource-transcription-sources   # schemas, one record per line, ids, size
git add sources Camena_catalogue && git commit -m "Fontes: rebuild"
```

The first build clones the two mirrors (about 830 MB) into `sources/mirrors/` (git-ignored); later runs reuse them, and `--update-mirrors` pulls them first. The Latin Library and Augustana records come from the wscorpus catalogues of the scrapes (`audit/corpora/<collection>/catalogue.sqlite` in the tools folder, see `audit/corpus-profiles/`); without them, the build skips those two files and leaves the ones in Git. A build whose output would not change rewrites nothing.

Publishing to la.ws is `python3 wstools.py books sources publish` (planned, step D5 of the data roadmap): it writes each changed file to its `Modulus:De fontibus/` page with the commit hash in the edit summary.

## Contributing

Add scans or QIDs you know in `local.json` (a pull request with the rebuilt files is welcome), or just tell an editor on la.ws. The pages on la.ws are copies; edit the files here, not there.
