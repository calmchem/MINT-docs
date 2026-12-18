"""MkDocs hook: generate the CLI reference from MINT's own argparse parser.

``docs/reference/cli.md`` holds the marker ``<!-- cli-reference -->``; it is
replaced at build time, so the page cannot drift from the code.  Building the
parser needs only the standard library (no numpy, ASE or torch).
"""

import argparse
import html
import os
import sys
from pathlib import Path

# The MINT source tree, checked out next to this repo (or set MINT_SRC).
MINT_SRC = Path(os.environ.get('MINT_SRC') or Path(__file__).resolve().parents[3] / 'MINT')
if not (MINT_SRC / 'mint' / 'cli' / 'parser.py').exists():
    raise SystemExit(f'MINT source not found at {MINT_SRC}; set MINT_SRC to a MINT checkout.')

MARKER = '<!-- cli-reference -->'
#: Argument groups shared by most commands: documented once, linked elsewhere.
SHARED = ('output', 'calculator')


def _code(text):
    return f'<code>{html.escape(str(text))}</code>'


def _help(action, prog):
    text = action.help or ''
    if text:
        params = dict(vars(action), prog=prog)
        text = text % params
    notes = []
    if action.required and action.option_strings:
        notes.append('**Required.**')
    if action.choices:
        notes.append('One of ' + ', '.join(_code(c) for c in action.choices) + '.')
    shown = action.default not in (None, False, True, argparse.SUPPRESS)
    if shown and 'default' not in text:
        notes.append(f'Default: {_code(action.default)}.')
    text = html.escape(text, quote=False)
    for char in '*_|[]':
        text = text.replace(char, '\\' + char)
    return ' '.join([text, *notes]).strip()


def _flags(action):
    if not action.option_strings:
        return _code(action.metavar or action.dest)
    names = ', '.join(_code(o) for o in action.option_strings)
    if action.nargs == 0:
        return names
    metavar = action.metavar or ('' if action.choices else action.dest.upper())
    if isinstance(metavar, tuple):
        metavar = ' '.join(metavar)
    return f'{names} {_code(metavar)}' if metavar else names


def _table(group, prog):
    rows = [a for a in group._group_actions
            if a.help != argparse.SUPPRESS and not isinstance(a, argparse._HelpAction)]
    if not rows:
        return []
    return ['| Option | Description |', '|---|---|',
            *(f'| {_flags(a)} | {_help(a, prog)} |' for a in rows), '']


def _signature(group):
    return [(a.option_strings, a.help) for a in group._group_actions]


def render():
    sys.path.insert(0, str(MINT_SRC))
    from mint.cli.parser import build_parser

    parser = build_parser()
    sub = next(a for a in parser._actions
               if isinstance(a, argparse._SubParsersAction))
    summaries = {c.dest: c.help for c in sub._choices_actions}
    aliases = {}
    for name, cmd in sub.choices.items():
        aliases.setdefault(id(cmd), []).append(name)

    shared = {}
    for g in sub.choices['opt']._action_groups:
        if g.title in SHARED:
            shared[g.title] = g

    out = ['## Shared options', '']
    for title, group in shared.items():
        out += [f'### {title.capitalize()} options', '', *_table(group, 'mint')]

    for names in aliases.values():
        name, *others = names
        cmd = sub.choices[name]
        out += [f'## mint {name}', '', (summaries.get(name) or '').strip(), '']
        if others:
            out += ['Aliases: ' + ', '.join(_code(o) for o in others) + '.', '']
        used = []
        for g in cmd._action_groups:
            if g.title in shared and _signature(g) == _signature(shared[g.title]):
                used.append(g.title)
                continue
            table = _table(g, cmd.prog)
            if table:
                title = {'positional arguments': 'Arguments',
                         'options': 'General'}.get(g.title, g.title)
                title = title[0].upper() + title[1:]
                out += [f'**{title}**', '', *table]
        if used:
            links = ' and '.join(f'[{t} options](#{t}-options)' for t in used)
            out += [f'Also accepts the shared {links}.', '']
    return '\n'.join(out)


def on_page_markdown(markdown, page, config, files):
    if MARKER in markdown:
        return markdown.replace(MARKER, render())
    return markdown
