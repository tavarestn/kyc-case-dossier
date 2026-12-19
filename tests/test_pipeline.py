from datetime import date

import pytest

from kyc_dossier.generate import GeneratorConfig, generate
from kyc_dossier.pipeline import DossierPipeline
from kyc_dossier.render import to_markdown

CFG = GeneratorConfig(n_customers=30, seed=7)


@pytest.fixture(scope="module")
def data():
    return generate(CFG)


@pytest.fixture(scope="module")
def pipe(data):
    return DossierPipeline(data, CFG.as_of)


def scenario_ids(data, scenario):
    c = data["customers"]
    return set(c.loc[c.scenario == scenario, "customer_id"])


def flagged(pipe, flag):
    f = pipe.table("risk_flags")
    return set(f.loc[f.flag == flag, "customer_id"])


def test_generator_is_reproducible():
    a, b = generate(CFG), generate(CFG)
    assert a["transactions"].equals(b["transactions"])


def test_every_customer_has_volumes(pipe, data):
    assert len(pipe.table("volume_windows")) == len(data["customers"])


def test_windows_are_monotonic(pipe):
    v = pipe.table("volume_windows")
    assert (v.in_30d <= v.in_60d).all() and (v.in_60d <= v.in_90d).all()


@pytest.mark.parametrize("scenario,flag", [
    ("turnover_spike", "TURNOVER_MISMATCH"),
    ("high_risk_corridor", "HIGH_RISK_JURISDICTION"),
    ("structuring", "POSSIBLE_STRUCTURING"),
    ("ubo_gap", "OWNERSHIP_GAP"),
    ("pep_ubo", "PEP_OWNER"),
])
def test_seeded_scenarios_are_detected(pipe, data, scenario, flag):
    expected = scenario_ids(data, scenario)
    assert expected, f"no customers seeded with {scenario}"
    assert expected <= flagged(pipe, flag)


def test_clean_customers_rarely_flagged(pipe, data):
    clean = scenario_ids(data, "clean")
    flagged_clean = clean & set(pipe.table("risk_flags").customer_id)
    assert len(flagged_clean) / len(clean) < 0.2


def test_top_counterparties_at_most_five(pipe):
    tc = pipe.table("top_counterparties")
    assert tc.groupby("customer_id").size().max() <= 5


def test_dossier_renders(pipe):
    d = pipe.build("C0002")  # seeded turnover spike
    md = to_markdown(d)
    assert d.risk_rating == "High"
    assert "TURNOVER_MISMATCH" in md and "Analyst checklist" in md


def test_unknown_customer(pipe):
    with pytest.raises(KeyError):
        pipe.build("C9999")


def test_as_of_excludes_future(data):
    early = DossierPipeline(data, date(2026, 9, 1))
    assert early.table("volume_windows").in_30d.sum() < DossierPipeline(data, CFG.as_of).table(
        "volume_windows").in_30d.sum() * 2
