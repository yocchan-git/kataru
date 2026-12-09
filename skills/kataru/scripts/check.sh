#!/usr/bin/env bash
# kataru を始める前に、道具がそろっているかを確かめる。何もインストールせず、何も書き換えない。
# 出力は 1 行に 1 つ。「ok」か「なし」と、足りないとできなくなること。

line() { printf '%-4s %-14s %s\n' "$1" "$2" "$3"; }

if command -v git >/dev/null 2>&1; then line ok git ""; else line なし git "コミットの履歴を集められない"; fi

if command -v gh >/dev/null 2>&1; then
  if gh auth status >/dev/null 2>&1; then line ok gh "（ログイン済み）"
  else line なし "gh のログイン" "プルリクエストとレビューを集められない（gh auth login が要る）"; fi
else
  line なし gh "プルリクエストとレビューを集められない"
fi

if command -v jq >/dev/null 2>&1; then line ok jq ""; else line なし jq "プルリクエストとレビューを集められない"; fi

if command -v python3 >/dev/null 2>&1; then line ok python3 ""; else line なし python3 "PDF にできない"; fi

chrome=""
for c in "/Applications/Google Chrome.app" "/Applications/Chromium.app" "/Applications/Microsoft Edge.app"; do
  [ -d "$c" ] && chrome="$c" && break
done
if [ -z "$chrome" ]; then
  for c in google-chrome chromium chromium-browser; do
    command -v "$c" >/dev/null 2>&1 && chrome="$c" && break
  done
fi
if [ -n "$chrome" ]; then name="${chrome##*/}"; line ok Chrome "（${name%.app}）"
else line なし Chrome "PDF にできない（HTML を書き出してブラウザで印刷することはできる）"; fi
