"""Public demo: no AWS SDK, credentials, file uploads or live API calls."""
import streamlit as st
import json
from pathlib import Path
from sentinel import estimate
from optimization import forecast
st.set_page_config(page_title="AWS Cost Sentinel Demo",layout="wide")
st.title("AWS Cost Sentinel — Demo")
st.warning("架空のサンプル単価を使用します。実際のAWS請求額ではありません。")
sample=json.loads(Path(__file__).with_name("example.json").read_text(encoding="utf-8"))
for row in sample:
    row.setdefault("target_units",row["monthly_units"])
rows=st.data_editor(sample,num_rows="fixed")
try:
    result=estimate(rows)
    for key,value in result["totals"].items():
        st.metric(key,str(value))
    st.dataframe(result["items"])
    st.download_button("JSON",json.dumps(result,default=str),"estimate.json")
except Exception as ex:
    st.error(str(ex))
st.caption("AWS認証情報は入力しないでください。公開デモには実環境接続機能がありません。")
