"""Keep the symbolic angle Jacobian finite at a zero sequence phasor."""
import pytest

from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var, atan2


@pytest.mark.parametrize('real,imaginary', ((1., 2.), (-3., 4.), (1e-12, -2e-12)))
def test_atan2_derivative_retains_exact_nonzero_law(real: float, imaginary: float) -> None:
    """Retain the analytic slope even for small nonzero phasors.

    :param real: Real phasor coordinate.
    :param imaginary: Imaginary phasor coordinate.
    :return: None.
    """
    x: Var = Var('x')
    y: Var = Var('y')
    angle: Expr = atan2(y, x)
    denominator: float = real * real + imaginary * imaginary
    assert angle.diff(x).eval(x=real, y=imaginary) == pytest.approx(-imaginary / denominator)
    assert angle.diff(y).eval(x=real, y=imaginary) == pytest.approx(real / denominator)


def test_atan2_origin_uses_finite_newton_boundary_convention() -> None:
    """A zero phasor has no derivative; use the documented zero Newton slope.

    :return: None.
    """
    x: Var = Var('x')
    y: Var = Var('y')
    angle: Expr = atan2(y, x)
    assert angle.eval(x=0., y=0.) == 0.
    assert angle.diff(x).eval(x=0., y=0.) == 0.
    assert angle.diff(y).eval(x=0., y=0.) == 0.
