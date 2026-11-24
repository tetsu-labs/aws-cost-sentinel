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
AWS認証は標準SDK認証チェーンを利用する。旧コミット7783407ではユーザー提供のActions画面で4ジョブ成功を確認。以降の変更のCI結果および実AWS接続は未確認。Terraform JSONには秘密が含まれる場合があるのでローカルのみで扱う。
追加IAM権限: ec2:DescribeInstances, cloudwatch:GetMetricStatistics, pricing:GetProducts, ce:GetCostAndUsage。API課金に注意。

## 公開デモ（未デプロイ）
`streamlit run demo.py` で起動。架空単価による見積もりのみ。AWS API、認証入力、ファイルアップロードなし。実環境版はローカル利用を前提とする。
## 公式単価の適用
Pricing APIの検索結果からSKUと単位を選び、単一の非段階USD単価に限り月額を計算する。全サービスの自動SKU解決や段階料金は未対応。
