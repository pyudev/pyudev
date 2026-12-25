# -*- coding: utf-8 -*-
# Copyright (C) 2026 Blaxk <francisebohjohn@gmail.com>
#
# This library is free software; you can redistribute it and/or modify it
# under the terms of the GNU Lesser General Public License as published by the
# Free Software Foundation; either version 2.1 of the License, or (at your
# option) any later version.
#
# This library is distributed in the hope that it will be useful, but WITHOUT
# ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or
# FITNESS FOR A PARTICULAR PURPOSE.  See the GNU Lesser General Public License
# for more details.
#
# You should have received a copy of the GNU Lesser General Public License
# along with this library; if not, write to the Free Software Foundation,
# Inc., 51 Franklin St, Fifth Floor, Boston, MA 02110-1301 USA
"""
tests.test_ctypeslib_utils
==========================

Tests loading ctypes libraries when ``find_library`` cannot locate them.
"""

from unittest import mock

import pytest

from pyudev._ctypeslib import utils


def test_load_ctypes_library_falls_back_to_soname():
    """
    If find_library fails, the bare soname is tried so the dynamic loader
    can find a bundled library without a working ldconfig cache.
    """
    sentinel = object()
    with (
        mock.patch.object(utils, "find_library", return_value=None),
        mock.patch.object(utils, "CDLL", return_value=sentinel) as cdll,
    ):
        assert utils.load_ctypes_library("udev", {}, {}) is sentinel
    cdll.assert_called_once_with("libudev.so.1", use_errno=True)


def test_load_ctypes_library_tries_next_candidate_on_oserror():
    """
    A candidate the loader cannot open does not stop later candidates.
    """
    sentinel = object()
    with (
        mock.patch.object(utils, "find_library", return_value="libudev.so.1"),
        mock.patch.object(
            utils, "CDLL", side_effect=[OSError("nope"), sentinel]
        ) as cdll,
    ):
        assert utils.load_ctypes_library("udev", {}, {}) is sentinel
    assert [call.args[0] for call in cdll.call_args_list] == [
        "libudev.so.1",
        "libudev.so",
    ]


def test_load_ctypes_library_raises_import_error_if_nothing_loads():
    """
    If no candidate loads, ImportError is raised as before.
    """
    with (
        mock.patch.object(utils, "find_library", return_value=None),
        mock.patch.object(utils, "CDLL", side_effect=OSError("nope")),
        pytest.raises(ImportError, match="No library named udev"),
    ):
        utils.load_ctypes_library("udev", {}, {})
