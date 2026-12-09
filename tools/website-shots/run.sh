#!/bin/zsh
# Screenshots of the real app for catchlineapp.com, in zh / es / en.
#
#   tools/website-shots/run.sh [--no-build] [zh-Hans es en]
#
# Builds the Debug app, runs WebsiteShotsTests on its own iPhone 18 Pro
# simulator (9:41, full battery) with scripted speech and real recognition,
# and writes PNGs to /Volumes/zheli/devtools/website-shots/<lang>/.
# Look at them, then tools/website-shots/export.sh makes the 598 x 1300 JPEGs
# in website/static/shots/. Needs node_modules and .env (SONIOX_API_KEY) at
# the repo root. Costs about 1 minute of Soniox audio per language.
# Run it on 2.0.2 or later: from there the simulator reads nothing aloud.
#
# tools/store-shots/run.sh uses this with another phone: SHOTS_NAME,
# SHOTS_DEVICE, SHOTS_OUT.
set -eu
setopt pipefail

HERE=${0:A:h}
REPO=${HERE:h:h}
IOS=$REPO/ios
SELFTEST=$REPO/tools/selftest
DEVTOOLS=/Volumes/zheli/devtools
DERIVED=$DEVTOOLS/ios-derived-website-shots
OUT=${SHOTS_OUT:-$DEVTOOLS/website-shots}
CLIPS=$OUT/clips
PORT=5190       # Pro plan: the caption screens
FREE_PORT=5191  # free plan: the settings
NAME=${SHOTS_NAME:-CatchLine Website Shots}
DEVICE=${SHOTS_DEVICE:-iPhone-18-Pro}
RUNTIME=${SHOTS_RUNTIME:-com.apple.CoreSimulator.SimRuntime.iOS-27-0}

BUILD=1
[[ ${1:-} == --no-build ]] && { BUILD=0; shift; }
LANGS=($@); (( ${#LANGS} )) || LANGS=(zh-Hans es en)
mkdir -p $OUT/logs $CLIPS

python3 $SELFTEST/make_clips.py --spec $HERE/sentences.json --out $CLIPS

[[ -e $REPO/.env ]] || { echo "no .env at the repo root (the mock needs SONIOX_API_KEY)"; exit 2; }
MOCKS=()
cleanup() { (( ${#MOCKS} )) && kill $MOCKS 2>/dev/null; xcrun simctl shutdown "$NAME" 2>/dev/null; return 0; }
trap cleanup EXIT
start_mock() { # port plan seconds (the real allowances)
  local PORT=$1
  cd $REPO/web
  MOCK_PLAN=$2 MOCK_QUOTA_SECONDS=$3 $REPO/node_modules/.bin/vite --port $PORT --strictPort --host 127.0.0.1 >$OUT/logs/mock-$1.log 2>&1 &
  MOCKS+=($!)
  cd $REPO
  for _ in {1..40}; do curl -s -m 2 -o /dev/null -X POST http://127.0.0.1:$PORT/api/session/status && return 0; sleep 0.5; done
  echo "mock didn't start ($OUT/logs/mock-$1.log)"; exit 2
}

xcrun simctl list devices | grep -q "$NAME (" || \
  xcrun simctl create "$NAME" com.apple.CoreSimulator.SimDeviceType.$DEVICE $RUNTIME >/dev/null
UDID=$(xcrun simctl list devices | grep "$NAME (" | head -1 | grep -oE '[0-9A-F-]{36}')
xcrun simctl boot $UDID 2>/dev/null || true
xcrun simctl bootstatus $UDID -b >/dev/null
xcrun simctl ui $UDID appearance light

if (( BUILD )); then
  cd $IOS
  xcodegen generate --quiet
  xcodebuild build-for-testing -project Catchline.xcodeproj -scheme CatchlineSelfTest \
    -destination "id=$UDID" -derivedDataPath $DERIVED -quiet >$OUT/logs/build.log 2>&1 \
    || { grep -E "error:" $OUT/logs/build.log | sort -u | head; echo "build failed ($OUT/logs/build.log)"; exit 2; }
  cd $REPO
fi
xcrun simctl privacy $UDID grant microphone com.deskfox.catchline
xcrun simctl status_bar $UDID override --time 9:41 --batteryState discharging --batteryLevel 100 \
  --dataNetwork wifi --wifiBars 3 --cellularBars 4
SRC=$(ls -t $DERIVED/Build/Products/CatchlineSelfTest_*.xctestrun | head -1)

start_mock $PORT paid 144000
start_mock $FREE_PORT free 180

FAILED=0
for lang in $LANGS; do
  echo "▶ $lang"
  dir=$OUT/$lang
  rm -rf $dir; mkdir -p $dir/metrics
  run=${SRC:h}/website-$lang.xctestrun
  python3 $SELFTEST/xctestrun.py $SRC $run SELFTEST_DIR=$dir SELFTEST_CLIPS=$CLIPS \
    SELFTEST_MOCK=http://127.0.0.1:$PORT SELFTEST_MOCK_EMPTY=http://127.0.0.1:$FREE_PORT SELFTEST_LANG=$lang SELFTEST_VARIANT=web SELFTEST_WEBSITE=1
  xcodebuild test-without-building -xctestrun $run -destination "id=$UDID" \
    -only-testing:CatchlineUITests/WebsiteShotsTests -resultBundlePath $dir/result.xcresult >$dir/xcodebuild.log 2>&1 || FAILED=1
  grep -E "^Test Case .*(passed|failed|skipped) \(|error:" $dir/xcodebuild.log || true
  xcrun xcresulttool export attachments --path $dir/result.xcresult --output-path $dir/attachments >/dev/null
  python3 - $dir <<'EOF'
import json, pathlib, re, shutil, sys
d = pathlib.Path(sys.argv[1])
for test in json.load(open(d / 'attachments/manifest.json')):
    for a in test['attachments']:
        m = re.match(r'web__.*?__\d+-([a-z-]+)', a['suggestedHumanReadableName'])
        if m and a['exportedFileName'].endswith('.png'):
            shutil.copy(d / 'attachments' / a['exportedFileName'], d / f'{m.group(1)}.png')
            print(' ', d / f'{m.group(1)}.png')
EOF
done
exit $FAILED
