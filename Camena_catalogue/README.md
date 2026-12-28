# CAMENA catalogue

One row per work in CAMENA (Corpus Automatum Multiplex Electorum Neolatinitatis
Auctorum, University of Mannheim), the collection of early modern Latin texts
we use as the reference text when aligning a book to its scan.

The list is built from the TEI XML of every CAMENA text, as mirrored by
[nevenjovanovic/camena-neolatinlit](https://github.com/nevenjovanovic/camena-neolatinlit)
(CC BY-SA, 1,751 files). Each TEI header names the author, the title and the
printed edition CAMENA transcribed (`sourceDesc`: place, printer, year), so the
catalogue also tells us which edition to look for as a scan. Works split over
several files (`_1`, `_3.2`, `_front`, `_idx`, `_index_II`) are one row.

The headers come in two forms: older TEI.2 files write the tags bare
(`<titleStmt>`), newer ones add TEIform attributes
(`<titleStmt TEIform="titleStmt">`). `build_catalogue.py` reads both; with the
bare form only, every file of the second kind gave a row with no author, title
or edition (277 of 553 works, the Vossius texts among them).

## Files

- `catalogue.tsv`: 553 works, tab-delimited, UTF-8, sorted by collection, author, work.
- `build_catalogue.py`: rebuilds `catalogue.tsv` from the mirror. It clones the
  mirror (blobless, ~600 MB checked out) into `work/` (git-ignored) unless it is
  already there, then writes the table.

```bash
python3 build_catalogue.py                 # clone into work/camena-neolatinlit and rebuild
python3 build_catalogue.py --clone ../camena-neolatinlit   # reuse an existing clone
```

## Columns

| column | meaning |
| --- | --- |
| `collection` | CAMENA collection: `cera` (epistolae, early modern letters), `historicapolitica` (history and politics), `poemata` (poetry), `thesaurus` (erudition, including the SJ texts) |
| `work` | file stem shared by the work's TEI files |
| `author` | `author` from the TEI header (as CAMENA gives it, e.g. `Masen, Jakob SJ`) |
| `title` | longest full title among the work's files |
| `short_title` | CAMENA's short title (`Title. - Place, year.`), where present |
| `edition` | `sourceDesc` of the printed edition transcribed, e.g. `Köln: Hermann Demen, 1678.` |
| `parts` | number of TEI files |
| `pages` | `<pb>` page-break markers: an estimate of the printed pages |
| `camena_path` | CAMENA's link for the text from the TEI header, usually the volume or collection page (e.g. `http://www.uni-mannheim.de/mateo/camenaref/vossius/`); blank where the header has none |
| `files` | the TEI files of the work (take them with `wstools.py books camena clone` or from the mirror) |

## Choosing a new project

1. Search `catalogue.tsv` for an author, title or place of printing, e.g.
   `grep -i valeriano Camena_catalogue/catalogue.tsv`.
2. Check that the work is not already on Latin Wikisource (author and title).
3. Look for a digitised copy of that exact edition (place, printer, year):
   the Munich digitisation centre (MDZ, `www.digitale-sammlungen.de`, where most
   CAMENA texts were scanned), Google Books, or archive.org.
4. Save the scan, the CAMENA TEI and a `book.conf` in a new folder here, as
   `ratio-studiorum-1616/` does, with a README giving provenance and licences.
