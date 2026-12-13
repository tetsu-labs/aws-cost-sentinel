import json
import os
HISTORY_PATH = os.environ.get('SENTINEL_HISTORY_PATH', 'finops-history.sqlite3')
import streamlit as st
from sentinel import estimate
from aws_api import prices, billing, client, REGIONS

st.set_page_config(page_title="AWS Cost Sentinel", layout="wide")
st.title("AWS Cost Sentinel — AWS料金・最適化")
from reporting import csv_report, yen
st.caption("手動見積もりは割引・税・無料枠・段階料金を含みません。AWS APIには読み取り権限が必要で、利用料金が発生する場合があります。")
a,b,c,d,e,f,g = st.tabs(["料金計算", "公式料金", "請求分析", "リソース分析", "Terraform", "予算管理", "最適化履歴"])
with a:
    with open("example.json", encoding="utf-8") as sample_file:
        sample = json.load(sample_file)
    for row in sample:
        row.setdefault("target_units", row["monthly_units"])
    st.warning("サンプル単価は架空です。確認済みのAWS単価に置き換えてください。")
    rows = st.data_editor(sample, num_rows="dynamic")
    try:
        result = estimate(rows)
        st.metric("現在の月額（USD）", str(result["totals"]["current_usd"]))
        st.metric("変更後の月額（USD）", str(result["totals"]["proposed_usd"]))
        st.metric("月間差額（USD）", str(result["totals"]["savings_usd"]))
        st.dataframe(result["items"])
        st.download_button("JSON出力", json.dumps(result, default=str), "estimate.json")
        fx = st.number_input("円換算レート（1 USD = JPY、手動）", min_value=0.01, value=150.0)
        st.caption("月額概算: ¥" + yen(result["totals"]["current_usd"], fx))
        st.download_button("CSV出力", csv_report(result["items"]), "estimate.csv", mime="text/csv")
    except Exception as e:
        st.error(str(e))
with b:
    region = st.selectbox("リージョン", list(REGIONS))
    service = st.text_input("サービスコード", "AmazonEC2")
    attrs = st.text_area("商品属性（JSON）", '{"instanceType":"t3.micro","operatingSystem":"Linux","tenancy":"Shared","preInstalledSw":"NA","capacitystatus":"Used"}')
    if st.button("公式単価を検索"):
        st.session_state.pop("price_rows", None)
        try:
            filters = json.loads(attrs)
            if not isinstance(filters, dict) or not filters:
                raise ValueError("商品属性を指定してください")
            st.session_state["price_rows"] = prices(client("pricing"), service, REGIONS[region], filters)
            st.session_state["price_query"] = (region, service, attrs)
            st.info("SKUと課金単位を選択してください。異なる課金項目は自動合算されません。")
        except Exception as e:
            st.error(str(e))
    if st.session_state.get("price_rows") and st.session_state.get("price_query") == (region, service, attrs):
        from pricing_apply import quote
        catalog = st.session_state["price_rows"]
        st.dataframe(catalog)
        sku = st.selectbox("SKU", sorted({r["sku"] for r in catalog}))
        unit = st.selectbox("課金単位", sorted({r["unit"] for r in catalog if r["sku"] == sku}))
        qty = st.number_input("月間使用量", min_value=0.0, value=730.0)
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
    start = st.date_input("開始日（含む）")
    end = st.date_input("終了日（含まない）")
    if st.button("請求情報を取得（API課金の可能性あり）"):
        try:
            if end <= start:
                raise ValueError("終了日は開始日より後にしてください")
            st.dataframe(billing(client("ce"), start.isoformat(), end.isoformat()))
        except Exception as e:
            st.error(str(e))

with d:
    from cloudwatch_scan import scan_ec2
    region_scan = st.selectbox("分析対象リージョン", list(REGIONS))
    if st.button("EC2を分析（API課金の可能性あり）"):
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
    if st.button("EBS・RDS・ALB・NATを分析（読み取り専用）"):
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
    st.warning("Plan JSONには秘密情報が含まれる場合があります。ローカルでのみ利用してください。")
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
    spend = st.number_input("現在の支出（USD）",min_value=0.0)
    elapsed = st.number_input("経過日数",key="elapsed_days",min_value=1,max_value=31,value=10)
    days = st.number_input("月の日数",key="month_days",min_value=28,max_value=31,value=30)
    budget = st.number_input("月間予算（USD）",min_value=0.0,value=100.0)
    try:
        st.json(forecast(spend,elapsed,days,budget))
    except ValueError as ex:
        st.error(str(ex))

with g:
    from finops_history import recommendations, save_scan, history, record_status, status_events
    import boto3
    st.warning("ローカル専用。推定削減額は実現額ではありません。複数候補を合算しないでください。")
    opt_region = st.selectbox("最適化リージョン", list(REGIONS), key="opt_region")
    opt_kind = st.selectbox("最適化対象", ["EC2", "EBS", "Lambda", "RDS", "ECS Fargate"])
    operations = {"EC2": ("get_ec2_instance_recommendations", "instanceRecommendations"),
                  "EBS": ("get_ebs_volume_recommendations", "volumeRecommendations"),
                  "Lambda": ("get_lambda_function_recommendations", "lambdaFunctionRecommendations"),
                  "RDS": ("get_rds_database_recommendations", "rdsDBRecommendations"),
                  "ECS Fargate": ("get_ecs_service_recommendations", "ecsServiceRecommendations")}
    if st.button("推奨取得・履歴保存（読み取り専用）"):
        st.session_state.pop("finops_result", None)
        try:
            code = REGIONS[opt_region]
            session = boto3.Session(region_name=code)
            account = session.client("sts").get_caller_identity()["Account"]
            rows = recommendations(session.client("compute-optimizer"), *operations[opt_kind], account=account, region=code)
            comparison = save_scan(HISTORY_PATH, account, code, opt_kind, rows)
            st.session_state["finops_result"] = (account, code, opt_kind, rows, comparison)
        except Exception as ex:
            st.error(str(ex))

    cached = st.session_state.get("finops_result")
    if cached and cached[1:3] == (REGIONS[opt_region], opt_kind):
        account, code, scope, rows, comparison = cached
        st.caption("取得時のAWSアカウント: " + account + "。認証先を変更した場合は再取得してください。")
        if st.button("保存済み表示をクリア"):
            st.session_state.pop("finops_result", None)
            st.rerun()
        st.dataframe(rows)
        st.json(comparison)
        snapshots = history(HISTORY_PATH, account, code, scope)
        st.dataframe(snapshots)
        if snapshots:
            st.line_chart(list(reversed(snapshots)), x="timestamp", y="recommendations")
            st.caption("推定月間削減額 USD（順位1のみ、未取得は欠損。実現額ではありません）")
            if any(s["estimated_usd"] is not None for s in snapshots):
                st.line_chart(list(reversed(snapshots)), x="timestamp", y="estimated_usd")
        arns = sorted({r["arn"] for r in rows})
        if arns:
            arn = st.selectbox("対応対象", arns)
            status = st.selectbox("対応状況", ["open", "reviewing", "implemented", "dismissed"])
            if st.button("対応状況を記録"):
                try:
                    current = boto3.Session(region_name=code).client("sts").get_caller_identity()["Account"]
                    if current != account:
                        raise ValueError("AWS account changed; rescan required")
                    record_status(HISTORY_PATH, account, code, scope, arn, status)
                    st.success("対応履歴を記録しました。削減額は未検証です。")
                except Exception as ex:
                    st.error(str(ex))
        st.dataframe(status_events(HISTORY_PATH, account, code, scope))

    st.subheader("実請求額の変更前後比較")
    st.caption("同一アカウント・サービス・日数の実請求差額。因果的な削減効果ではありません。Cost Explorer APIは課金される場合があります。")
    compare_service = st.text_input("Cost Explorerサービス名（完全一致）", value="Amazon Elastic Compute Cloud - Compute")
    usage_type = st.text_input("Usage Type（完全一致・空欄なら費用のみ）")
    change_day = st.date_input("変更日")
    compare_days = st.number_input("比較期間（変更前後それぞれの日数）", min_value=1, max_value=90, value=14)
    if st.button("実請求比較を取得"):
        st.session_state.pop("billing_comparison_result", None)
        try:
            from billing_comparison import compare_cost
            session = boto3.Session()
            account = session.client("sts", region_name="us-east-1").get_caller_identity()["Account"]
            st.session_state["billing_comparison_result"] = compare_cost(session.client("ce", region_name="us-east-1"), account, compare_service, change_day.isoformat(), int(compare_days), usage_type.strip() or None)
        except Exception as ex:
            st.error(str(ex))

    report = st.session_state.get("billing_comparison_result")
    if report:
        from finops_report import comparison_csv, comparison_html
        st.caption("直近の取得結果。アカウント情報を含むため共有に注意してください。")
        st.json(report)
        st.download_button("比較CSV", comparison_csv(report), "finops-comparison.csv", "text/csv")
        st.download_button("比較HTML", comparison_html(report), "finops-comparison.html", "text/html")

    st.subheader("使用量補正（手入力）")
    st.caption("同一単位・同一種類の使用量と対応するUSD費用を入力してください。異種サービスの合算には使用できません。")
    with st.form("usage_normalization"):
        bc = st.number_input("変更前費用 USD", min_value=0.0)
        ac = st.number_input("変更後費用 USD", min_value=0.0)
        bu = st.number_input("変更前使用量", min_value=0.0)
        au = st.number_input("変更後使用量", min_value=0.0)
        unit = st.text_input("共通使用量単位", value="hours")
        if st.form_submit_button("使用量補正を計算"):
            try:
                from billing_comparison import normalize_usage
                st.json(normalize_usage(bc,ac,bu,au,unit))
            except ValueError as ex:
                st.error(str(ex))
