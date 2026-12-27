# Zippto Night Owl analysis

A practical, cost-first read of Zippto's overnight delivery launch. The report and dashboard are authored for the decision in this dataset rather than a generic KPI walkthrough.

- **Decision memo + 12 answers + cleaning ledger + experiment:** [report.md](report.md)
- **Printable report PDF:** [report.pdf](report.pdf)
- **Interactive dashboard:** [dashboard.html](dashboard.html)
- **SQL query book:** [queries.sql](queries.sql)
- **Reproducible calculations:** [analyze.py](analyze.py)
- **Answer export:** [answers.csv](answers.csv)
- **PDF generator:** [make_report_pdf.py](make_report_pdf.py)

## Re-run

Extract the supplied dataset to `data/`, then run:

```powershell
python analyze.py
python build_dashboard.py
python make_report_pdf.py
```

The source dataset is intentionally excluded from this repository; add the supplied files locally under `data/` before running the calculations. The dashboard itself has no external assets or dependencies.
