# Security
Run dashboard locally on loopback only: streamlit run dashboard.py --server.address=127.0.0.1
Use AWS SSO or short-lived role credentials; never enter access keys into the app or commit them.
Deploy only demo.py publicly, without AWS credentials, mounted home directories or instance roles. Do not deploy dashboard.py publicly.
Terraform plan JSON may contain plaintext secrets; keep local and never attach to public issues.
The app does not create, stop or delete resources. Read APIs may incur charges.
CI includes pip-audit and redacted Gitleaks history scan. A passing scan is not a proof that no secret exists. Review repository contents and history manually before public release.
If a credential is exposed, revoke or rotate immediately, then remediate history.
