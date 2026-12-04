HCMUT PROJECT REPORT - LATEX TEMPLATE (MiKTeX + VS CODE)

This is a topic-neutral LaTeX template based on the supplied HCMUT report
project. It keeps the original class, folder layout, cover-page formatting,
chapter files, and figure/table commands. The main document is main.tex.

PROJECT STRUCTURE

  main.tex                  Main LaTeX file (build this file)
  hcmut-thesis.cls          HCMUT document class and cover-page formatting
  .vscode/settings.json     LaTeX Workshop build recipes for pdfLaTeX/BibTeX
  .vscode/extensions.json   Recommended VS Code extension
  main/                     Chapter source files
    overview.tex             Chapter 1 - Introduction
    theory.tex               Chapter 2 - Theoretical Background and Related Work
    sys-design.tex            Chapter 3 - System Analysis and Design
    implementation.tex       Chapter 4 - System Implementation
    eval.tex                 Chapter 5 - Experimental Results and Evaluation
    conclusion.tex           Chapter 6 - Conclusion and Future Work
  refs/example.bib           BibTeX database
  graphics/                  Images used in the report
  report_format.md           Editable report outline

1. MIKTEX REQUIREMENTS

  - Install MiKTeX and update it through MiKTeX Console.
  - In MiKTeX Console > Settings > General, enable automatic installation of
    missing packages (Always or Ask me).
  - This template does NOT use vntex or T5. It is intended for English-language
    reports compiled with pdfLaTeX. For Vietnamese text with full diacritics,
    use a Vietnamese-capable setup such as VnTeX or switch to XeLaTeX.

2. VS CODE

  - Install the LaTeX Workshop extension (James-Yu).
  - Open the project folder using File > Open Folder.
  - Open main.tex and build it. No separate "Set as Main File" step is needed.
  - The chapter files contain a root directive pointing to ../main.tex, so
    LaTeX Workshop can find the root document when a chapter file is open.
  - The provided recipes call pdflatex and bibtex directly; latexmk and Perl
    are not required.

3. CHECK MIKTEX COMMANDS

  Open a VS Code PowerShell terminal and run:

    where.exe pdflatex
    where.exe bibtex

  Both commands should return paths to the MiKTeX executables. If not, check
  the MiKTeX installation and Windows PATH, then restart VS Code.

4. BUILD

  - Open main.tex and press Ctrl+Alt+B to run the default pdfLaTeX recipe.
  - When references need updating, use the LaTeX Workshop command
    "Build with recipe" and select:
      pdfLaTeX -> BibTeX -> pdfLaTeX x2
  - Use "LaTeX Workshop: Clean up auxiliary files" if old build files cause
    stale references or confusing diagnostics.

5. CUSTOMIZE THE TEMPLATE

  - Update the title, supervisor, reviewer, student names/IDs, and report
    information in main.tex.
  - Edit the chapter files in main/. Rename, reorder, add, or remove sections
    to fit your own topic. You may also remove chapter includes from main.tex.
  - Put images in graphics/ or its subfolders and update the image paths.
  - Add references to refs/example.bib and cite them using \cite{citation_key}.
  - Keep labels unique; use prefixes such as fig:, tab:, eq:, and sec:.

FIGURES AND TABLES

  The class loads graphicx and caption. main.tex loads float, longtable,
  booktabs, and array. Commented examples of figure, table, and longtable
  environments are provided in main/sys-design.tex for copying as needed.

IMPORTANT

  - Build main.tex, not hcmut-thesis.cls or an individual chapter file.
  - Keep hcmut-thesis.cls and graphics/hcmut.png in their current locations.
  - The class keeps the original HCMUT cover layout, page geometry, and
    header/footer configuration.
