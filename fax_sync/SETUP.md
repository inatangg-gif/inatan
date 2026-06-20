# セットアップ手順

## 1. Python インストール（3.9以上）

https://www.python.org/downloads/ からインストール。
インストール時に「Add Python to PATH」にチェックを入れる。

## 2. ライブラリのインストール

コマンドプロンプトで実行：

```
pip install -r requirements.txt
```

## 3. Google Cloud Console で認証情報を取得

1. https://console.cloud.google.com/ にアクセス
2. 新しいプロジェクトを作成
3. 「APIとサービス」→「ライブラリ」→「Google Drive API」を有効化
4. 「APIとサービス」→「認証情報」→「認証情報を作成」→「OAuthクライアントID」
5. アプリケーションの種類：「デスクトップアプリ」を選択
6. 作成後、JSONをダウンロードし `fax_sync/credentials.json` として保存

## 4. config.json の編集

`fax_sync/config.json` を開き以下を設定：
- `fax_folder`：ネットワーク共有フォルダのパス（例：`\\server\fax\received`）
- `drive_inbox_folder_id`：Google Driveの「受信フォルダ」のID
- `drive_archive_folder_id`：Google Driveの「保管フォルダ」のID

**フォルダIDの確認方法：** Google DriveでフォルダをブラウザURLで開くと
`https://drive.google.com/drive/folders/XXXXXXXX` の `XXXXXXXX` 部分がID

## 5. 初回実行（ブラウザ認証）

```
cd C:\fax_sync
python fax_sync.py
```

ブラウザが開くのでGoogleアカウントでログインして許可する。
`token.json` が自動生成され、次回以降は認証不要。

## 6. Windowsタスクスケジューラの設定

1. 「タスクスケジューラ」を開く
2. 「基本タスクの作成」をクリック
3. 名前：「ファックス自動同期」
4. トリガー：「毎日」→ 繰り返し間隔「30分」
5. 操作：「プログラムの開始」
   - プログラム：`python`
   - 引数：`C:\fax_sync\fax_sync.py`
   - 開始場所：`C:\fax_sync`
