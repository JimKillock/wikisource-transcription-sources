Files for Wikisource editors, written by `books share` in ratio-studiorum-1616.

Liber.wiki        the Liber: page, with its pagelist in the Pages= field: paste it over the page
pagelist.txt      the <pagelist> block on its own: paste it into Pages= of the Liber: page
scans/NNNN.wiki   the text of Pagina:NNNN (NNNN is the scan number on the Liber: page)
mainspace/        the root and chapter pages; pages.tsv lists the title and the file of each

To put the pages on la.wikisource with your own bot login (see
docs/camena-workflow.md in wikisource-transcription-tools):

  python3 wstools.py --book ratio-studiorum-1616 books upload --pages FIRST-LAST
      (FIRST-LAST: the scans with texts in scans/)
  python3 wstools.py --book ratio-studiorum-1616 books assemble publish --dry-run
  python3 wstools.py --book ratio-studiorum-1616 books assemble publish --apply
