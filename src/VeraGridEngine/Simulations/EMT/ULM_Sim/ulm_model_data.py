"""Continuous phase-domain ULM inputs supplied by an EMT study."""

import math

import numpy as np


class UlmPoleResidueGroup:
    """One group of matrix residues sharing a transport delay."""

    __slots__ = ('_poles_s', '_residues', '_delay_s')

    def __init__(self, poles_s: np.ndarray, residues: np.ndarray, delay_s: float) -> None:
        """Take ownership of validated continuous coefficients for one group.

        :param poles_s: Stable poles in inverse seconds, in residue order.
        :param residues: Square phase matrices, with one matrix per pole.
        :param delay_s: Nonnegative transport delay in seconds.
        :return: None.
        :raises ValueError: If shape, stability, finiteness, or conjugacy is invalid.
        """
        poles: np.ndarray = np.array(poles_s, dtype=np.complex128, copy=True)
        matrices: np.ndarray = np.array(residues, dtype=np.complex128, copy=True)
        if poles.ndim != 1 or poles.size == 0 or not np.all(np.isfinite(poles)) or np.any(poles.real >= 0.0):
            raise ValueError('ULM requires a nonempty vector of finite, stable poles')
        else:
            pass
        if (matrices.ndim != 3 or matrices.shape[0] != poles.size or matrices.shape[1] == 0
                or matrices.shape[1] != matrices.shape[2] or not np.all(np.isfinite(matrices))):
            raise ValueError('ULM requires one finite square phase matrix per pole')
        else:
            pass
        if not math.isfinite(delay_s) or delay_s < 0.0:
            raise ValueError('ULM transport delay must be finite and nonnegative')
        else:
            pass

        # A real impulse needs conjugacy of the entire pole/residue pair, not
        # just the poles. Consume matching rows once to handle repeated poles.
        matched: np.ndarray = np.zeros(poles.size, dtype=bool)
        for index, pole in enumerate(poles):
            if not matched[index]:
                matched[index] = True
                if pole.imag == 0.0:
                    if np.any(matrices[index].imag != 0.0):
                        raise ValueError('ULM poles and matrix residues must be conjugate paired')
                    else:
                        pass
                else:
                    partners: np.ndarray = np.flatnonzero((poles == pole.conjugate()) & ~matched)
                    conjugate: np.ndarray = matrices[index].conj()
                    valid_partners: np.ndarray = partners[np.all(matrices[partners] == conjugate, axis=(1, 2))]
                    if valid_partners.size == 0:
                        raise ValueError('ULM poles and matrix residues must be conjugate paired')
                    else:
                        matched[valid_partners[0]] = True
            else:
                pass
        poles.flags.writeable = False
        matrices.flags.writeable = False
        self._poles_s: np.ndarray = poles
        self._residues: np.ndarray = matrices
        self._delay_s: float = delay_s

    @property
    def poles_s(self) -> np.ndarray:
        """Return a read-only pole vector in residue order."""
        return self._poles_s.view()

    @property
    def residues(self) -> np.ndarray:
        """Return the read-only array of square phase residue matrices."""
        return self._residues.view()

    @property
    def delay_s(self) -> float:
        """Return the common delay in seconds."""
        return self._delay_s


class UlmModelData:
    """Continuous ULM coefficients in an explicit phase order, before discretization.

    This input contains no solver state. Shape and reality checks do not certify
    terminal passivity; that is a separate numerical validation.
    """

    __slots__ = ('_phase_labels', '_characteristic_groups', '_characteristic_direct_s', '_propagation_groups')

    def __init__(self, phase_labels: tuple[str, ...], characteristic_groups: tuple[UlmPoleResidueGroup, ...],
                 characteristic_direct_s: np.ndarray, propagation_groups: tuple[UlmPoleResidueGroup, ...]) -> None:
        """Check and retain the independent characteristic and propagation fits.

        :param phase_labels: Ordered labels that index all terminal matrices.
        :param characteristic_groups: Undelayed strictly proper admittance groups.
        :param characteristic_direct_s: Real characteristic admittance feedthrough in siemens.
        :param propagation_groups: Strictly proper current propagation groups, possibly delayed.
        :return: None.
        :raises ValueError: If phase coordinates, feedthrough, or group delays are invalid.
        """
        labels: tuple[str, ...] = tuple(phase_labels)
        width: int = len(labels)
        if width == 0 or any(label not in ('N', 'A', 'B', 'C') for label in labels) or len(set(labels)) != width:
            raise ValueError('ULM requires distinct terminal phase labels from N, A, B, C')
        else:
            pass
        expected: tuple[int, int] = (width, width)
        direct: np.ndarray = np.asarray(characteristic_direct_s, dtype=np.complex128)
        if direct.shape != expected or not np.all(np.isfinite(direct)) or np.any(direct.imag != 0.0):
            raise ValueError('ULM characteristic feedthrough must be finite, real, and match the phase order')
        else:
            pass
        characteristic: tuple[UlmPoleResidueGroup, ...] = tuple(characteristic_groups)
        propagation: tuple[UlmPoleResidueGroup, ...] = tuple(propagation_groups)
        if not propagation:
            raise ValueError('ULM requires at least one propagation group')
        else:
            pass

        # Both coefficient families share one phase coordinate system. Delay
        # belongs to propagation only, not the characteristic admittance.
        for family in (characteristic, propagation):
            for group in family:
                if group.residues.shape[1:] != expected:
                    raise ValueError('ULM group matrices must match the model phase order')
                else:
                    pass
        if any(group.delay_s != 0.0 for group in characteristic):
            raise ValueError('ULM characteristic admittance groups must have zero delay')
        else:
            pass
        owned_direct: np.ndarray = direct.real.copy()
        owned_direct.flags.writeable = False
        self._phase_labels: tuple[str, ...] = labels
        self._characteristic_groups: tuple[UlmPoleResidueGroup, ...] = characteristic
        self._characteristic_direct_s: np.ndarray = owned_direct
        self._propagation_groups: tuple[UlmPoleResidueGroup, ...] = propagation

    @property
    def phase_labels(self) -> tuple[str, ...]:
        """Return the phase coordinates in the supplied order."""
        return self._phase_labels

    @property
    def characteristic_groups(self) -> tuple[UlmPoleResidueGroup, ...]:
        """Return the pole groups of the continuous characteristic admittance."""
        return self._characteristic_groups

    @property
    def characteristic_direct_s(self) -> np.ndarray:
        """Return the read-only characteristic feedthrough in siemens."""
        return self._characteristic_direct_s.view()

    @property
    def propagation_groups(self) -> tuple[UlmPoleResidueGroup, ...]:
        """Return the pole and delay groups of the continuous propagation fit."""
        return self._propagation_groups
