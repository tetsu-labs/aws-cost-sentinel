import json
import streamlit as st
from sentinel import estimate
from aws_api import prices, billing, client, REGIONS

st.set_page_config(page_title="AWS Cost Sentinel", layout="wide")
st.title("AWS Cost Sentinel")
st.caption("Manual estimates exclude discounts, taxes, free tiers and tiered pricing. AWS API calls require read-only credentials and may incur fees.")
a,b,c = st.tabs(["Estimate", "Pricing API", "Cost Explorer"])
with a:
    with open("example.json", encoding="utf-8") as f:
        sample = json.load(f)
    st.warning("Sample rates are fictional. Replace with verified AWS rates.")
    rows = st.data_editor(sample, num_rows="dynamic")
    try:
        result = estimate(rows)
        st.metric("Monthly USD", str(result["totals"]["current_usd"]))
        st.metric("Proposed USD", str(result["totals"]["proposed_usd"]))
        st.metric("Savings USD", str(result["totals"]["savings_usd"]))
        st.dataframe(result["items"])
        st.download_button("Export JSON", json.dumps(result, default=str), "estimate.json")
    except Exception as e:
        st.error(str(e))
with b:
    region = st.selectbox("Region", list(REGIONS))
    service = st.text_input("Service code", "AmazonEC2")
    attrs = st.text_area("Exact product attributes (JSON)", '{"instanceType":"t3.micro","operatingSystem":"Linux","tenancy":"Shared","preInstalledSw":"NA","capacitystatus":"Used"}')
    if st.button("Fetch pricing"):
        try:
            filters = json.loads(attrs)
            if not isinstance(filters, dict) or not filters:
                raise ValueError("Specify product filters")
            st.dataframe(prices(client("pricing"), service, REGIONS[region], filters))
            st.info("Select the matching SKU, meter and tier manually; returned prices are not automatically combined.")
        except Exception as e:
            st.error(str(e))
with c:
    start = st.date_input("Start (inclusive)")
    end = st.date_input("End (exclusive)")
    if st.button("Fetch billing (may incur API charges)"):
        try:
            if end <= start:
                raise ValueError("End must follow start")
            st.dataframe(billing(client("ce"), start.isoformat(), end.isoformat()))
        except Exception as e:
            st.error(str(e))
