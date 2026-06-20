# ファックスPDF自動同期システム 設計書

## 概要

会社のネットワーク共有フォルダ内のファックスPDFを、30分ごとにGoogle Driveへコピーし、コピーから1時間後に別フォルダへ自動移動するPythonスクリプト。

## 要件

- ソース：Windowsからアクセス可能なネットワーク共有フォルダ（SMB）
- 実行環境：Windows PC / サーバー（タスクスケジューラ）
- 実行間隔：30分ごと
- コピー対象：フォルダ内の全PDFファイル（毎回上書き）
- 移動タイミング：Google Driveへのコピーから1時間後
- 移動先：同じGoogle Drive内の別フォルダ

## ファイル構成

```
fax_sync/
├── fax_sync.py          # メインスクリプト
├── config.json          # 設定ファイル
├── sync_log.json        # コピー履歴（ファイル名・コピー日時・Drive上のファイルID）
├── fax_sync.log         # 実行ログ
└── credentials.json     # Google API認証情報（別途取得・配置）
```

## 設定ファイル（config.json）

```json
{
  "fax_folder": "\\\\server\\fax\\received",
  "drive_inbox_folder_id": "（Google DriveのフォルダID）",
  "drive_archive_folder_id": "（Google DriveのフォルダID）",
  "move_after_hours": 1
}
```

## 処理フロー

### 30分ごとの実行内容

**STEP 1：コピー処理**
1. `config.json` の `fax_folder` からPDFファイル一覧を取得
2. 各ファイルをGoogle Drive「受信フォルダ」（`drive_inbox_folder_id`）へアップロード
   - 同名ファイルが存在する場合は上書き
3. `sync_log.json` にファイル名・コピー日時・DriveファイルIDを記録

**STEP 2：移動処理**
1. `sync_log.json` を読み込み、コピー日時から1時間以上経過したエントリを抽出
2. 対象ファイルをGoogle Drive「保管フォルダ」（`drive_archive_folder_id`）へ移動
3. `sync_log.json` から移動済みエントリを削除

### 処理フロー図

```
[ネットワーク共有フォルダ]
        ↓ STEP1：30分ごとにコピー（上書き）
[Google Drive：受信フォルダ]
        ↓ STEP2：コピーから1時間後に移動
[Google Drive：保管フォルダ]
```

## sync_log.json の形式

```json
{
  "fax_20260620_001.pdf": {
    "copied_at": "2026-06-20T10:00:00",
    "drive_file_id": "1aBcDeFgHiJkLmNoPqRsTuVwXyZ"
  }
}
```

## Google API 認証

- Google Cloud Console でプロジェクト作成
- Google Drive API を有効化
- OAuth 2.0 クライアントID（デスクトップアプリ）を作成し `credentials.json` を取得
- 初回実行時にブラウザで認証 → `token.json` が自動生成される

## タスクスケジューラ設定

| 項目 | 設定値 |
|------|--------|
| トリガー | 毎日、30分ごとに繰り返し |
| 操作 | `python C:\fax_sync\fax_sync.py` |
| 開始場所 | `C:\fax_sync\` |

## 依存ライブラリ

```
google-auth
google-auth-oauthlib
google-api-python-client
```

インストール：`pip install google-auth google-auth-oauthlib google-api-python-client`

## エラー処理

- ネットワーク共有フォルダに接続できない場合：ログに記録してスキップ
- Google Drive APIエラー：ログに記録してリトライなしでスキップ（次回30分後に再試行）
- 実行ログは `fax_sync.log` に追記
