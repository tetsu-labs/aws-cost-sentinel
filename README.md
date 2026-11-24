# AWS Cost Sentinel — rebuild
旧v3のソースは未取得。本版は独立した再実装です。
Python 3.10+ / AWS認証不要の見積もりモード。
実行: python sentinel.py example.json
テスト: python -m unittest -v
単価は利用者がAWS公式料金から入力するUSD単価。サンプルは架空。税、割引、無料枠、段階料金は対象外。
実環境の検出・Pricing API・Cost Explorer・Terraform連携は今後の作業。自動削除は行わない。
