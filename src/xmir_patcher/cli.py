#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unified dispatch: run any tool module by bare name or dotted path.

  python -m xmir_patcher                 # menu
  python -m xmir_patcher connect6        # -> exploits.connect6
  python -m xmir_patcher install_fw      # -> install.install_fw
  python -m xmir_patcher install.install_fw
"""

import os
import sys
import runpy

_PKG_DIR = os.path.dirname(os.path.abspath(__file__))
_SUBDIRS = ('exploits', 'install', 'formats', 'tools')  # xmir_base 是 vendored，不参与分派


def resolve(name):
    """Map a bare or dotted module name to its package-relative dotted path."""
    name = name[:-3] if name.endswith('.py') else name
    if os.path.exists(os.path.join(_PKG_DIR, *name.split('.')) + '.py'):
        return name
    for sub in _SUBDIRS:
        fn = os.path.join(_PKG_DIR, sub, name + '.py')
        if os.path.exists(fn):
            return f"{sub}.{name}"
    sys.stderr.write(f"ERROR: XMiR: unknown module '{name}'\n")
    raise SystemExit(1)


def main():
    if len(sys.argv) < 2:
      from xmir_patcher.menu import menu
      menu()
      return

    mod = resolve(sys.argv[1])
    # reproduce 'python -m pkg.mod' semantics: argv[0] is the module file,
    # args shift left by one (modules check argv[0].endswith('connectN.py'))
    mod_fn = os.path.join(_PKG_DIR, *mod.split('.')) + '.py'
    sys.argv = [mod_fn] + sys.argv[2:]
    runpy.run_module(f'xmir_patcher.{mod}', run_name='__main__')


if __name__ == '__main__':
    main()
