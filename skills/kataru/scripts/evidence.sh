#!/usr/bin/env bash
# kataru: 本人が話したテーマ（例：「Vue 3 に上げた」）を、自分のコミットメッセージで裏付ける。
# コミットメッセージに正規表現が一致する自分のコミットを、月ごと・リポジトリごとに数え、例を出す。
# フォークや複製で同じコミットが複数のリポジトリにあっても、1件として数える。
# 読むのはコミットメッセージだけ。コードの中身は読まない。
#
# 使い方:
#   evidence.sh '<正規表現>' <リポジトリ or 親フォルダ>... [--since YYYY-MM] [--author メールか名前]...
#   例: evidence.sh 'vue ?3|Vue3化' ~/work
set -o pipefail

[ $# -lt 2 ] && { sed -n '2,9p' "$0"; exit 1; }
PATTERN="$1"; shift
SINCE=""; TARGETS=(); EXTRA_AUTHORS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --since) SINCE="$2"; shift 2 ;;
    --author) EXTRA_AUTHORS+=("$2"); shift 2 ;;
    *) TARGETS+=("$1"); shift ;;
  esac
done

EMAIL=$(git config --global user.email || true)
NAME=$(git config --global user.name || true)
ARGS=()
[ -n "$EMAIL" ] && ARGS+=(--author="$EMAIL")
[ -n "$NAME" ] && ARGS+=(--author="$NAME")
for a in "${EXTRA_AUTHORS[@]}"; do ARGS+=(--author="$a"); done
[ -n "$SINCE" ] && ARGS+=(--since="$SINCE-01")

TMP=$(mktemp); trap 'rm -f "$TMP"' EXIT
for t in "${TARGETS[@]}"; do
  [ -d "$t" ] || continue
  while IFS= read -r g; do
    r="${g%/.git}"; extra=()
    le=$(git -C "$r" config user.email 2>/dev/null); ln=$(git -C "$r" config user.name 2>/dev/null)
    [ -n "$le" ] && [ "$le" != "$EMAIL" ] && extra+=(--author="$le")
    [ -n "$ln" ] && [ "$ln" != "$NAME" ] && extra+=(--author="$ln")
    git -C "$r" log --all --no-merges "${ARGS[@]}" "${extra[@]}" --date=format:%Y-%m \
      --format="%H"$'\t'"%ad"$'\t'"$(basename "$r")"$'\t'"%s" 2>/dev/null
  done < <(find "$(cd "$t" && pwd)" -maxdepth 5 -type d -name .git 2>/dev/null | sort)
done | awk -F'\t' -v pat="$PATTERN" 'tolower($4) ~ tolower(pat) && !seen[$1]++' | cut -f2- | sort > "$TMP"

n=$(wc -l < "$TMP" | tr -d ' ')
echo "# 「$PATTERN」に一致する自分のコミット：${n}件"
[ "$n" -eq 0 ] && exit 0
echo
echo "## 月ごと"
cut -f1 "$TMP" | uniq -c | awk '{printf "%s:%s  ", $2, $1} END {print ""}'
echo
echo "## リポジトリごと"
cut -f2 "$TMP" | sort | uniq -c | sort -rn | awk '{printf "- %s: %s件\n", $2, $1}'
echo
echo "## 例（古い順に最大15件）"
echo '```'
head -15 "$TMP" | tr '\t' ' '
echo '```'
