#!/usr/bin/env bash
# 一键发布 dh-content-flow 到 GitHub（需先 gh auth login）
set -euo pipefail

cd "$(dirname "$0")"

GH="$(command -v gh || true)"
[ -x "$HOME/.local/bin/gh" ] && GH="$HOME/.local/bin/gh"

if [ -z "${GH:-}" ]; then
  echo "找不到 gh。先安装：brew install gh"
  exit 1
fi

if ! "$GH" auth status >/dev/null 2>&1; then
  echo "还没登录 GitHub。先执行："
  echo "  $GH auth login --hostname github.com --git-protocol https --web"
  exit 1
fi

LOGIN="$("$GH" api user -q .login)"
REPO="${1:-dh-content-flow}"
DESC="数字人口播内容流水线：选题打分 → 口播稿 lint → 分镜 HTML → 成片核验 → 数据复盘"

if "$GH" repo view "$LOGIN/$REPO" >/dev/null 2>&1; then
  echo "仓库已存在，直接推送"
  git remote add origin "https://github.com/$LOGIN/$REPO.git" 2>/dev/null || true
  git push -u origin main
else
  "$GH" repo create "$REPO" --public --source=. --remote=origin --push --description "$DESC"
fi

"$GH" repo edit "$LOGIN/$REPO" \
  --add-topic agent-skills,content-creation,workflow-automation,python,chinese 2>/dev/null || true

echo
echo "完成：https://github.com/$LOGIN/$REPO"
