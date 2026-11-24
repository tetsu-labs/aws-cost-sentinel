# 実環境検証（未実施）
AWS CLI SSO等の短期認証を使用。公開デモには認証情報を設定しない。
1. Pricing APIで東京・大阪のSKU/課金単位を公式料金表と比較。Cost Explorerは呼び出しごとに料金が発生し得るため回数を制限。
2. examples/validation で terraform init, terraform validate, terraform plan -var="enable_lab=true" -out=lab.tfplan を実行。 terraform show -json lab.tfplan でローカル解析。既定値falseではリソースを作成しない。
3. 費用と権限を確認してからのみ terraform apply lab.tfplan を実行。1GiBの暗号化gp3を作成する。EC2等は作らない。
4. EBSスキャンで未接続候補が表示されることを確認。削除判断は手動。
5. terraform destroy -var="enable_lab=true" で削除。AWSコンソールでも残存リソースを確認。請求への反映には時間差がある。
6. ログには秘密やアカウント識別子を含めない。EC2/RDS/ALB/NATは既存リソースがある場合に別途読み取り検証する。観測不足は未判定。
実行権限はスキャン用ロールと構築用ロールを分離。スキャン追加権限: ec2:DescribeVolumes, ec2:DescribeNatGateways, rds:DescribeDBInstances, elasticloadbalancing:DescribeLoadBalancers, cloudwatch:GetMetricStatistics. 読み取り専用でもAPI課金に注意。
