#!/usr/bin/env python3
"""Write the App Store listings in docs/app-store/listings/<locale>.json into App Store Connect.

Usage:
  python3 tools/asc_listings.py --check                 # offline: check limits, regenerate the .md files
  python3 tools/asc_listings.py VERSION_ID              # dry run: print what would change (default)
  python3 tools/asc_listings.py VERSION_ID --apply      # really write
  python3 tools/asc_listings.py VERSION_ID --locales ja,ko [--apply] [--brief]

VERSION_ID is an appStoreVersion id in an editable state (for example a new version in
PREPARE_FOR_SUBMISSION). Find it with:
  ~/.appstoreconnect/asc "/v1/apps/6821463028/appStoreVersions?limit=5"

What it writes:
  - App-level (appInfoLocalizations, on the app info that belongs to the editable version):
    name, subtitle, privacyPolicyUrl (copied from en-US when the JSON doesn't give one).
  - Version-level (appStoreVersionLocalizations): description, keywords, promotionalText,
    supportUrl and marketingUrl (copied from the version's en-US when the JSON doesn't give
    them), and whatsNew only when the JSON has a non-empty "whatsNew".
Missing localizations are created (POST); existing ones are updated (PATCH) only for fields
that differ. Fields "status", "reviewNotes" and "locale" are never uploaded.

All requests go through the existing helper ~/.appstoreconnect/asc (override with ASC_CLI),
so no key material lives in this repo. Without --apply only GET requests are made.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LISTINGS = ROOT / "docs" / "app-store" / "listings"
ASC = os.environ.get("ASC_CLI", os.path.expanduser("~/.appstoreconnect/asc"))

# Apple limits. Name, subtitle, promotional text and description count characters;
# keywords count bytes (UTF-8), which is why CJK keywords get only ~33 characters.
LIMITS = {"name": 30, "subtitle": 30, "promotionalText": 170, "description": 4000, "whatsNew": 4000}
KEYWORD_BYTES = 100
APP_INFO_FIELDS = ["name", "subtitle", "privacyPolicyUrl"]
VERSION_FIELDS = ["description", "keywords", "promotionalText", "supportUrl", "marketingUrl", "whatsNew"]
EDITABLE_VERSION_STATES = {"PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED",
                           "METADATA_REJECTED", "INVALID_BINARY"}
EDITABLE_APP_INFO_STATES = {"PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED"}
FIELD_LABELS = {"name": "名字", "subtitle": "副标题", "keywords": "关键词",
                "promotionalText": "宣传文本", "description": "介绍", "whatsNew": "新内容"}


# ---------- offline checks ----------

def load_listings(locales=None):
    files = sorted(p for p in LISTINGS.glob("*.json"))
    out = {}
    for p in files:
        data = json.loads(p.read_text(encoding="utf-8"))
        loc = data.get("locale")
        if loc != p.stem:
            sys.exit(f"{p.name}: locale field {loc!r} doesn't match the file name")
        if locales and loc not in locales:
            continue
        out[loc] = data
    if locales:
        missing = set(locales) - set(out)
        if missing:
            sys.exit(f"no listing file for: {', '.join(sorted(missing))}")
    return out


def words(text):
    import re
    return {w for w in re.split(r"[\s:：·・,、&\-–—()（）!?¿¡.。]+", text.lower()) if w}


def check(loc, d):
    """Return a list of problems (empty if fine)."""
    errs = []
    for f in ("name", "subtitle", "keywords", "promotionalText", "description"):
        if not d.get(f):
            errs.append(f"{f} is empty")
    for f, lim in LIMITS.items():
        v = d.get(f) or ""
        if len(v) > lim:
            errs.append(f"{f} has {len(v)} characters (limit {lim})")
    if "CatchLine" not in d.get("name", ""):
        errs.append("name must keep 'CatchLine'")
    kw = d.get("keywords", "")
    if len(kw.encode("utf-8")) > KEYWORD_BYTES:
        errs.append(f"keywords are {len(kw.encode('utf-8'))} bytes (limit {KEYWORD_BYTES})")
    items = [k.strip() for k in kw.split(",")]
    if any(k != k.strip() or not k for k in kw.split(",")):
        errs.append("keywords: no spaces around commas, no empty items")
    lowered = [k.lower() for k in items]
    if len(set(lowered)) != len(lowered):
        errs.append("keywords repeat an item")
    taken = words(d.get("name", "")) | words(d.get("subtitle", "")) | {"catchline"}
    dup = [k for k in items if k.lower() in taken]
    if dup:
        errs.append(f"keywords repeat words already in name/subtitle: {', '.join(dup)}")
    if not d.get("status"):
        errs.append("status (review note) missing")
    return errs


def stats(d):
    kw = d.get("keywords", "")
    return {"name": len(d.get("name", "")), "subtitle": len(d.get("subtitle", "")),
            "keywords_bytes": len(kw.encode("utf-8")),
            "promotionalText": len(d.get("promotionalText", "")),
            "description": len(d.get("description", ""))}


def render_md(loc, d):
    s = stats(d)
    lines = [
        f"# App Store 商店文案：{loc}",
        "",
        f"> **{d.get('status', '')}**。机器可读的版本是同目录的 `{loc}.json`，上传脚本读的是它；"
        f"这份 .md 由 `python3 tools/asc_listings.py --check` 从 JSON 生成，改文案请改 JSON 再重新生成。",
        "",
        "| 字段 | 内容 | 长度 / 上限 |",
        "|---|---|---|",
        f"| 名字 | {d['name']} | {s['name']} / 30 字符 |",
        f"| 副标题 | {d['subtitle']} | {s['subtitle']} / 30 字符 |",
        f"| 关键词 | `{d['keywords']}` | {s['keywords_bytes']} / 100 字节 |",
        f"| 宣传文本 | {d['promotionalText']} | {s['promotionalText']} / 170 字符 |",
        f"| 介绍 | 见下文 | {s['description']} / 4000 字符 |",
        "",
    ]
    if d.get("reviewNotes"):
        lines += ["## 请母语者重点核对", ""] + [f"- {n}" for n in d["reviewNotes"]] + [""]
    lines += ["## 介绍", "", "```text", d["description"], "```", ""]
    return "\n".join(lines)


def run_check(listings):
    bad = False
    print(f"{'locale':7} {'name':>4} {'sub':>4} {'kwB':>4} {'promo':>5} {'desc':>5}")
    for loc, d in listings.items():
        s = stats(d)
        print(f"{loc:7} {s['name']:>4} {s['subtitle']:>4} {s['keywords_bytes']:>4} "
              f"{s['promotionalText']:>5} {s['description']:>5}")
        for e in check(loc, d):
            bad = True
            print(f"  ERROR {loc}: {e}")
        (LISTINGS / f"{loc}.md").write_text(render_md(loc, d), encoding="utf-8")
    print("md files regenerated." if not bad else "fix the errors above.")
    return not bad


# ---------- App Store Connect ----------

def asc(path, method="GET", body=None):
    args = [ASC, path, method] + ([json.dumps(body, ensure_ascii=False)] if body is not None else [])
    p = subprocess.run(args, capture_output=True, text=True)
    out = p.stdout.split("\n", 1)
    try:
        status = int(out[0].strip())
    except ValueError:
        sys.exit(f"unexpected output from {ASC}: {p.stdout[:300]} {p.stderr[-300:]}")
    data = json.loads(out[1]) if len(out) > 1 and out[1].strip() else {}
    return status, data


def get_ok(path):
    status, data = asc(path)
    if status != 200:
        sys.exit(f"GET {path} -> {status}: {json.dumps(data, ensure_ascii=False)[:500]}")
    return data


BRIEF = False


def short(v, n=70):
    """Full value (multi-line indented) by default; one truncated line with --brief."""
    if v is None:
        return "∅"
    if not BRIEF:
        return v.replace("\n", "\n        ") if "\n" in v else v
    v = v.replace("\n", "⏎")
    return v if len(v) <= n else v[:n] + f"…({len(v)} chars)"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("version_id", nargs="?", help="editable appStoreVersion id")
    ap.add_argument("--apply", action="store_true", help="really write (default is a dry run)")
    ap.add_argument("--locales", help="comma-separated subset, e.g. ja,ko")
    ap.add_argument("--check", action="store_true", help="offline check and regenerate .md, no network")
    ap.add_argument("--app-info-id", help="use this appInfo instead of looking it up")
    ap.add_argument("--brief", action="store_true", help="truncate long values in the printout")
    a = ap.parse_args()
    global BRIEF
    BRIEF = a.brief

    locales = [x.strip() for x in a.locales.split(",")] if a.locales else None
    listings = load_listings(locales)
    if not listings:
        sys.exit("no listing files found")

    if a.check:
        sys.exit(0 if run_check(listings) else 1)
    if not a.version_id:
        ap.error("give a version id, or use --check")

    problems = {loc: check(loc, d) for loc, d in listings.items()}
    if any(problems.values()):
        for loc, errs in problems.items():
            for e in errs:
                print(f"ERROR {loc}: {e}")
        sys.exit("listing files fail the checks; run --check")

    # 1. version must be editable
    v = get_ok(f"/v1/appStoreVersions/{a.version_id}?include=app")
    va = v["data"]["attributes"]
    vstate = va.get("appVersionState") or va.get("appStoreState")
    app_id = v["data"]["relationships"]["app"]["data"]["id"]
    print(f"version {va.get('versionString')} ({a.version_id}) state={vstate} app={app_id}")
    if vstate not in EDITABLE_VERSION_STATES and va.get("appStoreState") not in EDITABLE_VERSION_STATES:
        sys.exit(f"version state {vstate} is not editable; create the new version first")

    # 2. the app info that goes with the editable version
    if a.app_info_id:
        app_info_id = a.app_info_id
    else:
        infos = get_ok(f"/v1/apps/{app_id}/appInfos")["data"]
        editable = [i for i in infos if (i["attributes"].get("state") or i["attributes"].get("appStoreState"))
                    in EDITABLE_APP_INFO_STATES]
        if len(editable) != 1:
            states = [(i["id"], i["attributes"].get("state")) for i in infos]
            sys.exit(f"expected exactly one editable appInfo, found {len(editable)}: {states}. "
                     "Name/subtitle can only change on the app info of a new version; pass --app-info-id to choose.")
        app_info_id = editable[0]["id"]
    print(f"appInfo {app_info_id}")

    # 3. existing localizations
    ail = {x["attributes"]["locale"]: x for x in
           get_ok(f"/v1/appInfos/{app_info_id}/appInfoLocalizations?limit=50")["data"]}
    avl = {x["attributes"]["locale"]: x for x in
           get_ok(f"/v1/appStoreVersions/{a.version_id}/appStoreVersionLocalizations?limit=50")["data"]}
    en_info = ail.get("en-US", {}).get("attributes", {})
    en_ver = avl.get("en-US", {}).get("attributes", {})

    # 4. plan
    plan = []  # (label, method, path, body)
    for loc, d in listings.items():
        want_info = {"name": d["name"], "subtitle": d["subtitle"],
                     "privacyPolicyUrl": d.get("privacyPolicyUrl") or en_info.get("privacyPolicyUrl")}
        want_ver = {"description": d["description"], "keywords": d["keywords"],
                    "promotionalText": d["promotionalText"],
                    "supportUrl": d.get("supportUrl") or en_ver.get("supportUrl"),
                    "marketingUrl": d.get("marketingUrl") or en_ver.get("marketingUrl")}
        if d.get("whatsNew"):
            want_ver["whatsNew"] = d["whatsNew"]
        want_info = {k: v for k, v in want_info.items() if v}
        want_ver = {k: v for k, v in want_ver.items() if v}

        for kind, existing, want, parent_rel, parent_id, typ in (
            ("app", ail.get(loc), want_info, "appInfo", app_info_id, "appInfoLocalizations"),
            ("version", avl.get(loc), want_ver, "appStoreVersion", a.version_id, "appStoreVersionLocalizations"),
        ):
            print(f"\n== {loc} [{kind}] " + ("update" if existing else "CREATE"))
            if existing:
                cur = existing["attributes"]
                changed = {k: v for k, v in want.items() if cur.get(k) != v}
                for k, v in want.items():
                    mark = "~" if k in changed else "="
                    print(f"  {mark} {k}: {short(cur.get(k))}" + (f"\n      -> {short(v)}" if k in changed else ""))
                if changed:
                    plan.append((f"{loc} {kind}", "PATCH", f"/v1/{typ}/{existing['id']}",
                                 {"data": {"type": typ, "id": existing["id"], "attributes": changed}}))
                else:
                    print("  (no change)")
            else:
                for k, v in want.items():
                    print(f"  + {k}: {short(v)}")
                attrs = dict(want, locale=loc)
                plan.append((f"{loc} {kind}", "POST", f"/v1/{typ}",
                             {"data": {"type": typ, "attributes": attrs,
                                       "relationships": {parent_rel: {"data": {"type": parent_rel + "s", "id": parent_id}}}}}))

    print(f"\n{len(plan)} write request(s) planned.")
    if not a.apply:
        print("Dry run only. Re-run with --apply to write.")
        return
    for label, method, path, body in plan:
        status, data = asc(path, method, body)
        ok = status in (200, 201)
        print(f"{'OK ' if ok else 'ERR'} {status} {method} {label}")
        if not ok:
            print(json.dumps(data, ensure_ascii=False, indent=1)[:2000])
            sys.exit("stopped at the first error; earlier requests were already applied")
    print("done.")


if __name__ == "__main__":
    main()
