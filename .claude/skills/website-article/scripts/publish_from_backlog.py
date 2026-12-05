#!/usr/bin/env python3
"""Publish CatchLine articles from the unpublished stock (website/content/backlog/) -- the mechanical part of
SKILL.md step 7.

Usage:
  python3 -I .claude/skills/website-article/scripts/publish_from_backlog.py list
      Articles still in stock (ledger status 入库, file present), with how many user questions each answers
      (rows of its question group in docs/marketing/questions.md), plus what was published or scheduled lately,
      so the next pick does not pile onto one topic.
  python3 -I .claude/skills/website-article/scripts/publish_from_backlog.py publish /learn/xxx --zh-title "中文标题" [--on next|YYYY-MM-DD]
      Without --on the article goes live with the next deploy. With --on it is scheduled: the file gets
      publish_on: <day>, build_site.py leaves it out until that day, and the daily publish job (WebsiteStack,
      plan.md 3.2) puts it live; `--on next` takes the first weekday after the last scheduled one.
      Either way it: git mv backlog/en/<path>.md -> en/<path>.md; sets status approved, updated (= go-live day) and
      every sources[].checked (= today); adds a row to the site map table (docs/marketing/website-sitemap.md);
      marks the article's question group in docs/marketing/questions.md section 4 with the page and the date;
      lists its verify claims in docs/marketing/launch-checks.md; marks the ledger row. Then runs lint_article.py on
      it. Exit code 1 if lint fails.

What it does not do, and the caller (a person or a scheduled session) must do before `publish`: re-open every source
and check it still says what the article says, check CatchLine features and button names against the current App
Store version, and fix the article in backlog/en/ if anything changed. After `publish`: commit, push, open a PR.
Dates are US Eastern; --date YYYY-MM-DD sets "today" (the day the sources were checked).
"""
import argparse, datetime, re, subprocess, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
CONTENT = REPO / 'website' / 'content'
EN = CONTENT / 'en'
BACKLOG = CONTENT / 'backlog'
LEDGER = BACKLOG / 'ledger.md'
SITEMAP = REPO / 'docs' / 'marketing' / 'website-sitemap.md'
QUESTIONS = REPO / 'docs' / 'marketing' / 'questions.md'
CHECKS = REPO / 'docs' / 'marketing' / 'launch-checks.md'
LINT = Path(__file__).resolve().parent / 'lint_article.py'
# front matter type -> section name used in the question bank and the site map (SKILL.md step 2)
SECTION = {'feature': '功能', 'use-case': '场景', 'guide': '教程', 'troubleshooting': '排错', 'compare': '对比',
           'article': '问答', 'glossary': '名词解释'}


def today():
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo('America/New_York')).date().isoformat()
    except Exception:
        return datetime.date.today().isoformat()


def read(p):
    return p.read_text(encoding='utf-8')


def write(p, text):
    p.write_text(text, encoding='utf-8')


def cells(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]


def ledger_rows():
    rows = []
    for line in read(LEDGER).splitlines():
        if line.startswith('| A-'):
            c = cells(line)
            if len(c) >= 8:
                rows.append({'id': c[0], 'path': c[1].strip('`'), 'question': c[2], 'qids': c[3],
                             'status': c[6], 'date': c[7]})
    return rows


def front(text):
    m = re.match(r'---\n(.*?)\n---\n', text, re.S)
    if not m:
        sys.exit('No front matter.')
    return m.group(1)


def field(head, name):
    m = re.search(rf'^{name}:\s*(.*)$', head, re.M)
    if not m:
        return ''
    v = m.group(1).split('  #')[0].strip()
    return v[1:-1] if len(v) >= 2 and v[0] == v[-1] == '"' else v


def claims(head):
    m = re.search(r'^verify:\s*\n((?:[ \t]+.*\n?)*)', head, re.M)
    if not m:
        return []
    return [c.strip().strip('"') for c in re.findall(r'-\s*claim:\s*(.+)', m.group(1))]


def question_groups():
    """question id -> group (last column of every question row in docs/marketing/questions.md)."""
    out = {}
    for line in read(QUESTIONS).splitlines():
        if re.match(r'\| E-\d+ \|', line):
            c = cells(line)
            out[c[0]] = c[-1]
    return out


def group_sizes():
    sizes = {}
    for g in question_groups().values():
        sizes[g] = sizes.get(g, 0) + 1
    return sizes


def first_qid(qids):
    m = re.search(r'\bE-\d+\b', qids or '')
    return m.group(0) if m else ''


def cmd_list(_):
    rows = ledger_rows()
    stock = [r for r in rows if r['status'] == '入库' and (BACKLOG / 'en' / (r['path'].strip('/') + '.md')).exists()]
    done = [r for r in rows if r['status'].startswith('已发布')]
    planned = [r for r in rows if r['status'].startswith('排期')]
    groups, sizes = question_groups(), group_sizes()
    print(f'库存里还有 {len(stock)} 篇；已从库存发布 {len(done)} 篇；排了期、还没到日子的 {len(planned)} 篇'
          f'（排到 {last_scheduled() or "无"}，下一个空的工作日 {next_free_day()}）。')
    for r in planned:
        print(f"  {r['status']}  {r['id']}  {r['path']}")
    if done:
        print('最近发的：')
        for r in done[-7:]:
            print(f"  {r['status']}  {r['id']}  {r['path']}")
    print('还在库存的（问题组的问法条数 / 编号 / 网址 / 主问题）：')
    for r in stock:
        n = sizes.get(groups.get(first_qid(r['qids']), ''), 0)
        print(f"  {n:>2}  {r['id']}  {r['path']}  | {r['question'][:90]}")


def last_scheduled():
    days = [m for r in ledger_rows() for m in re.findall(r'^(?:排期|已发布) (\d{4}-\d{2}-\d{2})', r['status'])]
    return max(days) if days else ''


def next_free_day():
    """First weekday after the last scheduled or published day, and not before today."""
    t = datetime.date.fromisoformat(today())
    last = last_scheduled()
    d = max(datetime.date.fromisoformat(last) + datetime.timedelta(days=1), t) if last else t
    while d.weekday() >= 5:
        d += datetime.timedelta(days=1)
    return d.isoformat()


def insert_after_last(lines, pred, new, start=0, stop=None):
    stop = len(lines) if stop is None else stop
    idx = [i for i in range(start, stop) if pred(lines[i])]
    if not idx:
        return False
    lines.insert(idx[-1] + 1, new)
    return True


def cmd_publish(a):
    date = a.date or today()
    on = next_free_day() if a.on == 'next' else (a.on or date)
    datetime.date.fromisoformat(on)
    if on < date:
        sys.exit(f'--on {on} is before today ({date}).')
    scheduled = on > date
    path = '/' + a.path.strip('/')
    rel = path.strip('/') + '.md'
    src, dst = BACKLOG / 'en' / rel, EN / rel
    row = next((r for r in ledger_rows() if r['path'] == path), None)
    if not row:
        sys.exit(f'{path} is not in the ledger.')
    if row['status'] != '入库':
        sys.exit(f"{path} has status {row['status']}, not 入库.")
    if not src.exists():
        sys.exit(f'No file {src}.')
    if dst.exists():
        sys.exit(f'{dst} already exists.')
    if not SITEMAP.exists():
        sys.exit(f'{SITEMAP.relative_to(REPO)} does not exist yet (plan.md 1.3); publish after the site is set up.')
    sm = read(SITEMAP)
    if f'| `{path}` |' in sm:
        sys.exit(f'{path} already has a site map row.')
    aid = row['id']

    # 1. move the file and set the publish fields
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['git', '-C', str(REPO), 'mv', str(src), str(dst)], check=True)
    text = read(dst)
    head = front(text)
    new_head = re.sub(r'^status:.*$', 'status: approved', head, count=1, flags=re.M)
    new_head = re.sub(r'^updated:.*$', f'updated: {on}', new_head, count=1, flags=re.M)
    if scheduled:
        new_head = re.sub(r'^(updated:.*)$', rf'\1\npublish_on: {on}   # 排期：这天以前 build_site.py 不发这篇', new_head,
                          count=1, flags=re.M)
    new_head = re.sub(r'^(\s+checked:\s*)\S+', rf'\g<1>{date}', new_head, flags=re.M)
    text = text.replace(head, new_head, 1)
    write(dst, text)
    head = new_head
    kind = field(head, 'type')
    title, desc = field(head, 'title'), field(head, 'description')
    section = SECTION.get(kind, '问答')
    parent = '/' + path.strip('/').split('/')[0] + '/'
    qid = first_qid(field(head, 'question_ids'))
    group = question_groups().get(qid, '')
    if not group:
        sys.exit(f'{qid or "no question id"}: not found in {QUESTIONS.relative_to(REPO)}; fix question_ids first.')

    # 2. site map row, after the last row of the same section (or of any content page).
    #    Columns as in the site map table: address, section, type, group, en title, zh title, description, parent,
    #    status, last updated. If the table there has other columns, change this line to match it.
    lines = sm.split('\n')
    new = (f'| `{path}` | {section} | {kind} | {group} | {title} | {a.zh_title} | {desc} | `{parent}` | '
           f'草/无 | {on} |')
    if not (insert_after_last(lines, lambda l: l.startswith(f'| `{parent}'), new)
            or insert_after_last(lines, lambda l: l.startswith('| `/'), new)):
        lines.append(new)
    write(SITEMAP, '\n'.join(lines))

    # 3. question group row (section 4 of the question bank): page address and status
    lines = read(QUESTIONS).split('\n')
    status = (f'排期 {on} 上线（从库存 {aid}，{date} 核对）' if scheduled else f'已上线 {on}（从库存 {aid}）')
    for i, l in enumerate(lines):
        if l.startswith(f'| {group} |'):
            c = cells(l)
            c[2], c[-1] = f'`{path}`', status
            lines[i] = '| ' + ' | '.join(c) + ' |'
            break
    else:
        sys.exit(f'No row for group {group} in section 4 of {QUESTIONS.relative_to(REPO)}.')
    write(QUESTIONS, '\n'.join(lines))

    # 4. verify claims: the pre-launch checklist for content pages (checked against the App Store version)
    cl = claims(head)
    if cl:
        if not CHECKS.exists():
            write(CHECKS, '# 上线前核对表\n\n内容页里没实测的说法，对着 App Store 上的正式版逐条核；对不上就改产品或写新页更正。\n\n'
                          '## 内容页\n')
        lines = read(CHECKS).split('\n')
        i = next((i for i, l in enumerate(lines) if l.startswith('## 内容页')), None)
        if i is None:
            lines += ['', '## 内容页']
            i = len(lines) - 1
        lines.insert(i + 1, f'- `{path}`（从库存 {aid}，{on} 上线）：' + '；'.join(cl))
        write(CHECKS, '\n'.join(lines))

    # 5. ledger
    lines = read(LEDGER).split('\n')
    for i, l in enumerate(lines):
        if l.startswith(f'| {aid} |'):
            c = cells(l)
            c[6], c[7] = (f'排期 {on}（{group}，{date} 核对）' if scheduled else f'已发布 {on}（{group}）'), date
            lines[i] = '| ' + ' | '.join(c) + ' |'
    write(LEDGER, '\n'.join(lines))

    print(f'{aid} {path} -> {dst.relative_to(REPO)}  组 {group}，verify {len(cl)} 条，'
          + (f'排期 {on} 上线' if scheduled else '下次发布就上线'))
    r = subprocess.run([sys.executable, '-I', str(LINT), str(dst)])
    sys.exit(r.returncode)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    sub.add_parser('list')
    pp = sub.add_parser('publish')
    pp.add_argument('path')
    pp.add_argument('--zh-title', required=True, help='中文标题，网站地图总表要一列')
    pp.add_argument('--date', help='today (the day the sources were re-checked), default today US Eastern')
    pp.add_argument('--on', help="go-live day: YYYY-MM-DD, or next = first weekday after the last scheduled one")
    a = p.parse_args()
    {'list': cmd_list, 'publish': cmd_publish}[a.cmd](a)


if __name__ == '__main__':
    main()
