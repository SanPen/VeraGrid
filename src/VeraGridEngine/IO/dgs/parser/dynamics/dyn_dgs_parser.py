# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices.branches.elmsind import ElmSind
from VeraGridEngine.IO.dgs.devices.controls.blkdef import BlkDef
from VeraGridEngine.IO.dgs.devices.controls.elmcomp import ElmComp
from VeraGridEngine.IO.dgs.devices.injections.elmgenstat import ElmGenstat
from VeraGridEngine.IO.dgs.devices.injections.elmlod import ElmLod
from VeraGridEngine.IO.dgs.devices.injections.elmsym import ElmSym
from VeraGridEngine.IO.dgs.devices.injections.elmxnet import ElmXnet
from VeraGridEngine.IO.dgs.devices.injections.elmvac import ElmVac
from VeraGridEngine.IO.dgs.devices.measurements.stavmea import StaVmea

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit

import math
from typing import (
    Dict,
    List,
    Tuple,
    Set,
    Iterable,
)


from VeraGridEngine.IO.dgs.parser.dynamics.models.dgs_load import build_dgs_load_template
from VeraGridEngine.Utils.Symbolic.symbolic_io import duplicate_block
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Branches.vsc import VSC
from VeraGridEngine.Devices.Branches.dc_line import DcLine
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Branches.switch import Switch
from VeraGridEngine.Devices.Dynamic.model_interconnections import add_interconnection_block
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Devices.Injections.current_injection import CurrentInjection
from VeraGridEngine.IO.dgs.devices.injections.elmdcibi import ElmDcibi
from VeraGridEngine.IO.dgs.devices.other.elmvalve import ElmValve
from VeraGridEngine.IO.dgs.parser.bindings.dgs_dynamic_connections import (
    DgsDynamicConnectionMap, DgsRelationKind, build_dynamic_connection_map,
)
from VeraGridEngine.IO.dgs.parser.bindings.dgs_variable_bindings import DgsVariableBindings
from VeraGridEngine.Templates.Rms.dc_line.dc_voltage_source import build_dc_constant_current_rms_template
from VeraGridEngine.Templates.Rms.dc_line.dc_valve_rms_template import build_dc_valve_rms_template

from VeraGridEngine.Devices.Branches.series_reactance import SeriesReactance

from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var, heaviside
from VeraGridEngine.Utils.procedural_logic import sampled_value, DelayedSwitchEventLogic
from VeraGridEngine.enumerations import (
    VarPowerFlowReferenceType,
    DgsImportField,
)
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import (
    initialize_bus_rms,
    promote_dc_bus_voltage_to_capacitive_state,
)

from VeraGridEngine.IO.dgs.parser.bindings.dgs_logical_actuator_binding import (find_common_passive_bus,
                                                                collect_unique_named_vars,
                                                                resolve_terminal_id,
                                                                DgsLogicalActuatorBranchBindingPlan,
                                                                build_logical_actuator_branch_plan,
                                                                seed_open_resistive_actuator)
from VeraGridEngine.Devices.Parents.dynamic_parent import DynamicDevice

from VeraGridEngine.IO.dgs.parser.dynamics.models.dynamic_model_import import (
    DynamicModelImport, DgsDynamicTemplateConversionResult,
)

from VeraGridEngine.IO.dgs.parser.dynamics.dgs_rms_preparation import (get_monopolar_vsc_dc_capacitance_pu_seconds,
                                                       select_ideal_ac_connector_constraint_ids,
                                                       build_dgs_default_rms_template,
                                                       build_dgs_rms_equipment_sources,
                                                       resolve_dgs_elmgenstat_source,
                                                       build_dgs_elmgenstat_fallback,
                                                       bind_dgs_elmsym_reference_frequencies,
                                                       bind_dgs_branch_conduction_status,
                                                       find_unique_rms_conduction_parameter)

from VeraGridEngine.Utils.Symbolic.block import (
    Block,
)
from VeraGridEngine.IO.dgs.parser.blocks.dgs_to_blocks import (
    ElmCompInstanceEntry,
    extract_elmcomp_direct_instances,
    get_unique_elmcomp_slot_entries,
)
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Dynamic.emt_template import EmtModelTemplate
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate

from VeraGridEngine.enumerations import (
    DynamicSimulationMode,
)

from VeraGridEngine.IO.dgs.parser.core.dgs_import_metadata import (
    get_import_field,
    set_import_field,
    assign_import_template,
)
from VeraGridEngine.IO.dgs.parser.events.dgs_event_import import (
    DgsEventScope, bind_dgs_event_source, find_event_variable, import_dgs_events,
)
from VeraGridEngine.IO.dgs.devices.dgs_events import DgsEventSource
from VeraGridEngine.IO.dgs.parser.dynamics.models.dgs_model_partition import DgsModelPartition
from VeraGridEngine.IO.dgs.parser.bindings.dgs_block_paths import translate_slot_blocks_to_runtime
from VeraGridEngine.IO.dgs.parser.bindings.dgs_shared_instance_binding import bind_dgs_shared_instances


def ref_id(x: str | None) -> str | None:
    """
    Ref id.

    :param x: x parameter.
    :return: Function result.
    """
    if x is None:
        return None
    s = str(x)
    if "\\" in s:
        return s.split("\\")[-1]
    else:
        return s


def _entry_slot_sort_key(entry: ElmCompInstanceEntry) -> int:
    """Return the exported frame order of one direct DGS entry.

    :param entry: Transient direct root-slot entry.
    :return: Source slot index, with absent indices sorted last.
    """
    slot_index: int | None = entry.slot_index
    if slot_index is None:
        return 2_147_483_647
    else:
        return slot_index


class DynDgsParser:
    """
    DynDgsParser
    """

    __slots__ = ("dgs_grid",
                 "grid",
                 "dynamic_simulation_mode",
                 "logger",
                 "dynamic_model_import",
                 "external_grid_source_ids",
                 "elm_gen_stat_source_ids",
                 "elm_sym_source_ids",
                 "elm_sym_reference_source_ids",
                 "effective_elm_sym_reference_source_ids",
                 "typeless_elm_lod_source_ids", "actuator_topology", "dc_command_connections")

    def __init__(self,
                 dgs_grid: DgsCircuit,
                 grid: MultiCircuit,
                 dynamic_simulation_mode: DynamicSimulationMode,
                 logger: Logger) -> None:

        """Share one import context with the dynamic-template importer.

        :param dgs_grid: Parsed source object graph.
        :param grid: Destination circuit shared with static import.
        :param dynamic_simulation_mode: Explicit RMS or EMT target.
        :param logger: Shared import diagnostic sink.
        :return: None.
        """
        super().__init__()

        self.dgs_grid: DgsCircuit = dgs_grid
        self.grid: MultiCircuit = grid
        self.dynamic_simulation_mode: DynamicSimulationMode = dynamic_simulation_mode
        self.logger: Logger = logger

        self.dynamic_model_import: DynamicModelImport = DynamicModelImport(
            dgs_circuit=dgs_grid, circuit=grid, target_domain=dynamic_simulation_mode, logger=logger,
        )
        self.external_grid_source_ids: Set[str] = set()
        self.elm_gen_stat_source_ids: Set[str] = set()
        self.elm_sym_source_ids: Set[str] = set()
        self.elm_sym_reference_source_ids: Set[str] = set()
        self.effective_elm_sym_reference_source_ids: Set[str] = set()
        self.typeless_elm_lod_source_ids: Set[str] = set()
        self.actuator_topology: Dict[DynamicDevice, Tuple[str, float | None]] = dict()
        self.dc_command_connections: dict[DynamicDevice, tuple[Var, DynamicDevice, Var]] = dict()

    @property
    def conversion_result(self) -> DgsDynamicTemplateConversionResult:
        """Expose importer-owned associations to physical preparation stages.

        :return: Canonical conversion result without a second mutable owner.
        """
        return self.dynamic_model_import.get_conversion_result()

    def import_events(self) -> int:
        """Construct events against final activated RMS instances.

        :return: Number of constructed programmed or conditional value changes.
        """
        if len(self.dgs_grid.events) == 0 and all(
                len(sources) == 0 for sources in self.conversion_result.event_sources_by_root.values()):
            return 0
        else:
            pass
        scopes: List[DgsEventScope] = list()
        devices: List[DynamicDevice] = list(candidate for candidate in self.grid.get_all_elements_dict()[0].values()
                                          if isinstance(candidate, DynamicDevice))
        definitions: Dict[str, BlkDef] = dict((item.ID, item) for item in self.dgs_grid.blkdefs)
        dsl_ids: Set[str] = set(item.ID for item in self.dgs_grid.elmdsls)
        root: ElmComp
        index: int
        names: List[str]
        name: str
        parent_scope: DgsEventScope
        partition: DgsModelPartition
        for root in self.dgs_grid.elmcomps:
            canonical: Dict[str, Block] | None = self.conversion_result.child_blocks_by_root_and_slot_id.get(root.ID, None)
            runtime_slots: Dict[str, Block] = dict()
            source_occurrences: List[DgsEventSource] = self.conversion_result.event_sources_by_root.get(root.ID, list())
            canonical_sources: Dict[str, Block] = dict((str(index), occurrence.block)
                for index, occurrence in enumerate(source_occurrences))
            runtime_sources: Dict[str, Block] = dict()
            template: RmsModelTemplate | EmtModelTemplate | None = self.conversion_result.templates_by_root_dgs_id.get(root.ID, None)
            runtime: Block | None = self.conversion_result.models_by_root_dgs_id.get(root.ID, None)
            if canonical is None:
                pass
            else:
                if template is not None and runtime is not None:
                    runtime_slots.update(translate_slot_blocks_to_runtime(template.block, runtime, canonical))
                    runtime_sources.update(translate_slot_blocks_to_runtime(template.block, runtime, canonical_sources))
                else:
                    pass
                partitions: List[DgsModelPartition] = self.conversion_result.partitions_by_root_dgs_id.get(root.ID, list())
                for partition in partitions:
                    if partition.template is not None:
                        runtime_slots.update(translate_slot_blocks_to_runtime(partition.template.block, partition.device.rms_model, canonical))
                        runtime_sources.update(translate_slot_blocks_to_runtime(partition.template.block, partition.device.rms_model, canonical_sources))
                    else:
                        pass
                entries: List[ElmCompInstanceEntry] = get_unique_elmcomp_slot_entries(
                    extract_elmcomp_direct_instances(self.dgs_grid, root))
                slots: Dict[str, str] = dict()
                entry: ElmCompInstanceEntry
                for entry in entries:
                    if entry.slot_name is not None and entry.element_id is not None:
                        if entry.slot_name in slots:
                            raise ValueError("Ambiguous event slot in DGS composite")
                        else:
                            slots[entry.slot_name] = entry.element_id
                    else:
                        pass
                for entry in entries:
                    source_block: Block | None = runtime_slots.get(entry.slot_id, None)
                    definition: BlkDef | None = definitions.get(entry.type_id, None)
                    if entry.element_kind != "ElmDsl" or source_block is None or definition is None:
                        pass
                    else:
                        owners: List[DynamicDevice] = list(device for device in devices
                            if any(child is source_block for child in device.rms_model.get_all_blocks()))
                        if len(owners) != 1:
                            self.logger.add_warning("DGS event source has no unique physical host", device=entry.element_id)
                        else:
                            symbols: Dict[str, Var] = dict()
                            for names in (definition.inputs, definition.outputs, definition.internals, definition.states, definition.params):
                                for name in names:
                                    try:
                                        symbols[name] = find_event_variable(source_block, name)
                                    except ValueError:
                                        # Unused declarations are absent from executable blocks.
                                        pass
                                    else:
                                        pass
                            scopes.append(DgsEventScope(entry.element_id, source_block, slots, symbols, owners[0]))
                occurrence: DgsEventSource
                for index, occurrence in enumerate(source_occurrences):
                    source_block = runtime_sources.get(str(index), None)
                    owning_source_ids: List[str] = list(fid for fid in occurrence.path if fid in dsl_ids)
                    definition = definitions.get(occurrence.definition_id, None)
                    if source_block is None or len(owning_source_ids) == 0 or definition is None:
                        self.logger.add_warning("DGS value event occurrence has no exact runtime binding",
                                                device="/".join(occurrence.path))
                    else:
                        owning_source_id: str = owning_source_ids[-1]
                        # Direct formula occurrences were already registered above.
                        already_registered: bool = any(scope.source_id == owning_source_id
                            and scope.block is source_block for scope in scopes)
                        if already_registered:
                            for registered_scope in scopes:
                                if registered_scope.source_id == owning_source_id and registered_scope.block is source_block:
                                    bind_dgs_event_source(occurrence, registered_scope)
                                else:
                                    pass
                        else:
                            owners = list(device for device in devices
                                if any(child is source_block for child in device.rms_model.get_all_blocks()))
                            if len(owners) != 1:
                                self.logger.add_warning("DGS nested event source has no unique physical host", device=owning_source_id)
                            else:
                                symbols = dict()
                                for parent_scope in scopes:
                                    if parent_scope.source_id == owning_source_id and parent_scope.definition_id is None:
                                        symbols.update(parent_scope.variables)
                                    else:
                                        pass
                                for names in (definition.inputs, definition.outputs, definition.internals, definition.states, definition.params):
                                    for name in names:
                                        try:
                                            symbols[name] = find_event_variable(source_block, name)
                                        except ValueError:
                                            symbols.pop(name, None)
                                        else:
                                            pass
                                nested_scope: DgsEventScope = DgsEventScope(owning_source_id, source_block, slots, symbols,
                                    owners[0], definition_id=definition.ID)
                                bind_dgs_event_source(occurrence, nested_scope)
                                scopes.append(nested_scope)
        return import_dgs_events(self.dgs_grid, self.grid, scopes, self.logger)

    def bind_dgs_switch_event_runtime(self) -> int:
        """Connect imported guarded switch modes to physical RMS conduction states.

        Multiple physical switches can sit in series on one equipment object. Their
        exported binary positions are multiplied so opening either terminal removes
        that equipment from the fixed-size RMS equations.

        :return: Number of installed physical models connected to switch-event modes.
        """
        device_by_idtag: Dict[str, DynamicDevice] = dict()
        physical_device: DynamicDevice
        for physical_device in self.grid.get_branches_iter(
                add_vsc=False,
                add_hvdc=False,
                add_switch=True,
        ):
            device_by_idtag[physical_device.idtag] = physical_device

        modes_by_device_idtag: Dict[str, List[Var]] = dict()
        root_template: RmsModelTemplate | EmtModelTemplate
        root_block: Block
        logic_entry: object
        mode_block: Block
        mode_parameter: Var
        root_id: str
        for root_id, root_template in self.conversion_result.templates_by_root_dgs_id.items():
            if isinstance(root_template, RmsModelTemplate):
                pass
            else:
                raise ValueError(
                    "DGS RMS switch-event binding received a non-RMS template"
                )
            installed_model: Block | None = self.conversion_result.models_by_root_dgs_id.get(root_id, None)
            if installed_model is None:
                installed_model = root_template.block
            else:
                pass
            for root_block in installed_model.get_all_blocks():
                for logic_entry in root_block.procedural_logic:
                    if isinstance(logic_entry, DelayedSwitchEventLogic):
                        if logic_entry.command_closed:
                            self.logger.add_warning(
                                msg="DGS close-switch event binding is not supported",
                                device=logic_entry.name,
                                value=logic_entry.target_switch_idtag,
                            )
                        else:
                            matching_modes: List[Var] = list()
                            matching_mode_uids: Set[int] = set()
                            for mode_block in installed_model.get_all_blocks():
                                for mode_parameter in mode_block.mode_dict.keys():
                                    if mode_parameter.name == logic_entry.output_var_name:
                                        if mode_parameter.uid not in matching_mode_uids:
                                            matching_modes.append(mode_parameter)
                                            matching_mode_uids.add(mode_parameter.uid)
                                        else:
                                            pass
                                    else:
                                        pass
                            if len(matching_modes) == 1:
                                device_modes: List[Var] | None = modes_by_device_idtag.get(
                                    logic_entry.target_device_idtag,
                                    None,
                                )
                                if device_modes is None:
                                    device_modes = list()
                                    device_modes.append(matching_modes[0])
                                    modes_by_device_idtag[
                                        logic_entry.target_device_idtag
                                    ] = device_modes
                                else:
                                    mode_is_new: bool = True
                                    existing_device_mode: Var
                                    for existing_device_mode in device_modes:
                                        if existing_device_mode.uid == matching_modes[0].uid:
                                            mode_is_new = False
                                        else:
                                            pass
                                    if mode_is_new:
                                        device_modes.append(matching_modes[0])
                                    else:
                                        pass
                            else:
                                self.logger.add_warning(
                                    msg="DGS switch event mode is missing or ambiguous",
                                    device=logic_entry.name,
                                    value=(
                                        f"{logic_entry.output_var_name}; "
                                        f"matches={len(matching_modes)}"
                                    ),
                                )
                    else:
                        pass

        bound_count: int = 0
        device_idtag: str
        switch_modes: List[Var]
        for device_idtag, switch_modes in modes_by_device_idtag.items():
            physical_device = device_by_idtag.get(device_idtag, None)
            if physical_device is None or physical_device.rms_model.empty():
                self.logger.add_warning(
                    msg="DGS switch event physical target is unavailable",
                    device=device_idtag,
                )
            else:
                conduction_owner: Block | None
                conduction_parameter: Var | None
                conduction_owner, conduction_parameter = (
                    find_unique_rms_conduction_parameter(
                        block=physical_device.rms_model,
                    )
                )
                if conduction_owner is None or conduction_parameter is None:
                    self.logger.add_warning(
                        msg="DGS switch event target has no unique RMS conduction state",
                        device=device_idtag,
                    )
                else:
                    conduction_expression: Expr | Const = conduction_owner.event_dict[
                        conduction_parameter
                    ]
                    switch_mode: Var
                    for switch_mode in switch_modes:
                        conduction_expression = conduction_expression * switch_mode
                    conduction_owner.event_dict[conduction_parameter] = (
                        conduction_expression
                    )
                    bound_count += 1
        return bound_count

    def bind_dgs_logical_actuator_runtime(self) -> int:
        """Bind each complete logical actuator group as one atomic operation.
        :return: Number of passive actuator RMS models bound.
        """
        branches_by_root_id: Dict[str, List[Line | SeriesReactance]] = dict()
        open_resistance_by_root_id: Dict[str, float] = dict()
        conflicting_root_ids: set[str] = set()
        candidate_branch: object
        for candidate_branch in self.actuator_topology:
            if isinstance(candidate_branch, (Line, SeriesReactance)):
                root_id: str | None = (
                    get_import_field(
                        candidate_branch.rms_model,
                        DgsImportField.DGS_LOGICAL_ACTUATOR_ROOT_ID,
                        self.dynamic_model_import.get_import_metadata(),
                    )
                )
                resistance_ohm: float | None = (
                    get_import_field(
                        candidate_branch.rms_model,
                        DgsImportField.DGS_OPEN_RESISTANCE_OHM,
                        self.dynamic_model_import.get_import_metadata(),
                    )
                )
                if root_id is None:
                    pass
                else:
                    root_branches: List[Line | SeriesReactance] | None = (
                        branches_by_root_id.get(root_id, None)
                    )
                    if root_branches is None:
                        root_branches = list()
                        branches_by_root_id[root_id] = root_branches
                    else:
                        pass
                    root_branches.append(candidate_branch)

                    if (
                            resistance_ohm is not None
                            and math.isfinite(resistance_ohm)
                            and resistance_ohm > 0.0
                    ):
                        existing_resistance: float | None = (
                            open_resistance_by_root_id.get(root_id, None)
                        )
                        if existing_resistance is None:
                            open_resistance_by_root_id[root_id] = resistance_ohm
                        else:
                            if math.isclose(
                                    existing_resistance,
                                    resistance_ohm,
                                    rel_tol=1.0e-12,
                                    abs_tol=1.0e-12,
                            ):
                                pass
                            else:
                                conflicting_root_ids.add(root_id)
                    else:
                        pass
            else:
                pass

        bound_count: int = 0
        root_id: str
        for root_id in sorted(branches_by_root_id.keys()):
            root_template: RmsModelTemplate | None = self.conversion_result.templates_by_root_dgs_id.get(
                root_id,
                None,
            )
            template_gate_vars: List[Var] = list()
            template_resistance_vars: List[Var] = list()
            if isinstance(root_template, RmsModelTemplate):
                template_gate_vars = collect_unique_named_vars(
                    block=root_template.block,
                    variable_name="gate",
                )
                template_resistance_vars = collect_unique_named_vars(
                    block=root_template.block,
                    variable_name="R",
                )
            else:
                pass

            branch_plans: List[DgsLogicalActuatorBranchBindingPlan] = list()
            plan_is_complete: bool = True
            branch: Line | SeriesReactance
            for branch in branches_by_root_id[root_id]:
                branch_plan: DgsLogicalActuatorBranchBindingPlan | None = (
                    build_logical_actuator_branch_plan(
                        line=branch,
                        circuit=self.grid,
                        import_metadata=self.dynamic_model_import.get_import_metadata(),
                    )
                )
                if branch_plan is None:
                    plan_is_complete = False
                else:
                    branch_plans.append(branch_plan)

            if (
                    root_id in conflicting_root_ids
                    or not isinstance(root_template, RmsModelTemplate)
                    or root_template.block.empty()
                    or len(template_gate_vars) != 1
                    or len(template_resistance_vars) != 1
                    or not plan_is_complete
                    or len(branch_plans) == 0
            ):
                self.logger.add_warning(
                    msg="DGS logical actuator group is incomplete or contradictory",
                    device=root_id,
                    value=len(branch_plans),
                    expected_value=len(branches_by_root_id[root_id]),
                )
            else:
                controller_block: Block = duplicate_block(root_template.block, self.grid.var_factory)
                seed_applied: bool = seed_open_resistive_actuator(
                    block=controller_block,
                    open_resistance_ohm=open_resistance_by_root_id.get(root_id, None),
                )
                controller_gate_vars: List[Var] = collect_unique_named_vars(
                    block=controller_block,
                    variable_name="gate",
                )
                controller_resistance_vars: List[Var] = collect_unique_named_vars(
                    block=controller_block,
                    variable_name="R",
                )
                if (
                        seed_applied
                        and len(controller_gate_vars) == 1
                        and len(controller_resistance_vars) == 1
                ):
                    # The first branch owns the sole controller instance. Every
                    # other pole references its variables in the final RMS graph.
                    branch_plans[0].line.rms_model.add(controller_block)
                    self.conversion_result.models_by_root_dgs_id[root_id] = controller_block
                    # The rails and branches now carry their models: drive the
                    # controller inputs from its native DC meters.
                    actuator_lines: List[Line | SeriesReactance] = list(plan.line for plan in branch_plans)
                    common_bus: Bus | None = find_common_passive_bus(lines=actuator_lines)
                    if common_bus is not None:
                        self.dynamic_model_import.add_logical_actuator_measurements(
                            root_id=root_id, controller=controller_block,
                            branches=actuator_lines, common_bus=common_bus)
                    else:
                        pass
                    gate_expression: Expr = heaviside(controller_gate_vars[0])
                    branch_plan: DgsLogicalActuatorBranchBindingPlan
                    for branch_plan in branch_plans:
                        branch_plan.status_owner.event_dict[
                            branch_plan.status_var
                        ] = gate_expression
                        branch_plan.status_owner.procedural_logic.append(
                            sampled_value(
                                output=branch_plan.status_var,
                                source=gate_expression,
                                name=(
                                    f"project_{branch_plan.status_var.name}"
                                    "_from_gate"
                                ),
                            )
                        )

                        branch_plan.resistance_owner.parameters.pop(
                            branch_plan.resistance_parameter,
                            None,
                        )
                        resistance_expression: Expr = (
                                controller_resistance_vars[0]
                                / Const(branch_plan.impedance_base_ohm)
                        )
                        branch_plan.resistance_owner.event_dict[
                            branch_plan.resistance_parameter
                        ] = resistance_expression
                        branch_plan.resistance_owner.procedural_logic.append(
                            sampled_value(
                                output=branch_plan.resistance_parameter,
                                source=resistance_expression,
                                name=(
                                    f"project_{branch_plan.resistance_parameter.name}"
                                    "_from_resistance"
                                ),
                            )
                        )

                        if (
                                branch_plan.inductance_parameter is not None
                                and branch_plan.inductance_owner is not None
                                and branch_plan.inductance_pu_seconds is not None
                        ):
                            branch_plan.inductance_owner.parameters[
                                branch_plan.inductance_parameter
                            ] = Const(branch_plan.inductance_pu_seconds)
                        else:
                            pass
                        # A successfully bound branch remains outside the static
                        # admittance matrix because its RMS model represents the
                        # complete valve-plus-impedance assembly.
                        branch_plan.line.active = False
                        branch_plan.line.active_prof.fill(False)
                        bound_count += 1
                else:
                    self.logger.add_warning(
                        msg="DGS logical actuator controller initialization is incomplete",
                        device=root_id,
                    )

        return bound_count

    def get_unambiguous_elmcomp_direct_instances(
            self, entries: Iterable[ElmCompInstanceEntry],
    ) -> List[ElmCompInstanceEntry]:
        """Select complete pblk/pelm relations with one unique slot identifier.

        Incomplete relations remain available in the source catalogue, but cannot
        become executable children or provide runtime parameter values.

        :param entries: Extracted direct relations, including source gaps.
        :return: Complete relations whose slot identifier occurs exactly once.
        """
        unique_slot_entries: List[ElmCompInstanceEntry] = (
            get_unique_elmcomp_slot_entries(entries=entries)
        )
        selected_entries: List[ElmCompInstanceEntry] = list()
        entry: ElmCompInstanceEntry
        for entry in unique_slot_entries:
            if (
                    entry.element_id is None
                    or not entry.element_reference_is_resolved
            ):
                pass
            else:
                selected_entries.append(entry)

        return selected_entries

    def prepare_dgs_logical_actuator_topology(self) -> int:
        """Reconstruct zero-impedance valve placement for logical composites.

        PowerFactory frames may export valve slots without physical ``ElmValve``
        rows. The paired passive branch and voltage-measurement terminals still
        define the exact series topology. Replacing the isolated valve-side node by
        the measured rail is electrically equivalent once the passive RMS branch
        receives the exported gate status.

        :param circuit: Imported VeraGrid circuit.
        :param dgs_circuit: Parsed source DGS tables.
        :param templates_by_root_dgs_id: Registered RMS templates by exact root FID.
        :param logger: Import diagnostic sink.
        :return: Number of passive actuator branches prepared for RMS.
        """
        dgs_element_by_id: Dict[str, DGSElement] = self.dgs_grid.build_dgs_element_index()

        bus_by_id: Dict[str, Bus] = dict()
        bus: Bus
        for bus in self.grid.buses:
            bus_by_id[str(bus.idtag)] = bus

        line_by_id: Dict[str, Line | SeriesReactance] = dict()
        physical_branch: object
        for physical_branch in self.grid.get_branches_iter(
                add_vsc=False,
                add_hvdc=False,
                add_switch=False,
        ):
            if isinstance(physical_branch, (Line, SeriesReactance)):
                line_by_id[str(physical_branch.idtag)] = physical_branch
            else:
                pass

        prepared_count: int = 0
        source_root: ElmComp
        for source_root in self.dgs_grid.elmcomps:
            root_id: str = str(source_root.ID)
            if int(source_root.outserv) == 0:
                direct_entries: List[ElmCompInstanceEntry] = (
                    self.get_unambiguous_elmcomp_direct_instances(
                        entries=extract_elmcomp_direct_instances(
                            circuit=self.dgs_grid,
                            root_element=source_root,
                        )
                    )
                )
                passive_entries: List[ElmCompInstanceEntry] = list()
                voltage_entries: List[ElmCompInstanceEntry] = list()
                direct_entry: ElmCompInstanceEntry
                for direct_entry in direct_entries:
                    if direct_entry.element_kind == "ElmSind":
                        passive_entries.append(direct_entry)
                    else:
                        if direct_entry.element_kind == "StaVmea":
                            voltage_entries.append(direct_entry)
                        else:
                            pass

                passive_entries.sort(key=_entry_slot_sort_key)
                voltage_entries.sort(key=_entry_slot_sort_key)
                passive_lines: List[Line | SeriesReactance] = list()
                passive_entry: ElmCompInstanceEntry
                for passive_entry in passive_entries:
                    passive_source_id: str | None = passive_entry.element_id
                    passive_line: Line | SeriesReactance | None = (
                        line_by_id.get(passive_source_id, None)
                        if passive_source_id is not None
                        else None
                    )
                    if passive_line is None:
                        pass
                    else:
                        passive_lines.append(passive_line)

                common_bus: Bus | None = find_common_passive_bus(lines=passive_lines)
                if (
                        common_bus is None
                        or len(passive_lines) == 0
                        or len(passive_lines) != len(passive_entries)
                        or len(passive_lines) != len(voltage_entries)
                ):
                    if len(passive_entries) > 0:
                        self.logger.add_warning(
                            msg="DGS logical actuator topology is ambiguous",
                            device=source_root.loc_name,
                            value=(
                                f"lines={len(passive_lines)}, "
                                f"meters={len(voltage_entries)}"
                            ),
                            expected_value=f"ElmSind={len(passive_entries)}",
                        )
                    else:
                        pass
                else:
                    rail_buses: List[Bus | None] = list(
                        None for passive_line in passive_lines
                    )
                    open_resistance_by_pair: List[float | None] = list(
                        None for passive_line in passive_lines
                    )
                    topology_is_complete: bool = True
                    root_open_resistance_ohm: float | None = None
                    resistance_is_coherent: bool = True
                    physical_resistance_declared: bool = False
                    legacy_resistance_omitted: bool = False
                    pair_index: int
                    for pair_index, passive_line in enumerate(passive_lines):
                        passive_source_id: str | None = passive_entries[
                            pair_index
                        ].element_id
                        passive_source_element: DGSElement | None = (
                            dgs_element_by_id.get(passive_source_id, None)
                            if passive_source_id is not None
                            else None
                        )
                        if isinstance(passive_source_element, ElmSind):
                            if passive_source_element.initial_resistance_column_declared:
                                physical_resistance_declared = True
                                if (
                                        passive_source_element.Rin is not None
                                        and math.isfinite(passive_source_element.Rin)
                                        and passive_source_element.Rin > 0.0
                                ):
                                    pair_resistance_ohm: float = float(
                                        passive_source_element.Rin
                                    )
                                    open_resistance_by_pair[pair_index] = pair_resistance_ohm
                                    if root_open_resistance_ohm is None:
                                        root_open_resistance_ohm = pair_resistance_ohm
                                    else:
                                        if math.isclose(
                                                root_open_resistance_ohm,
                                                pair_resistance_ohm,
                                                rel_tol=1.0e-12,
                                                abs_tol=1.0e-12,
                                        ):
                                            pass
                                        else:
                                            resistance_is_coherent = False
                                else:
                                    topology_is_complete = False
                                    self.logger.add_warning(
                                        msg="DGS logical actuator has invalid physical open resistance",
                                        device=passive_source_id,
                                        value=passive_source_element.Rin,
                                    )
                            else:
                                legacy_resistance_omitted = True
                        else:
                            topology_is_complete = False
                            self.logger.add_warning(
                                msg="DGS logical actuator physical source could not be resolved",
                                device=passive_source_id,
                            )

                        voltage_source_id: str | None = voltage_entries[
                            pair_index
                        ].element_id
                        voltage_meter: DGSElement | None = (
                            dgs_element_by_id.get(voltage_source_id, None)
                            if voltage_source_id is not None
                            else None
                        )
                        terminal_id: str | None = (
                            resolve_terminal_id(
                                pointer_id=voltage_meter.pbusbar,
                                dgs_element_by_id=dgs_element_by_id,
                            )
                            if isinstance(voltage_meter, StaVmea)
                            else None
                        )
                        rail_bus: Bus | None = (
                            bus_by_id.get(terminal_id, None)
                            if terminal_id is not None
                            else None
                        )
                        if rail_bus is None:
                            topology_is_complete = False
                            self.logger.add_warning(
                                msg="DGS logical actuator rail could not be resolved",
                                device=passive_line.name,
                                value=voltage_source_id,
                            )
                        else:
                            rail_buses[pair_index] = rail_bus
                            if (
                                    passive_line.bus_from is common_bus
                                    or passive_line.bus_to is common_bus
                            ):
                                pass
                            else:
                                topology_is_complete = False
                                self.logger.add_warning(
                                    msg="DGS passive actuator does not touch the shared node",
                                    device=passive_line.name,
                                    value=root_id,
                                )
                    if resistance_is_coherent:
                        pass
                    else:
                        topology_is_complete = False
                        self.logger.add_warning(
                            msg="DGS logical actuator has conflicting physical open resistances",
                            device=root_id,
                        )
                    if physical_resistance_declared and legacy_resistance_omitted:
                        topology_is_complete = False
                        self.logger.add_warning(
                            msg="DGS logical actuator mixes enriched and legacy resistance evidence",
                            device=root_id,
                        )
                    else:
                        pass
                    if topology_is_complete:
                        for pair_index, passive_line in enumerate(passive_lines):
                            rail_bus = rail_buses[pair_index]
                            if rail_bus is not None:
                                if passive_line.bus_from is common_bus:
                                    passive_line.bus_to = rail_bus
                                else:
                                    passive_line.bus_from = rail_bus

                                # The retained impedance is only one part of the
                                # PowerFactory valve-plus-impedance assembly. An
                                # exported in-service ElmSind must therefore not
                                # enter the static power flow by itself when the
                                # omitted ElmValve is open. Keep the physical shell
                                # out of the static admittance matrix. The DAE RMS
                                # formulation compiles every non-empty branch model,
                                # where gate and resistance are projected from the
                                # logical controller.
                                passive_line.active = False
                                passive_line.active_prof.fill(False)
                                self.actuator_topology[passive_line] = (
                                    root_id, open_resistance_by_pair[pair_index],
                                )
                                prepared_count += 1
                            else:
                                pass
                    else:
                        pass
            else:
                pass
        return prepared_count

    def prepare_dgs_rms_device(
            self,
            device: DynamicDevice,
            ideal_ac_connector_constraint_ids: Set[str],
            load_sources: Dict[str, ElmLod],
            registered_template_ids: Set[str],
            source_elements: Dict[str, DGSElement],
            controlled_source_ids: Set[str]) -> None:
        """Instantiate a standard template and register its concrete model.

        :param device: Static device whose model is prepared.
        :param ideal_ac_connector_constraint_ids: Independent ideal voltage constraints.
        :param load_sources: First exported ElmLod of each DGS ID.
        :param source_elements: Independent equipment and type records for RMS.
        :param controlled_source_ids: Equipment reserved for active composites.
        :param registered_template_ids: idtags of the circuit RMS templates, kept in step with the circuit.
        :return: None.
        """
        if device.rms_model.empty():
            load_source = load_sources.get(str(device.idtag), None)
            source = resolve_dgs_elmgenstat_source(str(device.idtag), self.dgs_grid.elmgenstats)
            if load_source is not None:
                type_id = ref_id(load_source.typ_id)
                typ = next((row for row in self.dgs_grid.typlods if row.ID == type_id), None)
                try:
                    if type_id and typ is None:
                        raise ValueError('Referenced TypLod was not exported')
                    if typ is not None and typ.lodst is None:
                        self.logger.add_warning(msg='DGS ElmLod RMS settings absent; using static impedance fallback', device=device.name)
                    template = build_dgs_load_template(self.grid.var_factory,load_source,typ,self.grid.fBase)
                except ValueError as error:
                    self.logger.add_error(msg='DGS ElmLod RMS model unsupported; device kept inactive', device=device.name, value=str(error))
                    device.active = False
                    template = None
            elif source is not None:
                if source.outserv != 0 and not device.active:
                    # Native controller import deliberately skips unavailable
                    # equipment. Its unused automatic selector is not evidence
                    # of missing signals in the active dynamic network.
                    template = None
                else:
                    has_controller: bool = any(root.outserv == 0 and any(
                        str(reference).strip().lstrip('#') == source.ID for reference in root.pelm
                        if reference is not None) for root in self.dgs_grid.elmcomps)
                    template = build_dgs_elmgenstat_fallback(
                        self.grid, device, source, self.logger, has_controller=has_controller)
            else:
                template = build_dgs_default_rms_template(
                    circuit=self.grid,
                    device=device,
                    external_grid_source_ids=self.external_grid_source_ids,
                    elmgenstat_source_ids=self.elm_gen_stat_source_ids,
                    elmsym_source_ids=self.elm_sym_source_ids,
                    typeless_elmlod_source_ids=self.typeless_elm_lod_source_ids,
                    ideal_ac_connector_constraint_ids=ideal_ac_connector_constraint_ids,
                    source_elements=source_elements,
                    controlled_source_ids=controlled_source_ids,
                    logger=self.logger,
                    standard_ac_templates=self.dynamic_model_import.standard_ac_templates,
                )
            if template is None:
                if device.active:
                    self.logger.add_warning(msg="DGS device has no standard RMS shell",
                                            device=device.name, device_class=device.device_type.value)
                else:
                    self.logger.add_info(msg="Out-of-service DGS device has no RMS model",
                                         device=device.name, device_class=device.device_type.value)
            else:
                assign_import_template(device, template)
                bind_dgs_branch_conduction_status(device)
                # Templates compare by idtag, so the idtag set answers the same
                # membership as the circuit list without traversing it.
                if template.idtag not in registered_template_ids:
                    self.grid.add_rms_model(template)
                    registered_template_ids.add(template.idtag)
                else:
                    pass
        else:
            pass

        # Topology evidence belongs to the installed branch, never its template.
        actuator: Tuple[str, float | None] | None = self.actuator_topology.get(device, None)
        if actuator is not None and not device.rms_model.empty():
            set_import_field(device.rms_model, DgsImportField.DGS_LOGICAL_ACTUATOR_ROOT_ID,
                             actuator[0], self.dynamic_model_import.get_import_metadata())
            set_import_field(device.rms_model, DgsImportField.DGS_OPEN_RESISTANCE_OHM,
                             actuator[1], self.dynamic_model_import.get_import_metadata())
        else:
            pass

    def prepare_dgs_circuit_for_rms(self) -> None:
        """
        Instantiate missing standard RMS models after one massive DGS import.

        Imported models take priority. Each missing model is instantiated as soon
        as its template is selected; metadata records the installed block UID.

        :return: None.
        """

        bus: Bus
        branch_devices: List[DynamicDevice] = list(
            self.grid.get_branches_iter(
                add_vsc=False,
                add_hvdc=False,
                add_switch=True,
            )
        )
        ideal_ac_connector_constraint_ids: Set[str] = (
            select_ideal_ac_connector_constraint_ids(
                circuit=self.grid,
                branch_devices=branch_devices,
            )
        )
        injection_devices: List[DynamicDevice] = list(self.grid.get_injection_devices_iter())
        device: DynamicDevice
        dc_bus_capacitance: Dict[Bus, float] = dict()

        # Split each active physical cable capacitance equally between its terminal
        # nodes, which is the standard lumped pi representation used by RMS.
        for bus in self.grid.buses:
            dc_bus_capacitance[bus] = 0.0
        dc_line: DcLine
        for dc_line in self.grid.dc_lines:
            if dc_line.active:
                dynamic_values: tuple[float, float] = dc_line.get_dynamic_values_pu_seconds(
                    Sbase=float(self.grid.Sbase),
                    logger=self.logger,
                )
                terminal_capacitance: float = 0.5 * max(
                    0.0,
                    float(dynamic_values[1]),
                )
                dc_bus_capacitance[dc_line.bus_from] += terminal_capacitance
                dc_bus_capacitance[dc_line.bus_to] += terminal_capacitance
            else:
                pass

        # A native monopolar converter places its exported cell energy directly at
        # its single DC terminal.  Add it to the same nodal coefficient as cable
        # shunts so the solver advances one physical voltage state rather than two
        # constrained copies of the same DC-link voltage.
        converter: VSC
        for converter in self.grid.get_vsc():
            converter_capacitance: float = (
                get_monopolar_vsc_dc_capacitance_pu_seconds(
                    converter=converter,
                    system_base_mva=float(self.grid.Sbase),
                )
            )
            if converter_capacitance > 0.0:
                dc_bus_capacitance[converter.bus_from] += converter_capacitance
            else:
                pass

        # Every device template connects against an existing bus shell, so buses are
        # initialized first and only when an imported model has not already done it.
        for bus in self.grid.buses:
            if bus.is_dc and not bus.is_grounded:
                bus_capacitance: float = dc_bus_capacitance.get(bus, 0.0)
            else:
                bus_capacitance = 0.0
            vdc_shell_var: Var | None = bus.rms_model.external_mapping.get(
                VarPowerFlowReferenceType.Vdc,
                None,
            )
            is_replaceable_dc_shell: bool = (
                    bus_capacitance > 0.0
                    and vdc_shell_var is not None
                    and len(bus.rms_model.state_vars) == 0
                    and len(bus.rms_model.algebraic_vars) == 1
                    and len(bus.rms_model.algebraic_eqs) == 0
                    and len(bus.rms_model.children) == 0
            )
            if bus.rms_model.empty():
                initialize_bus_rms(
                    bus=bus,
                    vf=self.grid.var_factory,
                    dc_shunt_capacitance_pu_seconds=bus_capacitance,
                )

            elif is_replaceable_dc_shell and vdc_shell_var is not None:
                # Dynamic association has already connected controller inputs to
                # this exact Vdc UID. Promote the existing variable in place so no
                # imported symbolic connection is invalidated by a replacement.
                promote_dc_bus_voltage_to_capacitive_state(
                    bus_rms_model=bus.rms_model,
                    vf=self.grid.var_factory,
                    dc_shunt_capacitance_pu_seconds=bus_capacitance,
                )

            else:
                pass

        # One lookup per device instead of one scan of the exported loads and of
        # the circuit templates; the first ElmLod of an ID wins, as before.
        load_sources: Dict[str, ElmLod] = dict()
        load_row: ElmLod
        for load_row in self.dgs_grid.elmlods:
            if load_row.ID not in load_sources:
                load_sources[load_row.ID] = load_row
            else:
                pass
        # Source equations belong to RMS preparation, after composite assignment.
        source_elements: Dict[str, DGSElement] = dict()
        controlled_source_ids: Set[str] = set()
        if self.dynamic_simulation_mode == DynamicSimulationMode.RMS:
            source_elements, controlled_source_ids = build_dgs_rms_equipment_sources(self.dgs_grid)
        else:
            pass
        registered_template_ids: Set[str] = set(template.idtag for template in self.grid.rms_models)

        # Branches are connected before injections so all passive network equations
        # are available when the RMS problem compiles its nodal balances.
        for device in branch_devices:
            self.prepare_dgs_rms_device(
                device=device,
                ideal_ac_connector_constraint_ids=ideal_ac_connector_constraint_ids,
                load_sources=load_sources,
                registered_template_ids=registered_template_ids,
                source_elements=source_elements,
                controlled_source_ids=controlled_source_ids,
            )

        for device in self.grid.get_vsc():
            self.prepare_dgs_rms_device(
                device=device,
                ideal_ac_connector_constraint_ids=ideal_ac_connector_constraint_ids,
                load_sources=load_sources,
                registered_template_ids=registered_template_ids,
                source_elements=source_elements,
                controlled_source_ids=controlled_source_ids,
            )

        for device in injection_devices:
            self.prepare_dgs_rms_device(
                device=device,
                ideal_ac_connector_constraint_ids=ideal_ac_connector_constraint_ids,
                load_sources=load_sources,
                registered_template_ids=registered_template_ids,
                source_elements=source_elements,
                controlled_source_ids=controlled_source_ids,
            )

    def complete_model_references(self) -> None:
        """Connect machine frames using the definitive device-owned variables.

        :return: None.
        """
        self.dynamic_model_import.connect_measurement_sources()
        if self.dynamic_simulation_mode == DynamicSimulationMode.RMS:
            self.connect_dc_equipment_commands()
        else:
            pass
        bind_dgs_shared_instances(
            circuit=self.grid,
            dgs_circuit=self.dgs_grid,
            templates_by_root_dgs_id=self.conversion_result.templates_by_root_dgs_id,
            child_blocks_by_root_and_slot_id=self.conversion_result.child_blocks_by_root_and_slot_id,
            logger=self.logger,
        )
        bind_dgs_elmsym_reference_frequencies(
            circuit=self.grid,
            branch_devices=list(self.grid.get_branches_iter(add_vsc=False, add_hvdc=False, add_switch=True)),
            elmsym_reference_source_ids=self.elm_sym_reference_source_ids,
            logger=self.logger,
            import_metadata=self.dynamic_model_import.get_import_metadata(),
        )

    def prepare_dc_equipment_commands(self) -> None:
        """Install DC command models before connecting the definitive RMS instances.

        :return: None.
        """
        sources: dict[str, ElmDcibi] = dict(
            (source.ID, source) for source in self.dgs_grid.elmdcibis if not source.outserv)
        valves: dict[str, ElmValve] = dict(
            (valve.ID, valve) for valve in self.dgs_grid.elmvalves if not valve.outserv)
        if not sources and not valves:
            return
        else:
            pass
        poles: dict[str, CurrentInjection] = dict(
            (pole.idtag, pole) for pole in self.grid.get_current_injections())
        switches: dict[str, Switch] = dict(
            (switch.idtag, switch) for switch in self.grid.get_switches() if switch.idtag in valves)
        owners: dict[int, DynamicDevice] = dict()
        devices: list[DynamicDevice]
        device: DynamicDevice
        block: Block
        for devices in (self.grid.get_injection_devices(), self.grid.get_vsc()):
            for device in devices:
                for block in device.rms_model.get_all_blocks():
                    owners[id(block)] = device

        connection_map: DgsDynamicConnectionMap = build_dynamic_connection_map(self.dgs_grid)
        root: ElmComp
        for root in self.dgs_grid.elmcomps:
            canonical: dict[str, Block] | None = self.conversion_result.child_blocks_by_root_and_slot_id.get(root.ID)
            if root.outserv or canonical is None or (
                    sources.keys().isdisjoint(root.pelm) and switches.keys().isdisjoint(root.pelm)):
                pass
            else:
                self.prepare_dc_equipment_root(
                    root, canonical, connection_map, sources, poles, valves, switches, owners)

    def prepare_dc_equipment_root(
            self, root: ElmComp, canonical: dict[str, Block], connection_map: DgsDynamicConnectionMap,
            sources: dict[str, ElmDcibi], poles: dict[str, CurrentInjection],
            valves: dict[str, ElmValve], switches: dict[str, Switch], owners: dict[int, DynamicDevice]) -> None:
        """Prepare DC equipment whose command ports have an exported producer.

        :param root: Active composite containing a current source.
        :param canonical: Canonical controller blocks by slot.
        :param connection_map: Source cable and slot identities.
        :param sources: Active native current sources by FID.
        :param poles: Imported terminal injections by device ID.
        :param valves: Active native valve records by FID.
        :param switches: Imported valve switches by FID.
        :param owners: Runtime controller block owners.
        :return: None.
        """
        runtime_slots: dict[str, Block] = dict()
        template: RmsModelTemplate | EmtModelTemplate | None = (
            self.conversion_result.templates_by_root_dgs_id.get(root.ID))
        runtime: Block | None = self.conversion_result.models_by_root_dgs_id.get(root.ID)
        if isinstance(template, RmsModelTemplate) and runtime is not None:
            runtime_slots.update(translate_slot_blocks_to_runtime(template.block, runtime, canonical))
        else:
            pass
        partition: DgsModelPartition
        for partition in self.conversion_result.partitions_by_root_dgs_id.get(root.ID, list()):
            if partition.template is not None:
                runtime_slots.update(translate_slot_blocks_to_runtime(
                    partition.template.block, partition.device.rms_model, canonical))
            else:
                pass

        # Resolve native cables before replacing either terminal's static RMS shell.
        factory: VarFactory = VarFactory()
        path: tuple[str, ...] = (root.ID,)
        bindings: DgsVariableBindings = DgsVariableBindings(connection_map, factory, path)
        endpoints: dict[int, ElmDcibi | ElmValve] = dict()
        entry: ElmCompInstanceEntry
        source: ElmDcibi | ElmValve | None
        for entry in get_unique_elmcomp_slot_entries(extract_elmcomp_direct_instances(self.dgs_grid, root)):
            if entry.element_id is None or entry.slot_id is None:
                pass
            else:
                block: Block | None = runtime_slots.get(entry.slot_id)
                source = sources.get(entry.element_id)
                if source is not None and (not source.c_pmod or ref_id(source.c_pmod) == root.ID):
                    port_name: str = "i0dc"
                elif entry.element_id in switches:
                    source = valves[entry.element_id]
                    port_name = "gate"
                else:
                    port_name = ""

                if source is not None and port_name:
                    command: Var = factory.add_var(port_name)
                    endpoint: Block = Block(in_vars=list((command,)))
                    bindings.register_named_interface(
                        path + (entry.element_id,), endpoint, {port_name: command})
                    endpoints[id(endpoint)] = source
                elif block is not None:
                    bindings.register_interface(path + (entry.element_id,), block)
                else:
                    pass

        # A routed or aliased cable can report more than one edge to the same port.
        connected_sources: set[str] = set()
        for producer, consumer, kind in bindings.mapped_connections(path, include_aliases=False):
            source = endpoints.get(id(consumer.owner))
            owner: DynamicDevice | None = owners.get(id(producer.owner))
            if source is not None and source.ID not in connected_sources and owner is not None and kind in (
                    DgsRelationKind.CABLE, DgsRelationKind.ROUTE, DgsRelationKind.SIGNAL_ALIAS):
                if isinstance(source, ElmDcibi):
                    terminal1: CurrentInjection | None = poles.get(f"{source.ID}:1")
                    terminal2: CurrentInjection | None = poles.get(f"{source.ID}:2")
                    if terminal1 is not None and terminal2 is not None and source.Inom is not None:
                        for pole, sign in ((terminal1, 1.0), (terminal2, -1.0)):
                            signed_base: float = sign * source.Inom * pole.bus.Vnom / (1000.0 * self.grid.Sbase)
                            controlled: RmsModelTemplate = build_dc_constant_current_rms_template(
                                self.grid.var_factory, commanded_current_base_pu=signed_base)
                            self.prepare_dc_command_model(pole, controlled, "i0dc", owner, producer.variable)
                    else:
                        self.logger.add_warning("DGS i0dc could not bind both terminal injections", device=source.loc_name)
                else:
                    valve: Switch = switches[source.ID]
                    if (source.Ron is not None and math.isfinite(source.Ron) and source.Ron >= 0.0
                            and source.Uf in (None, 0.0)
                            and (source.iopt_snubber != 1 or source.Cp in (None, 0.0))
                            and valve.bus_from.Vnom > 0.0
                            and math.isclose(valve.bus_from.Vnom, valve.bus_to.Vnom)):
                        resistance: float = source.Ron * self.grid.Sbase / valve.bus_from.Vnom ** 2
                        # PowerFactory never blocks a valve ideally: with Goff = 0 the
                        # T4 reference load flow shows 5.75e-7 A through each blocked
                        # valve at 575 V, i.e. 1e-9 S. A positive Goff is used as given.
                        off_conductance_siemens: float = (
                            source.Goff if source.Goff is not None and math.isfinite(source.Goff)
                            and source.Goff > 0.0 else 1e-9)
                        off_conductance: float = (off_conductance_siemens * valve.bus_from.Vnom ** 2
                                                  / self.grid.Sbase)
                        controlled = build_dc_valve_rms_template(
                            self.grid.var_factory, resistance_pu=resistance,
                            off_conductance_pu=off_conductance)
                        self.prepare_dc_command_model(valve, controlled, "gate", owner, producer.variable)
                    else:
                        self.logger.add_warning("DGS gate-controlled valve parameters are unsupported",
                                                device=source.loc_name)
                connected_sources.add(source.ID)
            else:
                pass

    def prepare_dc_command_model(self, device: DynamicDevice, template: RmsModelTemplate, port_name: str,
                                 owner: DynamicDevice, producer: Var) -> None:
        """Install a command receiver and record its pending connection.

        :param device: Receiving physical equipment.
        :param template: RMS model exposing the native command port.
        :param port_name: Native scalar command name.
        :param owner: Device owning the actual controller output.
        :param producer: Runtime variable driving the cable.
        :return: None.
        """
        assign_import_template(device, template)
        self.grid.add_rms_model(template)
        port: Var = next(variable for variable in device.rms_model.in_vars if variable.name == port_name)
        self.dc_command_connections[device] = (port, owner, producer)

    def connect_dc_equipment_commands(self) -> None:
        """Connect prepared DC ports in the final device reference phase.

        :return: None.
        """
        device: DynamicDevice
        port: Var
        owner: DynamicDevice
        producer: Var
        for device, (port, owner, producer) in self.dc_command_connections.items():
            model: Block = device.rms_model
            link: Block = add_interconnection_block(model, self.grid.var_factory, owner, list((producer,)))
            self.grid.var_factory.add_connection(var_to_subs=port, incoming_var=link.out_vars[0])
            # Preserve the link when the device model is materialized again.
            template: RmsModelTemplate | None = device.rms_template
            if template is not None:
                template.block = model.copy()
            else:
                pass
        self.dc_command_connections.clear()

    def classify_static_dev_and_build_missing_models(self) -> None:
        """Classify source equipment before topology and template construction.

        :return: None.
        """
        external_grid_source: ElmXnet
        for external_grid_source in self.dgs_grid.elmxnets:
            if external_grid_source.ID == "":
                pass
            else:
                self.external_grid_source_ids.add(external_grid_source.ID)

        # ElmVac voltage sources share the ElmXnet RMS law. Only those imported as
        # a Generator with impedance receive the Thevenin template; the rest are
        # ExternalGrid devices, whose template does not depend on this set.
        voltage_source: ElmVac
        for voltage_source in self.dgs_grid.elmvacs:
            if voltage_source.ID != "" and voltage_source.itype == 0:
                self.external_grid_source_ids.add(voltage_source.ID)
            else:
                pass

        elm_gen_stat_source: ElmGenstat
        for elm_gen_stat_source in self.dgs_grid.elmgenstats:
            if elm_gen_stat_source.ID == "":
                pass
            else:
                self.elm_gen_stat_source_ids.add(elm_gen_stat_source.ID)

        self.elm_sym_reference_source_ids.clear()
        elm_sym_source: ElmSym
        for elm_sym_source in self.dgs_grid.elmsyms:
            if elm_sym_source.ID == "":
                pass
            else:
                self.elm_sym_source_ids.add(elm_sym_source.ID)
                if int(elm_sym_source.ip_ctrl) == 1:
                    self.elm_sym_reference_source_ids.add(elm_sym_source.ID)
                else:
                    pass

        elmlod_source: ElmLod
        for elmlod_source in self.dgs_grid.elmlods:
            if (
                    elmlod_source.ID != ""
                    and ref_id(elmlod_source.typ_id) in {None, ""}
            ):
                self.typeless_elm_lod_source_ids.add(elmlod_source.ID)
            else:
                pass
