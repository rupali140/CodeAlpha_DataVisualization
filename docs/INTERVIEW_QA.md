# 15 interview questions on this project

**1. What problem does the project solve?**
It shows where a retailer makes and loses money. Profit by category, region, product and discount level is hard to see in raw rows, so the dashboard makes it explorable.

**2. Why this dataset?**
Sample Superstore is a well-known public retail dataset with sales, profit, discount and geography, so it supports every required section. It is fictional, and I say so in the README.

**3. What data problems did you find?**
The copy had 806 stray rows from other worksheets (no order date, non-numeric Row ID), 11 missing postal codes, dates stored as text and postal codes that had lost leading zeros. After cleaning, 9,994 rows remain and the totals match the published figures.

**4. Why did you keep the one repeated order line?**
It is identical except for Row ID, so it could be a genuine second line. Dropping it changed the totals away from the source. I flag it and keep it, and document that choice.

**5. How did you define the KPIs?**
Revenue is the sum of Sales, profit the sum of Profit, orders the distinct Order IDs, AOV is revenue over orders, and margin is total profit over total revenue.

**6. Why is margin a ratio of sums and not an average of line margins?**
Averaging line margins gives small orders the same weight as large ones. The ratio of sums is the real business margin.

**7. How is year-on-year calculated?**
The latest year in the filter against the prior year, using only the months present in the latest year. That keeps a part-year from being compared with a full year. It is hidden when there is no prior year.

**8. How did you verify your numbers?**
`src/validate_kpis.py` recomputes everything with the plain `csv` module and compares across 8 filter scenarios. Breakdowns must sum to the KPI totals. 36 checks pass.

**9. How do the filters work?**
A `Filters` dataclass holds the selections and one function applies them. Every metric and chart takes the filtered frame, so nothing is computed from unfiltered data. An empty selection means "all". Dependent filters are sanitised when a parent changes.

**10. Why Plotly for the dashboard and Matplotlib/Seaborn in the notebook?**
Plotly gives hover and interactivity in the app. Matplotlib and Seaborn suit static, reproducible analysis in the notebook. The Seaborn heatmap is also shown in the app.

**11. What was your main business insight?**
Discounts above 20% are unprofitable: -$135.4K at a -37.3% margin. Lines at 20% or less earned 21.8%. A discount cap or approval rule is the clearest recommendation.

**12. Why do the insights not look hardcoded?**
`src/insights.py` computes every figure from the filtered data and builds the text from it. Change the filter and the insights change.

**13. How did you handle outliers in the discount scatter?**
I trimmed the y-axis to the 1st-99th percentile and say in the subtitle how many extreme lines are off-screen. Nothing is removed from the data.

**14. What would you improve with more time?**
Cache heavy calculations, add forecasting, cost and returns data, a customer cohort view, automated tests in CI, and deployment on Streamlit Community Cloud.

**15. What are the limitations?**
The data is fictional and ends in 2018, profit has no cost breakdown, it covers the US only, and correlation is not causation. A discount may be tied to product mix, which I did not control for.
