# unvibe skills

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Agent Skills](https://img.shields.io/badge/Agent_Skills-Cursor_%7C_Claude_Code_%7C_Codex_%7C_Antigravity-1c1917)

[English](README.md) | [한국어](README.ko.md) | **日本語** | [简体中文](README.zh-CN.md)

コードベースの呼び出し順に読める単一 HTML ウォークスルーを生成し、必要に応じてソースファイルの関数順序も呼び出し順に並べ替える Agent Skills コレクションです。

`unvibe` はエントリーポイント（またはリポジトリ全体）から静的な呼び出し関係を追跡し、固定ファイルツリー、ステップ要約、文単位のツールチップ、識別子ハイライトを備えた自己完結型の HTML を 1 ファイルで出力します。静的解析による順序であり、実際の実行時順序を保証するものではありません。

![unvibe HTML ウォークスルーの例](assets/example-walkthrough.png)

> *出力例：スクロールに連動する左側の固定ファイルツリー、呼び出し先リンク（`→ N`）、出典付きのホバー／クリックツールチップ、ダブルクリックによる識別子ハイライト（`config`）。*

## スキル一覧

| スキル | 概要 |
|-------|--------------|
| [`unvibe`](unvibe/SKILL.md) | ファイルツリー、目次、ステップ要約、文単位の解説を含む単一 HTML ウォークスルーを生成します。 |
| [`unvibe-reflow`](unvibe-reflow/SKILL.md) | 動作を変えずに関数宣言を追跡した呼び出し順に並べ替え、指定された HTML の行番号引用を更新します。 |

両スキルは言語・フレームワーク非依存で、解説文はユーザーの言語で出力されます。`unvibe-reflow` は宣言順序が動作やコンパイルに影響する移動、または安全性を確認できない移動を自動的にスキップします。`unvibe` の追跡結果を利用できるよう、両フォルダを並べて配置してください。

## 主な機能

- **自己完結型の単一 HTML**: CDN・ビルド・ローカルサーバー不要で、ブラウザから直接開けます。
- **固定ファイルツリー & 目次**: スクロール位置に合わせて現在のステップを自動ハイライトし、セクション間を素早く移動できます。
- **分岐ステップの色分け**: 条件分岐や代替・エラー経路のステップ番号、ツリーバッジ、`→ N` リンクを主経路とは異なる色で区別します。
- **ライブラリ・アルゴリズム要約タブ**: 別タブで使用されているライブラリ一覧と主要アルゴリズムを要約表示し、ステップ番号から該当箇所へジャンプできます。
- **文単位の解説**: ホバー、クリック／タップ、キーボード（`Enter`/`Space`, `Esc`）で各文の入出力・理由と出典（プロジェクトコード／ライブラリ）を確認できます。
- **識別子ダブルクリックハイライト**: 変数名や関数名をダブルクリックすると、同じステップ内のすべての参照箇所をハイライトします。
- **高速な決定論的レンダラー**: 外部依存のない Python 3.9+ ビルダー（[`unvibe/scripts/render.py`](unvibe/scripts/render.py)）を同梱し、原文そのままの抜粋、HTML エスケープ、引用・リンク・ID の静的検証を即時に実行します（Python がない環境では直接 HTML 生成にフォールバック）。
- **安全なリフロー**: ファイル単位で移動とチェックを行い、宣言順序ガードと失敗時の自動ロールバックを備えています。

## インストール

`unvibe`（`page.md`、`tone.md`、`scripts/render.py` を含む）と `unvibe-reflow` の両フォルダを、利用するエージェントのスキルディレクトリへコピーします：

| エージェント | プロジェクトパス | ユーザーパス |
|---|---|---|
| Cursor | `.agents/skills/` または `.cursor/skills/` | `~/.agents/skills/` または `~/.cursor/skills/` |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |
| Codex | `.agents/skills/` | `~/.agents/skills/` |
| Antigravity | `.agents/skills/` | `~/.gemini/config/skills/`（レガシー: `~/.gemini/antigravity/skills/`） |

その他の IDE では、それぞれの Agent Skills 探索パスを確認してください。

自動呼び出しを無効化する場合：
- **Cursor / Claude Code**: 各 `SKILL.md` の frontmatter に `disable-model-invocation: true` を追加。
- **Codex**: 各スキルの `agents/openai.yaml` で `policy.allow_implicit_invocation: false` を設定。

## 使い方

以下はシェルコマンドではなく、自然言語プロンプトの例です：

| プロンプト | 範囲 |
|---------|-------|
| `unvibe <関数名>` | 指定した関数から正常系のプロジェクト内呼び出しを深さ優先で追跡します。 |
| `unvibe start` | プログラムのエントリーポイントから正常系の呼び出しを深さ優先で追跡します。 |
| `unvibe all` | 分岐や例外経路を含むプロジェクト全体の呼び出し関係を追跡し、未解決の動的呼び出しを明示します。 |
| `unvibe-reflow` | 既存の unvibe HTML または呼び出しトレースをもとに関数宣言を並べ替えます。 |

明示的にスキルを指定する場合は、Codex では `$unvibe start`、Cursor・Claude Code・Antigravity では `/unvibe start` を使用します（`unvibe-reflow` も同様）。

範囲を省略すると、`unvibe` は追跡前にエントリーポイント（`start`）かコードベース全体（`all`）かを一度だけ確認します。デフォルトのない複数エントリーポイントがある場合も選択を求めます。出力はデフォルトで `.docs/YYYY-MM-DD-HHMM-<entry>-flow.html` に保存されます。

### インタラクション操作

| 操作 | 動作 |
|---|---|
| 文にホバー | 出典付きの解説ツールチップを表示 |
| クリック / タップ / `Enter` / `Space` | ツールチップを固定／解除 |
| 識別子をダブルクリック | 現在のステップ内の同一識別子をハイライト |
| `→ N`・ツリー／要約番号・呼び出し元行にホバー | 対象ステップのコードまたは呼び出し元文をプレビュー（`render.py`） |
| 呼び出し元行をクリック | 呼び出し元の文へスクロール移動（複数ある場合は選択メニューを表示）（`render.py`） |
| リンクされた関数名をクリック | 定義ポップオーバーと移動ボタンを表示（`Ctrl`/`Cmd`+クリックで直接移動）（`render.py`） |
| `→ N` バッジをクリック | 呼び出し先のステップへ移動 |
| `Esc` | 固定ツールチップと識別子ハイライトを解除 |

## 動作フロー

```mermaid
flowchart LR
  A[範囲を選択] --> B[呼び出し関係を追跡]
  B --> C[HTML 生成<br/>render.py または page.md + tone.md]
  C --> D[文章・引用・リンクを検証]
  D -.任意.-> E[unvibe-reflow]
```

## ファイル構成

- `unvibe/SKILL.md`: 範囲選択、静的呼び出し追跡、出力・最終チェック手順
- `unvibe/page.md`: HTML/CSS/JS 契約、アクセシビリティ、引用検証ルール
- `unvibe/tone.md`: タイトル・要約・ツールチップの文章ルール
- `unvibe/scripts/render.py`: 依存なしの Python 3.9+ HTML ビルダー兼静的検証スクリプト
- `unvibe-reflow/SKILL.md`: 安全な関数並べ替えと引用更新手順

## ライセンス

[MIT](LICENSE)
