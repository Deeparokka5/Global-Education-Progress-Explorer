# Global Education Progress Explorer

**Exploring Enrollment and Completion Rates Across Countries Over Time**

Visual Data Science | Interactive Dashboard Project | TU Wien

## 1. Project overview

Global Education Progress Explorer is an interactive dashboard designed to communicate important changes in education participation and completion to a broad audience, including researchers, education policymakers and other stakeholders. The dashboard combines four complementary visualizations, summary indicators and dynamic findings on a single screen.

**Research question:** How have education enrollment and completion rates changed in different countries over time?

The application is built with Python, Pandas, Dash, Plotly and CSS, and supports packaging as a standalone Windows executable using PyInstaller.

### Dashboard preview

![Enrollment dashboard, primary education, 2000–2020](docs/dashboard-preview.png)

The screenshot shows the Enrollment indicator with Primary education, 2000–2020, and the available-countries-per-level option. 

## 2. Run the submitted dashboard (Windows)

1. Open `Global_Education_Explorer.exe` (located in `dist/` in the development project).
2. The application starts a local server and opens the dashboard in your default web browser. If the browser does not open automatically, copy the local URL displayed in the console into your browser.
3. Keep the console window open while using the dashboard.
4. To stop the application, press `Ctrl+C` in the console or close the console window.

A correctly built standalone executable includes the required Python dependencies, cleaned datasets and CSS. Python installation is not required for the end user. Ordinary dashboard analysis runs locally; internet access is only needed to visit external links, such as the data source. The first launch may take longer while the packaged application initializes.

## 3. Dashboard features

| Visualization        | Purpose                                                                             | Visual encoding                                                                       |
| :------------------- | :---------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------ |
| Line chart           | Compare historical enrollment or completion trends across selected countries.       | Year on the horizontal axis, rate on the vertical axis, distinct country colors.      |
| Donut chart          | Show the proportion of comparable countries with increases, decreases or no change. | Segment size, consistent direction colors, percentages and counts.                    |
| Horizontal bar chart | Identify up to ten countries with the largest increases or decreases.               | Bar length and position represent percentage-point change; direct labels show values. |
| Vertical bar chart   | Compare average changes across education levels.                                    | Bar height and a zero baseline distinguish positive and negative changes.             |

Blue represents increases, red represents decreases and gray represents unchanged values in the change visualizations. Labels, numbers and bar direction provide additional information beyond color. The unchanged category is shown when its count is nonzero.

Four KPI cards summarize the number of comparable countries, the average rate change, the number of countries with increases at all available levels, and the number with increases in both enrollment and completion. A dynamic Key Finding highlights the selected data's main pattern.

### Interactive controls

| Control                           | Function                                                                                                                 |
| :-------------------------------- | :----------------------------------------------------------------------------------------------------------------------- |
| Education indicator               | Switch between enrollment and completion.                                                                                |
| Education level                   | Select primary, lower secondary, upper secondary or tertiary education where available.                                  |
| Start year / End year             | Select a valid period with comparable country observations.                                                              |
| Select Countries to Compare       | Change the countries in the trend chart only; the other charts retain their broader eligible-country samples.            |
| Compare Enrollment and Completion | Show both indicators in the trend chart when available, using different line styles and matched observations.            |
| Ranking direction                 | Switch between the largest increases and largest decreases.                                                              |
| Country sample                    | Compare the same countries across levels or use available countries separately for each level.                           |
| Reset filters / Fullscreen        | Restore the default dashboard view or expand the dashboard.                                                              |
| Plotly chart tools                | Inspect values using hover tooltips and zoom or pan where supported. Use autoscale/reset axes to restore the chart view. |

### Linked visualizations

- Click an increased or decreased donut segment to update the ranking direction.
- Click a country in the ranking chart to focus the trend chart on that country.
- Click a bar in the education-level chart to update the education-level filter.

The corresponding dropdown controls provide alternative ways to perform these selections.

## 4. Key findings: default example

The default view compares **primary enrollment from 2000 to 2020**, with Nepal, the United Kingdom and Ghana selected for the trend chart.

| Measure                                                            |     Result |
| :----------------------------------------------------------------- | ---------: |
| Countries with observations in both years                          |        116 |
| Average enrollment rate change (equal country weights)             |   +1.36 pp |
| Countries with increases                                           | 49 (42.2%) |
| Countries with decreases                                           | 67 (57.8%) |
| Countries with increases at all four levels                        |   11 of 41 |
| Countries with increases in both primary enrollment and completion |    2 of 12 |

**Main insight:** Despite an average increase of 1.36 percentage points in primary enrollment, most comparable countries experienced a decline (57.8%). Large increases in some countries can outweigh decreases in others. An average alone therefore does not describe the experience of most countries.

The selected country trends also differ: Nepal increased by 7.6 pp, the United Kingdom by 1.7 pp and Ghana by 18.5 pp. Sierra Leone recorded the largest increase among comparable countries, rising from 63.3% to 142.8% (+79.5 pp).

Using the same 41 countries across all four education levels, the average changes were:

| Education level | Average change |
| :-------------- | -------------: |
| Primary         |        -2.7 pp |
| Lower secondary |        +9.9 pp |
| Upper secondary |       +19.2 pp |
| Tertiary        |       +22.3 pp |

Tertiary enrollment had the largest average increase in this matched sample. The primary average in this chart differs from the overall +1.36 pp KPI because the two calculations use different country samples (41 versus 116). These findings describe the default view; all relevant results change with the selected filters.

### Completion example (dashboard screenshot)

Switch to **Completion**, retain **Primary** and **2000–2020**, and select **Available countries per level** in the education-level chart.

| Measure | Result |
| --- | ---: |
| Countries with observations in both years | 14 |
| Average completion rate change | +14.21 pp |
| Countries with increases | 14 (100%) |
| Countries with decreases | 0 (0%) |
| Countries with increases at all three available levels | 14 of 14 |
| Countries with increases in both primary enrollment and completion | 2 of 12 |
| Primary completion coverage | 14 of 159 eligible countries |

Rwanda recorded the largest primary completion increase, from 27.8% to 62.9% (+35.0 pp, calculated from unrounded rates). Average completion changes were +14.2 pp for primary, +21.0 pp for lower secondary and +22.5 pp for upper secondary education. Although the available-sample option permits different country groups, the supplied data yield the same 14 countries at all three levels for this period.

**Interpretation:** All 14 comparable countries improved, but only 14 of 159 countries with any valid primary completion observation have data at both endpoints. This finding cannot be generalized to all countries. The selected trend countries (Nepal, United Kingdom and Ghana) have observations within the period but not at both exact endpoints; their trend summaries use their own first and last observed years and do not enter the 14-country endpoint comparison.

## 5. Data and methodology

**Data source:** [Our World in Data — education enrollment and completion rates](https://ourworldindata.org/grapher/primary-secondary-enrollment-completion-rates).

The supplied source CSV contains 9,070 rows and 10 columns (1970–2025). The dashboard loads two cleaned CSV files:

| File | Rows | CSV year range | Valid country rate year range | Education levels |
| --- | ---: | --- | --- | --- |
| `Dataset/enrollment_only_cleaned.csv` | 8,937 | 1970–2025 | 1970–2025 | Primary, lower secondary, upper secondary, tertiary |
| `Dataset/completion_only_cleaned.csv` | 1,699 | 1990–2025 | 1996–2024 | Primary, lower secondary, upper secondary |

Counts refer to rows in the supplied cleaned CSVs, not unique countries or individual students. After ISO alpha-3 country/territory filtering, reshaping and removal of missing rates and duplicates, the enrollment data contain 21,338 valid country-year-level observations across 222 country/territory codes, and completion contains 3,651 observations across 169 codes. CSV year ranges include rows without usable rates; valid country rate ranges describe observations actually available for analysis. The exact original export date/version and full indicator metadata were not supplied. Coverage varies by country, indicator and level; selectable years depend on the presence of comparable country pairs. Country/territory codes are used to identify observations and regional aggregates are excluded from country-level comparisons.

### Calculations and interpretation

- **Percentage-point change (pp):** end-year rate minus start-year rate. An increase from 70% to 90% is +20 pp, not a 20% relative increase.
- **Comparable countries:** a country must have an observation for the selected indicator and level in both selected years. Missing observations are not replaced with zero.
- **Average change:** the arithmetic mean of the individual country changes. Each comparable country has equal weight; this is not a population-weighted global rate.
- **Distribution:** countries are classified by whether the change is positive, negative or zero. The donut represents countries, not students.
- **Common sample:** education-level comparison uses countries with valid observations at every available level in both years. The alternative available-countries method may use different samples across levels and should be interpreted with caution.
- **Both indicators:** the relevant KPI uses countries with comparable enrollment and completion observations for the selected level. Tertiary completion is unavailable in the supplied data.
- **Gross Enrollment Ratio (GER):** enrollment values are interpreted as gross ratios, which can exceed 100% because the numerator includes students outside the official age group. See the [UNESCO Institute for Statistics glossary](https://databrowser.uis.unesco.org/resources/glossary) for the general definition. The exact original indicator metadata remain unconfirmed.
- **Completion rate:** The percentage of the relevant population that has completed a particular education level. The exact completion-age cohort in the supplied dataset is unconfirmed.
- **Missing years:** trends show observed values and may connect across missing years. Connecting observations does not create estimated or interpolated data values.

### Limitations

The dashboard is descriptive: it does not establish the causes of changes, measure education quality, or directly measure dropout. A decrease in a gross enrollment ratio is not necessarily a decrease in the number of enrolled students. Completion and enrollment are distinct indicators. Incomplete country coverage can affect averages and rankings; small or different samples should not be generalized to all countries.

## 6. Project structure

```text
Global_Education_Progress_Explorer_Enhanced/
├── assets/
│   └── style.css
├── Dataset/
│   ├── completion_only_cleaned.csv
│   └── enrollment_only_cleaned.csv
├── docs/
│   └── dashboard-preview.png
├── notebook/
│   ├── completion.ipynb
│   └── enrollment.ipynb
├── src/
│   ├── completion.py
│   ├── dashboard.py
│   └── enrollment.py
├── test/
│   ├── check_analysis.py
│   ├── check_browser.py
│   └── check_notebooks.py
├── build_windows.bat
├── requirements.txt
├── requirements-notebooks.txt
└── README.md

```

The original `primary-secondary-enrollment-completion-rates.csv` may also be retained in `Dataset/` for provenance; it is not required by the dashboard loader.

Generated directories: `dist/` contains the final executable, `build/` contains temporary PyInstaller artifacts, `.venv/` contains a local Python environment, and `browser_evidence/` contains test screenshots. These directories are not source-code requirements; only the final EXE is explicitly required for the dashboard submission.

## 7. Run from source (developers)

Python 3.11 or 3.12 is recommended. Open PowerShell in the project root and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python src/dashboard.py

```

If PowerShell prevents environment activation, use the virtual environment's Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src/dashboard.py

```

## 8. Supporting notebooks

The Enrollment and Completion notebooks provide the supporting exploratory analysis and use the shared analysis modules. The Enrollment notebook defaults to primary education, 2000–2020; the Completion notebook uses 2000–2024. The default countries can differ because of data availability.

Install the notebook dependencies and execute the notebooks to refresh their saved outputs after changing shared analysis code:

```powershell
python -m pip install -r requirements-notebooks.txt nbconvert
python -m nbconvert --to notebook --execute --inplace notebook/enrollment.ipynb notebook/completion.ipynb

```

Alternatively, open each notebook in VS Code or Jupyter, restart the kernel, run all cells and save.

## 9. Testing and validation

From the project root, with the virtual environment active, run:

```powershell
python -m pip install -r requirements.txt
python test/check_analysis.py
python test/check_notebooks.py
python -m pip install playwright
python -m playwright install chromium
python test/check_browser.py

```

| Test                 | Scope                                                                                                        |
| :------------------- | :----------------------------------------------------------------------------------------------------------- |
| `check_analysis.py`  | Calculations, comparable samples, chart outputs, date selection, titles, reset and linked callback behavior. |
| `check_notebooks.py` | Saved notebook charts, consistency with shared analysis, ranking directions and sample methods.              |
| `check_browser.py`   | Live dashboard rendering, screen fit, filters, linked interactions, reset and browser errors.                |

The notebook consistency test reads saved notebook JSON and compares Plotly figures; it does not execute notebooks and does not require the Jupyter environment. Install notebook dependencies separately to regenerate outputs.

Browser screenshots are saved in `browser_evidence/` at 1920 × 1080, 1366 × 768 and 1280 × 720. Inspect them for readability. Manually check the compare toggle, multi-country selection, hover, zoom, fullscreen and keyboard focus. A successful test of Python source is not a substitute for testing the packaged executable.

## 10. Build the Windows executable

On Windows, with Python available on PATH, run:

```powershell
.\build_windows.bat

```

The build script creates a virtual environment, installs dependencies and PyInstaller, runs the calculation and notebook checks, and bundles the cleaned datasets and CSS with the application.

**Output:** `dist/Global_Education_Explorer.exe`

Test the packaged application with:

```powershell
python test/check_browser.py --exe dist/Global_Education_Explorer.exe

```

Before submission, copy the executable to a separate folder and verify that it starts and displays all charts without relying on the source project. Preferably test it on a Windows computer without Python installed.

## 11. Submission

The required dashboard deliverable is **`Global_Education_Explorer.exe`**. Keep the source code, notebooks, README and testing evidence as supporting materials or provide them if requested. Temporary build files and the local virtual environment do not need to be submitted.

The dashboard is designed to address the assignment's four-visualization, appropriate-chart, visual-encoding, interactivity and single-screen requirements. Verify screen fit and packaged execution using the tests above before submission. Its purpose is to communicate meaningful findings, not simply display data.
