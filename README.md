# kataru

話すだけで、エンジニアの職務経歴書と履歴書ができる Claude Code のスキル。

自分で「書く」のではなく、AI に「思い出させてもらう」職務経歴書です。AI があなたの git と GitHub の履歴を手がかりにインタビューし、思い出せない実績や数字、自分では気づいていない強みを引き出して、**根拠つきの強み**・職務経歴書・履歴書にまとめます。

## できること

- **履歴から質問する**：コミットや PR、レビューの件数の推移から「この時期に何がありましたか？」と聞く。白紙から思い出す必要はない
- **AI の時代の実績を掘る**：コミットの多くを AI が書いていても、設計・技術選定・レビュー・品質担保・仕組みづくりといった、あなたの判断を実績として掘り出す
- **謙遜は根拠で引き上げ、盛りすぎは証拠で抑える**：「普通のエンジニアです」には履歴で反証し、履歴と合わない話は確かめる
- **守秘に配慮する**：社名やサービス名のぼかし方、金額を比率にするかを一緒に決める
- **そのまま出せる形で出力**：職務経歴書（PDF）、履歴書（厚生労働省の様式例に沿った PDF）、根拠つきの強み（面接での話し方つき）
- **途中で止めても再開できる**：次のセッションで、続きから聞いてくれる

音声入力と組み合わせると、話すだけでインタビューが進みます。

## インストール

Claude Code で次を実行します。

```
/plugin install kataru --marketplace yocchan-git/kataru
```

古い Claude Code では2段階で入れます。

```
/plugin marketplace add yocchan-git/kataru
/plugin install kataru@kataru
```

プラグインを使わない場合は、スキルのフォルダを `~/.claude/skills/` に置きます。

```bash
git clone https://github.com/yocchan-git/kataru.git
ln -s "$(pwd)/kataru/skills/kataru" ~/.claude/skills/kataru
```

## 使い方

Claude Code で「職務経歴書を作りたい」と話しかけるか、`/kataru:kataru`（手動で入れた場合は `/kataru`）を実行します。

1. 履歴を使うか、話すだけで進めるかを選ぶ
2. 履歴を使うなら、リポジトリのフォルダを教える（親フォルダでも可。下のリポジトリをまとめて見る）
3. あとは質問に答えるだけ。1回に聞かれるのは1〜3問
4. 強みの下書き → 確認 → 守秘 → 職務経歴書と履歴書の順に進み、一緒に直す

できあがるファイル（`~/Documents/kataru/`）：

| ファイル | 中身 |
|---|---|
| `shokumu-keirekisho.md` / `.pdf` | 職務経歴書 |
| `rirekisho.md` / `.pdf` | 履歴書（厚生労働省の様式例）。写真は `photo.jpg`（`.png`、`.webp` も可）を置けば入る |
| `strengths.md` | 根拠つきの強み。根拠のエピソード、履歴の証拠、成果、面接での話し方 |
| `timeline.md`、`notes.md`、`progress.md` | 履歴のタイムライン、インタビューのメモ、進み具合 |

## データの扱い

- 読むのは履歴の**メタデータだけ**（日付、コミットメッセージ、ファイルの種類、PR のタイトルと件数）。コードの中身は読まない
- 書き込むのは `~/Documents/kataru/`（環境変数 `KATARU_DIR` で変更可）だけ。作業中のリポジトリには書かない
- 履歴書の個人情報（氏名・住所・電話など）は、会話で伝えるか、自分でファイルに書くかを選べる
- インタビューの内容と、集めた履歴（コミットメッセージや PR のタイトルなど）は、Claude Code を通じて Anthropic の API に送られる。社外秘の扱いが気になる場合は、伏せたい名前や数字をインタビューの中で言い換えてかまわない

## 必要なもの

- [Claude Code](https://code.claude.com/)
- git：コミットの履歴を集める
- [gh](https://cli.github.com/)（ログイン済み）と jq：自分が出した PR とレビューした PR を集計する
- python3 と Google Chrome（Chromium、Edge でも可）：職務経歴書と履歴書を PDF にする

全部そろえてから使うのをおすすめします。kataru は最初に道具がそろっているかを確かめ、足りなければインストールするかを聞きます。入れずに進めることもでき、その場合は PR とレビューの集計や PDF への書き出しを飛ばします。

macOS で動作を確認しています。

## 仕組み

| ファイル | 役割 |
|---|---|
| `skills/kataru/SKILL.md` | インタビューの流れと原則 |
| `skills/kataru/references/` | 各フェーズの詳しい進め方、守秘のルール |
| `skills/kataru/templates/` | 職務経歴書・履歴書・強みのテンプレート |
| `skills/kataru/scripts/check.sh` | 始める前に、道具がそろっているかを確かめる |
| `skills/kataru/scripts/collect.sh` | git と gh から、時期ごとのタイムラインの素材を集める |
| `skills/kataru/scripts/evidence.sh` | 話に出たテーマ（例：「Vue 3 に上げた」）を、コミットの件数で裏付ける |
| `skills/kataru/scripts/shokumu_pdf.py`、`rirekisho_pdf.py` | 職務経歴書と履歴書を PDF にする |

なぜ作ったか、仕様は [SPEC.md](SPEC.md) にあります。

## ライセンス

MIT
