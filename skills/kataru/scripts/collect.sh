#!/usr/bin/env bash
# kataru: 自分の git / GitHub の履歴から、時期ごとのタイムラインの素材を集める。
# 読むのはメタデータ（日付・コミットメッセージ・ファイルの拡張子・PR のタイトル）だけ。コードの中身は読まない。
#
# 使い方:
#   collect.sh <リポジトリ or 親フォルダ>... [--since YYYY-MM] [--author メールか名前]... [--no-gh]
#   親フォルダを渡すと、その下（深さ5まで）の git リポジトリをすべて対象にする。
#   自分のコミットは、git の user.email / user.name（グローバルと各リポジトリの設定）で判定する。
#   会社用など別のメールでもコミットしていたら --author で足す。
# 出力: Markdown（標準出力）
set -o pipefail  # macOS の bash 3.2 では空配列と -u が両立しないため -u は付けない

SINCE=""
USE_GH=1
TARGETS=()
EXTRA_AUTHORS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --since) SINCE="$2"; shift 2 ;;
    --no-gh) USE_GH=0; shift ;;
    --author) EXTRA_AUTHORS+=("$2"); shift 2 ;;
    -h|--help) sed -n '2,12p' "$0"; exit 0 ;;
    *) TARGETS+=("$1"); shift ;;
  esac
done
[ ${#TARGETS[@]} -eq 0 ] && { echo "対象のリポジトリかフォルダを指定してください" >&2; exit 1; }

EMAIL=$(git config --global user.email || true)
NAME=$(git config --global user.name || true)
AUTHOR_ARGS=()
[ -n "$EMAIL" ] && AUTHOR_ARGS+=(--author="$EMAIL")
[ -n "$NAME" ] && AUTHOR_ARGS+=(--author="$NAME")
for a in "${EXTRA_AUTHORS[@]}"; do AUTHOR_ARGS+=(--author="$a"); done
SINCE_ARGS=()
[ -n "$SINCE" ] && SINCE_ARGS+=(--since="$SINCE-01")

# 実績になりやすいコミットメッセージのキーワード
KEYWORDS='改善|高速|速度|性能|パフォーマンス|N\+1|障害|緊急|hotfix|移行|migrat|導入|刷新|リファクタ|refactor|自動化|設計|基盤|共通化|perf|cache|キャッシュ|セキュリティ|脆弱|削減|並列|監視|alert|WAF|IAM|terraform|CI|CD|deploy|新規|feat'
# AI と一緒に書いたコミットの目印
AI_TRAILER='Co-Authored-By:.*(Claude|Copilot|Cursor|Codex|Gemini|Devin|anthropic|openai)'

repos=()
# 指定したフォルダ自身がリポジトリでも、その下のリポジトリもすべて対象にする
for t in "${TARGETS[@]}"; do
  [ -d "$t" ] || continue
  t=$(cd "$t" && pwd)
  while IFS= read -r g; do repos+=("${g%/.git}"); done < <(find "$t" -maxdepth 5 -type d -name .git 2>/dev/null | sort)
done

# リポジトリごとの user.email / user.name も自分として数える（会社用のメールを設定している場合など）
mylog() {
  local extra=() le ln
  le=$(git -C "$1" config user.email 2>/dev/null); ln=$(git -C "$1" config user.name 2>/dev/null)
  [ -n "$le" ] && [ "$le" != "$EMAIL" ] && extra+=(--author="$le")
  [ -n "$ln" ] && [ "$ln" != "$NAME" ] && extra+=(--author="$ln")
  git -C "$1" log --all --no-merges "${AUTHOR_ARGS[@]}" "${extra[@]}" "${SINCE_ARGS[@]}" "${@:2}" 2>/dev/null
}

echo "# 履歴の素材"
echo
echo "- 集めた日: $(date +%Y-%m-%d)"
echo "- 作者の判定: git の user.name / user.email（グローバルと各リポジトリ）と --author に一致するコミット"
echo "- 「AI共著」は Co-Authored-By に AI の名前があるコミット。AI が書いた分の下限の目安（付けていない運用もある）"
echo

# フォークや複製（同じ履歴を持つリポジトリ）でコミットを二重に数えないよう、コミットのハッシュで重複を除く
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT
: > "$W/seen"

echo "## リポジトリごとの概要"
echo
echo "- 「自分/全体」の括弧内は、先に数えたリポジトリと共通のコミット（フォークや複製で引き継いだ履歴）。合計の集計からは除いている"
echo
echo "| リポジトリ | 自分/全体 | 期間 | AI共著 | 主なファイルの種類 |"
echo "|---|---|---|---|---|"
active=()
for r in "${repos[@]}"; do
  mylog "$r" --format=%H | sort -u > "$W/own"
  n=$(wc -l < "$W/own" | tr -d ' ')
  [ "$n" -eq 0 ] && continue
  shared=$(comm -12 "$W/own" "$W/seen" | wc -l | tr -d ' ')
  sort -u "$W/seen" "$W/own" -o "$W/seen"
  total=$(git -C "$r" log --all --no-merges "${SINCE_ARGS[@]}" --format=%h 2>/dev/null | wc -l | tr -d ' ')
  if [ "$shared" -eq "$n" ]; then
    echo "| $(basename "$r") | 重複（自分のコミットはすべて他のリポジトリと共通） | | | |"
    continue
  fi
  active+=("$r")
  note=""; [ "$shared" -gt 0 ] && note="（共通 $shared）"
  first=$(mylog "$r" --format=%ad --date=format:%Y-%m | tail -1)
  last=$(mylog "$r" --format=%ad --date=format:%Y-%m | head -1)
  ai=$(mylog "$r" --format='%H%n%b%n--END--' | grep -ciE "$AI_TRAILER" || true)
  ext=$(mylog "$r" --name-only --format= | grep -oE '\.[A-Za-z0-9]+$' | grep -vE '^\.(lock|map|png|jpg|svg|gitkeep|sha256)$' | sort | uniq -c | sort -rn | head -4 | awk '{printf "%s(%s) ", $2, $1}')
  echo "| $(basename "$r") | $n/$total$note | $first〜$last | $ai | $ext |"
done
echo

monthly() { sort | uniq -c | awk '{printf "%s:%s  ", $2, $1} END {print ""}'; }

echo "## 月ごとの自分のコミット数（全リポジトリ合計、重複を除く）"
echo
for r in "${active[@]}"; do mylog "$r" --format='%H %ad' --date=format:%Y-%m; done | sort -u -k1,1 | awk '{print $2}' | monthly
echo
echo "## 月ごとの AI共著コミット数（全リポジトリ合計、重複を除く）"
echo
for r in "${active[@]}"; do
  mylog "$r" --format='%x01%H %ad%n%b' --date=format:%Y-%m | awk -v pat="$AI_TRAILER" '/^\001/{m=substr($0,2); next} tolower($0) ~ tolower(pat) {print m}'
done | sort -u -k1,1 | awk '{print $2}' | monthly
echo

echo "## リポジトリごとの目立つコミット（キーワードで抽出、重複は除く）"
: > "$W/shown"
for r in "${active[@]}"; do
  lines=$(mylog "$r" --date=format:%Y-%m --format='%H %ad %s' | grep -iE "$KEYWORDS" \
    | awk -v shown="$W/shown" 'BEGIN {while ((getline h < shown) > 0) s[h]=1} !($1 in s) && !seen[substr($0,50,24)]++' | head -25)
  [ -z "$lines" ] && continue
  echo "$lines" | awk '{print $1}' >> "$W/shown"
  echo
  echo "### $(basename "$r")"
  echo '```'
  echo "$lines" | cut -c42-
  echo '```'
done
echo

if [ "$USE_GH" -eq 1 ] && command -v gh >/dev/null 2>&1 && command -v jq >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then
  # 取得したものは手元で集計する。検索 API の回数制限に当たらないよう、期間の合間に少し待つ
  TMP="$W"
  GH_LOGIN=$(gh api user --jq .login 2>/dev/null)
  # 1000件の上限を避けるため、四半期ごとに分けて取る（期間の初めは --since か、自分の最初のコミットの月）
  START="$SINCE"
  if [ -z "$START" ]; then
    START=$(for r in "${active[@]}"; do mylog "$r" --format=%ad --date=format:%Y-%m | tail -1; done | sort | head -1)
  fi
  [ -z "$START" ] && START=$(date +%Y-%m)
  echo '[]' > "$TMP/authored.json"; echo '[]' > "$TMP/reviewed.json"
  y=${START%-*}; m=$((10#${START#*-})); m=$(( (m - 1) / 3 * 3 + 1 ))
  now=$(date +%Y-%m)
  while [ ! "$(printf '%04d-%02d' "$y" "$m")" \> "$now" ]; do
    from=$(printf '%04d-%02d-01' "$y" "$m")
    ny=$y; nm=$((m + 3)); [ $nm -gt 12 ] && { nm=$((nm - 12)); ny=$((y + 1)); }
    to=$(date -j -v-1d -f %Y-%m-%d "$(printf '%04d-%02d-01' "$ny" "$nm")" +%Y-%m-%d 2>/dev/null || date -d "$(printf '%04d-%02d-01' "$ny" "$nm") -1 day" +%Y-%m-%d)
    echo "GitHub: $from〜$to を取得中…" >&2
    for kind in author reviewed-by; do
      out="$TMP/authored.json"; fields=createdAt,repository,title
      [ $kind = reviewed-by ] && { out="$TMP/reviewed.json"; fields=createdAt,repository,author; }
      part=$(gh search prs --$kind=@me --created="$from..$to" --limit 1000 --json $fields 2>/dev/null || echo '[]')
      [ "$(echo "$part" | jq length)" -ge 1000 ] && echo "（$from〜$to の $kind は1000件で打ち切り）" >&2
      echo "$part" | jq -s '.[0] + .[1]' "$out" - > "$out.tmp" && mv "$out.tmp" "$out"
    done
    y=$ny; m=$nm
    [ "$(printf '%04d-%02d' "$y" "$m")" \> "$now" ] && break
    sleep 8
  done

  echo "## GitHub の PR（gh search、四半期ごとに取得）"
  echo
  echo "### 自分が出した PR（月ごと）"
  jq -r '.[].createdAt[0:7]' "$TMP/authored.json" | monthly
  echo
  echo "### 自分がレビューした PR（月ごと、自分が出したものは除く）"
  jq -r --arg me "$GH_LOGIN" '.[] | select(.author.login != $me) | .createdAt[0:7]' "$TMP/reviewed.json" | monthly
  echo
  echo "### レビューした PR のリポジトリ別件数"
  jq -r --arg me "$GH_LOGIN" '.[] | select(.author.login != $me) | .repository.name' "$TMP/reviewed.json" | sort | uniq -c | sort -rn | head -15 | awk '{printf "- %s: %s\n", $2, $1}'
  echo
  echo "### 自分が出した PR のタイトル（新しい順に最大60件）"
  echo '```'
  jq -r 'sort_by(.createdAt) | reverse | .[0:60][] | "\(.createdAt[0:7]) [\(.repository.name)] \(.title)"' "$TMP/authored.json"
  echo '```'
else
  echo "## GitHub の PR"
  echo
  echo "（gh か jq がない、または gh にログインしていないため省略）"
fi
