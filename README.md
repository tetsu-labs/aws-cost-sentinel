# AWS Cost Sentinel
AWS構築前の見積もりと構築後のコスト分析を支援するFinOpsプロトタイプ。旧v3とは独立した再実装。
## 起動
Python 3.10+:
```
pip install -r requirements.txt
streamlit run dashboard.py
python -m unittest -v
```
Docker: docker build -t aws-cost-sentinel . ; docker run --rm -p 127.0.0.1:8501:8501 aws-cost-sentinel
## 機能
- 手動単価による月額見積もり、変更前後比較、JSON出力
- 東京・大阪のPricing API検索（SKU・段階の選択は手動）
- Cost Explorerのサービス別月額取得
- CloudWatch EC2の30日間の日次最大CPU値によるレビュー候補抽出
- Terraform plan JSONからEC2、EBS、NAT Gatewayの一部使用量抽出
- 線形予算予測
## 制約
サンプル単価は架空。税、割引、無料枠、段階料金、転送量等は完全には扱わない。Terraform結果は部分的な使用量一覧であり完全な料金見積もりではない。低CPUは削除の根拠ではない。自動削除機能なし。
AWS認証は標準SDK認証チェーンを利用する。実AWS接続、Docker起動、CI合格は未確認。Terraform JSONには秘密が含まれる場合があるのでローカルのみで扱う。
追加IAM権限: ec2:DescribeInstances, cloudwatch:GetMetricStatistics, pricing:GetProducts, ce:GetCostAndUsage。API課金に注意。
