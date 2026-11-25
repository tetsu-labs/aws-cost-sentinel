# Release gates — RC1 candidate
- [x] Separate offline demo entrypoint and Dockerfile
- [x] Strict single-rate and progressive-tier calculation
- [x] Explicit partial Terraform scope documented
- [x] Read-only IAM policy and opt-in Pricing API smoke script
- [x] CI configuration: Python matrix, UI, Docker, dependency audit, Git history scan, isolated demo
- [x] Previous CI baseline #50 passed (owner screenshot)
- [ ] Current CI: all seven jobs pass; 57 registered tests
- [ ] Verify actual AWS catalog selectors and compare supported meters against official prices
- [ ] Verify Cost Explorer and CloudWatch against real account data
- [ ] Review dependency and secret scan results plus repository history manually
- [ ] Confirm license with owner
- [ ] Deploy isolated demo without AWS credentials and verify access
- [ ] Owner approves publication and release
No release tag or public deployment has been created. The latest CI status API returned no results; do not infer success.
