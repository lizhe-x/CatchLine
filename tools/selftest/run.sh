#!/bin/zsh
# CatchLine self-test: one command (docs/selftest/README.md).
#
#   tools/selftest/run.sh            quick run: iPhone 16 simulator, 中文 UI, every scenario (~10 min)
#   tools/selftest/run.sh --full     + screenshot gallery on iPhone SE, iPhone 18 Pro Max,
#                                    English UI, dark mode, a large Dynamic Type size
#   --only FaceToFaceTests[/testX]   run just these (repeatable)
#   --no-build                       reuse the last build-for-testing
#   --keep-mocks                     leave the mock servers running afterwards
#   --no-history                     don't append to docs/selftest/history.csv
#   --device <udid>                  phase 2: a real iPhone, real sound through the air
#                                    (run_device.sh; its own options follow)
#
# Writes /Volumes/zheli/devtools/selftest-reports/<version>-<build>-<timestamp>/
# (report.md, index.html, screenshots/, variants/) and appends one line to
# docs/selftest/history.csv. Exit code 0 = no unexpected failures.
set -u
setopt pipefail

MODE=quick; ONLY=(); BUILD=1; KEEP_MOCKS=0; HISTORY=1
[[ ${1:-} == --device ]] && { shift; exec ${0:A:h}/run_device.sh "$@"; }
while (( $# )); do
  case $1 in
    --quick) MODE=quick ;;
    --full) MODE=full ;;
    --only) ONLY+=("$2"); shift ;;
    --no-build) BUILD=0 ;;
    --keep-mocks) KEEP_MOCKS=1 ;;
    --no-history) HISTORY=0 ;;
    -h|--help) sed -n 2,18p $0; exit 0 ;;
    *) echo "unknown option $1"; exit 2 ;;
  esac
  shift
done

HERE=${0:A:h}
REPO=${HERE:h:h}
IOS=$REPO/ios
DEVTOOLS=/Volumes/zheli/devtools
DERIVED=$DEVTOOLS/ios-derived-selftest
CLIPS=$DEVTOOLS/selftest/clips
LOGS=$DEVTOOLS/selftest/logs
REPORTS=$DEVTOOLS/selftest-reports
RUNTIME=${SELFTEST_RUNTIME:-com.apple.CoreSimulator.SimRuntime.iOS-27-0}
MOCK_PORT=5180     # large quota: every scenario
EMPTY_PORT=5181    # quota already used up: the paywall scenario
BUNDLE=com.deskfox.catchline
STARTED=$(date +%s)
mkdir -p $LOGS $REPORTS

say_step() { print -P "%F{cyan}▶ $*%f"; }
die() { print -P "%F{red}✗ $*%f"; exit 2; }

# ---- speech clips -----------------------------------------------------------
if [[ ! -f $CLIPS/manifest.json || $HERE/sentences.json -nt $CLIPS/manifest.json ]]; then
  say_step "Making speech clips → $CLIPS"
  python3 $HERE/make_clips.py --out $CLIPS || die "make_clips.py failed"
fi

# ---- mock API (web/vite.config.ts) -------------------------------------------
STARTED_MOCKS=()
mock_quota() { curl -s -m 2 -X POST http://127.0.0.1:$1/api/session/status | python3 -c 'import json,sys; print(json.load(sys.stdin)["plan"]["remainingSeconds"])' 2>/dev/null; }
start_mock() { # port quota min_remaining max_remaining
  local port=$1 quota=$2 low=$3 high=$4 left
  left=$(mock_quota $port)
  if [[ -n $left ]] && (( left >= low && left <= high )); then return 0; fi
  if [[ -n $left ]]; then
    # Ours from an earlier run, with the wrong quota: restart it.
    pkill -f "vite --port $port " 2>/dev/null; sleep 1
  fi
  [[ -d $REPO/node_modules ]] || { say_step "npm ci"; (cd $REPO && npm ci --no-audit --no-fund >$LOGS/npm-ci.log 2>&1) || die "npm ci failed ($LOGS/npm-ci.log)"; }
  [[ -e $REPO/.env ]] || die "no .env at the repo root (the mock needs SONIOX_API_KEY)"
  say_step "Starting mock API on :$port (quota ${quota}s)"
  (cd $REPO/web && MOCK_QUOTA_SECONDS=$quota nohup npx vite --port $port --strictPort --host 127.0.0.1 >$LOGS/mock-$port.log 2>&1 &)
  for _ in {1..40}; do [[ -n $(mock_quota $port) ]] && break; sleep 0.5; done
  [[ -n $(mock_quota $port) ]] || die "mock on :$port didn't start ($LOGS/mock-$port.log)"
  STARTED_MOCKS+=($port)
}
start_mock $MOCK_PORT 100000 3600 1000000
start_mock $EMPTY_PORT 5 0 9
stop_mocks() { (( KEEP_MOCKS )) && return; for p in $STARTED_MOCKS; do pkill -f "vite --port $p " 2>/dev/null; done; }
trap stop_mocks EXIT

# ---- simulators (our own, named) ---------------------------------------------
sim() { # name devicetype → udid (created if missing, booted, microphone allowed)
  local name=$1 type=$2 udid
  udid=$(xcrun simctl list devices -j | python3 -c "
import json,sys
for rt, devs in json.load(sys.stdin)['devices'].items():
    for d in devs:
        if d['name'] == sys.argv[1] and d.get('isAvailable'): print(d['udid']); raise SystemExit" "$name")
  if [[ -z $udid ]]; then
    udid=$(xcrun simctl create "$name" $type $RUNTIME) || die "couldn't create simulator $name"
  fi
  xcrun simctl boot $udid 2>/dev/null
  xcrun simctl bootstatus $udid -b >/dev/null 2>&1
  xcrun simctl privacy $udid grant microphone $BUNDLE 2>/dev/null
  xcrun simctl status_bar $udid override --time 9:41 --batteryState charged --batteryLevel 100 2>/dev/null
  echo $udid
}
say_step "Simulators"
MAIN=$(sim "CatchLine Selftest" com.apple.CoreSimulator.SimDeviceType.iPhone-16)
DEVICES=("CatchLine Selftest (iPhone 16)")
if [[ $MODE == full ]]; then
  SE=$(sim "CatchLine Selftest SE" com.apple.CoreSimulator.SimDeviceType.iPhone-SE-3rd-generation)
  MAX=$(sim "CatchLine Selftest Max" com.apple.CoreSimulator.SimDeviceType.iPhone-18-Pro-Max)
  DEVICES+=("CatchLine Selftest SE (iPhone SE 3)" "CatchLine Selftest Max (iPhone 18 Pro Max)")
fi

# ---- build once -------------------------------------------------------------
if (( BUILD )); then
  say_step "build-for-testing (Debug) → $DERIVED"
  (cd $IOS && xcodegen generate --quiet) || die "xcodegen failed"
  (cd $IOS && xcodebuild build-for-testing -project Catchline.xcodeproj -scheme CatchlineSelfTest \
      -destination "id=$MAIN" -derivedDataPath $DERIVED -quiet >$LOGS/build.log 2>&1) \
    || { grep -E "error:" $LOGS/build.log | sort -u | head -20; die "build failed ($LOGS/build.log)"; }
fi
XCTESTRUN=$(ls -t $DERIVED/Build/Products/CatchlineSelfTest_*.xctestrun 2>/dev/null | head -1)
[[ -n $XCTESTRUN ]] || die "no .xctestrun in $DERIVED (run without --no-build)"

VERSION=$(grep -m1 'MARKETING_VERSION' $IOS/project.yml | sed -E 's/.*"(.*)".*/\1/')
BUILDNO=$(grep -m1 'CURRENT_PROJECT_VERSION' $IOS/project.yml | sed -E 's/.*"(.*)".*/\1/')
RUN=$VERSION-$BUILDNO-$(date +%Y%m%d-%H%M%S)
OUT=$REPORTS/$RUN
mkdir -p $OUT/variants

# ---- run ----------------------------------------------------------------------
FAILED_RUNS=0
run_variant() { # name udid lang gallery(0/1) [xcodebuild test selectors...]
  local name=$1 udid=$2 lang=$3 gallery=$4; shift 4
  local dir=$OUT/variants/$name
  mkdir -p $dir/metrics
  say_step "Tests: $name ($lang)"
  # Next to the original: its paths are relative to its own folder (__TESTROOT__).
  local xctestrun=${XCTESTRUN:h}/selftest-$name.xctestrun
  python3 $HERE/xctestrun.py $XCTESTRUN $xctestrun SELFTEST_DIR=$dir SELFTEST_CLIPS=$CLIPS \
    SELFTEST_MOCK=http://127.0.0.1:$MOCK_PORT SELFTEST_MOCK_EMPTY=http://127.0.0.1:$EMPTY_PORT \
    SELFTEST_LANG=$lang SELFTEST_VARIANT=$name SELFTEST_GALLERY=$gallery
  xcodebuild test-without-building -xctestrun $xctestrun -destination "id=$udid" \
      -resultBundlePath $dir/result.xcresult "$@" >$dir/xcodebuild.log 2>&1 || FAILED_RUNS=$((FAILED_RUNS + 1))
  grep -q "^Test Case " $dir/xcodebuild.log || { grep -E "error" $dir/xcodebuild.log | head -5; die "no tests ran on $name ($dir/xcodebuild.log)"; }
  grep -E "^Test Case .*(passed|failed) \(" $dir/xcodebuild.log | sed -E 's/^Test Case .-\[CatchlineUITests\.//; s/\]. / /'
}

if (( ${#ONLY} )); then
  SELECT=(); for t in $ONLY; do SELECT+=(-only-testing:CatchlineUITests/$t); done
else
  SELECT=(-skip-testing:CatchlineUITests/GalleryTests -skip-testing:CatchlineUITests/DeviceTests)
fi
run_variant main $MAIN zh-Hans 0 $SELECT

if [[ $MODE == full ]]; then
  G=(-only-testing:CatchlineUITests/GalleryTests)
  run_variant se $SE zh-Hans 1 $G
  run_variant max $MAX zh-Hans 1 $G
  run_variant english $MAIN en 1 $G
  xcrun simctl ui $MAIN appearance dark
  run_variant dark $MAIN zh-Hans 1 $G
  xcrun simctl ui $MAIN appearance light
  xcrun simctl ui $MAIN content_size accessibility-large
  run_variant largetext $MAIN zh-Hans 1 $G
  xcrun simctl ui $MAIN content_size large
fi

# ---- report -------------------------------------------------------------------
COMMIT=$(git -C $REPO rev-parse --short HEAD)
BRANCH=$(git -C $REPO rev-parse --abbrev-ref HEAD)
DIRTY=$([[ -n $(git -C $REPO status --porcelain -- ios tools) ]] && echo true || echo false)
MINUTES=$(( ($(date +%s) - STARTED + 30) / 60 ))
python3 - $OUT/run.json <<EOF
import json, sys
json.dump({"run": "$RUN", "version": "$VERSION", "build": "$BUILDNO", "commit": "$COMMIT", "branch": "$BRANCH",
           "dirty": "$DIRTY" == "true", "mode": "$MODE", "minutes": $MINUTES,
           "devices": [d for d in """${(j:|:)DEVICES}""".split("|")]}, open(sys.argv[1], "w"), indent=2)
EOF
say_step "Report"
HIST_ARGS=(); (( HISTORY )) || HIST_ARGS=(--no-history)
(( ${#ONLY} )) && HIST_ARGS=(--no-history)  # partial runs don't go into the history
python3 $HERE/report.py $OUT $HIST_ARGS
STATUS=$?
echo "Report: $OUT/report.md"
echo "Gallery: $OUT/index.html"
exit $STATUS
