# ADR-002: Use Streamlit for Analytics Dashboard

## Status
Accepted

## Context
Quantum needed a dashboard to visualize:
- Sales trends over time
- Customer segmentation results
- ML forecast accuracy
- Data quality metrics
- Ad-hoc file profiling

Requirements:
- Real-time updates (refresh on data changes)
- Interactive filters (date, store, category)
- Fast deployment (no frontend team)
- Python-first (data team can maintain)

Options considered:
- Tableau/Power BI: Great but expensive, requires licenses
- React SPA: Flexible but requires frontend engineer
- Streamlit: Python-native, rapid development
- Dash (Plotly): Similar to Streamlit, more complex

## Decision
Use Streamlit as the analytics dashboard framework.

## Rationale
1. **Python-Native:** Data team (Pandas/Numpy/scikit-learn) can build and maintain
2. **Speed:** Dashboard built in <2 days, not weeks
3. **Interactivity:** Filters, caching, and state management built-in
4. **Deployment:** Works in Docker, CI/CD friendly
5. **Visualizations:** Plotly integration for professional charts
6. **Cost:** Open source, free hosting options

## Consequences
- **Positive:**
  - Easy iteration and updates
  - Excellent for exploratory data analysis
  - Great for internal teams (not public-facing)
  - Very fast to prototype ideas
  
- **Negative:**
  - Less suitable for public-facing dashboards (UX is "functional")
  - Performance scales to ~1000 users (not millions)
  - Limited custom styling vs React

## Implementation
- Main app: `app/main.py`
- Views: `app/views/` (overview, customers, forecast, anomalies, quality, upload)
- State: Streamlit session_state for caching and filtering
- Performance: `@st.cache_resource` for expensive computations
- Deployment: Docker image in production

## Alternative: Power BI Export
Star schema exported to Parquet files (`output/powerbi/`) allows Power BI to consume if needed in future.
