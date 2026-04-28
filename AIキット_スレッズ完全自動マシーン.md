# スレッズ完全自動マシーン 概要

Threads（Metaのテキスト系SNS）への自動投稿・分析を行うWebアプリ。AIキットで生成したポストをこのツール経由でThreadsに自動投稿する。

---

## ツール情報

- **本番URL**: https://threads-auto-af.vercel.app
- **技術スタック**: Next.js + Supabase + Vercel

---

## 仕組み

ユーザーがスレッズ完全自動マシーンのWebサイトでThreads APIを連携すると、アカウントごとにWebhook（`taf_` で始まるキー）が発行される。このWebhookを使って外部から投稿をセットできる。

```
AIキット → Webhook送信 → スレッズ完全自動マシーン → Threads APIで投稿
```

---

## Webhookの叩き方

### エンドポイント

```
POST https://threads-auto-af.vercel.app/api/v1/posts
```

### 認証

`Authorization: Bearer {Webhook}` ヘッダーで渡す。

### 通常ポスト（メインのみ）

```json
{
  "posts": [
    {
      "text": "投稿するテキスト",
      "scheduled_at": "2026-04-01T12:00:00+09:00"
    }
  ]
}
```

### 2連型ポスト（メイン＋ぶら下げ）

```json
{
  "posts": [
    {
      "text": "メインポスト（フック）",
      "thread": ["ぶら下げ1のテキスト", "ぶら下げ2のテキスト"],
      "scheduled_at": "2026-04-01T12:00:00+09:00"
    }
  ]
}
```

### 複数ポスト一括送信

`posts` 配列に複数入れれば一括でセットできる。

```json
{
  "posts": [
    {
      "text": "1本目",
      "scheduled_at": "2026-04-01T12:03:00+09:00"
    },
    {
      "text": "2本目",
      "thread": ["ぶら下げテキスト"],
      "scheduled_at": "2026-04-01T18:28:00+09:00"
    }
  ]
}
```

### PowerShellでの送信例

```powershell
$headers = @{
  "Content-Type" = "application/json"
  "Authorization" = "Bearer taf_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
}
$body = @{
  posts = @(
    @{
      text = "メインポスト"
      thread = @("ぶら下げテキスト")
      scheduled_at = "2026-04-01T12:03:00+09:00"
    }
  )
} | ConvertTo-Json -Depth 3
Invoke-RestMethod -Uri "https://threads-auto-af.vercel.app/api/v1/posts" -Method POST -Headers $headers -Body $body
```

---

## 投稿の安全制限

- **過去の日時は設定不可**（現在時刻+5分以降のみ許可）
- **同アカウントで `scheduled_at` 同士が5分以内の投稿は自動スキップ**
- スキップされた投稿はレスポンスの `skipped` に理由が返る
- **1分で10投稿 → アカウント凍結の実績あり。投稿時刻は最低5分間隔を守ること**

---

## 2つのポストタイプと自動セルフリプ

| タイプ | 構造 | セルフリプの位置 |
|---|---|---|
| **通常ポスト** | メインのみ（threadなし） | メインの下（2つ目） |
| **2連型ポスト** | メイン + ぶら下げ（threadあり） | ぶら下げの下（3つ目） |

自動セルフリプはスレッズ完全自動マシーンの設定画面で閾値を設定できる。インプレッション数が閾値を超えたポストに自動でセルフリプがつく。

---

## パフォーマンスデータ取得

ポスト改善のために直近の成績を取得するAPI。

```
GET https://threads-auto-af.vercel.app/api/v1/performance?days=7&limit=5
Authorization: Bearer {Webhook}
```

**パラメータ:** `days`=直近何日分（デフォルト7）、`limit`=上位何件（デフォルト10）

**レスポンス:** 各ポストの `text`（全文）・`views`（インプ数）・`type`（通常/2連型）・`posted_at` を返す。
