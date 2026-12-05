"""Pack what build_site.py reads into one tar.gz, for the daily publish Lambda (website/publish/daily_publish.py).

Usage: python3 -I website/tools/source_bundle.py --out <file.tar.gz>
website/deploy.sh runs this and uploads the file to s3://<source bucket>/source/site-source.tar.gz.

The bundle is laid out like the repo, so build_site.py finds everything where it expects it:
  website/pages, website/static, website/content (without backlog/), website/tools,
  docs/marketing/website-sitemap.md, infra/cdk.json,
  git-dates.json   {repo path: date of the last commit touching it}; build_site.py reads it through
                   CATCHLINE_GIT_DATES because there is no git in Lambda (sitemap lastmod)
  bundle.json      the commit and time it was made, copied into state/runs.jsonl
Files are taken from the working tree, the same ones deploy.sh just built and published.
Standard library only.
"""
import argparse, datetime, io, json, pathlib, subprocess, tarfile

REPO = pathlib.Path(__file__).resolve().parents[2]
DIRS = ['website/pages', 'website/static', 'website/content', 'website/tools']
FILES = ['docs/marketing/website-sitemap.md', 'infra/cdk.json']
SKIP_DIRS = {'backlog', '__pycache__', '.DS_Store'}


def collect():
    out = []
    for d in DIRS:
        for p in sorted((REPO / d).rglob('*')):
            rel = p.relative_to(REPO)
            if p.is_file() and not SKIP_DIRS & set(rel.parts) and not p.name.endswith('.pyc') and p.name != '.DS_Store':
                out.append(rel.as_posix())
    out += [f for f in FILES if (REPO / f).is_file()]
    return out


def git(*args):
    return subprocess.run(['git', '-C', str(REPO), *args], capture_output=True, text=True, check=True).stdout


def git_dates(paths):
    """Last commit date (%cs, as build_site.git_date) of each path, from one pass over the log."""
    want, dates, day = set(paths), {}, None
    for line in git('log', '--format=@%cs', '--name-only', '--', *DIRS, *FILES).splitlines():
        if line.startswith('@'):
            day = line[1:]
        elif line and line in want and line not in dates:
            dates[line] = day
    return dates


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', required=True, help='the .tar.gz to write')
    a = ap.parse_args()
    paths = collect()
    try:
        commit = git('rev-parse', '--short', 'HEAD').strip()
        dirty = bool(git('status', '--porcelain', '--', *DIRS, *FILES).strip())
        dates = git_dates(paths)
    except (OSError, subprocess.CalledProcessError):
        commit, dirty, dates = None, None, {}
    meta = {'commit': commit, 'dirty': dirty, 'files': len(paths),
            'made': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}

    def add_json(t, name, obj):
        data = json.dumps(obj, indent=0, sort_keys=True).encode()
        info = tarfile.TarInfo(name)
        info.size, info.mtime, info.mode = len(data), int(datetime.datetime.now().timestamp()), 0o644
        t.addfile(info, io.BytesIO(data))

    out = pathlib.Path(a.out)
    with tarfile.open(out, 'w:gz') as t:
        for rel in paths:
            t.add(REPO / rel, arcname=rel, recursive=False)
        add_json(t, 'git-dates.json', dates)
        add_json(t, 'bundle.json', meta)
    print(f'Source bundle {out}: {len(paths)} files, commit {commit}{" (uncommitted changes)" if dirty else ""}')


if __name__ == '__main__':
    main()
