#!/usr/bin/env bash
# fps-collect.sh — 真机帧率采集：3 轮 dumpsys gfxinfo framestats，输出 P50/P90/P95 与 janky%。
# 不伪造数据；没有 adb 时退出码 3。
set -euo pipefail

PROG="$(basename "$0")"
ADB="${ADB:-adb}"
PKG=""
ROUNDS=3
SECONDS_PER_ROUND=10
REFRESH=""
JSON=0

usage() {
  cat <<'EOF'
用法:
  fps-collect.sh --package <包名> [选项]

必填:
  --package <pkg>      被测应用包名，例如 com.example.app

选项:
  --rounds <n>         采集轮数，默认 3（1–10）
  --seconds <n>        每轮操作时长（秒），默认 10（1–300）
  --refresh <hz>       指定屏幕刷新率；不填则尝试从 dumpsys display 读取，读不到按 60 处理
  --json               输出机器可读 JSON（不打印文本表）
  -h, --help           显示本帮助

说明:
  - 脚本不自动操作界面：每轮会提示你在设备上执行固定手势，等待后抓 framestats。
  - 需要 adb 在 PATH 中，且当前恰好连一台设备（可设 $ADB 指定 adb 路径）。
  - 只统计 FLAGS 最低位为 1 的完整帧；不完整帧不计入分位数。
  - 单帧耗时 = (FRAME_COMPLETED - INTENDED_VSYNC) / 1e6 毫秒。
  - janky% 优先取 dumpsys 头部统计；取不到时按单帧预算计算，并在 Source 列标注。

退出码:
  0  采集成功
  3  adb 缺失 / 无设备 / 包未安装 / 参数错误
  4  抓取成功但没有可用的完整帧数据
EOF
}

err() {
  printf '%s: %s\n' "$PROG" "$*" >&2
}

is_uint() {
  case "$1" in
    ''|*[!0-9]*) return 1 ;;
    *) return 0 ;;
  esac
}

json_escape() {
  printf '%s' "$1" | tr -d '\r\n' | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g'
}

json_num_or_null() {
  case "$1" in
    ''|NA) printf 'null' ;;
    *) printf '%s' "$1" ;;
  esac
}

percentile() {
  # $1: 每行一个数值的文件；$2: 百分位（50/90/95）；nearest-rank
  local file="$1" p="$2"
  sort -n "$file" | awk -v p="$p" '
    { a[NR] = $1 }
    END {
      if (NR == 0) { printf "NA"; exit }
      idx = int((p * NR + 99) / 100)
      if (idx < 1) idx = 1
      if (idx > NR) idx = NR
      printf "%.2f", a[idx]
    }'
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    -h|--help)
      usage
      exit 0
      ;;
    --package)
      [ "$#" -ge 2 ] || { err "--package 缺少参数值"; exit 3; }
      PKG="$2"
      shift 2
      ;;
    --rounds)
      [ "$#" -ge 2 ] || { err "--rounds 缺少参数值"; exit 3; }
      ROUNDS="$2"
      shift 2
      ;;
    --seconds)
      [ "$#" -ge 2 ] || { err "--seconds 缺少参数值"; exit 3; }
      SECONDS_PER_ROUND="$2"
      shift 2
      ;;
    --refresh)
      [ "$#" -ge 2 ] || { err "--refresh 缺少参数值"; exit 3; }
      REFRESH="$2"
      shift 2
      ;;
    --json)
      JSON=1
      shift
      ;;
    *)
      err "未知参数: $1"
      usage >&2
      exit 3
      ;;
  esac
done

if [ -z "$PKG" ]; then
  err "必须提供 --package <包名>"
  usage >&2
  exit 3
fi
case "$PKG" in
  *[!A-Za-z0-9._]*)
    err "包名不合法: $PKG（只允许字母、数字、点、下划线）"
    exit 3
    ;;
esac

if ! is_uint "$ROUNDS" || [ "$ROUNDS" -lt 1 ] || [ "$ROUNDS" -gt 10 ]; then
  err "--rounds 必须是 1–10 的整数"
  exit 3
fi
if ! is_uint "$SECONDS_PER_ROUND" || [ "$SECONDS_PER_ROUND" -lt 1 ] || [ "$SECONDS_PER_ROUND" -gt 300 ]; then
  err "--seconds 必须是 1–300 的整数"
  exit 3
fi
if [ -n "$REFRESH" ]; then
  if ! awk -v v="$REFRESH" 'BEGIN { exit !(v ~ /^[0-9]+(\.[0-9]+)?$/ && v + 0 > 0) }'; then
    err "--refresh 必须是正数（例如 60 / 90 / 120）"
    exit 3
  fi
fi

if ! command -v "$ADB" >/dev/null 2>&1; then
  err "未找到 adb（\$ADB 或 PATH）。请先安装 Android platform-tools，或设置 ADB=/path/to/adb。"
  exit 3
fi
if ! "$ADB" get-state >/dev/null 2>&1; then
  err "adb 已安装但没有可用设备。先执行 adb devices，并确认已开启 USB 调试 / 无线调试。"
  exit 3
fi
if ! "$ADB" shell pm list packages 2>/dev/null | tr -d '\r' | grep -Fqx "package:${PKG}"; then
  err "设备上未安装包 $PKG（先安装待测版本）。"
  exit 3
fi

if [ -z "$REFRESH" ]; then
  DETECTED="$("$ADB" shell dumpsys display 2>/dev/null | tr -d '\r' \
    | grep -oE 'fps=[0-9]+(\.[0-9]+)?' | head -n 1 | cut -d= -f2 || true)"
  case "$DETECTED" in
    ''|*[!0-9.]*)
      REFRESH=60
      REFRESH_SOURCE="fallback:60（未检测到，可用 --refresh 指定）"
      ;;
    *)
      REFRESH="$DETECTED"
      REFRESH_SOURCE="dumpsys display"
      ;;
  esac
else
  REFRESH_SOURCE="--refresh"
fi

THRESHOLD="$(awk -v hz="$REFRESH" 'BEGIN { printf "%.2f", 1000 / hz }')"
SERIAL="$("$ADB" get-serialno 2>/dev/null | tr -d '\r' || true)"
MODEL="$("$ADB" shell getprop ro.product.model 2>/dev/null | tr -d '\r' || true)"
ANDROID_VER="$("$ADB" shell getprop ro.build.version.release 2>/dev/null | tr -d '\r' || true)"

WORKDIR="$(mktemp -d "${TMPDIR:-/tmp}/fps-collect.XXXXXX")"
cleanup() {
  rm -rf "$WORKDIR"
}
trap cleanup EXIT INT TERM

ALL_FRAMES="$WORKDIR/all.frames"
ROWS="$WORKDIR/rounds.tsv"
: > "$ALL_FRAMES"
: > "$ROWS"

printf '设备: %s %s (Android %s), serial: %s\n' \
  "${MODEL:-未知型号}" "${PKG}" "${ANDROID_VER:-未知版本}" "${SERIAL:-未知}" >&2
printf '目标包: %s；刷新率: %sHz（%s）；单帧预算: %sms\n' \
  "$PKG" "$REFRESH" "$REFRESH_SOURCE" "$THRESHOLD" >&2
printf '开始 %s 轮采集，每轮 %s 秒。\n' "$ROUNDS" "$SECONDS_PER_ROUND" >&2

round=1
while [ "$round" -le "$ROUNDS" ]; do
  printf '\n[第 %s/%s 轮] 已 reset。请在设备上执行固定手势，持续 %s 秒...\n' \
    "$round" "$ROUNDS" "$SECONDS_PER_ROUND" >&2
  "$ADB" shell dumpsys gfxinfo "$PKG" reset >/dev/null 2>&1 || true
  sleep "$SECONDS_PER_ROUND"

  RAW="$WORKDIR/round-${round}.txt"
  if ! "$ADB" exec-out dumpsys gfxinfo "$PKG" framestats > "$RAW" 2>/dev/null; then
    err "第 $round 轮抓取 framestats 失败"
    exit 4
  fi
  if ! grep -q -- '---PROFILEDATA---' "$RAW"; then
    err "第 $round 轮输出中没有 ---PROFILEDATA---，无法解析（系统可能不支持该命令）"
    exit 4
  fi

  FRAMES="$WORKDIR/round-${round}.frames"
  awk -F',' '
    /^---PROFILEDATA---/ { prof = 1; hdr = 0; next }
    prof && /^---/ { prof = 0; next }
    prof && !hdr {
      hdr = 1
      n = NF
      for (j = 1; j <= n; j++) {
        v = $j
        gsub(/^[ \t\r]+|[ \t\r]+$/, "", v)
        name[j] = toupper(v)
        gsub(/[^A-Z0-9]/, "", name[j])
        if (name[j] == "FLAGS") iflags = j
        else if (name[j] == "INTENDEDVSYNC") iiv = j
        else if (name[j] == "FRAMECOMPLETED") ifc = j
      }
      next
    }
    prof && hdr {
      if (iflags == "" || iiv == "" || ifc == "") next
      f = $iflags + 0
      a = $iiv + 0
      b = $ifc + 0
      if (f % 2 != 1) next
      if (a <= 0 || b <= 0) next
      ms = (b - a) / 1000000
      if (ms > 0 && ms < 5000) printf "%.3f\n", ms
    }
  ' "$RAW" > "$FRAMES"

  N="$(wc -l < "$FRAMES" | tr -d ' ')"
  if [ "${N:-0}" -eq 0 ]; then
    err "第 $round 轮没有完整帧（确认操作了页面，或把 --seconds 调长）"
    exit 4
  fi
  cat "$FRAMES" >> "$ALL_FRAMES"

  P50="$(percentile "$FRAMES" 50)"
  P90="$(percentile "$FRAMES" 90)"
  P95="$(percentile "$FRAMES" 95)"

  JANKY_HEADER="$(grep -m1 -oE 'Janky frames: [0-9]+ \([0-9.]+%\)' "$RAW" \
    | grep -oE '[0-9.]+%' | tr -d '%' || true)"
  if [ -n "$JANKY_HEADER" ]; then
    JANKY="$JANKY_HEADER"
    JANKY_SRC="dumpsys"
  else
    JANKY="$(awk -v t="$THRESHOLD" '
      { c++; if ($1 + 0 > t + 0) j++ }
      END { if (c > 0) printf "%.2f", j * 100 / c; else printf "NA" }
    ' "$FRAMES")"
    JANKY_SRC="computed"
  fi

  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
    "$round" "$N" "$P50" "$P90" "$P95" "$JANKY" "$JANKY_SRC" >> "$ROWS"
  round=$((round + 1))
done

ALL_N="$(wc -l < "$ALL_FRAMES" | tr -d ' ')"
ALL_P50="$(percentile "$ALL_FRAMES" 50)"
ALL_P90="$(percentile "$ALL_FRAMES" 90)"
ALL_P95="$(percentile "$ALL_FRAMES" 95)"
ALL_JANKY="$(awk -v t="$THRESHOLD" '
  { c++; if ($1 + 0 > t + 0) j++ }
  END { if (c > 0) printf "%.2f", j * 100 / c; else printf "NA" }
' "$ALL_FRAMES")"

if [ "$JSON" -eq 1 ]; then
  ROUNDS_JSON=""
  first=1
  while IFS=$'\t' read -r r n p50 p90 p95 j s; do
    if [ "$first" -eq 1 ]; then
      first=0
    else
      ROUNDS_JSON="${ROUNDS_JSON},"
    fi
    ROUNDS_JSON="${ROUNDS_JSON}{\"round\":${r},\"frames\":${n},\"p50_ms\":$(json_num_or_null "$p50"),\"p90_ms\":$(json_num_or_null "$p90"),\"p95_ms\":$(json_num_or_null "$p95"),\"janky_percent\":$(json_num_or_null "$j"),\"janky_source\":\"${s}\"}"
  done < "$ROWS"

  P95_OK="false"
  if awk -v p="$ALL_P95" -v t="$THRESHOLD" 'BEGIN { exit !(p + 0 <= t + 0) }'; then
    P95_OK="true"
  fi

  printf '{"package":"%s","device":{"serial":"%s","model":"%s","android":"%s","refresh_rate_hz":%s,"refresh_source":"%s"},"threshold_ms":%s,"rounds":[%s],"overall":{"frames":%s,"p50_ms":%s,"p90_ms":%s,"p95_ms":%s,"janky_percent":%s,"janky_source":"computed","p95_within_threshold":%s},"note":"frame_time=(FRAME_COMPLETED-INTENDED_VSYNC)/1e6 ms; incomplete frames excluded"}\n' \
    "$(json_escape "$PKG")" \
    "$(json_escape "$SERIAL")" \
    "$(json_escape "${MODEL:-未知型号}")" \
    "$(json_escape "${ANDROID_VER:-未知版本}")" \
    "$REFRESH" "$(json_escape "$REFRESH_SOURCE")" "$THRESHOLD" \
    "$ROUNDS_JSON" \
    "$ALL_N" "$ALL_P50" "$ALL_P90" "$ALL_P95" "$ALL_JANKY" "$P95_OK"
  exit 0
fi

printf '\n%-6s %7s %9s %9s %9s %9s %s\n' \
  "Round" "Frames" "P50(ms)" "P90(ms)" "P95(ms)" "Janky%" "Source"
while IFS=$'\t' read -r r n p50 p90 p95 j s; do
  printf '%-6s %7s %9s %9s %9s %9s %s\n' "$r" "$n" "$p50" "$p90" "$p95" "$j" "$s"
done < "$ROWS"
printf '%-6s %7s %9s %9s %9s %9s %s\n' \
  "All" "$ALL_N" "$ALL_P50" "$ALL_P90" "$ALL_P95" "$ALL_JANKY" "computed"

if awk -v p="$ALL_P95" -v t="$THRESHOLD" 'BEGIN { exit !(p + 0 <= t + 0) }'; then
  printf '\n单帧预算 %sms（%sHz）：P95 %sms，达标。\n' "$THRESHOLD" "$REFRESH" "$ALL_P95"
else
  printf '\n单帧预算 %sms（%sHz）：P95 %sms，超出预算，建议按 docs/perf-baseline.md §7 归因。\n' \
    "$THRESHOLD" "$REFRESH" "$ALL_P95"
fi
printf 'Janky%% 的 Source=dumpsys 表示取自 gfxinfo 头部统计；Source=computed 表示按单帧预算计算。\n'
printf '基线表模板与复测触发条件见 docs/perf-baseline.md。\n'
