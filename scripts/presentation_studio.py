#!/usr/bin/env python3
"""Theory Pedagogy's local adapter to the one shared James PPT module."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


def module_root(explicit=None):
    configured = explicit or os.environ.get('JAMES_SIMPLISTIC_PPT_ROOT')
    candidates = [Path(configured).expanduser()] if configured else [Path.home()/'.agents/skills/james-simplistic-ppt-skill', Path.home()/'.codex/skills/james-simplistic-ppt-skill']
    for candidate in candidates:
        skill = candidate/'SKILL.md'
        if skill.is_file() and 'name: james-simplistic-ppt-skill' in skill.read_text(encoding='utf-8'):
            return candidate.resolve()
    raise ValueError('James Simplistic PPT module is unavailable; set JAMES_SIMPLISTIC_PPT_ROOT to its verified local package. No alternative engine was selected.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--module-root', help='Explicit verified package, normally unnecessary')
    parser.add_argument('--node', default=os.environ.get('JAMES_NODE') or shutil.which('node'))
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('doctor')
    commands.add_parser('gallery', help='Return gallery and board paths for the host to display')
    select = commands.add_parser('select', help='Record a choice already made after previewing')
    select.add_argument('--theme', required=True)
    select.add_argument('--selected-by', choices=['user','delegated'], required=True)
    select.add_argument('--out', required=True)
    build = commands.add_parser('build')
    build.add_argument('--spec', required=True)
    build.add_argument('--selection', required=True, help='Receipt of the visual choice; no default selection')
    build.add_argument('--out', required=True)
    build.add_argument('--backend', choices=['pptxgenjs','artifact'], default='pptxgenjs')
    args = parser.parse_args()
    try:
        root = module_root(args.module_root)
        node = shutil.which(args.node) or args.node if args.node else None
        if not node or not Path(node).is_file():
            raise ValueError('Existing Node runtime not found; supply --node. Nothing was installed.')
        if args.command in ('doctor','gallery'):
            command = [node,str(root/'scripts/template-gallery.mjs'),'--check' if args.command=='doctor' else '--show']
        elif args.command=='select':
            command = [node,str(root/'scripts/template-gallery.mjs'),'--select',args.theme,'--selected-by',args.selected_by,'--out',args.out]
        else:
            command = [node,str(root/'scripts/render-dual.mjs'),'--spec',args.spec,'--selection',args.selection,'--out',args.out,'--backend',args.backend]
        env = dict(os.environ)
        runtime_modules = Path.home()/'.local/share/theory-pedagogy-assistant-runtime/node/node_modules'
        if not env.get('JAMES_NODE_MODULES') and (runtime_modules/'pptxgenjs').is_dir():
            env['JAMES_NODE_MODULES'] = str(runtime_modules)
        result = subprocess.run(command, text=True, capture_output=True, timeout=120, env=env)
        if result.stdout: print(result.stdout,end='')
        if result.stderr: print(result.stderr,end='',file=sys.stderr)
        return result.returncode
    except subprocess.TimeoutExpired:
        print('Presentation operation timed out. Inspect the requested output before retrying; completion is unknown.',file=sys.stderr)
        return 2
    except (OSError,ValueError) as error:
        print(str(error),file=sys.stderr)
        return 1


if __name__=='__main__':
    raise SystemExit(main())
