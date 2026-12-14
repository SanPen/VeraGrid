# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Semantic identity helpers for canonical Basic Library block definitions."""

from __future__ import annotations

from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import BlockType, ModalTemplateKind


def get_modal_template_kind(block: Block) -> ModalTemplateKind | None:
    """Convert the persisted modal template identity of a block into its enum.

    The identity is stored as text so older files keep opening; every
    decision compares the converted :class:`ModalTemplateKind`.

    :param block: Block whose identity is read.
    :return: Matching kind, or ``None`` when the block has no known identity.
    """
    stored_kind: str | None = block.modal_template_kind
    kind: ModalTemplateKind
    for kind in ModalTemplateKind:
        if kind.value == stored_kind:
            return kind
        else:
            pass
    return None


def mark_block_as_basic_library_definition(block: Block) -> None:
    """Record that a template block was materialized from the Basic Library.

    Native basic blocks already preserve their :class:`BlockType` in the
    diagram. Catalog and exact-mathematical templates do not, so they need a
    persisted semantic identity. Existing generated-template identities are
    deliberately preserved because they may be required to restore structural
    configuration after reopening a model.

    :param block: Materialized symbolic block belonging to the Basic Library.
    :return: None.
    """
    if block.modal_template_kind is None:
        # Reuse the existing generated-template contract so save/open remains
        # backward compatible and no new persistence field is introduced.
        block.modal_template_kind = ModalTemplateKind.BASIC_LIBRARY.value
    else:
        # Structural builders such as configurable integrators already carry a
        # stronger identity and are classified through their native BlockType.
        pass


def block_has_canonical_basic_dae(block: Block, block_type: BlockType | None) -> bool:
    """Return whether a block owns a canonical Basic Library DAE definition.

    The decision uses only stable semantic identity. Native primitives are
    recognized by their persisted :class:`BlockType`; template-based catalogue
    entries are recognized by the marker attached when they are materialized.
    Names and symbolic equation text are intentionally ignored because both
    are user-editable and cannot provide a reliable model contract.

    :param block: Symbolic block whose DAE ownership is being classified.
    :param block_type: Persisted native block type, or ``None`` for templates.
    :return: ``True`` when the Basic Library defines the block equations.
    """
    if get_modal_template_kind(block) == ModalTemplateKind.BASIC_LIBRARY:
        return True
    else:
        pass

    if block_type is None:
        return False
    else:
        pass

    # These are the native primitives exposed by the Basic Library. Other
    # builder-backed types can represent complete RMS or EMT device models and
    # therefore must not become canonical merely because they have a builder.
    canonical_block_types: tuple[BlockType, ...] = (
        BlockType.PROCEDURAL_LOGIC,
        BlockType.CONST,
        BlockType.GAIN,
        BlockType.SUM,
        BlockType.DIVIDE,
        BlockType.PRODUCT,
        BlockType.ABS,
        BlockType.INTEGRATOR,
        BlockType.STARTUP_FREEZE_INTEGRATOR,
        BlockType.DERIVATIVE,
        BlockType.POWER,
        BlockType.SIN,
        BlockType.COS,
        BlockType.TAN,
        BlockType.EXP,
        BlockType.LOG,
        BlockType.LOG10,
        BlockType.SQRT,
        BlockType.ASIN,
        BlockType.ACOS,
        BlockType.ATAN,
        BlockType.SINH,
        BlockType.COSH,
        BlockType.TANH,
        BlockType.FLOOR,
        BlockType.CEIL,
        BlockType.ROUND,
        BlockType.REAL,
        BlockType.IMAG,
        BlockType.CONJ,
        BlockType.ANGLE,
        BlockType.HEAVISIDE,
        BlockType.RAND,
        BlockType.ATAN2,
        BlockType.MIN,
        BlockType.MAX,
        BlockType.INVERSE_LOOKUP_ARRAY,
        BlockType.INVERSE_LOOKUP_ARRAY_OBJECT,
        BlockType.INVERSE_LOOKUP_ARRAY_LINEAR_NOCLIPPING,
        BlockType.LOOKUP_ARRAY_LINEAR,
        BlockType.LOOKUP_ARRAY_SPLINE,
        BlockType.LOOKUP_ARRAY_LINEAR_FIXED,
        BlockType.LOOKUP_ARRAY_LINEAR_VARIABLE,
        BlockType.LOOKUP_ARRAY_OBJECT_LINEAR_NOCLIPPING,
        BlockType.LOOKUP_ARRAY_OBJECT,
        BlockType.LOOKUP_ARRAY_OBJECT_SPLINE,
        BlockType.LOOKUP_MATRIX_LINEAR,
        BlockType.LOOKUP_MATRIX_SPLINE,
        BlockType.LOOKUP_MATRIX_LINEAR_OBJECT,
        BlockType.LOOKUP_MATRIX_SPLINE_OBJECT,
    )
    return block_type in canonical_block_types
