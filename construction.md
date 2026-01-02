# 1. システム構成・インフラ
実行環境: GCP (Google Compute Engine / e2-micro インスタンス)

OS: Ubuntu/Debian 上で Docker または直接実行

コスト: 実質0円（e2-micro の無料枠内）

データベース: SQLite

サーバー内のローカルディスクに保存

コスト: 0円

開発言語・ライブラリ:

Python (Discord.py)

Tortoise-ORM (非同期DB操作)

タイムゾーン: JST (Asia/Tokyo) に統一

# 2. データベース設計（Tortoise-ORM スキーマ）
songs テーブル:

id: 連番主キー

url: 楽曲URL (ユニークインデックス。同期時の重複防止用)

user_id: 投稿者のDiscord ID

comment: URL以外のメッセージテキスト

created_at: 投稿日時（JST）

users テーブル:

user_id: Discord ID (主キー)

last_post_at: 最後に受理された投稿のタイムスタンプ（JST。1日1投稿判定用）

# 3. 機能仕様詳細
## ① 投稿監視・バリデーション (on_message)
トリガー: 特定のフォーラムチャンネルへの新規投稿

判定項目:

URL数: 投稿内にURLが1つのみか（正規表現で抽出）

ドメイン: 許可リスト（YouTube, Spotify, Apple Music, YouTube Music, niconico）に含まれるか

1日1投稿制限: users テーブルを参照し、当日の 0:00 以降に投稿があるか判定

違反時のアクション:

当該メッセージの即座削除 (message.delete)

投稿者へ DM（ダイレクトメッセージ） で理由を通知（親切設計として、削除したURLを引用）

## ② コンテンツ処理・記録
既出判定: DB内に同一URLが存在するかチェック。

存在する場合、Botが「〇〇さんも知っているようです！」とスレッドに返信。

4人以上の場合は代表3名＋「詳細を表示」ボタン。

データ保存: バリデーションを通過した投稿を songs と users に記録。

## ③ スラッシュコマンド
/gacha-song: DBからランダムに1曲選出（実行者のみに見える Ephemeral）。

/sync_db (管理者用): * フォーラムの過去ログを全スキャン。

バリデーションに適合する投稿をDBへ一括取り込み（既存データはスキップ）。

# 4. プロジェクト構造（再掲）
既存の構成を尊重し、以下のように拡張します。

Plaintext

.
├── commands/
│   ├── dev/
│   │   ├── sync_db.py     # 管理者用同期コマンド
│   │   └── (既存ファイル)
│   └── gacha_song.py         # /gacha-song
├── models/
│   ├── database.py        # Tortoise-ORM 初期化
│   └── schema.py          # テーブル定義
├── listeners/
│   └── monitor.py         # 投稿監視 (on_message)
├── data/
│   └── db.sqlite3         # SQLiteデータベースファイル
├── main.py                # Bot起動・DB接続開始処理
└── (既存ファイル)

#  5. 運用方針
バックアップ: 明示的なバックアップは取らず、万が一のDB紛失時は /sync_db コマンドで Discord 上の過去ログから復旧する。

デプロイ: GCE上で実行。