# Meridian: Sales Intelligence Dashboard

**CodeAlpha Data Analytics Internship · Task 3: Data Visualization** · by Rupali Jat

An interactive sales dashboard built with Python, Pandas, NumPy, Matplotlib, Seaborn, Plotly and Streamlit. Every number and chart recalculates from the sidebar filters.

![Executive overview](assets/screenshots/01-executive-overview.png)

## Business problem

A retailer growing its revenue wants to know where it actually makes money. Which categories, regions and products drive profit, which lose it, and what are discounts costing? The dashboard answers this in six pages.

## Dataset

Tableau's *Sample - Superstore*, a fictional US retailer: 9,994 order lines, 5,009 orders, 793 customers, 3 Jan 2015 to 30 Dec 2018. See [data/README.md](data/README.md) for the source, the download link, and a licence note.

## Technologies

Python 3.11+, Pandas, NumPy, Plotly (dashboard charts), Matplotlib and Seaborn (notebook and the correlation view), Streamlit (app), custom CSS (theme).

## Install and run

```bash
cd CodeAlpha_DataVisualization
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Open http://localhost:8501. Extra commands:

```bash
python -m src.validate_kpis        # 36 checks against an independent recomputation
python -m src.insights             # print the generated business insights
python -m jupyter lab notebooks/   # open the analysis notebook
```

## Features

- **Executive Overview**: revenue, profit, orders, average order value, margin, like-for-like year-on-year change, sparklines.
- **Sales Analysis**: monthly trend, yearly bars, category and sub-category, region, top products, seasonality.
- **Profitability**: profit by category, sub-category, region and state; discount versus profit; loss-making products with CSV download.
- **Interactive Explorer**: pick the grouping, measure, chart type, top N and time grain.
- **Business Insights**: findings written from the filtered data, each with a recommendation.
- **Data & Method**: cleaning report, KPI definitions, attribution.
- Filters for date, region, category, sub-category and product, all linked. Dark glass-style theme, bundled fonts, responsive layout.

## Data cleaning

| Check | Result |
|---|---|
| Stray rows from other worksheets | 806 removed |
| Missing Order Date, invalid numbers or dates | none left after that |
| Repeated order lines | 1 flagged and kept (could be a genuine second line) |
| Missing postal codes | 11 marked "Unknown" (not used in any KPI) |
| Types | dates parsed, postal codes kept as text, categoricals set |

Derived fields: Year, Month, Quarter, Days to Ship, Profit Margin, Is Loss, Discount Band.

## Findings (from the full data)

- Revenue is $2.30M and profit $286.4K, a 12.5% margin.
- Revenue grew 20.4% in 2018 and 29.5% in 2017, but profit grew only 14.2% in 2018, so margin fell 0.7 points to 12.7%.
- Discounts above 20% (13.9% of order lines) lost $135.4K at a -37.3% margin. Lines at 20% or less earned $421.8K at 21.8%.
- Technology gives 50.8% of profit from 36.4% of revenue. Furniture's margin is only 2.5%.
- Tables (-$17.7K), Bookcases (-$3.5K) and Supplies (-$1.2K) lose money.
- West earns a 14.9% margin, Central 7.9%. Texas lost $25.7K.
- 301 of 1,850 products (16.3%) lose $77.1K combined. The worst is the Cubify CubeX 3D Printer Double Head Print, at -$8.9K.
- October to December bring 38.2% of annual revenue.
- The top 20% of customers produce 48.1% of revenue.

## Screenshots

| | |
|---|---|
| ![Sales](assets/screenshots/02-sales-analysis.png) | ![Profitability](assets/screenshots/03-profitability.png) |
| ![Explorer](assets/screenshots/04-interactive-explorer.png) | ![Insights](assets/screenshots/05-business-insights.png) |

## Project structure

| Path | Purpose |
|---|---|
| `app.py` | Streamlit app: page layout, sidebar filters, navigation |
| `src/data_loader.py` | Loads the CSV, cleans it, builds derived columns, returns a cleaning report |
| `src/filters.py` | Filter dataclass and the function that applies it |
| `src/metrics.py` | All calculations: KPIs, YoY, breakdowns, discount bands, seasonality |
| `src/charts.py` | Every Plotly figure plus the Seaborn correlation view |
| `src/insights.py` | Builds insight text from the calculated numbers |
| `src/theme.py` | CSS, fonts and the HTML for cards, hero and sections |
| `src/fmt.py` | Money, percent and number formatting |
| `src/validate_kpis.py` | Independent recomputation that checks the app's numbers |
| `notebooks/01_sales_analysis.ipynb` | Executed exploratory analysis |
| `assets/` | Logo, fonts (SIL OFL), screenshots, notebook figures |
| `docs/` | LinkedIn demo script and interview Q&A |

## Limitations

- The data is a fictional sample from 2015 to 2018, so the findings illustrate method and are not real market facts.
- Profit is as supplied. There is no cost, returns or marketing data to break it down further.
- The data covers the US only and has no forecasting or customer-level cohort analysis.
- Year-on-year compares the latest year in the filter with the prior one over the same months. It is hidden when there is no prior year.
- Streamlit holds the data in memory, which suits this size but not millions of rows.

## Credits

Data: Tableau Software, *Sample - Superstore*. Fonts: Michroma, Manrope and IBM Plex Mono (SIL Open Font License, see `assets/fonts/LICENSES.txt`).
