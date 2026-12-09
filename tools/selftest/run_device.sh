#!/bin/zsh
# CatchLine self-test, phase 2: a real iPhone, real sound through the air
# (docs/selftest/README.md, “第二阶段：真机”). Started by `run.sh --device <udid>`.
#
#   tools/selftest/run.sh --device <udid> --room-is-free   the device suite (~8 min)
#   --room-is-free            required: the owner said, just now, that it may make noise.
#                             It plays speech out loud for ~4 min, and the phone hears
#                             whatever is said in the room.
#   --only Class[/test]       run just these (repeatable; no history line)
#   --no-build                reuse the last device build
#   --no-history              don't append to docs/selftest/history.csv
#   --speaker "Mac mini Speakers"   the Mac output device the clips play from
#   --volume 0.5              that device's volume during the run if it's muted or
#                             below 0.3 (restored afterwards)
#
# The iPhone lies next to the Mac's speaker (see the report for the distance
# assumed), unlocked, on the same Wi-Fi as the Mac, connected by USB.
# Writes /Volumes/zheli/devtools/selftest-reports/<version>-<build>-device-<time>/
# and one history.csv line with mode "device". Exit code 0 = no unexpected failures.
set -u
setopt pipefail

UDID=${1:-}
[[ -n $UDID && $UDID != -* ]] || { sed -n 2,20p $0; exit 2; }
shift
ONLY=(); BUILD=1; HISTORY=1; SPEAKER="Mac mini Speakers"; VOLUME=0.5; ROOM_IS_FREE=0
while (( $# )); do
  case $1 in
    --only) ONLY+=("$2"); shift ;;
    --room-is-free) ROOM_IS_FREE=1 ;;
    --no-build) BUILD=0 ;;
    --no-history) HISTORY=0 ;;
    --speaker) SPEAKER=$2; shift ;;
    --volume) VOLUME=$2; shift ;;
    -h|--help) sed -n 2,20p $0; exit 0 ;;
    *) echo "unknown option $1"; exit 2 ;;
  esac
  shift
done

HERE=${0:A:h}
REPO=${HERE:h:h}
IOS=$REPO/ios
DEVTOOLS=/Volumes/zheli/devtools
DERIVED=$DEVTOOLS/ios-derived-selftest-device
CLIPS=$DEVTOOLS/selftest/clips
DEVICE_CLIPS=$DEVTOOLS/selftest/device-clips   # the calibration click (made here)
LOGS=$DEVTOOLS/selftest/logs-device
REPORTS=$DEVTOOLS/selftest-reports
SPEAKER_BIN=$DEVTOOLS/selftest/bin/selftest-speaker
HUB_PORT=5190      # the hub, on the Mac's LAN address (the phone reaches it over Wi-Fi)
MOCK_PORT=5192     # the mock API, loopback only (the hub forwards to it)
READER_PORT=5199   # on the phone: the app's loopback reader for the test runner
BUNDLE=com.deskfox.catchline
STARTED=$(date +%s)
mkdir -p $LOGS $REPORTS ${SPEAKER_BIN:h}

say_step() { print -P "%F{cyan}▶ $*%f"; }
die() { print -P "%F{red}✗ $*%f"; exit 2; }
load() { uptime | sed -E 's/.*load averages?: //'; }
LOAD_START=$(load)

# 2026-12-09: a run played into someone's meeting, and their words were recognized and logged.
(( ROOM_IS_FREE )) || die "this plays speech out loud for ~4 min, and the phone hears the room: ask the owner, then add --room-is-free"

# ---- the phone -----------------------------------------------------------------
say_step "iPhone $UDID"
LINE=$(xcrun devicectl list devices 2>/dev/null | grep -F $UDID)
[[ -n $LINE ]] || die "no device $UDID (xcrun devicectl list devices)"
[[ $LINE == *" connected "* || $LINE == *"available (paired)"* ]] || die "the iPhone isn't connected: $LINE"
LOCK=$(xcrun devicectl device info lockState --device $UDID 2>&1)
[[ $LOCK == *"passcodeRequired: false"* ]] || die "unlock the iPhone (devicectl: $(echo $LOCK | tail -2 | tr '\n' ' '))"
DETAILS=$(xcrun devicectl device info details --device $UDID 2>/dev/null)
MODEL=$(echo $DETAILS | sed -nE 's/.*Marketing Name: (.*)/\1/p' | head -1)
IOSVER=$(echo $DETAILS | sed -nE 's/.*OS Version: (.*)/\1/p' | head -1)
[[ $DETAILS == *"Developer Mode Status: Enabled"* ]] || die "Developer Mode is off on the iPhone (Settings → Privacy & Security)"

# ---- the Mac's addresses the phone can reach --------------------------------------
# Its Wi-Fi/LAN address, and if it shares its connection over USB (Internet
# Sharing: a bridge interface the phone's USB link is a member of), that one too:
# on a China-region iPhone the app's Wi-Fi can be off ("无线数据"), the wired path not.
private_ip() { [[ $1 == 192.168.* || $1 == 10.* || $1 == 172.1[6-9].* || $1 == 172.2?.* || $1 == 172.3[01].* ]]; }
IFACE=$(route -n get default 2>/dev/null | awk '/interface:/{print $2}')
MAC_IP=$(ipconfig getifaddr $IFACE 2>/dev/null)
ADDRESSES=()
private_ip "$MAC_IP" && ADDRESSES+=($MAC_IP)
for i in $(ifconfig -l); do
  [[ $i == bridge* ]] || continue
  a=$(ifconfig $i 2>/dev/null | awk '/inet /{print $2; exit}')
  [[ -n $a ]] && private_ip $a && ADDRESSES+=($a)
done
(( ${#ADDRESSES} )) || die "the Mac has no private LAN address for the hub ($IFACE: $MAC_IP)"
TOKEN=$(python3 -c 'import secrets; print(secrets.token_urlsafe(18))')
HUB=http://${(j:,:)${ADDRESSES/%/:$HUB_PORT}}/$TOKEN      # http://a:p,b:p/<token>
HUB_CHECK=http://${ADDRESSES[1]}:$HUB_PORT/$TOKEN

# ---- clips, speaker -----------------------------------------------------------------
if [[ ! -f $CLIPS/manifest.json || $HERE/sentences.json -nt $CLIPS/manifest.json ]]; then
  say_step "Making speech clips → $CLIPS"
  python3 $HERE/make_clips.py --out $CLIPS || die "make_clips.py failed"
fi
# A sharp click (0.3 s silence, 60 ms 1 kHz tone, 0.3 s silence) for DeviceTests.testClockCalibration.
if [[ ! -f $DEVICE_CLIPS/manifest.json ]]; then
  mkdir -p $DEVICE_CLIPS
  python3 - $DEVICE_CLIPS <<'PY' || die "couldn't make the calibration click"
import json, math, os, struct, sys, wave
out, rate = sys.argv[1], 16000
tone = [int(0.7 * 32767 * math.sin(2 * math.pi * 1000 * i / rate)) for i in range(int(0.06 * rate))]
samples = [0] * int(0.3 * rate) + tone + [0] * int(0.3 * rate)
path = os.path.join(out, "click.wav")
with wave.open(path, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
    w.writeframes(struct.pack("<%dh" % len(samples), *samples))
json.dump({"click": {"file": path, "lang": None, "text": "", "duration_ms": len(samples) * 1000 // rate,
                     "onset_ms": 300, "end_ms": 360}}, open(os.path.join(out, "manifest.json"), "w"), indent=2)
PY
fi
if [[ ! -x $SPEAKER_BIN || $HERE/speaker.swift -nt $SPEAKER_BIN ]]; then
  say_step "Building the speaker tool"
  swiftc -O -swift-version 5 $HERE/speaker.swift -o $SPEAKER_BIN >$LOGS/speaker-build.log 2>&1 || die "speaker build failed ($LOGS/speaker-build.log)"
fi

nobody_in_a_call() {
  local apps
  apps=$($SPEAKER_BIN capturing) || die "can't tell whether an app on this Mac uses a microphone ($SPEAKER_BIN capturing failed); nothing was played"
  [[ -z $apps ]] || die "someone may be in a call on this Mac (using the microphone: ${apps//$'\n'/, }); nothing was played"
}
nobody_in_a_call

VERSION=$(grep -m1 'MARKETING_VERSION' $IOS/project.yml | sed -E 's/.*"(.*)".*/\1/')
BUILDNO=$(grep -m1 'CURRENT_PROJECT_VERSION' $IOS/project.yml | sed -E 's/.*"(.*)".*/\1/')
RUN=$VERSION-$BUILDNO-device-$(date +%Y%m%d-%H%M%S)
OUT=$REPORTS/$RUN
VDIR=$OUT/variants/device
mkdir -p $VDIR/metrics $VDIR/hub

# ---- sound: the Mac's speaker, not too quiet; put back afterwards --------------------
# (turned up only once the room is known to be quiet, see turn_up)
OSA_VOLUME=$(osascript -e 'output volume of (get volume settings)' 2>/dev/null)
OSA_MUTED=$(osascript -e 'output muted of (get volume settings)' 2>/dev/null)
read DEV_VOLUME DEV_MUTED <<< "$($SPEAKER_BIN volume $SPEAKER 2>/dev/null)"
[[ -n ${DEV_VOLUME:-} ]] || die "no output device “$SPEAKER” ($SPEAKER_BIN devices)"
RESTORE_VOLUME=0; SET_VOLUME=""; PLAY_VOLUME=""
turn_up() {
  if [[ $DEV_MUTED == 1 ]] || python3 -c "import sys; sys.exit(0 if float('$DEV_VOLUME') < 0.3 else 1)" 2>/dev/null; then
    say_step "“$SPEAKER” volume $DEV_VOLUME, muted $DEV_MUTED → $VOLUME for the run"
    $SPEAKER_BIN volume $SPEAKER $VOLUME 0 >/dev/null
    RESTORE_VOLUME=1
  fi
  SET_VOLUME=$($SPEAKER_BIN volume $SPEAKER)   # what it reads as now, to see later whether someone changed it
  PLAY_VOLUME=${SET_VOLUME%% *}
}

# ---- mock (loopback) + hub (LAN) --------------------------------------------------------
PIDS=()
cleanup() {
  for pid in $PIDS; do kill $pid 2>/dev/null; done
  pkill -f "vite.js --port $MOCK_PORT " 2>/dev/null
  # Put the volume back, unless someone changed it meanwhile: then it's theirs.
  if (( RESTORE_VOLUME )) && [[ $($SPEAKER_BIN volume $SPEAKER 2>/dev/null) == $SET_VOLUME ]]; then
    $SPEAKER_BIN volume $SPEAKER $DEV_VOLUME $DEV_MUTED >/dev/null 2>&1
  fi
}
trap cleanup EXIT INT TERM

VITE=$REPO/node_modules/vite/bin/vite.js
[[ -f $VITE ]] || VITE=${REPO%%/.claude/worktrees/*}/node_modules/vite/bin/vite.js  # a worktree: the main checkout's
[[ -f $VITE ]] || die "no vite (npm ci at the repo root)"
[[ -e $REPO/.env ]] || die "no .env at the repo root (the mock needs SONIOX_API_KEY)"
pkill -f "vite.js --port $MOCK_PORT " 2>/dev/null
say_step "Mock API on 127.0.0.1:$MOCK_PORT, hub on ${(j:, :)ADDRESSES} :$HUB_PORT"
(cd $REPO/web && MOCK_QUOTA_SECONDS=100000 exec node $VITE --port $MOCK_PORT --strictPort --host 127.0.0.1 >$LOGS/mock-$MOCK_PORT.log 2>&1) &
PIDS+=($!)
for _ in {1..40}; do curl -s -m 2 -X POST http://127.0.0.1:$MOCK_PORT/api/session/status | grep -q remainingSeconds && break; sleep 0.5; done
curl -s -m 2 -X POST http://127.0.0.1:$MOCK_PORT/api/session/status | grep -q remainingSeconds || die "mock didn't start ($LOGS/mock-$MOCK_PORT.log)"
python3 $HERE/device_hub.py --bind ${(j:,:)ADDRESSES} --port $HUB_PORT --token $TOKEN --mock http://127.0.0.1:$MOCK_PORT \
  --clips $CLIPS,$DEVICE_CLIPS --out $VDIR/hub --speaker $SPEAKER_BIN --device $SPEAKER >$LOGS/hub.log 2>&1 &
PIDS+=($!)
for _ in {1..20}; do curl -s -m 1 $HUB_CHECK/clock | grep -q mac && break; sleep 0.5; done
curl -s -m 1 $HUB_CHECK/clock | grep -q mac || die "hub didn't start ($LOGS/hub.log)"

# ---- build ------------------------------------------------------------------------------
if (( BUILD )); then
  say_step "build-for-testing (Debug, iPhone) → $DERIVED"
  (cd $IOS && xcodegen generate --quiet) || die "xcodegen failed"
  (cd $IOS && xcodebuild build-for-testing -project Catchline.xcodeproj -scheme CatchlineSelfTest \
      -destination "id=$UDID" -derivedDataPath $DERIVED -allowProvisioningUpdates -quiet >$LOGS/build.log 2>&1) \
    || { grep -E "error:" $LOGS/build.log | sort -u | head -20; die "build failed ($LOGS/build.log)"; }
fi
XCTESTRUN=$(ls -t $DERIVED/Build/Products/CatchlineSelfTest_iphoneos*.xctestrun 2>/dev/null | head -1)
[[ -n $XCTESTRUN ]] || die "no device .xctestrun in $DERIVED (run without --no-build)"
DEVRUN=${XCTESTRUN:h}/selftest-device.xctestrun
# SELFTEST_HUB without "http://": on the iPhone a value's "//" arrives as "/".
python3 $HERE/xctestrun.py $XCTESTRUN $DEVRUN SELFTEST_DEVICE=1 SELFTEST_HUB=${HUB#http://} SELFTEST_RUN=$RUN \
  SELFTEST_READER_PORT=$READER_PORT SELFTEST_LANG=zh-Hans SELFTEST_VARIANT=device \
  "SELFTEST_MANIFEST=$(python3 -c 'import json,sys; m = {}; [m.update(json.load(open(p))) for p in sys.argv[1:]]; print(json.dumps(m))' $CLIPS/manifest.json $DEVICE_CLIPS/manifest.json)"

# ---- run ----------------------------------------------------------------------------------
FAILED_RUNS=0
run_tests() { # name selectors...
  local name=$1; shift
  say_step "Tests on $MODEL: $name"
  xcodebuild test-without-building -xctestrun $DEVRUN -destination "id=$UDID" \
      -resultBundlePath $VDIR/$name.xcresult "$@" >$VDIR/$name.log 2>&1 || FAILED_RUNS=$((FAILED_RUNS + 1))
  grep -q "^Test Case " $VDIR/$name.log || { grep -E "error|Error" $VDIR/$name.log | head -8; die "no tests ran ($VDIR/$name.log)"; }
  grep -E "^Test Case .*(passed|failed|skipped) \(" $VDIR/$name.log | sed -E 's/^Test Case .-\[CatchlineUITests\.//; s/\]. / /'
}
# People's words don't stay in a test report: this run's logs go, here and on the phone.
discard_run() {
  rm -rf $OUT $LOGS/pull-$RUN
  local empty=$(mktemp -d)
  echo "thrown away: someone was talking in the room" >$empty/note.txt
  if xcrun devicectl device copy to --device $UDID --domain-type appDataContainer --domain-identifier $BUNDLE \
       --source $empty --destination Documents/SelfTest/$RUN --remove-existing-content true >/dev/null 2>&1; then
    DISCARDED="this run's logs are deleted (Mac and iPhone)"
  else
    DISCARDED="this run's logs are deleted on the Mac, but NOT on the iPhone (the app's Documents/SelfTest/$RUN)"
  fi
  rm -rf $empty
}
# The room, measured by the phone before anything is played. Anything but a
# clear "quiet" stops the run.
ROOM=unknown
check_room() { # name
  run_tests $1 -only-testing:CatchlineUITests/DeviceTests/testRoomIsQuiet
  if grep -qE "testRoomIsQuiet\]' failed" $VDIR/$1.log; then
    local loud=$(grep -oE '"loud_ms": [0-9]+' $VDIR/$1.log | head -1 | grep -oE '[0-9]+$')
    discard_run
    die "the room isn't quiet (${loud:-?} ms of sound in 7 s): someone may be talking; nothing was played; $DISCARDED"
  fi
  grep -qE "testRoomIsQuiet\]' passed" $VDIR/$1.log && ROOM=quiet
}
ready_to_play() {
  [[ $ROOM == quiet ]] || die "couldn't tell whether the room is quiet (the phone's room check didn't pass); nothing was played"
  nobody_in_a_call # again: building takes minutes
  turn_up
}
throw_away_if_someone_talked() {
  # The marker, or the reason the later scenarios give for being skipped.
  grep -qE "SOMEONE ELSE IS TALKING|someone is talking in the room" $VDIR/*.log || return 0
  grep -hoE "SOMEONE ELSE IS TALKING: [0-9]+ characters.*" $VDIR/*.log | sort -u # counts only, no words
  discard_run
  die "someone was talking in the room: stopped, and $DISCARDED"
}
check_room room
if (( ${#ONLY} )); then
  SELECT=(); for t in $ONLY; do SELECT+=(-only-testing:CatchlineUITests/$t); done
  ready_to_play
  run_tests only $SELECT
  throw_away_if_someone_talked
else
  # First use first: it answers the real microphone prompt (the rest need the microphone).
  run_tests first-use -only-testing:CatchlineUITests/FirstUseTests/testFirstUse
  [[ $ROOM == quiet ]] || check_room room-again # no permission before the first use
  ready_to_play
  run_tests suite \
    -only-testing:CatchlineUITests/CaptionsTests/testSpanishIntoChinese \
    -only-testing:CatchlineUITests/CaptionsTests/testLecture \
    -only-testing:CatchlineUITests/FaceToFaceTests/testHoldSpeakRelease \
    -only-testing:CatchlineUITests/FaceToFaceTests/testTapListensAndTheirReplyAndSlideOff \
    -only-testing:CatchlineUITests/DeviceTests/testClockCalibration \
    -only-testing:CatchlineUITests/DeviceTests/testColdPressFirstWord \
    -only-testing:CatchlineUITests/DeviceTests/testOwnVoiceIsNotCaptioned \
    -only-testing:CatchlineUITests/DeviceTests/testOpeningTheAppLeavesMusicAlone
  throw_away_if_someone_talked
fi

# ---- the app's own logs (the record; the hub's copy is a fallback) -----------------------------
say_step "Copying the app's logs from the iPhone"
PULL=$LOGS/pull-$RUN
rm -rf $PULL
if xcrun devicectl device copy from --device $UDID --domain-type appDataContainer --domain-identifier $BUNDLE \
     --source Documents/SelfTest/$RUN --destination $PULL >$LOGS/pull.log 2>&1 && ls $PULL/*.jsonl >/dev/null 2>&1; then
  cp $PULL/*.jsonl $VDIR/metrics/
else
  print -P "%F{yellow}couldn't copy the app's logs ($LOGS/pull.log): using the hub's live copy%f"
  for f in $VDIR/hub/*.jsonl(N); do [[ ${f:t} == hub.jsonl ]] || cp $f $VDIR/metrics/; done
fi

cleanup
trap - EXIT INT TERM
LOAD_END=$(load)

# ---- report ---------------------------------------------------------------------------------
COMMIT=$(git -C $REPO rev-parse --short HEAD)
BRANCH=$(git -C $REPO rev-parse --abbrev-ref HEAD)
DIRTY=$([[ -n $(git -C $REPO status --porcelain -- ios tools) ]] && echo true || echo false)
MINUTES=$(( ($(date +%s) - STARTED + 30) / 60 ))
python3 - $OUT/run.json <<EOF
import json, sys
json.dump({"run": "$RUN", "version": "$VERSION", "build": "$BUILDNO", "commit": "$COMMIT", "branch": "$BRANCH",
           "dirty": "$DIRTY" == "true", "mode": "device", "minutes": $MINUTES,
           "devices": ["$MODEL (iOS $IOSVER, $UDID)"],
           "device": {"model": "$MODEL", "ios": "$IOSVER", "udid": "$UDID"},
           "sound": {"speaker": "$SPEAKER", "volume_during_run": "$PLAY_VOLUME", "volume_before": "$DEV_VOLUME",
                     "muted_before": "$DEV_MUTED", "restored": bool($RESTORE_VOLUME),
                     "system_output_volume": "$OSA_VOLUME", "system_output_muted": "$OSA_MUTED",
                     "distance": "phone lying on the desk within ~0.5 m of the Mac mini, USB-connected (assumed, not measured)"},
           "network": {"mac": "$MAC_IP", "interface": "$IFACE", "hub_addresses": "${(j:,:)ADDRESSES}", "hub_port": $HUB_PORT},
           "mac_load": {"start": "$LOAD_START", "end": "$LOAD_END"}}, open(sys.argv[1], "w"), indent=2)
EOF
say_step "Report"
HIST_ARGS=(); (( HISTORY )) || HIST_ARGS=(--no-history)
(( ${#ONLY} )) && HIST_ARGS=(--no-history)
# The newest finished simulator run (quick or full) to put next to the iPhone's numbers.
SIM=$(python3 - $REPORTS <<'PY'
import json, os, sys
runs = []
for name in os.listdir(sys.argv[1]):
    d = os.path.join(sys.argv[1], name)
    try:
        info = json.load(open(os.path.join(d, "run.json")))
    except (OSError, ValueError):
        continue
    try:
        summary = json.load(open(os.path.join(d, "summary.json")))["summary"]
    except (OSError, ValueError, KeyError):
        continue
    # A whole run (not an --only one): it has the speech timings.
    if info.get("mode") in ("quick", "full") and summary.get("onset_to_first_caption_ms") is not None:
        runs.append((os.path.getmtime(os.path.join(d, "summary.json")), d))
print(max(runs)[1] if runs else "")
PY
)
[[ -n $SIM ]] && HIST_ARGS+=(--simulator $SIM)
python3 $HERE/report.py $OUT $HIST_ARGS
STATUS=$?
echo "Mac load: start $LOAD_START · end $LOAD_END"
echo "Report: $OUT/report.md"
echo "Gallery: $OUT/index.html"
exit $STATUS
