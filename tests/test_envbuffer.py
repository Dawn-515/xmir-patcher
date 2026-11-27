#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import binascii
import unittest

from xmir_patcher.formats.envbuffer import EnvBuffer


class TestEnvBuffer(unittest.TestCase):

  def test_parse_text(self):
    env = EnvBuffer("bootfile=uImage\nboot_partition=kernel0\nnocrc\n", delim = '\n', crc_prefix = False)
    self.assertEqual(env.var['bootfile'], 'uImage')
    self.assertEqual(env.var['boot_partition'], 'kernel0')
    self.assertIsNone(env.var['nocrc'])

  def test_parse_text_skips_empty_and_leading_eq(self):
    env = EnvBuffer("=badkey\n\na=1", delim = '\n', crc_prefix = False)
    self.assertEqual(env.var, {'a': '1'})

  def test_pack_roundtrip(self):
    env = EnvBuffer()
    env.var = {'bootfile': 'uImage', 'boot_partition': 'kernel0'}
    buf = env.pack(512)
    self.assertEqual(len(buf), 512)
    crc = int.from_bytes(buf[:4], byteorder = 'little')
    self.assertEqual(crc, binascii.crc32(buf[4:]))
    env2 = EnvBuffer(buf)
    self.assertEqual(env2.var, {'bootfile': 'uImage', 'boot_partition': 'kernel0'})

  def test_pack_overflow(self):
    env = EnvBuffer()
    env.var = {'k': 'v' * 600}
    with self.assertRaises(OSError):
      env.pack(512)


if __name__ == '__main__':
  unittest.main()
