# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

import math
from enum import Enum, auto

from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices.branches.elmscap import ElmScap
from VeraGridEngine.IO.dgs.devices.injections.elmasm import ElmAsm
from VeraGridEngine.IO.dgs.devices.injections.elmdcibi import ElmDcibi
from VeraGridEngine.IO.dgs.devices.injections.elmgenstat import ElmGenstat
from VeraGridEngine.IO.dgs.devices.injections.elmsvs import ElmSvs
from VeraGridEngine.IO.dgs.devices.types.typasmo import TypAsmo

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit

from typing import Dict, List, Set, Tuple, Sequence

from VeraGridEngine.basic_structures import Logger


from VeraGridEngine.IO.dgs.parser.equipment.dgs_asm import build_dgs_asm_template
from VeraGridEngine.IO.dgs.parser.dynamics.models.dgs_adapter_block_from_native_dgs import build_dgs_elmgenstat_voltage_block
from VeraGridEngine.IO.dgs.parser.dynamics.models.dgs_genstat_protection import apply_genstat_voltage_protection
from VeraGridEngine.Devices.Branches.dc_line import DcLine
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Branches.series_reactance import SeriesReactance
from VeraGridEngine.Devices.Branches.switch import Switch
from VeraGridEngine.Devices.Branches.transformer import Transformer2W
from VeraGridEngine.Devices.Branches.vsc import VSC
from VeraGridEngine.Devices.Dynamic.emt_template import EmtModelTemplate
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Injections.battery import Battery
from VeraGridEngine.Devices.Injections.controllable_shunt import ControllableShunt
from VeraGridEngine.Devices.Injections.current_injection import CurrentInjection
from VeraGridEngine.Devices.Injections.external_grid import ExternalGrid
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.Injections.shunt import Shunt
from VeraGridEngine.Devices.Injections.static_generator import StaticGenerator
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Parents.dynamic_parent import DynamicDevice
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.enumerations import (
    ConverterControlType,
    GeneratorType,
    DeviceType,
    ParamPowerFlowReferenceType,
    VarPowerFlowReferenceType,
    DgsImportField,
)
from VeraGridEngine.Templates.Rms.synchronous_machines.genrow_rms_template import get_genrow_rms_template
from VeraGridEngine.Templates.Rms.dc_line.dc_voltage_source import build_dc_constant_current_rms_template
from VeraGridEngine.Templates.Rms.line.line_rms_template import (
    get_dc_capacitor_rms_template,
    get_dc_line_rms_template,
    get_ideal_ac_connector_rms_template,
    get_line_rms_template,
)
from VeraGridEngine.Templates.Rms.load_characteristics.load_rms_template import (
    get_load_rms_template,
    get_voltage_dependent_power_rms_template,
)
from VeraGridEngine.enumerations import VoltageDependentPowerModel
from VeraGridEngine.Templates.Rms.buses.shunt_template import get_shunt_template, get_dc_shunt_template
from VeraGridEngine.Templates.Rms.transformers.transformer_rms_template import (
    get_ideal_transformer2w_rms,
    get_transformer2w_rms,
)
from VeraGridEngine.Templates.Rms.common.voltage_source_template import (
    VoltageSourceBuild,
    build_thevenin_voltage_source,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import (
    initialize_bus_rms,
    promote_dc_bus_voltage_to_capacitive_state,
)
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.Utils.procedural_logic import DelayedSwitchEventLogic
import VeraGridEngine.Utils.Symbolic.symbolic as sym

from VeraGridEngine.IO.dgs.parser.core.dgs_import_metadata import (
    DgsImportMetadata,
    assign_import_template,
    get_import_field,
)


class DgsRmsPreparationReport:
    """
    Store the deterministic outcome of DGS RMS-shell preparation.

    This report distinguishes newly prepared physical devices from devices that
    already carried an imported model and unsupported physical classes that were
    left untouched.
    """

    __slots__ = (
        "_prepared_bus_count",
        "_prepared_device_count",
        "_preserved_device_count",
        "_unsupported_device_count",
        "_failed_device_count",
    )

    def __init__(self) -> None:
        """Initialize all preparation counters to zero."""
        self._prepared_bus_count: int = 0
        self._prepared_device_count: int = 0
        self._preserved_device_count: int = 0
        self._unsupported_device_count: int = 0
        self._failed_device_count: int = 0

    def record_prepared_bus(self) -> None:
        """Record one bus shell created by the preparation stage."""
        self._prepared_bus_count += 1

    def record_prepared_device(self) -> None:
        """Record one physical-device shell created by the preparation stage."""
        self._prepared_device_count += 1

    def record_preserved_device(self) -> None:
        """Record one pre-existing physical-device model left unchanged."""
        self._preserved_device_count += 1

    def record_unsupported_device(self) -> None:
        """Record one unsupported physical class left unchanged."""
        self._unsupported_device_count += 1

    def record_failed_device(self) -> None:
        """Record one handled per-device preparation failure."""
        self._failed_device_count += 1

    def get_prepared_bus_count(self) -> int:
        """Return the number of newly initialized bus shells."""
        return self._prepared_bus_count

    def get_prepared_device_count(self) -> int:
        """Return the number of newly initialized device shells."""
        return self._prepared_device_count

    def get_preserved_device_count(self) -> int:
        """Return the number of imported models preserved unchanged."""
        return self._preserved_device_count

    def get_unsupported_device_count(self) -> int:
        """Return the number of unsupported device classes."""
        return self._unsupported_device_count

    def get_failed_device_count(self) -> int:
        """Return the number of handled device preparation failures."""
        return self._failed_device_count


class _BusUnionFind:
    """Track deterministic AC-bus components during ideal-link contraction."""

    __slots__ = ("_parent", "_rank")

    def __init__(self, buses: List[Bus]) -> None:
        """Initialize one singleton component per imported bus.

        :param buses: Imported buses in stable circuit order.
        :return: None.
        """
        self._parent: Dict[Bus, Bus] = dict()
        self._rank: Dict[Bus, int] = dict()
        bus: Bus
        for bus in buses:
            self._parent[bus] = bus
            self._rank[bus] = 0
        else:
            pass

    def find(self, bus: Bus) -> Bus:
        """Return and compress the representative of one bus component.

        :param bus: Bus whose topology representative is required.
        :return: Deterministic representative bus.
        """
        root: Bus = bus
        while self._parent[root] is not root:
            root = self._parent[root]
        else:
            pass
        cursor: Bus = bus
        next_bus: Bus
        while self._parent[cursor] is not cursor:
            next_bus = self._parent[cursor]
            self._parent[cursor] = root
            cursor = next_bus
        else:
            pass
        return root

    def union(self, bus_from: Bus, bus_to: Bus) -> bool:
        """Join components and report whether the link enters the forest.

        :param bus_from: First terminal bus.
        :param bus_to: Second terminal bus.
        :return: ``True`` when the connector joins distinct components.
        """
        root_from: Bus = self.find(bus=bus_from)
        root_to: Bus = self.find(bus=bus_to)
        if root_from is root_to:
            return False
        else:
            rank_from: int = self._rank[root_from]
            rank_to: int = self._rank[root_to]
            if rank_from < rank_to:
                self._parent[root_from] = root_to
            else:
                self._parent[root_to] = root_from
                if rank_from == rank_to:
                    self._rank[root_from] = rank_from + 1
                else:
                    pass
            return True


def select_ideal_ac_connector_constraint_ids(
        circuit: MultiCircuit,
        branch_devices: List[DynamicDevice],
) -> Set[str]:
    """Select an acyclic basis of closed ideal AC connectors.

    PowerFactory contracts closed switches and zero-impedance lines before
    solving the network. Imposing every equality in a meshed busbar creates
    redundant multipliers and undefined cycle flows in a fixed-size DAE. A
    deterministic spanning forest retains the same voltage topology while the
    remaining ideal chords carry exact zero transfer flow.

    :param circuit: Imported circuit owning the AC buses.
    :param branch_devices: Physical branches in stable preparation order.
    :return: Device IDs whose templates impose voltage equality.
    """
    union_find: _BusUnionFind = _BusUnionFind(buses=list(circuit.buses))
    constraint_ids: Set[str] = set()
    device: DynamicDevice
    for device in branch_devices:
        is_ideal_ac_connector: bool = False
        if isinstance(device, Switch):
            is_ideal_ac_connector = True
        else:
            if isinstance(device, (Line, SeriesReactance)):
                impedance_square: float = (
                        float(device.R_corrected) ** 2 + float(device.X) ** 2
                )
                is_ideal_ac_connector = impedance_square <= 1.0e-24
            else:
                pass
        is_active_ac_connector: bool = (
                is_ideal_ac_connector
                and bool(device.active)
                and not bool(device.bus_from.is_dc)
                and not bool(device.bus_to.is_dc)
        )
        if is_active_ac_connector:
            joins_components: bool = union_find.union(
                bus_from=device.bus_from,
                bus_to=device.bus_to,
            )
            if joins_components:
                constraint_ids.add(str(device.idtag))
            else:
                pass
        else:
            pass
    else:
        pass
    return constraint_ids


def _get_source_dgs_id_from_runtime_idtag(api_idtag: str | None) -> str | None:
    """Recover the source DGS FID from one expanded runtime identifier.

    DGS rows with ``ngnum > 1`` are expanded into individual VeraGrid devices
    whose identifiers end in ``:<parallel number>``. Reference-machine flags
    belong to the source row, so topology binding must compare the original FID.

    :param api_idtag: Runtime device identifier.
    :return: Source DGS identifier, or ``None`` when it is unavailable.
    """
    if api_idtag is None or api_idtag == "":
        source_dgs_id: str | None = None
    else:
        identifier_parts: List[str] = api_idtag.rsplit(":", maxsplit=1)
        if len(identifier_parts) == 2 and identifier_parts[1].isdigit():
            source_dgs_id = identifier_parts[0]
        else:
            source_dgs_id = api_idtag
    return source_dgs_id


def _find_state_owner_block(model: Block, state_uid: int) -> Block:
    """Find the block of one device model that declares one state.

    The native machine equations are one block of the model, beside its
    controllers, so the rotor states are not declared on the model root.

    :param model: Complete RMS model of one device.
    :param state_uid: Exact UID of the state retained by the adapter.
    :return: Block declaring the state, or the model root when none does.
    """
    owner: Block = model
    found: bool = False
    block: Block
    for block in model.get_all_blocks():
        if not found and any(variable.uid == state_uid for variable in block.state_vars):
            owner = block
            found = True
        else:
            pass
    return owner


def _find_root_var_by_uid(block: Block, variable_uid: int) -> Var | None:
    """Find one root-block variable through its stable symbolic identity.

    :param block: Configured ElmSym wrapper block.
    :param variable_uid: Exact symbolic variable UID retained by the adapter.
    :return: Matching variable, or ``None`` for an incomplete block contract.
    """
    variable_collections: List[List[Var]] = list([
        block.state_vars,
        block.algebraic_vars,
        block.in_vars,
        block.out_vars,
        list(block.parameters.keys()),
    ])
    matching_variable: Var | None = None
    variable_collection: List[Var]
    candidate: Var
    for variable_collection in variable_collections:
        for candidate in variable_collection:
            if matching_variable is None and candidate.uid == variable_uid:
                matching_variable = candidate
            else:
                pass
        else:
            pass
    else:
        pass
    return matching_variable


def _build_active_ac_bus_components(
        circuit: MultiCircuit,
        branch_devices: List[DynamicDevice],
) -> _BusUnionFind:
    """Build active AC synchronous areas without crossing DC equipment.

    :param circuit: Imported circuit owning the buses.
    :param branch_devices: Imported non-HVDC branch devices.
    :return: Union-find containing every active AC connected component.
    """
    components: _BusUnionFind = _BusUnionFind(buses=list(circuit.buses))
    branch: DynamicDevice
    for branch in branch_devices:
        connects_active_ac_buses: bool = (
                bool(branch.active)
                and branch.bus_from is not None
                and branch.bus_to is not None
                and not bool(branch.bus_from.is_dc)
                and not bool(branch.bus_to.is_dc)
        )
        if connects_active_ac_buses:
            components.union(
                bus_from=branch.bus_from,
                bus_to=branch.bus_to,
            )
        else:
            pass
    else:
        pass
    return components


def bind_dgs_elmsym_reference_frequencies(
        circuit: MultiCircuit,
        branch_devices: List[DynamicDevice],
        elmsym_reference_source_ids: Set[str],
        logger: Logger,
        import_metadata: DgsImportMetadata | None = None,
) -> int:
    """Bind each adapted ElmSym angle to its DGS reference-machine speed.

    PowerFactory evaluates ``d(phi)/dt = omega_base * (speed - fref)``. For a
    reference machine exported with ``ip_ctrl=1``, ``fref`` is that machine's
    own speed; every other synchronous machine in the same connected AC area
    uses the same frame. The binding is resolved exclusively from DGS FIDs and
    active topology, so disconnected islands cannot leak a frequency signal.

    :param circuit: Prepared imported circuit.
    :param branch_devices: Imported non-HVDC branch devices.
    :param elmsym_reference_source_ids: Active ``ElmSym.ip_ctrl=1`` source FIDs.
    :param logger: Diagnostic sink for ambiguous or incomplete source data.
    :param import_metadata: Shared metadata registry for an owned DGS import.
    :return: Number of adapted machines bound to an explicit reference frame.
    """
    components: _BusUnionFind = _build_active_ac_bus_components(
        circuit=circuit,
        branch_devices=branch_devices,
    )
    reference_generator_by_component: Dict[Bus, Generator] = dict()
    reference_source_by_component: Dict[Bus, str] = dict()
    ambiguous_components: Set[Bus] = set()
    generator: Generator
    for generator in circuit.get_generators():
        source_id: str | None = _get_source_dgs_id_from_runtime_idtag(
            api_idtag=generator.idtag,
        )
        is_reference_candidate: bool = (
                bool(generator.active)
                and generator.bus is not None
                and source_id is not None
                and source_id in elmsym_reference_source_ids
        )
        if is_reference_candidate and generator.bus is not None and source_id is not None:
            component: Bus = components.find(bus=generator.bus)
            existing_source_id: str | None = reference_source_by_component.get(
                component,
                None,
            )
            if existing_source_id is None:
                reference_generator_by_component[component] = generator
                reference_source_by_component[component] = source_id
            else:
                if existing_source_id == source_id:
                    # Parallel units expanded from one reference row share one
                    # physical frequency frame; the first stable unit suffices.
                    pass
                else:
                    ambiguous_components.add(component)
        else:
            pass
    else:
        pass

    ambiguous_component: Bus
    for ambiguous_component in ambiguous_components:
        logger.add_warning(
            msg="Multiple DGS reference machines occupy one connected AC area",
            value=reference_source_by_component.get(ambiguous_component, ""),
            expected_value="One ElmSym.ip_ctrl=1 source per connected AC area",
            device_class="ElmSym",
        )
    else:
        pass

    reference_speed_by_component: Dict[Bus, Var] = dict()
    component: Bus
    reference_generator: Generator
    for component, reference_generator in reference_generator_by_component.items():
        if component in ambiguous_components:
            pass
        else:
            reference_block: Block = reference_generator.rms_model
            reference_speed: Var | None = None
            if import_metadata is not None and reference_block.uid in import_metadata.blocks:
                reference_speed_uid_raw: int | None = get_import_field(
                    reference_block, DgsImportField.DGS_ELMSYM_SPEED_VAR_UID, import_metadata,
                )
                if reference_speed_uid_raw is not None:
                    reference_speed = _find_root_var_by_uid(
                        _find_state_owner_block(reference_block, reference_speed_uid_raw),
                        reference_speed_uid_raw)
                else:
                    pass
            else:
                pass
            if reference_speed is None:
                logger.add_warning(
                    msg="DGS reference machine lacks an adapted RMS speed state",
                    device=reference_generator.name,
                    value=reference_source_by_component.get(component, ""),
                    device_class="ElmSym",
                )
            else:
                reference_speed_by_component[component] = reference_speed
    else:
        pass

    bound_machine_count: int = 0
    for generator in circuit.get_generators():
        machine_block: Block = generator.rms_model
        is_adapted_machine: bool = (
                import_metadata is not None
                and machine_block.uid in import_metadata.blocks
                and get_import_field(machine_block, DgsImportField.DGS_ELMSYM_RUNTIME_ADAPTER, import_metadata)
        )
        if is_adapted_machine and bool(generator.active) and generator.bus is not None:
            component = components.find(bus=generator.bus)
            reference_speed = reference_speed_by_component.get(component, None)
            rotor_angle_uid_raw: int | None = (
                get_import_field(
                    machine_block,
                    DgsImportField.DGS_ELMSYM_ROTOR_ANGLE_VAR_UID,
                    import_metadata,
                )
            )
            local_speed_uid_raw: int | None = (
                get_import_field(
                    machine_block,
                    DgsImportField.DGS_ELMSYM_SPEED_VAR_UID,
                    import_metadata,
                )
            )
            # The machine block owns the rotor states and its base-frequency
            # parameter. Resolve both from it, without storing parameter data in the parser.
            physics_block: Block = (machine_block if rotor_angle_uid_raw is None
                                    else _find_state_owner_block(machine_block, rotor_angle_uid_raw))
            angular_frequency: Var | None = physics_block.api_obj_mapping.get(
                ParamPowerFlowReferenceType.omega_base, None,
            )
            metadata_is_complete: bool = (
                    reference_speed is not None
                    and rotor_angle_uid_raw is not None
                    and local_speed_uid_raw is not None
                    and angular_frequency is not None
            )
            if metadata_is_complete:
                rotor_angle: Var | None = _find_root_var_by_uid(
                    block=physics_block,
                    variable_uid=rotor_angle_uid_raw,
                )
                local_speed: Var | None = _find_root_var_by_uid(
                    block=physics_block,
                    variable_uid=local_speed_uid_raw,
                )
            else:
                rotor_angle = None
                local_speed = None
                angular_frequency = None
            variables_are_complete: bool = (
                    rotor_angle is not None
                    and local_speed is not None
                    and angular_frequency is not None
                    and reference_speed is not None
            )
            if variables_are_complete:
                rotor_angle_index: int = physics_block.state_vars.index(rotor_angle)
                physics_block.state_eqs[rotor_angle_index] = (
                        angular_frequency * (local_speed - reference_speed)
                )
                bound_machine_count += 1
            else:
                pass
        else:
            pass
    else:
        pass
    return bound_machine_count


def _build_dgs_standard_vsc_rms_template(
        circuit: MultiCircuit,
        device: VSC,
) -> RmsModelTemplate:
    """
    Build the standard loss-balanced RMS shell for one imported VSC.

    The shell supports native monopolar and bipolar topologies. It deliberately
    contains no controller dynamics: an exact exported composite is activated
    before this preparation stage and therefore takes precedence.

    :param circuit: Circuit supplying the symbolic factory and system base.
    :param device: Imported converter carrying loss and control properties.
    :return: Assignable standard RMS converter template.
    """
    dc_voltage: Var = circuit.var_factory.add_var(
        "Vdc",
        VarPowerFlowReferenceType.Vf_dc,
    )
    ac_voltage_magnitude: Var = circuit.var_factory.add_var(
        "Vm",
        VarPowerFlowReferenceType.Vmt,
    )
    ac_voltage_angle: Var = circuit.var_factory.add_var(
        "Va",
        VarPowerFlowReferenceType.Vat,
    )
    dc_power: Var = circuit.var_factory.add_var(
        "Pf",
        VarPowerFlowReferenceType.Pf,
    )
    ac_active_power: Var = circuit.var_factory.add_var(
        "Pt",
        VarPowerFlowReferenceType.Pt,
    )
    ac_reactive_power: Var = circuit.var_factory.add_var(
        "Qt",
        VarPowerFlowReferenceType.Qt,
    )
    idle_loss: Var = circuit.var_factory.add_var("alpha1")
    linear_loss: Var = circuit.var_factory.add_var("alpha2")
    quadratic_loss: Var = circuit.var_factory.add_var("alpha3")
    epsilon: Const = circuit.var_factory.add_const(1.0e-9)

    # Retain a physical fixed-Q contract only when the imported DGS explicitly
    # selected Q control. Other modes remain neutral until their exact exported
    # controller replaces this fallback.
    if device.control2 == ConverterControlType.Qac:
        reactive_power_target_pu: float = float(device.control2_val) / float(circuit.Sbase)
    else:
        reactive_power_target_pu = 0.0

    ac_current_magnitude: Expr = sym.sqrt(
        ac_active_power * ac_active_power
        + ac_reactive_power * ac_reactive_power
        + epsilon
    ) / (ac_voltage_magnitude + epsilon)
    converter_loss: Expr = (
            idle_loss
            + linear_loss * ac_current_magnitude
            + quadratic_loss * ac_current_magnitude * ac_current_magnitude
    )

    # One converter control closes the independent DC/AC active-power degree of
    # freedom. The target already carries the sign convention established by
    # the static DGS converter mapping, so no case-specific sign is introduced.
    if device.control1 == ConverterControlType.Vm_dc:
        active_control_equation: Expr = (
                dc_voltage - Const(float(device.control1_val))
        )
    else:
        if device.control1 == ConverterControlType.Pdc:
            active_control_equation = (
                    dc_power
                    - Const(float(device.control1_val) / float(circuit.Sbase))
            )
        else:
            # ``Pac`` is the regular remaining contract. More elaborate droop
            # modes are supplied by their exported composite; the fallback
            # retains their configured active-power operating target.
            active_control_equation = (
                    ac_active_power
                    - Const(float(device.control1_val) / float(circuit.Sbase))
            )

    block: Block = Block(
        name="DGS VSC RMS shell",
        in_vars=list([
            dc_voltage,
            ac_voltage_magnitude,
            ac_voltage_angle,
        ]),
        algebraic_vars=list([
            dc_power,
            ac_active_power,
        ]),
        algebraic_eqs=list([
            dc_power + ac_active_power - converter_loss,
            active_control_equation,
        ]),
        parameters={
            idle_loss: Const(float(device.alpha1)),
            linear_loss: Const(float(device.alpha2)),
            quadratic_loss: Const(float(device.alpha3)),
            ac_reactive_power: Const(reactive_power_target_pu),
        },
        init_eqs={
            dc_power: converter_loss - ac_active_power,
        },
        external_mapping={
            VarPowerFlowReferenceType.Vf_dc: dc_voltage,
            VarPowerFlowReferenceType.Vmt: ac_voltage_magnitude,
            VarPowerFlowReferenceType.Vat: ac_voltage_angle,
            VarPowerFlowReferenceType.Pf: dc_power,
            VarPowerFlowReferenceType.Pt: ac_active_power,
            VarPowerFlowReferenceType.Qt: ac_reactive_power,
        },
        api_obj_mapping={
            ParamPowerFlowReferenceType.alpha1: idle_loss,
            ParamPowerFlowReferenceType.alpha2: linear_loss,
            ParamPowerFlowReferenceType.alpha3: quadratic_loss,
        },
    )
    template: RmsModelTemplate = RmsModelTemplate(name="DGS VSC RMS shell")
    template.tpe = DeviceType.VscDevice
    template.block = block
    return template


def resolve_dgs_elmgenstat_source(device_id: str, sources: List[ElmGenstat]) -> ElmGenstat | None:
    """Resolve exact source FIDs and the static importer's numbered parallel units."""
    matches = [source for source in sources if source.ID == device_id]
    if not matches:
        base, separator, index = device_id.rpartition(':')
        if separator and index.isdigit() and str(int(index)) == index:
            matches = [source for source in sources if source.ID == base
                       and 1 <= int(index) <= max(1, int(source.ngnum))]
    return matches[0] if len(matches) == 1 else None


def build_dgs_elmgenstat_rms_template(
        circuit: MultiCircuit,
        device_tpe: DeviceType,
        model: int = 1,
) -> RmsModelTemplate:
    """Build the selected uncontrolled source law around its solved operating point.

    Model 1 is constant current, 3 constant impedance and 4 constant power.
    These fallback laws do not reconstruct missing controller dynamics.
    """
    if model not in (1, 3, 4):
        raise ValueError(f'Unsupported ElmGenstat fallback model {model}')
    label = {1: 'constant current', 3: 'constant impedance', 4: 'constant power'}[model]
    template = get_voltage_dependent_power_rms_template(
        vfactory=circuit.var_factory,
        voltage_model=(VoltageDependentPowerModel.ConstantImpedance if model == 3
                       else VoltageDependentPowerModel.ConstantCurrent),
        name=f'DGS ElmGenstat {label} RMS model',
    )
    if model == 4:
        block = template.block
        power = block.external_mapping[VarPowerFlowReferenceType.P]
        reactive = block.external_mapping[VarPowerFlowReferenceType.Q]
        p0 = next(var for var, value in block.event_dict.items() if value is power)
        q0 = next(var for var, value in block.event_dict.items() if value is reactive)
        block.algebraic_eqs = [power - p0, reactive - q0]
    template.tpe = device_tpe
    return template


def build_dgs_elmgenstat_fallback(
        circuit: MultiCircuit, device: DynamicDevice, source: ElmGenstat, logger: Logger,
        has_controller: bool = False,
) -> RmsModelTemplate | None:
    """Preserve explicit native source laws when a controller cannot be assembled."""
    model = source.iSimModel
    if source.ip_ctrl == 1:
        reason = 'Reference-machine voltage-source equations are unavailable'
    elif model == 2 and (source.uk is None or source.Pcu is None):
        reason = 'Voltage-source model requires exported uk and Pcu'
    elif model == 0 and has_controller:
        reason = 'Automatic model selection requires the unresolved controller input signals'
    elif model in (None, 0, 1) and source.iDelay not in (None, 0):
        reason = 'Enabled dq reference delay requires a complete current-source equipment model'
    elif model not in (None, 0, 1, 2, 3, 4):
        reason = f'Unknown native model selection {model}'
    else:
        # The caller resolves active controller ownership. A retained c_pmod
        # pointer may refer to an explicitly disabled composite and must not
        # make the uncontrolled electrical source disappear from RMS.
        if has_controller:
            logger.add_warning(
                msg='DGS ElmGenstat controller unavailable; retaining only the selected source law',
                device=device.name, device_class='ElmGenstat', value=f'iSimModel={model}')
        try:
            if model == 2:
                block = build_dgs_elmgenstat_voltage_block(
                    circuit.Sbase, source.sgn * (max(1, int(source.ngnum)) if device.idtag == source.ID else 1),
                    source.uk, source.Pcu * (max(1, int(source.ngnum)) if device.idtag == source.ID else 1))
                # No executable controller: hold its voltage boundary at the
                # load-flow initialized internal phasor, not the terminal phasor.
                for command in list(block.in_vars[2:]):
                    block.event_dict[command] = block.init_eqs.pop(command)
                block.in_vars = block.in_vars[:2]
                template = RmsModelTemplate(name='DGS ElmGenstat fixed internal voltage RMS model')
                template.block, template.tpe = block, device.device_type
            else:
                template = build_dgs_elmgenstat_rms_template(circuit, device.device_type, model=model or 1)
            if model != 3:
                apply_genstat_voltage_protection(template.block, source.umin or 0., source.uonthr, source.Tondelay)
            return template
        except ValueError as error:
            reason = str(error)
    # Missing dynamic data must not remove the source's electrical injection
    # from the power flow. Leave its RMS model unresolved and report why.
    logger.add_warning(msg='DGS ElmGenstat RMS model unsupported; electrical status preserved',
                       device=device.name, device_class='ElmGenstat', value=reason)
    return None


def build_dgs_elmsym_fixed_injection_rms_template(
        circuit: MultiCircuit,
        device_tpe: DeviceType,
) -> RmsModelTemplate:
    """Build an algebraic fallback for an unresolved ElmSym source.

    The fallback has the same constant-power equations as the generic load
    shell, but its static parameter contract belongs to Generator/Battery.
    Using generator-specific keys lets the normal device mapper provide P/Q
    without teaching every Generator model about load-only Pl0/Ql0 keys.

    :param circuit: Circuit owning the shared variable factory.
    :param device_tpe: Generator or battery presentation type.
    :return: Fixed-injection RMS shell with generator P/Q mappings.
    """
    template: RmsModelTemplate = get_load_rms_template(
        vfactory=circuit.var_factory,
        name="DGS unresolved ElmSym fixed injection RMS shell",
    )
    template.tpe = device_tpe
    block: Block
    for block in template.block.get_all_blocks():
        active_power: Var | None = block.api_obj_mapping.pop(
            ParamPowerFlowReferenceType.Pl0,
            None,
        )
        reactive_power: Var | None = block.api_obj_mapping.pop(
            ParamPowerFlowReferenceType.Ql0,
            None,
        )
        if active_power is not None:
            block.api_obj_mapping[
                ParamPowerFlowReferenceType.generator_p_pu
            ] = active_power
        if reactive_power is not None:
            block.api_obj_mapping[
                ParamPowerFlowReferenceType.generator_q_pu
            ] = reactive_power
    return template


def _find_registered_thevenin_template(
        circuit: MultiCircuit,
        resistance_pu: float,
        reactance_pu: float,
) -> RmsModelTemplate | None:
    """Find one reusable external-grid template with the same impedance.

    DGS projects commonly contain several ``ElmXnet`` devices backed by the
    same positive-sequence source declaration. The circuit catalogue should
    expose that declaration once while each device keeps an independent block
    copied by the normal template setter.

    :param circuit: Circuit whose public RMS catalogue is searched.
    :param resistance_pu: Required positive-sequence resistance.
    :param reactance_pu: Required positive-sequence reactance.
    :return: Matching registered template, or ``None`` when none exists.
    """
    registered_template: RmsModelTemplate
    for registered_template in circuit.rms_models:
        is_thevenin_template: bool = (
                registered_template.tpe is DeviceType.GeneratorDevice
                and registered_template.name
                == "DGS external grid Thevenin RMS shell"
        )
        if is_thevenin_template:
            registered_resistance: float | None = None
            registered_reactance: float | None = None
            parameter: Var
            parameter_value: Const | Expr
            for parameter, parameter_value in registered_template.block.parameters.items():
                if parameter.name == "R1" and isinstance(parameter_value, Const):
                    registered_resistance = float(parameter_value.value)
                elif parameter.name == "X1" and isinstance(parameter_value, Const):
                    registered_reactance = float(parameter_value.value)
                else:
                    pass
            if (
                    registered_resistance == resistance_pu
                    and registered_reactance == reactance_pu
            ):
                return registered_template
            else:
                pass
        else:
            pass
    return None


def build_dgs_rms_equipment_sources(
        source: DgsCircuit,
) -> Tuple[Dict[str, DGSElement], Set[str]]:
    """Index independent-equipment data once for one RMS preparation pass.

    :param source: Parsed DGS records shared with the static conversion.
    :return: Equipment/type lookup and FIDs referenced by active composites.
    """
    # Physical rows stay in the source graph until RMS preparation needs them.
    elements: Dict[str, DGSElement] = dict()
    element: DGSElement
    collection: Sequence[DGSElement]
    for collection in (source.elmasms, source.typasmos, source.elmsvss, source.elmdcibis, source.elmscaps):
        for element in collection:
            elements[str(element.ID).strip().lstrip('#')] = element
    controlled_ids: Set[str] = set(
        str(reference).strip().lstrip('#')
        for root in source.elmcomps if root.outserv == 0
        for reference in root.pelm if reference is not None)
    return elements, controlled_ids


class DgsStandardAcTemplate(Enum):
    """Identify reusable standard AC models by their equation variant."""

    CONNECTOR = auto()
    REDUNDANT_CONNECTOR = auto()
    PASSIVE_BRANCH = auto()
    TRANSFORMER = auto()


def get_dgs_standard_ac_template(
        circuit: MultiCircuit,
        kind: DgsStandardAcTemplate,
        templates: dict[DgsStandardAcTemplate, RmsModelTemplate] | None,
) -> RmsModelTemplate:
    """Get the standard declaration before cloning a device model.

    :param circuit: Circuit that owns the template's symbolic variables.
    :param kind: Equation variant selected for the physical device.
    :param templates: Import-local cache, or None for standalone construction.
    :return: Shared declaration for this variant.
    """
    cached: RmsModelTemplate | None = templates.get(kind, None) if templates is not None else None
    template: RmsModelTemplate
    if cached is not None:
        template = cached
    elif kind is DgsStandardAcTemplate.TRANSFORMER:
        template = get_transformer2w_rms(vf=circuit.var_factory, use_phasor_template=False)
    elif kind is DgsStandardAcTemplate.PASSIVE_BRANCH:
        template = get_line_rms_template(
            vfactory=circuit.var_factory, name="DGS passive branch RMS shell")
    elif kind is DgsStandardAcTemplate.CONNECTOR:
        template = get_ideal_ac_connector_rms_template(
            vfactory=circuit.var_factory, name="DGS ideal AC connector RMS shell",
            enforce_voltage_constraint=True)
    else:
        template = get_ideal_ac_connector_rms_template(
            vfactory=circuit.var_factory, name="DGS redundant ideal AC connector RMS shell",
            enforce_voltage_constraint=False)

    # Storing a cached template again leaves the cache unchanged.
    if templates is not None:
        templates[kind] = template
    else:
        pass
    return template


def build_dgs_default_rms_template(
        circuit: MultiCircuit,
        device: DynamicDevice,
        external_grid_source_ids: Set[str],
        elmgenstat_source_ids: Set[str],
        elmsym_source_ids: Set[str],
        typeless_elmlod_source_ids: Set[str],
        ideal_ac_connector_constraint_ids: Set[str],
        source_elements: Dict[str, DGSElement] | None = None,
        controlled_source_ids: Set[str] | None = None,
        logger: Logger | None = None,
        standard_ac_templates: dict[DgsStandardAcTemplate, RmsModelTemplate] | None = None,
) -> RmsModelTemplate | None:
    """
    Build the standard RMS shell appropriate for one imported physical device.

    The exact DGS source identity is used to distinguish an ``ElmXnet`` that the
    static importer represents as a ``Generator`` for short-circuit studies from
    a real synchronous generator. No names or project-specific labels are used.

    :param circuit: Circuit owning the shared variable factory.
    :param device: Physical device whose RMS model is missing.
    :param external_grid_source_ids: Exact FIDs exported from ``ElmXnet`` and type-0 ``ElmVac``.
    :param elmgenstat_source_ids: Exact FIDs exported from ``ElmGenstat``.
    :param elmsym_source_ids: Exact FIDs exported from ``ElmSym``.
    :param typeless_elmlod_source_ids: Exact FIDs of ``ElmLod`` objects whose
        DGS type reference is empty.
    :param ideal_ac_connector_constraint_ids: Ideal links selected for the
        acyclic voltage-constraint basis.
    :param source_elements: Native independent-equipment and type lookup.
    :param controlled_source_ids: FIDs reserved for active composite assembly.
    :param logger: Diagnostic sink for unsupported independent machine data.
    :param standard_ac_templates: Standard AC declarations scoped to this import.
    :return: Standard RMS template, or ``None`` for an unsupported class.
    """
    template: RmsModelTemplate | None

    # Resolve the exact FID first; expanded parallel machines retain the same
    # source row and type, but receive independently owned runtime variables.
    native_source: DGSElement | None = None
    if source_elements is not None:
        native_source = source_elements.get(str(device.idtag), None)
        if native_source is None:
            source_id: str | None = _get_source_dgs_id_from_runtime_idtag(device.idtag)
            if source_id is not None:
                native_source = source_elements.get(source_id, None)
            else:
                pass
        else:
            pass
    else:
        pass
    if isinstance(native_source, ElmDcibi) and isinstance(device, CurrentInjection):
        # Both terminal injections retain the FID of the supported ideal source.
        return build_dc_constant_current_rms_template(circuit.var_factory)
    elif isinstance(native_source, ElmScap) and isinstance(device, Switch) and native_source.outserv == 0:
        # The static carrier is open because a capacitor draws no steady DC
        # current. Its DGS service status controls whether RMS stores charge.
        capacitance_f: float | None = native_source.ccap
        if capacitance_f is not None and all(
                math.isfinite(value) and value > 0.0
                for value in (capacitance_f, device.bus_from.Vnom, device.bus_to.Vnom, circuit.Sbase)):
            return get_dc_capacitor_rms_template(
                vfactory=circuit.var_factory,
                capacitance_f=capacitance_f,
                from_base_kv=device.bus_from.Vnom,
                to_base_kv=device.bus_to.Vnom,
                system_base_mva=circuit.Sbase,
            )
        elif logger is not None:
            logger.add_warning(
                msg="DGS DC capacitor requires positive capacitance (ElmScap.ccap) and RMS bases",
                device=device.name, device_class=native_source.element_type, value=native_source.ID,
            )
        else:
            pass
    elif isinstance(native_source, ElmAsm) and isinstance(device, Generator):
        # Do not disguise a failed active composite as an independent machine.
        if (not device.active or native_source.outserv != 0
                or native_source.idfig not in (0, 2)
                or (controlled_source_ids is not None and str(native_source.ID).strip().lstrip('#') in controlled_source_ids)):
            return None
        else:
            machine_type: DGSElement | None = None
            if source_elements is not None:
                machine_type = source_elements.get(str(native_source.typ_id).strip().lstrip('#'), None)
            else:
                pass
            if not isinstance(machine_type, TypAsmo):
                device.active = False
                if logger is not None:
                    logger.add_warning(msg='Native ElmAsm RMS requires an exported TypAsmo',
                                       device=device.name, device_class='ElmAsm', value=native_source.ID)
                else:
                    pass
                return None
            else:
                pass
            try:
                return build_dgs_asm_template(
                    factory=circuit.var_factory, source=native_source,
                    machine_type=machine_type, system_mva=circuit.Sbase,
                    terminal_kv=device.bus.Vnom)
            except (ValueError, NotImplementedError) as error:
                # Keep the imported physical device, but do not simulate an
                # active machine whose required native equations were rejected.
                device.active = False
                if logger is not None:
                    logger.add_warning(msg='Standalone native ElmAsm RMS model unsupported: ' + str(error),
                                       device=device.name, device_class='ElmAsm', value=str(error))
                else:
                    pass
                return None
    elif isinstance(native_source, ElmSvs) and isinstance(device, (Shunt, ControllableShunt)):
        if controlled_source_ids is not None and str(native_source.ID).strip().lstrip('#') in controlled_source_ids:
            return None
        else:
            # Preserve the previous SVC law and its load-flow initialized P/Q/V;
            # an ordinary shunt template would overwrite it with API B instead.
            template = get_voltage_dependent_power_rms_template(
                vfactory=circuit.var_factory,
                voltage_model=VoltageDependentPowerModel.ConstantImpedance,
                name="DGS native SVC held susceptance")
            template.tpe = device.device_type
            return template
    else:
        pass

    # Branch shells reproduce the static network equations around the solved
    # operating point. DC lines retain their current state, while AC passive
    # branches use the standard polar power-balance model.
    is_two_terminal_dc_branch: bool = (
            isinstance(device, (Line, SeriesReactance, Switch))
            and device.bus_from.is_dc
            and device.bus_to.is_dc
    )
    if isinstance(device, DcLine) or is_two_terminal_dc_branch:
        if isinstance(device, DcLine):
            dynamic_values: tuple[float, float] | None = (
                device.get_applied_dynamic_values_pu_seconds(
                    Sbase=float(circuit.Sbase),
                )
            )
            use_dynamic_inductance: bool = (
                    dynamic_values is not None
                    and float(dynamic_values[0]) > 0.0
            )
        else:
            # Legacy DC-connected passive branches have no physical cable
            # template, so their established model is exact Ohm law.
            use_dynamic_inductance = False
        template = get_dc_line_rms_template(
            vfactory=circuit.var_factory,
            name="DGS DC line RMS shell",
            use_dynamic_inductance=use_dynamic_inductance,
        )
    else:
        if isinstance(device, VSC):
            # A native converter without an assignable exported composite still
            # needs its standard AC/DC loss balance.  When an exact DGS dynamic
            # adapter exists, activation runs first and this fallback is never
            # installed, so imported controls always retain precedence.
            template = _build_dgs_standard_vsc_rms_template(
                circuit=circuit,
                device=device,
            )
        else:
            if isinstance(device, Transformer2W):
                transformer_impedance_square: float = (
                        float(device.R_corrected) ** 2 + float(device.X) ** 2
                )
                if transformer_impedance_square <= 1.0e-24:
                    # PowerFactory permits ideal transformers and contracts
                    # them in the static network. The exact constraint model
                    # preserves that topology without a numerically arbitrary
                    # large series admittance in the dynamic DAE.
                    existing_ideal_template: RmsModelTemplate | None = None
                    registered_template: RmsModelTemplate
                    for registered_template in circuit.rms_models:
                        if (
                                registered_template.tpe
                                is DeviceType.Transformer2WDevice
                                and registered_template.name
                                == "rms_ideal_trafo_template"
                        ):
                            existing_ideal_template = registered_template
                            break
                        else:
                            pass
                    if existing_ideal_template is None:
                        template = get_ideal_transformer2w_rms(
                            vf=circuit.var_factory,
                        )
                    else:
                        template = existing_ideal_template
                else:
                    template = get_dgs_standard_ac_template(
                        circuit, DgsStandardAcTemplate.TRANSFORMER, standard_ac_templates)
            else:
                if isinstance(device, Switch):
                    switch_kind: DgsStandardAcTemplate = (
                        DgsStandardAcTemplate.CONNECTOR
                        if str(device.idtag) in ideal_ac_connector_constraint_ids
                        else DgsStandardAcTemplate.REDUNDANT_CONNECTOR
                    )
                    template = get_dgs_standard_ac_template(circuit, switch_kind, standard_ac_templates)
                else:
                    if isinstance(device, (Line, SeriesReactance)):
                        passive_resistance: float = float(device.R_corrected)
                        passive_impedance_square: float = passive_resistance ** 2 + float(device.X) ** 2
                        if passive_impedance_square <= 1.0e-24:
                            # Zero-impedance lines use the same constraint variants as switches.
                            line_kind: DgsStandardAcTemplate = (
                                DgsStandardAcTemplate.CONNECTOR
                                if str(device.idtag) in ideal_ac_connector_constraint_ids
                                else DgsStandardAcTemplate.REDUNDANT_CONNECTOR
                            )
                        else:
                            line_kind = DgsStandardAcTemplate.PASSIVE_BRANCH
                        template = get_dgs_standard_ac_template(circuit, line_kind, standard_ac_templates)
                    else:
                        # ``ElmXnet``, and an ``ElmVac`` that holds its own terminal behind
                        # an impedance, are deliberately represented as a Generator by the
                        # static DGS importer. Their exact FIDs retain the voltage-source
                        # semantics without relying on a display name or slack heuristic.
                        if isinstance(device, ExternalGrid) or (
                                isinstance(device, Generator)
                                and str(device.idtag) in external_grid_source_ids
                        ):
                            if (
                                    isinstance(device, Generator)
                                    and str(device.idtag) in external_grid_source_ids
                                    and (
                                    abs(float(device.R1)) > 0.0
                                    or abs(float(device.X1)) > 0.0
                            )
                            ):
                                # The static importer derives R1/X1 from ElmXnet
                                # snss/rntxn or from the ElmVac R1/X1 in ohms. Preserve
                                # that finite source impedance instead of clamping its terminal.
                                source_resistance: float = float(device.R1)
                                source_reactance: float = float(device.X1)
                                existing_thevenin_template: RmsModelTemplate | None = (
                                    _find_registered_thevenin_template(
                                        circuit=circuit,
                                        resistance_pu=source_resistance,
                                        reactance_pu=source_reactance,
                                    )
                                )
                                if existing_thevenin_template is None:
                                    template = build_thevenin_voltage_source(
                                        vfactory=circuit.var_factory,
                                        resistance_pu=source_resistance,
                                        reactance_pu=source_reactance,
                                        name="DGS external grid Thevenin RMS shell",
                                    )
                                else:
                                    template = existing_thevenin_template
                            else:
                                # Native ideal ExternalGrid devices and DGS
                                # sources without usable impedance retain the
                                # established ideal-voltage boundary condition.
                                template = VoltageSourceBuild(
                                    vfactory=circuit.var_factory,
                                    name="DGS external grid RMS shell",
                                )
                        else:
                            source_id: str = str(device.idtag)
                            is_elmgenstat_injection: bool = (
                                    isinstance(
                                        device,
                                        (
                                            Generator,
                                            Battery,
                                            StaticGenerator,
                                            CurrentInjection,
                                        ),
                                    )
                                    and source_id in elmgenstat_source_ids
                            )
                            if is_elmgenstat_injection:
                                # ElmGenstat can map to Generator, Battery or
                                # StaticGenerator according to technology. Its
                                # exact source identity, not that presentation
                                # class, owns the native RMS source law.
                                template = build_dgs_elmgenstat_rms_template(
                                    circuit=circuit,
                                    device_tpe=device.device_type,
                                )
                            else:
                                if (
                                        isinstance(device, (Generator, Battery))
                                        and source_id in elmsym_source_ids
                                ):
                                    # Do not fabricate dynamics for an
                                    # unresolved exported synchronous source.
                                    template = build_dgs_elmsym_fixed_injection_rms_template(
                                        circuit=circuit,
                                        device_tpe=device.device_type,
                                    )
                                elif isinstance(device, (Generator, Battery)) and device.tpe == GeneratorType.Asynchronous:
                                    # Native induction equipment must retain its selected rotor
                                    # circuit and source graph; a synchronous shell is not a fallback.
                                    template = None
                                elif isinstance(device, (Generator, Battery)):
                                    template = get_genrow_rms_template(
                                        vfactory=circuit.var_factory,
                                        name="DGS synchronous machine RMS shell",
                                    )
                                else:
                                    # Fixed injections share algebraic shells
                                    # initialized from the solved operating point.
                                    if isinstance(device, Load):
                                        if source_id in typeless_elmlod_source_ids:
                                            # A typeless ElmLod is a static
                                            # admittance initialized from its
                                            # load-flow result.
                                            template = get_voltage_dependent_power_rms_template(
                                                vfactory=circuit.var_factory,
                                                voltage_model=(
                                                    VoltageDependentPowerModel.
                                                    ConstantImpedance
                                                ),
                                                name=(
                                                    "DGS typeless ElmLod constant impedance RMS model"
                                                ),
                                            )
                                        else:
                                            template = get_load_rms_template(
                                                vfactory=circuit.var_factory,
                                                name="DGS fixed load RMS shell",
                                            )
                                    else:
                                        if isinstance(device, (StaticGenerator, CurrentInjection)):
                                            template = get_load_rms_template(
                                                vfactory=circuit.var_factory,
                                                name="DGS fixed injection RMS shell",
                                            )
                                        else:
                                            if isinstance(device, (Shunt, ControllableShunt)):
                                                if device.bus.is_dc:
                                                    template = get_dc_shunt_template(
                                                        vfactory=circuit.var_factory, name="DGS DC shunt RMS shell")
                                                else:
                                                    template = get_shunt_template(
                                                        vfactory=circuit.var_factory,
                                                        name="DGS shunt RMS shell",
                                                        phasor=False,
                                                    )
                                            else:
                                                template = None

    return template


def find_unique_rms_conduction_parameter(
        block: Block,
) -> tuple[Block | None, Var | None]:
    """Find the single retained ``u`` parameter in a standard RMS shell.

    :param block: Root block of one prepared physical device.
    :return: Owning block and parameter, or two ``None`` values if ambiguous.
    """
    parameter_owner: Block | None = None
    conduction_parameter: Var | None = None
    candidate_block: Block
    candidate_parameter: Var
    for candidate_block in block.get_all_blocks():
        for candidate_parameter in candidate_block.event_dict.keys():
            if candidate_parameter.name == "u":
                if conduction_parameter is None:
                    parameter_owner = candidate_block
                    conduction_parameter = candidate_parameter
                else:
                    return None, None
            else:
                pass
    return parameter_owner, conduction_parameter


def bind_dgs_branch_conduction_status(device: DynamicDevice) -> None:
    """Set the conduction status ``u`` of a branch's standard RMS shell from its service state.

    An out-of-service branch (outserv, or opened by its cubicle switches) keeps
    its shell with ``u = 0`` so it carries no power; an in-service one has ``u = 1``.

    :param device: Physical device whose standard RMS shell was just assigned.
    :return: None.
    """
    if isinstance(device, (DcLine, Line, SeriesReactance, Switch, Transformer2W)):
        conduction_owner, conduction_parameter = find_unique_rms_conduction_parameter(
            block=device.rms_model,
        )
        if conduction_owner is not None and conduction_parameter is not None:
            conduction_owner.event_dict[conduction_parameter] = Const(
                1.0 if device.active else 0.0
            )
        else:
            pass
    else:
        pass


def bind_dgs_switch_event_runtime(
        circuit: MultiCircuit,
        templates_by_root_dgs_id: Dict[
            str,
            RmsModelTemplate | EmtModelTemplate,
        ],
        logger: Logger,
) -> int:
    """Connect imported guarded switch modes to physical RMS conduction states.

    Multiple physical switches can sit in series on one equipment object. Their
    exported binary positions are multiplied so opening either terminal removes
    that equipment from the fixed-size RMS equations.

    :param circuit: Prepared circuit containing physical RMS shells.
    :param templates_by_root_dgs_id: Imported composite templates keyed by root FID.
    :param logger: Import diagnostic sink.
    :return: Number of physical RMS shells connected to switch-event modes.
    """
    device_by_idtag: Dict[str, DynamicDevice] = dict()
    physical_device: DynamicDevice
    for physical_device in circuit.get_branches_iter(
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
    for root_template in templates_by_root_dgs_id.values():
        if isinstance(root_template, RmsModelTemplate):
            pass
        else:
            raise ValueError(
                "DGS RMS switch-event binding received a non-RMS template"
            )
        for root_block in root_template.block.get_all_blocks():
            for logic_entry in root_block.procedural_logic:
                if isinstance(logic_entry, DelayedSwitchEventLogic):
                    if logic_entry.command_closed:
                        logger.add_warning(
                            msg="DGS close-switch event binding is not supported",
                            device=logic_entry.name,
                            value=logic_entry.target_switch_idtag,
                        )
                    else:
                        matching_modes: List[Var] = list()
                        matching_mode_uids: Set[int] = set()
                        for mode_block in root_template.block.get_all_blocks():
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
                            logger.add_warning(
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
            logger.add_warning(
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
                logger.add_warning(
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


def prepare_dgs_rms_device(
        circuit: MultiCircuit,
        device: DynamicDevice,
        external_grid_source_ids: Set[str],
        elmgenstat_source_ids: Set[str],
        elmsym_source_ids: Set[str],
        typeless_elmlod_source_ids: Set[str],
        ideal_ac_connector_constraint_ids: Set[str],
        logger: Logger,
        report: DgsRmsPreparationReport,
        import_metadata: DgsImportMetadata | None = None,
        source_elements: Dict[str, DGSElement] | None = None,
        controlled_source_ids: Set[str] | None = None,
) -> None:
    """
    Preserve or prepare the RMS model of one DGS physical device.

    :param circuit: Circuit owning the shared variable factory.
    :param device: Physical device to inspect.
    :param external_grid_source_ids: Exact FIDs exported from ``ElmXnet`` and type-0 ``ElmVac``.
    :param elmgenstat_source_ids: Exact FIDs exported from ``ElmGenstat``.
    :param elmsym_source_ids: Exact FIDs exported from ``ElmSym``.
    :param typeless_elmlod_source_ids: Exact FIDs of typeless ``ElmLod``.
    :param ideal_ac_connector_constraint_ids: Ideal links selected for the
        acyclic voltage-constraint basis.
    :param logger: Diagnostic sink for partial failures.
    :param source_elements: Optional independent-equipment source lookup.
    :param controlled_source_ids: Equipment reserved for active composites.
    :param report: Mutable preparation report.
    :return: None.
    """
    if device.rms_model.empty():
        template: RmsModelTemplate | None = build_dgs_default_rms_template(
            circuit=circuit,
            device=device,
            external_grid_source_ids=external_grid_source_ids,
            elmgenstat_source_ids=elmgenstat_source_ids,
            elmsym_source_ids=elmsym_source_ids,
            typeless_elmlod_source_ids=typeless_elmlod_source_ids,
            ideal_ac_connector_constraint_ids=ideal_ac_connector_constraint_ids,
            source_elements=source_elements,
            controlled_source_ids=controlled_source_ids,
            logger=logger,
        )
        if template is None:
            report.record_unsupported_device()
            logger.add_warning(
                msg="DGS device has no standard RMS shell",
                device=device.name,
                device_class=device.device_type.value,
            )
        else:
            try:
                # The regular template setter duplicates and connects the model
                # through the same path used by VeraGrid's Dynamic Editor.
                assign_import_template(device, template)
                bind_dgs_branch_conduction_status(device)
                # The device keeps a typed reference to its reusable template.
                # Register that public object in the circuit so VeraGrid
                # persistence writes the referenced declaration before devices
                # are reconstructed on reopen.
                if template in circuit.rms_models:
                    pass
                else:
                    circuit.add_rms_model(template)
            except (TypeError, ValueError, KeyError) as exc:
                report.record_failed_device()
                logger.add_warning(
                    msg="DGS standard RMS shell could not be assigned",
                    device=device.name,
                    device_class=device.device_type.value,
                    value=str(exc),
                )
            else:
                report.record_prepared_device()
    else:
        # Imported DGS controllers have priority over generic electrical shells.
        report.record_preserved_device()


def get_monopolar_vsc_dc_capacitance_pu_seconds(
        converter: VSC,
        system_base_mva: float,
) -> float:
    """
    Return the native ``ElmVscmono`` DC-link energy coefficient.

    PowerFactory two-level converters own ``Cdc`` directly. For legacy MMC
    imports without a terminal coefficient, the three phase-leg submodule
    banks retain their established ``Ceq = 3 * Cmod / (2 * Nsm)`` reduction.
    The returned coefficient converts the selected physical capacitance to the bus RMS equation
    ``dVpu/dt = Ppu / (Cpu_seconds * Vpu)``.  Invalid or inapplicable device
    data produce zero so a partially exported DGS remains usable.

    :param converter: DGS-converted VSC connected to the DC bus.
    :param system_base_mva: Circuit power base in MVA.
    :return: Equivalent DC-link capacitance in per-unit seconds.
    """
    is_monopolar_dc_converter: bool = (
            converter.active
            and converter.bus_dc_n is None
            and converter.bus_from.is_dc
            and not converter.bus_from.is_grounded
    )
    dc_link_capacitance_uf: float = float(converter.dc_link_capacitance_uf)
    arm_capacitance_uf: float = float(converter.mmc_arm_capacitance_uf)
    dc_bus_base_kv: float = float(converter.bus_from.Vnom)
    physical_data_ready: bool = (
            is_monopolar_dc_converter
            and (dc_link_capacitance_uf > 0.0 or arm_capacitance_uf > 0.0)
            and dc_bus_base_kv > 0.0
            and system_base_mva > 0.0
    )
    if physical_data_ready:
        # A two-level converter owns Cdc directly. Legacy MMC imports retain
        # the existing arm-energy reduction when no terminal capacitor exists.
        if dc_link_capacitance_uf > 0.0:
            equivalent_capacitance_f: float = dc_link_capacitance_uf * 1.0e-6
        else:
            equivalent_capacitance_f = 1.5 * arm_capacitance_uf * 1.0e-6
        dc_bus_base_volts: float = dc_bus_base_kv * 1.0e3
        system_base_watts: float = system_base_mva * 1.0e6
        capacitance_pu_seconds: float = (
                equivalent_capacitance_f
                * dc_bus_base_volts
                * dc_bus_base_volts
                / system_base_watts
        )
    else:
        capacitance_pu_seconds = 0.0
    return capacitance_pu_seconds


def prepare_dgs_circuit_for_rms(
        circuit: MultiCircuit,
        external_grid_source_ids: Set[str],
        logger: Logger,
        elmgenstat_source_ids: Set[str] | None = None,
        elmsym_source_ids: Set[str] | None = None,
        elmsym_reference_source_ids: Set[str] | None = None,
        typeless_elmlod_source_ids: Set[str] | None = None,
        import_metadata: DgsImportMetadata | None = None,
        dgs_circuit: DgsCircuit | None = None,
) -> DgsRmsPreparationReport:
    """
    Complete missing standard RMS shells after one massive DGS import.

    The function is deterministic, idempotent and independent of PowerFactory.
    It does not replace imported dynamic models: only empty runtime slots receive
    standard electrical shells so the circuit can enter the normal RMS workflow.

    :param circuit: Imported circuit to prepare.
    :param external_grid_source_ids: Exact FIDs exported from ``ElmXnet`` and type-0 ``ElmVac``.
    :param logger: Diagnostic sink for unsupported classes and partial failures.
    :param elmgenstat_source_ids: Optional exact FIDs exported from ``ElmGenstat``.
    :param elmsym_source_ids: Optional exact FIDs exported from ``ElmSym``.
    :param elmsym_reference_source_ids: Optional active ``ElmSym.ip_ctrl=1``
        FIDs defining the frequency frame of each connected AC area.
    :param typeless_elmlod_source_ids: Optional exact FIDs exported from
        ``ElmLod`` without a ``TypLod`` reference.
    :param dgs_circuit: Optional source records for independent native equipment.
    :param import_metadata: Shared metadata registry for an owned DGS import.
    :return: Structured preparation report.
    """
    # Resolve source identity once, before selecting missing equipment models.
    source_elements: Dict[str, DGSElement] = dict()
    controlled_source_ids: Set[str] = set()
    if dgs_circuit is not None:
        source_elements, controlled_source_ids = build_dgs_rms_equipment_sources(dgs_circuit)
    else:
        pass
    report: DgsRmsPreparationReport = DgsRmsPreparationReport()
    effective_elmgenstat_source_ids: Set[str]
    if elmgenstat_source_ids is None:
        effective_elmgenstat_source_ids = set()
    else:
        effective_elmgenstat_source_ids = elmgenstat_source_ids
    effective_elmsym_source_ids: Set[str]
    if elmsym_source_ids is None:
        effective_elmsym_source_ids = set()
    else:
        effective_elmsym_source_ids = elmsym_source_ids
    effective_elmsym_reference_source_ids: Set[str]
    if elmsym_reference_source_ids is None:
        effective_elmsym_reference_source_ids = set()
    else:
        effective_elmsym_reference_source_ids = elmsym_reference_source_ids
    effective_typeless_elmlod_source_ids: Set[str]
    if typeless_elmlod_source_ids is None:
        effective_typeless_elmlod_source_ids = set()
    else:
        effective_typeless_elmlod_source_ids = typeless_elmlod_source_ids
    bus: Bus
    branch_devices: List[DynamicDevice] = list(
        circuit.get_branches_iter(
            add_vsc=False,
            add_hvdc=False,
            add_switch=True,
        )
    )
    ideal_ac_connector_constraint_ids: Set[str] = (
        select_ideal_ac_connector_constraint_ids(
            circuit=circuit,
            branch_devices=branch_devices,
        )
    )
    injection_devices: List[DynamicDevice] = list(circuit.get_injection_devices_iter())
    device: DynamicDevice
    dc_bus_capacitance: Dict[Bus, float] = dict()

    # Split each active physical cable capacitance equally between its terminal
    # nodes, which is the standard lumped pi representation used by RMS.
    for bus in circuit.buses:
        dc_bus_capacitance[bus] = 0.0
    dc_line: DcLine
    for dc_line in circuit.dc_lines:
        if dc_line.active:
            dynamic_values: tuple[float, float] = dc_line.get_dynamic_values_pu_seconds(
                Sbase=float(circuit.Sbase),
                logger=logger,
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
    for converter in circuit.get_vsc():
        converter_capacitance: float = (
            get_monopolar_vsc_dc_capacitance_pu_seconds(
                converter=converter,
                system_base_mva=float(circuit.Sbase),
            )
        )
        if converter_capacitance > 0.0:
            dc_bus_capacitance[converter.bus_from] += converter_capacitance
        else:
            pass

    # Every device template connects against an existing bus shell, so buses are
    # initialized first and only when an imported model has not already done it.
    for bus in circuit.buses:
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
                vf=circuit.var_factory,
                dc_shunt_capacitance_pu_seconds=bus_capacitance,
            )
            report.record_prepared_bus()
        elif is_replaceable_dc_shell and vdc_shell_var is not None:
            # Dynamic association has already connected controller inputs to
            # this exact Vdc UID. Promote the existing variable in place so no
            # imported symbolic connection is invalidated by a replacement.
            promote_dc_bus_voltage_to_capacitive_state(
                bus_rms_model=bus.rms_model,
                vf=circuit.var_factory,
                dc_shunt_capacitance_pu_seconds=bus_capacitance,
            )
            report.record_prepared_bus()
        else:
            pass

    # Branches are connected before injections so all passive network equations
    # are available when the RMS problem compiles its nodal balances.
    for device in branch_devices:
        prepare_dgs_rms_device(
            circuit=circuit,
            device=device,
            external_grid_source_ids=external_grid_source_ids,
            elmgenstat_source_ids=effective_elmgenstat_source_ids,
            elmsym_source_ids=effective_elmsym_source_ids,
            typeless_elmlod_source_ids=effective_typeless_elmlod_source_ids,
            ideal_ac_connector_constraint_ids=ideal_ac_connector_constraint_ids,
            logger=logger,
            report=report,
            import_metadata=import_metadata,
            source_elements=source_elements,
            controlled_source_ids=controlled_source_ids,
        )

    for device in circuit.get_vsc():
        prepare_dgs_rms_device(
            circuit=circuit,
            device=device,
            external_grid_source_ids=external_grid_source_ids,
            elmgenstat_source_ids=effective_elmgenstat_source_ids,
            elmsym_source_ids=effective_elmsym_source_ids,
            typeless_elmlod_source_ids=effective_typeless_elmlod_source_ids,
            ideal_ac_connector_constraint_ids=ideal_ac_connector_constraint_ids,
            logger=logger,
            report=report,
            import_metadata=import_metadata,
            source_elements=source_elements,
            controlled_source_ids=controlled_source_ids,
        )

    for device in injection_devices:
        prepare_dgs_rms_device(
            circuit=circuit,
            device=device,
            external_grid_source_ids=external_grid_source_ids,
            elmgenstat_source_ids=effective_elmgenstat_source_ids,
            elmsym_source_ids=effective_elmsym_source_ids,
            typeless_elmlod_source_ids=effective_typeless_elmlod_source_ids,
            ideal_ac_connector_constraint_ids=ideal_ac_connector_constraint_ids,
            logger=logger,
            report=report,
            import_metadata=import_metadata,
            source_elements=source_elements,
            controlled_source_ids=controlled_source_ids,
        )

    # PowerFactory evaluates every synchronous-machine angle in its connected
    # area's exported reference frame. This second pass must happen after all
    # generator wrappers exist because the equation references another device's
    # speed state through its globally stable symbolic UID.
    bind_dgs_elmsym_reference_frequencies(
        circuit=circuit,
        branch_devices=branch_devices,
        elmsym_reference_source_ids=effective_elmsym_reference_source_ids,
        logger=logger,
        import_metadata=import_metadata,
    )

    return report
