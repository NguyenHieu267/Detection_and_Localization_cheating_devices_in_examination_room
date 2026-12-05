\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{hcmut-thesis}

\DeclareOption*{\PassOptionsToClass{\CurrentOption}{memoir}}
\ProcessOptions\relax
\LoadClass[12pt,a4paper]{memoir}

% English-language template: no VnTeX dependency.
% T1 is the standard font encoding for pdfLaTeX with Latin-script text.
\RequirePackage[T1]{fontenc}
\RequirePackage[utf8]{inputenc}
\RequirePackage{anyfontsize,mathptmx}

\RequirePackage{geometry,graphicx,indentfirst,setspace}
\RequirePackage{tikz}
\RequirePackage[center]{caption}

\RequirePackage{fancyhdr,hyperref}
\RequirePackage[super,square,sort]{natbib}

% Change to [english,vietnamese] to use Vietnamese labels
\RequirePackage[english]{babel}

% Custom commands
\newcommand{\Month}{
  \ifcase \the\month
  \or January
  \or February
  \or March
  \or April
  \or May
  \or June
  \or July
  \or August
  \or September
  \or October
  \or November
  \or December
  \fi
}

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
\newcommand{\@reviewer}{Reviewer}
\newcommand{\reviewer}[1]{\renewcommand{\@reviewer}{#1}}

\newcommand{\@stuname}{STUDENT:\ H (xxxxxxx)}
\newcommand{\stuname}[1]{\renewcommand{\@stuname}{#1}}

\newcommand{\@reportplace}{Ho Chi Minh City}
\newcommand{\reportplace}[1]{\renewcommand{\@reportplace}{#1}}

\newcommand{\@reporttime}{\Month \the\year}
\newcommand{\reporttime}[1]{\renewcommand{\@reporttime}{#1}}

% Configurations
\usetikzlibrary{calc}

\geometry{
  paper=a4paper,
  left=3cm,
  right=2cm,
  vmargin=2cm,
  includeheadfoot=true,
  headheight=30pt
}

\renewcommand{\large}{\fontsize{15}{15}\selectfont}
\renewcommand{\Large}{\fontsize{20}{20}\selectfont}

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
  citecolor=red,
  urlcolor=blue
}

\renewcommand{\headrulewidth}{0.3pt}
\renewcommand{\footrulewidth}{0pt}

\pagestyle{fancy}
\fancyhf{}

% ============================================================
% HEADER AND FOOTER
% ============================================================

\pagestyle{fancy}
\fancyhf{}

% Display chapter title instead of section title
\if@twoside
  \fancyhead[EL,OR]{\bfseries\nouppercase\leftmark}
\else
  \fancyhead[R]{\bfseries\nouppercase\leftmark}
\fi

% Page number at the bottom center
\fancyfoot[C]{\thepage}

\renewcommand{\headrulewidth}{0.3pt}
\renewcommand{\footrulewidth}{0pt}

\fancyfoot[C]{\thepage}

% Custom pages and sections
\def\coverpage{
  \pagestyle{empty}
  \fontsize{15}{18}\selectfont\bfseries

  \begin{tikzpicture}[remember picture,overlay]
    \draw[line width=3pt](
    $(current page.north west) + (3.0cm,-2.0cm)$
    ) rectangle (
    $(current page.south east) + (-2.0cm,2.0cm)$
    );
    \draw[line width=1pt](
    $(current page.north west) + (2.9cm,-1.9cm)$
    ) rectangle (
    $(current page.south east) + (-1.9cm,1.9cm)$
    );
  \end{tikzpicture}

  \vspace*{-3\baselineskip}
  \begin{center}
    \MakeUppercase{\@upperuniname}

    \MakeUppercase{\@uniname}

    \MakeUppercase{\@deptname}
    \vfill
    \includegraphics[scale=0.4]{graphics/hcmut.png}
    \vfill
    REPORT

    \MakeUppercase{\@reporttype}

    {\mdseries\MakeUppercase{\@semester}}
    \vfill
    {\fontsize{20}{24}\selectfont
    \MakeUppercase{\parbox[c]{0.8\linewidth}{\centering\@title}}}
    \vfill
    MAJOR: \MakeUppercase{\@stumajor}
  \end{center}
  \vfill
  \hfill\parbox[t]{13.5cm}{
    \begin{tabular}{@{}l l@{}}
      COUNCIL: & \@defcouncil \\
      SUPERVISOR(s): & \@supervisor \\
      REVIEWER(s): & \@reviewer \\
    \end{tabular}

    \hspace*{5cm}---o0o---

    \@stuname
  }
  \vfill
  \mdseries
  \begin{center}
    \MakeUppercase{\@reportplace, \the\year}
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
