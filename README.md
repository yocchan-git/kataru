# kataru

話すだけで、エンジニアの職務経歴書ができるWebアプリ。

自分で「書く」のではなく、AIに「思い出させてもらう」職務経歴書。AIが音声でインタビューし、git の履歴を手がかりに具体的な数字やエピソードを引き出して、**根拠つきの強み**と職務経歴書にまとめる。

仕様と、なぜ作るのかは [SPEC.md](SPEC.md)。

## 使い方（Claude Code のスキル版）

```sh
ln -s "$(pwd)/skills/kataru" ~/.claude/skills/kataru
```

Claude Code で「職務経歴書を作りたい」と話しかけるか、`/kataru` を実行する。

- 出力と途中経過のメモは `~/Documents/kataru/` に書かれる（環境変数 `KATARU_DIR` で変更可）。リポジトリの中には書かない
- 読むのは git と GitHub の履歴のメタデータ（日付、コミットメッセージ、ファイルの種類、PR のタイトル）だけで、コードの中身は読まない
- 途中で止めても、次のセッションで続きから再開できる
- 職務経歴書と履歴書は PDF にもできる（`scripts/shokumu_pdf.py`、`scripts/rirekisho_pdf.py`。履歴書は厚生労働省の様式例。Google Chrome が必要）
