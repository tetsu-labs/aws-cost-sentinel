# AWS read-only setup
Use an AWS CLI SSO profile or temporary role credentials, never commit keys.
Minimum API actions for the implemented adapters: pricing:GetProducts and ce:GetCostAndUsage, Resource "*". Cost Explorer must be enabled and account permissions must allow billing access. API requests can cost money.
Local: pip install -r requirements.txt; streamlit run dashboard.py
Docker: docker build -t aws-cost-sentinel .; docker run --rm -p 127.0.0.1:8501:8501 aws-cost-sentinel
Docker command runs offline estimates; live APIs require securely provided temporary credentials.
No live AWS requests or deployment have been performed.
