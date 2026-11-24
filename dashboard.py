import json
import streamlit as st
from sentinel import estimate
from aws_api import prices, billing, client, REGIONS

st.set_page_config(page_title="AWS Cost Sentinel", layout="wide")
st.title("AWS Cost Sentinel — AWS料金・最適化")
from reporting import csv_report, yen
st.caption("手動見積もりは割引・税・無料枠・段階料金を含みません。AWS APIには読み取り権限が必要で、利用料金が発生する場合があります。")
a,b,c,d,e,f = st.tabs(["料金計算", "公式料金", "請求分析", "リソース分析", "Terraform", "予算管理"])
with a:
    with open("example.json", encoding="utf-8") as sample_file:
        sample = json.load(sample_file)
    for row in sample:
        row.setdefault("target_units", row["monthly_units"])
    st.warning("サンプル単価は架空です。確認済みのAWS単価に置き換えてください。")
    rows = st.data_editor(sample, num_rows="dynamic")
    try:
        result = estimate(rows)
        st.metric("Monthly USD", str(result["totals"]["current_usd"]))
        st.metric("Proposed USD", str(result["totals"]["proposed_usd"]))
        st.metric("Savings USD", str(result["totals"]["savings_usd"]))
        st.dataframe(result["items"])
        st.download_button("Export JSON", json.dumps(result, default=str), "estimate.json")
        fx = st.number_input("円換算レート（1 USD = JPY、手動）", min_value=0.01, value=150.0)
        st.caption("月額概算: ¥" + yen(result["totals"]["current_usd"], fx))
        st.download_button("CSV出力", csv_report(result["items"]), "estimate.csv", mime="text/csv")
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
            st.session_state["price_rows"] = prices(client("pricing"), service, REGIONS[region], filters)
            st.info("Select the matching SKU, meter and tier manually; returned prices are not automatically combined.")
        except Exception as e:
            st.error(str(e))
    if st.session_state.get("price_rows"):
        from pricing_apply import quote
        catalog = st.session_state["price_rows"]
        st.dataframe(catalog)
        sku = st.selectbox("SKU", sorted({r["sku"] for r in catalog}))
        unit = st.selectbox("Unit", sorted({r["unit"] for r in catalog if r["sku"] == sku}))
        qty = st.number_input("Monthly quantity", min_value=0.0, value=730.0)
        try:
            st.json(quote(catalog, sku, unit, qty))
        except ValueError as ex:
            st.warning(str(ex))
    st.subheader("EC2・EBS公式単価の自動見積もり")
    kind = st.selectbox("対象サービス", ["EC2", "EBS"])
    variant = st.text_input("インスタンス / ボリュームタイプ", "t3.micro" if kind == "EC2" else "gp3", key="auto_variant_"+kind)
    quantity = st.number_input("使用量（EC2: 時間、EBS: GB月）", min_value=0.0, value=730.0 if kind == "EC2" else 10.0, key="auto_quantity_"+kind)
    if st.button("公式料金で見積もる"):
        try:
            from catalog_estimate import resolve
            st.json(resolve(client("pricing"), REGIONS[region], kind, variant, quantity))
        except Exception as ex:
            st.error(str(ex))
    st.subheader("追加サービスの公式料金見積もり")
    meter = st.selectbox("課金項目", ["S3 Standard","RDS MySQL","ALB hours","ALB LCU","NAT hours","NAT GB"])
    db_variant = st.text_input("RDSインスタンスタイプ", "db.t3.micro")
    meter_qty = st.number_input("選択した課金項目の月間使用量", min_value=0.0, value=730.0)
    if st.button("追加サービスの単価を取得"):
        try:
            from extended_catalog import lookup
            st.json(lookup(client("pricing"), REGIONS[region], meter, meter_qty, db_variant))
        except Exception as ex:
            st.error(str(ex))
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

with d:
    from cloudwatch_scan import scan_ec2
    region_scan = st.selectbox("Scan region", list(REGIONS))
    if st.button("Scan EC2 (AWS API charges may apply)"):
        try:
            import boto3
            region_code = REGIONS[region_scan]
            st.dataframe(scan_ec2(boto3.client("ec2",region_name=region_code),boto3.client("cloudwatch",region_name=region_code)))
        except Exception as ex:
            st.error(str(ex))
    st.subheader("削減シナリオ（手動入力・USD）")
    from savings import scenario
    current_qty = st.number_input("現在の使用量", min_value=0.0, value=100.0)
    proposed_qty = st.number_input("変更後の使用量", min_value=0.0, value=50.0)
    scenario_rate = st.number_input("使用量あたり単価", min_value=0.0, value=0.1)
    extra_cost = st.number_input("代替構成の月額追加費用", min_value=0.0)
    st.json(scenario(current_qty, proposed_qty, scenario_rate, extra_cost))
    days_scan = st.slider("追加リソース観測日数",1,30,30)
    if st.button("Scan EBS / RDS / ALB / NAT (read-only)"):
        try:
            import boto3
            from resource_scan import inventory
            code = REGIONS[region_scan]
            scan_rows = inventory(*(boto3.client(name,region_name=code) for name in ("ec2","rds","elbv2","cloudwatch")),days=days_scan)
            st.dataframe(scan_rows)
            from candidate_cost import price_candidates
            st.caption("削減候補の対象料金（実際の削減額ではありません）")
            st.dataframe(price_candidates(client("pricing"),code,scan_rows))
        except Exception as ex:
            st.error(str(ex))
with e:
    from plan_parser import parse_plan
    st.warning("Plan JSON may contain secrets. Run locally; do not upload to shared servers.")
    uploaded = st.file_uploader("terraform show -json output",type=["json"])
    if uploaded:
        try:
            plan = json.loads(uploaded.getvalue())
            result = parse_plan(plan)
            st.dataframe(result["rows"])
            st.dataframe(result["unpriced_or_unknown"])
            st.caption(result["warning"])
            from plan_cost import cost_plan
            plan_rates = st.text_area("料金表 JSON: type, variant, meter, usd_per_unit", "[]")
            rate_rows = json.loads(plan_rates)
            rates = {(row["type"],str(row["variant"]),row["meter"]):row["usd_per_unit"] for row in rate_rows}
            st.json(cost_plan(plan,rates))
            plan_region = st.selectbox("見積もり対象リージョン", list(REGIONS))
            confirmed = st.checkbox("EC2は全てLinux・共有・オンデマンド、全対象が指定リージョンであることを確認")
            if st.button("公式料金で部分見積もり", disabled=not confirmed):
                from auto_plan import estimate_plan
                st.json(estimate_plan(client("pricing"), REGIONS[plan_region], plan, confirmed))
        except Exception as ex:
            st.error(str(ex))
with f:
    from optimization import forecast
    spend = st.number_input("Spend USD",min_value=0.0)
    elapsed = st.number_input("経過日数",key="elapsed_days",min_value=1,max_value=31,value=10)
    days = st.number_input("月の日数",key="month_days",min_value=28,max_value=31,value=30)
    budget = st.number_input("Budget USD",min_value=0.0,value=100.0)
    try:
        st.json(forecast(spend,elapsed,days,budget))
    except ValueError as ex:
        st.error(str(ex))
