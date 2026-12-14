# v0.1.0-beta (proposed, unpublished)
Local AWS FinOps dashboard for manual and catalog pricing, billing comparison, CloudWatch resource screening, partial Terraform estimates, budgets, Compute Optimizer history and CSV/HTML reports.
- Windows launcher and local Docker image; isolated fictional-rate demo.
- Read-only AWS API access; no resource modification.
- Supported catalog regions: Tokyo and Osaka. Optimizer: EC2, EBS, Lambda, RDS, ECS Fargate (live compatibility unverified).
- Usage normalization is descriptive, not causal. Missing, estimated or incompatible billing data is rejected.
- Local database and reports contain sensitive data; no public deployment of authenticated dashboard.
- Automated CI previously passed; latest revision and real Windows/Docker/AWS acceptance must be checked.
- License and owner publication approval pending. See beta-checklist.md.
