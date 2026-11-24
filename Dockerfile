FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY sentinel.py aws_api.py dashboard.py example.json cloudwatch_scan.py plan_parser.py optimization.py terraform_compare.py pricing_apply.py demo.py resource_scan.py plan_cost.py reporting.py catalog_estimate.py savings.py extended_catalog.py auto_plan.py candidate_cost.py ./
RUN useradd -m appuser
USER appuser
EXPOSE 8501
CMD ["streamlit","run","dashboard.py","--server.address=0.0.0.0"]
