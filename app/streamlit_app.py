"""Streamlit front end: pick a customer, read the dossier, export it.

    streamlit run app/streamlit_app.py
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from kyc_dossier.generate import GeneratorConfig, generate  # noqa: E402
from kyc_dossier.pipeline import DossierPipeline  # noqa: E402
from kyc_dossier.render import to_markdown  # noqa: E402

st.set_page_config(page_title="KYC Case Dossier", layout="wide")
st.title("KYC pre-analysis case dossier")
st.caption("Synthetic data only. The dossier gathers facts; the analyst owns the decision.")


@st.cache_resource
def load(seed: int, n: int) -> DossierPipeline:
    cfg = GeneratorConfig(n_customers=n, seed=seed)
    return DossierPipeline(generate(cfg), cfg.as_of)


with st.sidebar:
    seed = st.number_input("Random seed", value=42, step=1)
    n = st.slider("Customers", 10, 200, 40)

pipe = load(int(seed), int(n))
overview = pipe.portfolio_overview()

st.subheader("Portfolio triage")
st.dataframe(overview, use_container_width=True, hide_index=True)

cid = st.selectbox("Open a case", overview["customer_id"])
dossier = pipe.build(cid)
md = to_markdown(dossier)

c1, c2, c3 = st.columns(3)
c1.metric("Indicative rating", dossier.risk_rating)
c2.metric("Red flags", len(dossier.flags))
c3.metric("Turnover ratio (90d)", f"{dossier.volumes['turnover_ratio']}x")

st.markdown(md)
st.download_button("Download dossier (.md)", md, file_name=f"dossier_{cid}.md")
