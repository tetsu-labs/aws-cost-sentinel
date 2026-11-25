# v1.0.0-rc.1 — proposed release scope
Not yet tagged or published.
- Local dashboard: manual estimates, supported AWS catalog meters, billing API, read-only resource review, partial Terraform plan pricing, budget projection, CSV/JSON.
- Offline public demo: fictional rates; no AWS APIs or file uploads.
- Supported regions: Tokyo and Osaka (catalog matching not yet live verified).
- Terraform: EC2 Linux/shared/on-demand with explicit confirmation; EBS capacity; NAT and ALB base hours; explicit single-AZ MySQL RDS base hours. S3 usage must be supplied separately. Data transfer, extra IOPS, LCU, RDS storage, tax, discounts and free tiers are not included in automatic plan totals.
- Candidate costs are not guaranteed savings. No automatic mutation.
- CI baseline #50 succeeded per owner screenshot; later commits require new verification.
- Release blockers: current CI, secret/history scan, license approval, live API and billing checks, demo deployment and owner publication approval.
