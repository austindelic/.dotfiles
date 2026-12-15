"""On-demand project metadata. No fetch, package installs or sourcing projects."""
from datetime import date
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import tomllib

cache = Path(os.getenv('XDG_CACHE_HOME') or Path.home()/'.cache')/'zsh/projects.json'
mode, *args = sys.argv[1:]
manifests = {'package.json': 'JS/TS', 'Cargo.toml': 'Rust', 'go.mod': 'Go',
             'pyproject.toml': 'Python', 'build.zig': 'Zig', 'Package.swift': 'Swift'}


def run(directory, *command):
    try:
        return subprocess.run(command, cwd=directory, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, timeout=5, text=True,
                              errors='replace', env=dict(os.environ, GIT_NO_LAZY_FETCH='1')).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ''


def inspect(directory):
    def git(*args):
        return run(directory, 'git', '--no-optional-locks', *args)
    row = dict(updated=int(directory.stat().st_mtime), changes=None, behind=0,
               branch='', trees=[], checked=int(time.time()))
    if (directory/'.git').exists():
        state = git('status', '--porcelain=v1', '--branch').splitlines()
        if state:
            row.update(branch=state[0], changes=len(state)-1)
        row['behind'] = int(git('rev-list', '--count', 'HEAD..@{upstream}') or 0)
        row['updated'] = int(git('log', '-1', '--format=%ct') or row['updated'])
        row['trees'] = git('worktree', 'list').splitlines()
    return row


def show(directory, row):
    print(directory.name, ' '.join(v for k,v in manifests.items() if (directory/k).exists()))
    if row:
        if row['changes'] is not None:
            print(row['branch'], '·', row['changes'], 'changes ·', row['behind'], 'behind upstream')
        print('Last commit or directory update', date.fromtimestamp(row['updated']))
        print('Snapshot', date.fromtimestamp(row['checked']))
        print(*row['trees'][:6], sep='\n')
    else:
        print('Run project refresh for Git snapshots.')
    port = ''
    tasks = {p.name for p in (directory/'.mise/tasks').glob('*') if p.is_file()}
    for name in ('mise.toml', '.mise.toml'):
        try:
            with (directory/name).open('rb') as stream:
                config = tomllib.load(stream)
                tasks.update(config.get('tasks', {}))
                env = config.get('env', {})
                if isinstance(env, dict):
                    port = str(env.get('PORT', port))
        except (OSError, ValueError):
            pass
    if port.isdecimal() and len(port) <= 5 and 0 < int(port) < 65536:
        print('Declared PORT', port)
    if tasks:
        print('Tasks', ', '.join(sorted(tasks)[:20]))
    readme = directory/'README.md'
    if readme.is_file():
        with readme.open(errors='replace') as stream:
            print(stream.read(750))


def summary(directory, cached):
    show(directory, data.get(str(directory)) if cached else inspect(directory))
    if (directory/'package.json').exists() and not (directory/'node_modules').exists():
        print('No node_modules directory. Check the package manager before installing.')
    for filename, tool in [('.nvmrc','node'), ('.node-version','node'), ('.python-version','python3')]:
        version = directory/filename
        if version.is_file():
            wanted = version.read_text().strip().lstrip('v')
            actual = run(directory, tool, '--version').split()
            print(tool, 'requested', wanted, 'active', ' '.join(actual) or 'missing')
            if wanted and wanted[0].isdigit() and actual:
                parts = wanted.split('.')
                if actual[-1].lstrip('v').split('.')[:len(parts)] != parts:
                    print('Possible runtime mismatch')
    port = os.getenv('PORT', '')
    if port.isdecimal() and len(port) <= 5 and 0 < int(port) < 65536:
        listener = run(directory, 'lsof', '-nP', '-iTCP:'+port, '-sTCP:LISTEN')
        print('PORT', port, 'already in use' if listener else 'no visible listener')
    if os.getenv('ZSH_WARN_PRODUCTION') == '1' and any(
            os.getenv(k,'').lower() in ('prod','production') for k in ('NODE_ENV','APP_ENV','RAILS_ENV')):
        print('Advisory: an environment variable indicates production. Verify the actual target.')


try:
    data = json.loads(cache.read_text())
except (OSError, ValueError):
    data = {}
if mode == 'summary':
    path = Path(args[0])
    summary(Path(run(path, 'git', 'rev-parse', '--show-toplevel') or path), '--cached' in args[1:])
    sys.exit()

if mode == 'refresh':
    data = {}
    for root in map(Path, args):
        if root.is_dir():
            for path in sorted(root.iterdir()):
                if path.is_dir() and not path.name.startswith('.') and not path.is_symlink():
                    data[str(path.resolve())] = inspect(path)
    cache.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=cache.parent, delete=False) as f:
        json.dump(data, f)
    os.replace(f.name, cache)
    print('Indexed', len(data), 'directories')
    sys.exit()

if mode == 'preview':
    path = Path(args[0]).resolve()
    show(path, data.get(str(path)))
    sys.exit()
if not data:
    sys.exit('Run project refresh first.')
roots = {Path(p).resolve() for p in args}
for name, row in sorted(data.items(), key=lambda item: item[1]['updated'], reverse=True):
    if Path(name).parent not in roots or not Path(name).is_dir():
        continue
    if mode == 'archive':
        if row['changes'] == 0 and time.time()-row['updated'] > 90*86400:
            print(date.fromtimestamp(row['updated']), name)
    elif mode == 'recent' or (mode == 'dirty' and row['changes']) or (mode == 'outdated' and row['behind']):
        sys.stdout.buffer.write(os.fsencode(name)+b'\0')
