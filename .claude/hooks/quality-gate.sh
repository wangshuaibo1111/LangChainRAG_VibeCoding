#!/bin/bash
# ============================================================
# Git Commit 质量门 — PreToolUse 钩子（守门员）
#
# 拦截所有 Bash(git commit ...) 调用，检查是否持有两张有效通行证：
#   - tester.json         (单元测试通过)
#   - quality-engineer.json (质量审查通过)
#
# 放行条件：两张证都存在、未过期(10分钟内)、passed=true
# 阻止条件：缺证、过期、passed=false
#
# 例外放行：git commit --amend、git commit --no-verify
# ============================================================

set -euo pipefail

# --- 读取 stdin JSON，提取命令 ---
INPUT=$(cat 2>/dev/null || echo '{}')

# 从 JSON 中提取 command 字段
COMMAND=$(echo "$INPUT" | python -c "import sys,json; print(json.load(sys.stdin).get('tool_input',{}).get('command',''))" 2>/dev/null || \
         echo "$INPUT" | grep -o '"command":"[^"]*"' | head -1 | sed 's/"command":"//;s/"$//')

# 只拦截包含 "git commit" 的命令
if ! echo "$COMMAND" | grep -qE 'git commit'; then
  exit 0
fi

# --- 例外放行 ---

# --amend
if echo "$COMMAND" | grep -q '\-\-amend'; then
  echo "[quality-gate] --amend 提交通行，跳过检查" >&2
  exit 0
fi

# --no-verify 或 -n
if echo "$COMMAND" | grep -qE '(\-\-no-verify|\s\-n\s|\s\-n$|^git commit \-n)'; then
  echo "[quality-gate] --no-verify / -n 提交通行，跳过检查" >&2
  exit 0
fi

# 环境变量跳过
if [ "${BYPASS_QUALITY_GATE:-0}" = "1" ]; then
  echo "[quality-gate] BYPASS_QUALITY_GATE=1，跳过检查" >&2
  exit 0
fi

# --- 检查通行证 ---

MARKER_DIR=".claude/.quality-gate"
NOW=$(date +%s)
MAX_AGE=600  # 10 分钟

check_pass() {
  local file="$1"
  local name="$2"

  if [ ! -f "$file" ]; then
    echo "[quality-gate] ❌ 阻止：缺少「${name}」通行证" >&2
    echo "[quality-gate]    请先运行 tester 和 quality-engineer" >&2
    return 1
  fi

  # 提取 timestamp 并检查过期
  local ts
  ts=$(python -c "import json; print(json.load(open('$file')).get('timestamp',''))" 2>/dev/null)
  if [ -n "$ts" ]; then
    local ts_epoch
    ts_epoch=$(python -c "from datetime import datetime; print(int(datetime.fromisoformat('$ts'.replace('Z','+00:00')).timestamp()))" 2>/dev/null || echo 0)
    if [ "$ts_epoch" != "0" ]; then
      local age=$((NOW - ts_epoch))
      if [ $age -gt $MAX_AGE ]; then
        echo "[quality-gate] ❌ 阻止：「${name}」通行证已过期（${age}秒前）" >&2
        echo "[quality-gate]    请重新运行检查" >&2
        return 1
      fi
    fi
  fi

  # 检查 passed 字段
  local passed
  passed=$(python -c "import json; print(json.load(open('$file')).get('passed',False))" 2>/dev/null)
  if [ "$passed" != "True" ]; then
    local summary
    summary=$(python -c "import json; print(json.load(open('$file')).get('summary',''))" 2>/dev/null)
    echo "[quality-gate] ❌ 阻止：「${name}」检查未通过 — ${summary:-未提供原因}" >&2
    return 1
  fi

  echo "[quality-gate] ✅ 「${name}」通行证有效" >&2
  return 0
}

RESULT=0
check_pass "$MARKER_DIR/tester.json" "单元测试" || RESULT=1
check_pass "$MARKER_DIR/quality-engineer.json" "质量审查" || RESULT=1

if [ $RESULT -ne 0 ]; then
  echo "[quality-gate] ⛔ 提交被阻止。请先通过 tester 和 quality-engineer 检查" >&2
  exit 2
fi

echo "[quality-gate] ✅ 两张通行证均有效，放行提交" >&2
exit 0
