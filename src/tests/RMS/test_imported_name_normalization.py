# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Name normalization preserves existing names and registry order."""
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms import normalize_imported_variable_names
from VeraGridEngine.Utils.Symbolic.symbolic import Var


def test_normalization_reserves_existing_names_and_deduplicates_registries() -> None:
    """Existing names win and derivative variables are normalized only once.

    :return: None.
    """
    vf: VarFactory = VarFactory()
    old: Var = vf.add_var('a_b')
    old_suffix: Var = vf.add_var('a_b_2')
    old_diff: Var = vf.add_diff_var('d.a')
    existing: set[int] = {variable.non_mutable_uid for variable in (old, old_suffix, old_diff)}
    first: Var = vf.add_var('a.b')
    second: Var = vf.add_var('a-b')
    derivative: Var = vf.add_diff_var('d.a', shared_reference='shared')
    diff_only: Var = vf.add_diff_var('a.b')
    normalize_imported_variable_names(vf, existing)
    assert [old.name, old_suffix.name, old_diff.name] == ['a_b', 'a_b_2', 'd.a']
    assert [first.name, second.name, derivative.name, diff_only.name] == ['a_b_3', 'a_b_4', 'd_a', 'a_b_5']
