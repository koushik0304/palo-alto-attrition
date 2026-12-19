# Workforce Attrition Patterns and Risk Hotspot Analysis

Diagnostic HR analytics for a Palo Alto Networks case study (Unified Mentor internship).

## Deliverables
- `app.py`: Streamlit dashboard
- [Research paper](Research_Paper.pdf)
- [Executive summary](Executive_Summary.pdf)

## Dashboard
Four views (Overview, Departments & Roles, Demographics, Tenure & Workload) with filters for department,
job role, tenure range, overtime and business travel, plus demographic filters.

## Headline results
| Measure | Value |
|---|---|
| Overall attrition | 16.1% (237 of 1,470) |
| Overtime vs no overtime | 30.5% vs 10.4% |
| 0-2 years at company | 29.8% |
| Sales Representatives | 39.8% |
| Entry level with overtime | 52.6% |

These are associations in a sample dataset, not proof of cause.

## Run it
```bash
pip install -r requirements.txt
streamlit run app.py
```
To rebuild the PDFs: `pip install reportlab matplotlib scipy` then `python make_reports.py`.
