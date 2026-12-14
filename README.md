# AWS Cost Sentinel
AWS構築前の料金見積もりと構築後の読み取り専用コスト分析を支援するFinOpsプロトタイプ。公開候補版の準備中。
## Windowsで起動
Python 3.12（Windows Python Launcher付き）をインストールし、ZIPを展開して `start.bat` を実行。初回は依存関係の取得にネット接続が必要です。ブラウザで http://127.0.0.1:8501 を開きます。

## 起動
Python 3.10–3.12:
```
pip install -r requirements.txt
streamlit run dashboard.py --server.address=127.0.0.1
python -m unittest discover -v
```
Docker: docker build -t aws-cost-sentinel . ; docker run --rm -p 127.0.0.1:8501:8501 aws-cost-sentinel
## 機能
- 手動単価の見積もり、JPY換算、CSV/JSON出力
- 東京・大阪のAWS公式カタログ検索、対象メーターの単価・段階料金計算（実接続未検証）
- Cost Explorer、EC2/EBS/RDS/ALB/NATの読み取り専用分析
- 部分的なTerraform Plan料金推定、線形予算予測
## 制約
サンプル単価は架空。税、割引、無料枠、転送量等を完全には扱わない。低稼働候補の料金は確定削減額ではない。自動削除なし。Terraform JSONはローカルでのみ扱う。
## 公開デモ（未公開）
```
docker build -f Dockerfile.demo -t sentinel-demo .
docker run --rm -p 127.0.0.1:8501:8501 sentinel-demo
```
AWS認証・ファイルアップロードなし。公開時はこの専用イメージのみ利用する。
## 実環境検証（未実施）
短期認証を使用し、iam/read-only.jsonを権限設計の出発点とする。費用と権限の確認後に python live_smoke.py --live --profile PROFILE を実行。Pricing APIのみを対象とする。詳しくは docs/live-validation.md。
## 品質と公開状態
統合ブランチの配布改善後のCI run 49094900092 は成功確認済み。最新版のCIはActionsで確認してください。実環境検証、ライセンス承認、公開承認が必要。docs/release-notes-rc1.md と docs/security.md を参照。

## 最適化履歴（統合ブランチ）
Compute OptimizerのEC2/EBS/Lambda/RDS/ECS Fargate推奨を取得し、アカウント・リージョン・対象種別ごとにローカルSQLiteへ保存します。対応状況は追記方式です。推奨候補数ではなく一意のリソース数を表示します。推奨の消失や対応済み記録は実現削減額を意味しません。DBは機密情報を含むため共有・公開しないでください。実AWS検証は未実施。
単体テスト: `python -m unittest test_finops_history -v`
Dockerの履歴はコンテナ削除で消えます。永続化する場合は専用の名前付きボリュームを /app/data にマウントし、アプリユーザーの書き込み権限を確認してください。AWS認証は別途設定が必要です。

### 実請求比較
Cost Explorerで同一アカウント・サービスの変更前後の等日数のUnblendedCostを比較します。欠損・推定請求・非USDは拒否します。使用量・価格・クレジット等の影響を分離していないため、差額は因果的な削減額ではありません。API料金が発生する場合があります。RDS/ECS推奨も追加済みですが実AWS検証は未実施です。

## ベータ版の公開判定
[試験手順と公開条件](docs/beta-checklist.md) を参照。現時点では未公開で、ライセンスは所有者の承認待ちです。
