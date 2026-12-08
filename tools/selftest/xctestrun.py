#!/usr/bin/env python3
"""Copies the .xctestrun that build-for-testing made, ready for one self-test run.

- Passes the self-test settings (KEY=VALUE arguments) to the UI test runner.
- Turns off Xcode's Thread Performance Checker (libRPAC) in the app under
  test: while it's on, every main-thread wait it notices costs seconds of
  backtrace symbolication, which made a ~0.1 s stall measure as 5–7 s.
  The app then runs like a normal Debug launch, and the hang watchdog
  measures the app, not the checker.
- Screenshots instead of a screen recording (less disk, less CPU).

Usage: xctestrun.py SRC DST KEY=VALUE...
"""
import plistlib
import sys

src, dst, *pairs = sys.argv[1:]
with open(src, "rb") as f:
    plist = plistlib.load(f)

for name, target in plist.items():
    if name.startswith("__") or not isinstance(target, dict):
        continue
    target["UITargetAppPerformanceAntipatternCheckerEnabled"] = False
    target["PreferredScreenCaptureFormat"] = "screenshots"
    env = target.setdefault("EnvironmentVariables", {})
    if "libRPAC" in env.get("DYLD_INSERT_LIBRARIES", ""):
        del env["DYLD_INSERT_LIBRARIES"]
    for key in [k for k in env if k.startswith("PERFC_")]:
        del env[key]
    testing = target.setdefault("TestingEnvironmentVariables", {})
    for pair in pairs:
        key, _, value = pair.partition("=")
        testing[key] = value

with open(dst, "wb") as f:
    plistlib.dump(plist, f)
