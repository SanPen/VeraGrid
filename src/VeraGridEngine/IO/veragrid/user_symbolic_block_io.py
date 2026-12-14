# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

import zipfile

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Dynamic.emt_template import EmtModelTemplate
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import DynamicSimulationMode, FileType
from VeraGridEngine.IO.file_open import FileOpen, FileOpenOptions
from VeraGridEngine.IO.veragrid.zip_interface import save_veragrid_data_to_zip
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic_io import duplicate_block_across_factories


def convert_symbolic_template_domain(
        template: RmsModelTemplate | EmtModelTemplate,
        target_mode: DynamicSimulationMode,
) -> RmsModelTemplate | EmtModelTemplate:
    """Create a template wrapper for another symbolic simulation domain.

    The symbolic block remains owned by the source circuit factory. The final
    import duplicates that graph exactly once into the destination factory;
    this function only changes the RMS or EMT template wrapper.

    :param template: Source template whose symbolic graph and metadata are preserved.
    :param target_mode: RMS or EMT domain requested for the configured template.
    :return: New domain-specific wrapper referencing the original symbolic block.
    :raises ValueError: If the requested domain is neither RMS nor EMT.
    """
    converted_template: RmsModelTemplate | EmtModelTemplate
    if target_mode is DynamicSimulationMode.RMS:
        converted_template = RmsModelTemplate(name=template.name)
    elif target_mode is DynamicSimulationMode.EMT:
        converted_template = EmtModelTemplate(name=template.name)
    else:
        raise ValueError("Symbolic templates require RMS or EMT target mode")

    # Metadata belongs to the reusable template, while the block remains in
    # the source factory until the destination import is committed.
    converted_template.code = template.code
    converted_template.comment = template.comment
    converted_template.tpe = template.tpe
    converted_template.block = template.block
    converted_template.is_user_defined = template.is_user_defined
    return converted_template


def open_user_symbolic_template_archive(file_name: str) -> tuple[MultiCircuit | None, Logger]:
    """Open and validate one self-describing user symbolic template archive.

    A ``.vgblock`` archive is a normal VeraGrid ZIP file whose circuit holds a
    single RMS or EMT template and no network data. The archive circuit is
    returned as-is, so its templates can be previewed and later copied into
    another circuit with :func:`import_symbolic_templates_from_circuit`.

    :param file_name: Source ``.vgblock`` archive path.
    :return: Pair ``(circuit, logger)``. ``circuit`` is the archive circuit when
        the archive is valid, otherwise ``None``; ``logger`` holds the opening
        and validation diagnostics.
    """
    logger: Logger = Logger()
    archive_circuit: MultiCircuit | None
    try:
        # The extension is intentionally not registered as a general project
        # format, so the VeraGrid parser must be selected explicitly.
        file_open: FileOpen = FileOpen(
            file_name=file_name,
            options=FileOpenOptions(file_type=FileType.VeraGrid),
        )
        archive_circuit = file_open.open()
        logger += file_open.logger
    except (KeyError, OSError, RuntimeError, TypeError, ValueError, zipfile.BadZipFile) as error:
        logger.add_error(
            msg="The user symbolic template archive could not be imported",
            value=str(error),
        )
        archive_circuit = None

    if archive_circuit is not None and logger.error_count() == 0:
        # An archive is valid only when it packages exactly one reusable
        # template and nothing that belongs to a network project.
        template_count: int = (
                len(archive_circuit.rms_models)
                + len(archive_circuit.emt_models)
        )
        circuit_device_count: int = (
                archive_circuit.get_all_elements_number()
                - template_count
                - archive_circuit.get_scenarios_number()
        )
        diagram_count: int = len(archive_circuit.diagrams)
        if template_count != 1:
            logger.add_error(
                msg="A user symbolic template archive must contain exactly one template",
                value=template_count,
                expected_value=1,
            )
            archive_circuit = None
        elif circuit_device_count != 0:
            logger.add_error(
                msg="A user symbolic template archive cannot contain circuit devices",
                value=circuit_device_count,
                expected_value=0,
            )
            archive_circuit = None
        elif diagram_count != 0:
            logger.add_error(
                msg="A user symbolic template archive cannot contain circuit diagrams",
                value=diagram_count,
                expected_value=0,
            )
            archive_circuit = None
        else:
            pass
    else:
        # Opening failed or reported errors: nothing can be previewed.
        archive_circuit = None

    return archive_circuit, logger


def get_symbolic_templates(circuit: MultiCircuit) -> list[RmsModelTemplate | EmtModelTemplate]:
    """Collect every RMS and EMT symbolic template of one circuit.

    The RMS templates come first and the EMT templates after them, each
    collection in its own circuit order. This is the order used to preview
    and to import the templates of a source circuit.

    :param circuit: Circuit owning the RMS and EMT template collections.
    :return: New list with the RMS templates followed by the EMT templates.
    """
    templates: list[RmsModelTemplate | EmtModelTemplate] = list()
    rms_template: RmsModelTemplate
    for rms_template in circuit.rms_models:
        templates.append(rms_template)
    emt_template: EmtModelTemplate
    for emt_template in circuit.emt_models:
        templates.append(emt_template)
    return templates


def import_symbolic_templates_from_circuit(
        source_circuit: MultiCircuit,
        target_circuit: MultiCircuit,
        source_templates: list[RmsModelTemplate | EmtModelTemplate] | None = None,
) -> list[RmsModelTemplate | EmtModelTemplate]:
    """Copy portable symbolic templates between independent circuits.

    Every block graph is rebuilt in the target circuit factory. Template and
    symbolic identities are therefore independent from the source project,
    while names, compatible device types, comments, codes and editor diagrams
    are preserved.

    :param source_circuit: Loaded circuit providing RMS and EMT templates.
    :param target_circuit: Open circuit receiving independent template copies.
    :param source_templates: Optional ordered template selection configured by
        the caller. ``None`` imports both source-circuit template collections.
    :return: Symbolic templates registered in the target circuit.
    """
    imported_templates: list[RmsModelTemplate | EmtModelTemplate] = list()

    # A configured selection retains row order. Normal archive imports build
    # the same typed sequence from the two source-circuit collections.
    templates_to_import: list[RmsModelTemplate | EmtModelTemplate]
    if source_templates is None:
        templates_to_import = get_symbolic_templates(circuit=source_circuit)
    else:
        templates_to_import = source_templates

    source_template: RmsModelTemplate | EmtModelTemplate
    for source_template in templates_to_import:
        target_block: Block = duplicate_block_across_factories(
            block=source_template.block,
            source_var_factory=source_circuit.var_factory,
            target_var_factory=target_circuit.var_factory,
            copy_diagram=True,
        )

        # Each configured wrapper carries its own domain, so mixed RMS and EMT
        # imports retain the independent choice made for every table row.
        source_mode: DynamicSimulationMode
        if isinstance(source_template, RmsModelTemplate):
            source_mode = DynamicSimulationMode.RMS
        elif isinstance(source_template, EmtModelTemplate):
            source_mode = DynamicSimulationMode.EMT
        else:
            raise TypeError("A symbolic import requires RMS or EMT templates")

        target_template: RmsModelTemplate | EmtModelTemplate = convert_symbolic_template_domain(
            template=source_template,
            target_mode=source_mode,
        )
        target_template.block = target_block
        target_template.is_user_defined = True
        if isinstance(target_template, RmsModelTemplate):
            target_circuit.add_rms_model(obj=target_template)
        elif isinstance(target_template, EmtModelTemplate):
            target_circuit.add_emt_model(obj=target_template)
        else:
            raise TypeError("A symbolic import requires RMS or EMT templates")
        imported_templates.append(target_template)

    return imported_templates


def export_user_symbolic_template(
        file_name: str,
        template: RmsModelTemplate | EmtModelTemplate,
        source_var_factory: VarFactory,
) -> None:
    """Export one symbolic template through the normal VeraGrid file contract.

    The archive owns an otherwise empty :class:`MultiCircuit` containing one
    RMS or EMT template. Its block is duplicated into the archive circuit
    factory so saving cannot modify the open editor graph and reopening can use
    the same parser as every ``.veragrid`` project.

    :param file_name: Destination ``.vgblock`` path.
    :param template: Complete RMS or EMT template selected for export.
    :param source_var_factory: Factory owning ``template.block``.
    :return: None.
    :raises RuntimeError: If normal VeraGrid persistence reports an error.
    :raises TypeError: If ``template`` is not an RMS or EMT template.
    """
    # The archive circuit owns the persisted graph and contains no network data.
    archive_circuit: MultiCircuit = MultiCircuit(name=template.name)
    archive_block: Block = duplicate_block_across_factories(
        block=template.block,
        source_var_factory=source_var_factory,
        target_var_factory=archive_circuit.var_factory,
        copy_diagram=True,
    )

    # Preserve the template metadata while making the archive provenance explicit.
    if isinstance(template, RmsModelTemplate):
        archive_rms_template: RmsModelTemplate = RmsModelTemplate(name=template.name)
        archive_rms_template.code = template.code
        archive_rms_template.comment = template.comment
        archive_rms_template.tpe = template.tpe
        archive_rms_template.block = archive_block
        archive_rms_template.is_user_defined = True
        archive_circuit.add_rms_model(obj=archive_rms_template)
    elif isinstance(template, EmtModelTemplate):
        archive_emt_template: EmtModelTemplate = EmtModelTemplate(name=template.name)
        archive_emt_template.code = template.code
        archive_emt_template.comment = template.comment
        archive_emt_template.tpe = template.tpe
        archive_emt_template.block = archive_block
        archive_emt_template.is_user_defined = True
        archive_circuit.add_emt_model(obj=archive_emt_template)
    else:
        raise TypeError("A user symbolic archive requires an RMS or EMT template")

    # Reuse the normal VeraGrid persistence contract with no sessions or extra JSON.
    logger: Logger = Logger()
    save_veragrid_data_to_zip(
        filename_zip=file_name,
        circuit=archive_circuit,
        sessions_data=list(),
        json_files=dict(),
        logger=logger,
    )
    if logger.error_count() == 0:
        pass
    else:
        raise RuntimeError(str(logger))
    return None
