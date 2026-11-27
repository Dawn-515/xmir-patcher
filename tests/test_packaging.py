#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Smoke tests for the package layout: vendored bootstrap and entry modules."""

import os
import unittest


class TestVendoredBootstrap(unittest.TestCase):

  def test_xmir_base_shim(self):
    from xmir_patcher import xmir_base
    import telnetlib
    import fdt
    import ubireader
    base_dir = os.path.dirname(os.path.abspath(xmir_base.__file__))
    self.assertIn(base_dir, os.path.dirname(telnetlib.__file__) or '')
    self.assertTrue(os.path.abspath(telnetlib.__file__).startswith(base_dir))
    self.assertTrue(os.path.abspath(fdt.__file__).startswith(base_dir))
    self.assertTrue(os.path.abspath(ubireader.__file__).startswith(base_dir))

  def test_safe_entry_modules_importable(self):
    # modules without top-level device/network side effects
    import xmir_patcher
    from xmir_patcher import gateway
    from xmir_patcher import envbuffer
    from xmir_patcher import devtree
    from xmir_patcher import xqmodel
    from xmir_patcher import xqimage
    from xmir_patcher import po2lmo
    from xmir_patcher import lmo2po
    from xmir_patcher import read_info
    self.assertTrue(callable(gateway.die))
    self.assertGreater(xqmodel.get_modelid_by_name('R2100'), 0)

  def test_gateway_module_path_anchor(self):
    # import_module must resolve connectN.py next to gateway.py, not in cwd
    from xmir_patcher import gateway
    fn = os.path.join(os.path.dirname(os.path.abspath(gateway.__file__)), 'connect6.py')
    self.assertTrue(os.path.exists(fn))


if __name__ == '__main__':
  unittest.main()
