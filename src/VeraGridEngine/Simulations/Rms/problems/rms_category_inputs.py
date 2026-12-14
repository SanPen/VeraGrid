"""Bind nonlocal physical coordinates consumed by vectorized RMS categories."""
from typing import Dict, List

from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var


def bind_external_category_variables(equations: List[Expr], names: Dict[int, str],
                                     aliases: Dict[int, str], state_variables: List[Var],
                                     algebraic_variables: List[Var], positions: Dict[int, int],
                                     global_positions: Dict[int, int], state_count: int,
                                     array_name: str) -> None:
    """Add used physical coordinates that are outside a model's own terminals.

    :param equations: Final category equations, including mapped outputs.
    :param names: Category UID to executable array binding.
    :param aliases: Category UID to local alias.
    :param state_variables: Category coordinates belonging to global states.
    :param algebraic_variables: Category coordinates belonging to global algebraics.
    :param positions: Category UID to gather-row position.
    :param global_positions: Physical global variable positions.
    :param state_count: First global algebraic column.
    :param array_name: Existing category input-array identifier.
    :return: None.
    """
    # A remote measurement is an input, not another physical unknown or residual.
    # Register its actual UID so differentiation and gathering use the same bus.
    equation: Expr
    variable: Var
    for equation in equations:
        for variable in equation.get_vars():
            global_position: int | None = global_positions.get(variable.uid, None)
            if variable.uid not in names and global_position is not None:
                position: int = len(positions)
                positions[variable.uid] = position
                names[variable.uid] = f'{array_name}[{position}]'
                aliases[variable.uid] = f'{array_name}_{position}'
                if global_position < state_count:
                    state_variables.append(variable)
                else:
                    algebraic_variables.append(variable)
            else:
                pass
