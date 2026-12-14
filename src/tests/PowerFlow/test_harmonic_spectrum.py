import numpy as np
import pytest

from VeraGridEngine.Devices import Bus, HarmonicSpectrum, Load, MultiCircuit
from VeraGridEngine.IO.veragrid.pack_unpack import gather_model_as_jsons, parse_veragrid_data


def test_spectrum_device_project_roundtrip() -> None:
    """Keep a reusable spectrum and its load reference across a project roundtrip.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = Bus()
    grid.add_bus(bus)
    spectrum: HarmonicSpectrum = HarmonicSpectrum(entries='5,0.2,30;7,0.1,-90')
    grid.add_element(spectrum)
    load: Load = Load()
    load.harmonic_spectrum = spectrum
    grid.add_load(bus=bus, api_obj=load)

    restored: MultiCircuit = parse_veragrid_data(gather_model_as_jsons(grid))
    restored_spectrum: HarmonicSpectrum = restored.harmonic_spectra[0]
    orders, values = restored_spectrum.get_values()
    assert restored.loads[0].harmonic_spectrum is restored_spectrum
    np.testing.assert_allclose(orders, [5.0, 7.0])
    np.testing.assert_allclose(values, [0.2 * np.exp(1j * np.pi / 6), -0.1j])
    restored.delete_element(restored_spectrum)
    assert restored.loads[0].harmonic_spectrum is None


@pytest.mark.parametrize('entries', ['5,0.1', '1,0.1,0', '5,-1,0', '5,0.1,0;5,0.2,0', 'nan,1,0'])
def test_invalid_spectrum(entries: str) -> None:
    """Reject spectrum records that cannot produce a valid harmonic source.

    :param entries: Invalid spectrum text.
    :return: None.
    """
    spectrum: HarmonicSpectrum = HarmonicSpectrum(entries=entries)
    with pytest.raises(ValueError):
        spectrum.get_values()
