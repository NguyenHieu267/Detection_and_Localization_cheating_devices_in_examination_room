\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{hcmut-thesis}

\DeclareOption*{\PassOptionsToClass{\CurrentOption}{memoir}}
\ProcessOptions\relax
\LoadClass[12pt,a4paper]{memoir}

% pdfLaTeX (MiKTeX): UTF-8 input, Times font. T5 encoding lets the
% Vietnamese names (Nguyễn, Hiếu, Đạt, ...) print with their diacritics.
\RequirePackage[T1,T5]{fontenc}
\RequirePackage[utf8]{inputenc}
\RequirePackage{anyfontsize,mathptmx}

\RequirePackage{geometry,graphicx,indentfirst,setspace}
\RequirePackage{tikz}
\RequirePackage[center]{caption}

\RequirePackage{fancyhdr,hyperref}
% References: biblatex (numeric style, as the DACNGD1 template); loaded in main.tex

% Change to [english,vietnamese] to use Vietnamese labels
\RequirePackage[english]{babel}

% Custom commands
\newcommand{\Month}{%
  \ifcase\month\or January\or February\or March\or April\or May\or June%
  \or July\or August\or September\or October\or November\or December\fi}

\newcommand{\@upperuniname}{Vietnam National University Ho Chi Minh City}
\newcommand{\@uniname}{Ho Chi Minh City University of Technology}

\newcommand{\@deptname}{Faculty of Computer Science and Engineering}
\newcommand{\deptname}[1]{\renewcommand{\@deptname}{#1}}

\newcommand{\@reporttype}{Graduation Thesis}
\newcommand{\reporttype}[1]{\renewcommand{\@reporttype}{#1}}

\newcommand{\@stumajor}{Computer Engineering}
\newcommand{\stumajor}[1]{\renewcommand{\@stumajor}{#1}}

\renewcommand{\@title}{Report title}

\newcommand{\@defcouncil}{Council}
\newcommand{\defcouncil}[1]{\renewcommand{\@defcouncil}{#1}}

\newcommand{\@supervisor}{Supervisor}
\newcommand{\supervisor}[1]{\renewcommand{\@supervisor}{#1}}

\newcommand{\@secretary}{Secretary}
\newcommand{\secretary}[1]{\renewcommand{\@secretary}{#1}}

\newcommand{\@councilchair}{Chair}
\newcommand{\councilchair}[1]{\renewcommand{\@councilchair}{#1}}
\newcommand{\@councilmember}{Member}
\newcommand{\councilmember}[1]{\renewcommand{\@councilmember}{#1}}
\newcommand{\@semester}{Semester}
\newcommand{\semester}[1]{\renewcommand{\@semester}{#1}}

\newcommand{\@stuname}{STUDENT:\ H (xxxxxxx)}
\newcommand{\stuname}[1]{\renewcommand{\@stuname}{#1}}

\newcommand{\@reportplace}{Ho Chi Minh City}
\newcommand{\reportplace}[1]{\renewcommand{\@reportplace}{#1}}

\newcommand{\@reporttime}{\Month\ \the\year}
\newcommand{\reporttime}[1]{\renewcommand{\@reporttime}{#1}}

% Configurations
\usetikzlibrary{calc}

\geometry{
  paper=a4paper,
  left=3cm,
  right=2cm,
  vmargin=2cm
}

\renewcommand{\large}{\fontsize{15}{15}\selectfont}
\renewcommand{\Large}{\fontsize{20}{20}\selectfont}

% Body text 13pt; with \OnehalfSpacing the line spacing is about 1.5
\renewcommand{\normalsize}{\fontsize{13}{15}\selectfont}
\normalsize

\OnehalfSpacing
\raggedbottom
\renewcommand{\arraystretch}{1.2}

% Set depth of numbering for sections and table of contents
\setsecnumdepth{subsection}
\settocdepth{subsection}

% Set numwidths (see Section 9)
\setlength{\cfttablenumwidth}{3em}
\setlength{\cftfigurenumwidth}{3em}

\AtBeginDocument{\renewcommand*\bibname{References}}

\hypersetup{
  colorlinks=true,
  linkcolor=black,
  citecolor=black,
  urlcolor=black
}

% Template style: no running header, page number at the bottom centre.
\pagestyle{fancy}
\fancyhf{}
\fancyfoot[C]{\thepage}
\renewcommand{\headrulewidth}{0pt}
\renewcommand{\footrulewidth}{0pt}

% Custom pages and sections
% Cover page laid out like the faculty template (DACNGD1_Template/sections/cover-page.tex).
% \stuname takes table rows: \textbf{STUDENT 1:} & Name -- ID \\ ...
\def\coverpage{
  \pagestyle{empty}

  \begin{tikzpicture}[remember picture,overlay]
    \draw[line width=3pt](
    $(current page.north west) + (3.0cm,-2.0cm)$
    ) rectangle (
    $(current page.south east) + (-2.0cm,2.0cm)$
    );
    \draw[line width=1pt](
    $(current page.north west) + (3.1cm,-2.1cm)$
    ) rectangle (
    $(current page.south east) + (-2.1cm,2.1cm)$
    );
  \end{tikzpicture}

  \begin{center}
    \fontsize{15}{18}\selectfont
    \textbf{\MakeUppercase{\@upperuniname}}

    \textbf{\MakeUppercase{\@uniname}}

    \textbf{\MakeUppercase{\@deptname}}
    \vfill
    \includegraphics[scale=0.4]{graphics/hcmut.png}
    \vfill
    \textbf{REPORT}

    \textbf{\MakeUppercase{\@reporttype}}

    \textbf{\MakeUppercase{\@semester}}

    \rule{0.8\textwidth}{0.5pt}

    {\fontsize{18}{22}\selectfont
    \textcolor{blue}{\textbf{\MakeUppercase{\@title}}}\par}

    \rule{0.8\textwidth}{0.5pt}

    \vspace{0.4cm}
    \textbf{MAJOR: \MakeUppercase{\@stumajor}}

    \vspace{0.2cm}
    \begin{tabular}{l l}
      \textbf{COUNCIL:} & \@defcouncil \\
      \textbf{SUPERVISOR(s):} & \@supervisor \\
    \end{tabular}

    \textbf{------o0o------}

    \begin{tabular}{l l}
      \@stuname
    \end{tabular}
    \vfill
    \MakeUppercase{\@reportplace}, \@reporttime
  \end{center}
  \normalsize
  \cleardoublepage

  \pagestyle{fancy}
}

\providecommand{\phantomsection}{}
\newenvironment{preface}[1]{
  \vspace*{\stretch{2}}
  \thispagestyle{plain}
  {\noindent \bfseries \Huge #1}%
  \phantomsection\addcontentsline{toc}{chapter}{#1}
  \begin{center}
  \end{center}
}{
  \vspace*{\stretch{5}}
  \clearpage
}
