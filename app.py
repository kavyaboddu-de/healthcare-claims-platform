import streamlit as st
import duckdb, json
from src.pipeline import ROOT
st.set_page_config(page_title='Healthcare Claims Intelligence',layout='wide')
st.title('Healthcare Claims Intelligence')
st.caption('Synthetic data | Local AWS architecture simulation')
if not (ROOT/'data/gold/healthcare.duckdb').exists():
    st.error('Run python -m src.pipeline first.'); st.stop()
with duckdb.connect(str(ROOT/'data/gold/healthcare.duckdb'),read_only=True) as db:
    totals=db.execute("SELECT count(*),sum(billed),sum(paid),sum(billed) FILTER (WHERE status='Pending') FROM fact_claims").fetchone()
    cols=st.columns(4)
    for col,label,value in zip(cols,['Accepted claims','Billed','Paid','Pending billed'],[str(totals[0]),*[f'${x or 0:,.2f}' for x in totals[1:]]]): col.metric(label,value)
    provider_df = db.cursor().execute(
        "SELECT provider_name, denial_rate FROM mart_provider"
    ).fetchdf()

    st.subheader("Provider denial rates (%)")
    st.bar_chart(provider_df.set_index("provider_name")["denial_rate"])
    status_df = db.cursor().execute(
        "SELECT * FROM mart_status"
    ).fetchdf()

    st.subheader("Claims by status")
    st.dataframe(status_df)
    denials_df = db.cursor().execute(
        "SELECT * FROM mart_denials"
    ).fetchdf()

    st.subheader("Denial reasons")
    st.dataframe(denials_df)
st.subheader('Pipeline quality report'); st.json(json.loads((ROOT/'reports/quality.json').read_text()))
