"""Check the continuous phase-domain ULM study input boundary."""

import numpy as np
import pytest

from VeraGridEngine.Simulations.EMT.ULM_Sim.ulm_model_data import UlmModelData, UlmPoleResidueGroup


def test_ulm_group_rejects_nonconjugate_matrix_residues() -> None:
    """A conjugate pole pair must produce a real matrix impulse response.

    :return: None.
    """
    poles: np.ndarray = np.array([-2.0 + 1.0j, -2.0 - 1.0j])
    residue: np.ndarray = np.array([[0.5 + 0.25j, 0.1], [0.2, 0.3]])
    matrices: np.ndarray = np.array([residue, residue.conj()])
    group: UlmPoleResidueGroup = UlmPoleResidueGroup(poles_s=poles, residues=matrices, delay_s=0.001)
    np.testing.assert_array_equal(group.residues, matrices)
    matrices[1, 0, 1] += 0.25j
    with pytest.raises(ValueError, match='ULM poles and matrix residues must be conjugate paired'):
        UlmPoleResidueGroup(poles_s=poles, residues=matrices, delay_s=0.001)
    # Rejecting another input never mutates the already accepted group.
    np.testing.assert_array_equal(group.residues[1], residue.conj())


def test_ulm_model_owns_continuous_snapshot_and_preserves_phase_order() -> None:
    """The study model retains matrix coordinates without aliasing caller arrays.

    :return: None.
    """
    poles: np.ndarray = np.array([-3.0])
    matrices: np.ndarray = np.array([[[0.02, 0.01], [0.003, 0.04]]])
    direct: np.ndarray = np.array([[0.004, 0.001], [0.001, 0.003]])
    expected_matrices: np.ndarray = matrices.copy()
    expected_direct: np.ndarray = direct.copy()
    characteristic: UlmPoleResidueGroup = UlmPoleResidueGroup(poles_s=poles, residues=matrices, delay_s=0.0)
    propagation: UlmPoleResidueGroup = UlmPoleResidueGroup(poles_s=poles, residues=matrices, delay_s=0.001)
    model: UlmModelData = UlmModelData(phase_labels=('C', 'A'), characteristic_groups=(characteristic,),
                                      characteristic_direct_s=direct, propagation_groups=(propagation,))
    poles[0] = -9.0
    matrices[:] = 0.0
    direct[:] = 0.0
    assert model.phase_labels == ('C', 'A')
    np.testing.assert_array_equal(model.characteristic_direct_s, expected_direct)
    np.testing.assert_array_equal(model.characteristic_groups[0].poles_s, np.array([-3.0]))
    np.testing.assert_array_equal(model.propagation_groups[0].residues, expected_matrices)
    assert model.propagation_groups[0].delay_s == 0.001
    assert not model.characteristic_direct_s.flags.writeable
    assert not model.characteristic_groups[0].poles_s.flags.writeable
    assert not model.propagation_groups[0].residues.flags.writeable
