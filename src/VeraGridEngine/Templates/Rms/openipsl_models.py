# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Statically registered -derived RMS control components."""
from VeraGridEngine.enumerations import InternationalStandardModel
from VeraGridEngine.Templates.Rms.load_characteristics.catalogue_loads import (
    build_catalogue_load_template, build_catalogue_load_switch_template,
    build_catalogue_load_variation_template, build_catalogue_psat_voltage_dependent_template,
    build_catalogue_psat_pq_limited_template, build_catalogue_psat_mixed_template,
    build_catalogue_psat_frequency_dependent_template, build_catalogue_psat_zip_template,
)
from VeraGridEngine.Templates.Rms.governors.wehgov import build_wehgov_template
from VeraGridEngine.Templates.Rms.governors.wpidhy import build_wpidhy_template
from VeraGridEngine.Templates.Rms.governors.wsieg1 import build_wsieg1_template
from VeraGridEngine.Templates.Rms.converters.regfma1_light import build_regfma1_light_template
from VeraGridEngine.Templates.Rms.converters.regfma1_pq_lims import build_regfma1_pq_lims_template
from VeraGridEngine.Templates.Rms.converters.regfma1_regfma1 import build_regfma1_regfma1_template
from VeraGridEngine.Templates.Rms.converters.regfma1_pq_lims_and_vr import build_regfma1_pq_lims_and_vr_template
from VeraGridEngine.Templates.Rms.converters.regfma1_pq_lims_and_fcl import build_regfma1_pq_lims_and_fcl_template
from VeraGridEngine.Templates.Rms.solar_pv_generation.elm_genstat import build_elm_genstat_template
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_pv_array import build_pv_array_template
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_pv_plant import build_pv_plant_template
from VeraGridEngine.Templates.Rms.solar_pv_generation.sta_vmea import build_stavmea_template
from VeraGridEngine.Templates.Rms.solar_pv_generation.picdro import build_picdro_template
from VeraGridEngine.Templates.Rms.solar_pv_generation.elm_phi_pll import build_elm_phi_pll_template
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_cp_function import build_ge_type3_cp_function_template
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_multi_powers import build_ge_type3_multi_powers_template
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_rotor_model import build_ge_type3_rotor_model_template
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_turbine_model import build_ge_type3_turbine_model_template
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_wind_power_model import build_ge_type3_wind_power_model_template
from VeraGridEngine.Templates.Rms.converters.volts_hertz_controller import build_volts_hertz_controller_template
from VeraGridEngine.Templates.Rms.renewable_controls.irradiance_to_power import build_irradiance_to_power_template
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_controller import build_controller_template
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_current_limiter import build_current_limiter_template
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_dc_bus_bar import build_dc_bus_bar_template
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_pv_module import build_pv_module_template
from VeraGridEngine.Templates.Rms.excitation_systems.avr_type_i import build_avr_type_i_template
from VeraGridEngine.Templates.Rms.excitation_systems.avr_type_ii import build_avr_type_ii_template
from VeraGridEngine.Templates.Rms.excitation_systems.avr_type_iii import build_avr_type_iii_template
from VeraGridEngine.Templates.Rms.excitation_limiters.psat_field_current import build_psat_field_current_template
from VeraGridEngine.Templates.Rms.excitation_limiters.psat_oel import build_psat_oel_template
from VeraGridEngine.Templates.Rms.power_system_stabilizers.pss_type_i import build_pss_type_i_template
from VeraGridEngine.Templates.Rms.power_system_stabilizers.pss_type_ii import build_pss_type_ii_template
from VeraGridEngine.Templates.Rms.power_system_stabilizers.pss_type_iii import build_pss_type_iii_template
from VeraGridEngine.Templates.Rms.governors.tg_type_i import build_tg_type_i_template
from VeraGridEngine.Templates.Rms.governors.tg_type_ii import build_tg_type_ii_template
from VeraGridEngine.Templates.Rms.governors.tg_type_iii import build_tg_type_iii_template
from VeraGridEngine.Templates.Rms.governors.tg_type_iv import build_tg_type_iv_template
from VeraGridEngine.Templates.Rms.governors.tg_type_v import build_tg_type_v_template
from VeraGridEngine.Templates.Rms.governors.tg_type_vi import build_tg_type_vi_template
from VeraGridEngine.Templates.Rms.voltage_compensators.ieeevc import build_ieeevc_template
from VeraGridEngine.Templates.Rms.excitation_systems.rectifier_commutation_voltage_drop import build_rectifier_commutation_voltage_drop_template
from VeraGridEngine.Templates.Rms.excitation_systems.rotating_exciter import build_rotating_exciter_template
from VeraGridEngine.Templates.Rms.excitation_systems.rotating_exciter_limited import build_rotating_exciter_limited_template
from VeraGridEngine.Templates.Rms.excitation_systems.rotating_exciter_with_demagnetization import build_rotating_exciter_with_demagnetization_template
from VeraGridEngine.Templates.Rms.excitation_systems.rotating_exciter_with_demagnetization_limited import build_rotating_exciter_with_demagnetization_limited_template
from VeraGridEngine.Templates.Rms.excitation_systems.rotating_exciter_with_demagnetization_var_lim import build_rotating_exciter_with_demagnetization_var_lim_template
from VeraGridEngine.Templates.Rms.excitation_systems.select_logic import build_select_logic_template
from VeraGridEngine.Templates.Rms.excitation_systems.constant_excitation import build_constant_excitation_template
from VeraGridEngine.Templates.Rms.excitation_systems.esurry import build_esurry_template
from VeraGridEngine.Templates.Rms.excitation_systems.urst5t import build_urst5t_template
from VeraGridEngine.Templates.Rms.excitation_limiters.psse_if_comparisor import build_if_comparisor_template
from VeraGridEngine.Templates.Rms.excitation_limiters.psse_oel import build_oel_template
from VeraGridEngine.Templates.Rms.power_system_stabilizers.disabled_pss import build_disabled_pss_template
from VeraGridEngine.Templates.Rms.protection_relays.bus_frequency import build_bus_frequency_template
from VeraGridEngine.Templates.Rms.protection_relays.step_detector import build_step_detector_template
from VeraGridEngine.Templates.Rms.protection_relays.vtgtpat_stage import build_vtgtpat_stage_template
from VeraGridEngine.Templates.Rms.protection_relays.voltage_magnitude import build_voltage_magnitude_template
from VeraGridEngine.Templates.Rms.governors.acceleration_limiter import build_acceleration_limiter_template
from VeraGridEngine.Templates.Rms.governors.dm_select import build_dm_select_template
from VeraGridEngine.Templates.Rms.governors.flag import build_flag_template
from VeraGridEngine.Templates.Rms.governors.load_limiter import build_load_limiter_template
from VeraGridEngine.Templates.Rms.governors.load_limiter_du import build_load_limiter_du_template
from VeraGridEngine.Templates.Rms.governors.pid_governor import build_pid_governor_template
from VeraGridEngine.Templates.Rms.governors.pid_governor_du import build_pid_governor_du_template
from VeraGridEngine.Templates.Rms.governors.r_select import build_r_select_template
from VeraGridEngine.Templates.Rms.governors.turbine import build_turbine_template
from VeraGridEngine.Templates.Rms.governors.governor import build_governor_template
from VeraGridEngine.Templates.Rms.governors.wehgov_turbine import build_wehgov_turbine_template
from VeraGridEngine.Templates.Rms.governors.constant_power import build_constant_power_template
from VeraGridEngine.Templates.Rms.excitation_systems.simulink_excitation_system import build_simulink_excitation_system_template
from VeraGridEngine.Templates.Rms.excitation_systems.simulink_excitation_system_kp0 import build_simulink_excitation_system_kp0_template
from VeraGridEngine.Templates.Rms.excitation_limiters.simulink_oel import build_simulink_oel_template
from VeraGridEngine.Templates.Rms.power_system_stabilizers.simulink_pss import build_simulink_pss_template
from VeraGridEngine.Templates.Rms.governors.simulink_governor import build_simulink_governor_template
from VeraGridEngine.Templates.Rms.governors.simulink_turbine_pm import build_simulink_turbine_pm_template
from VeraGridEngine.Templates.Rms.governors.simulink_turbine_tm import build_simulink_turbine_tm_template
from VeraGridEngine.Templates.Rms.converters.regfma1_lp_filter import build_regfma1_lp_filter_template
from VeraGridEngine.Templates.Rms.converters.regfma1_p_fdrp import build_regfma1_p_fdrp_template
from VeraGridEngine.Templates.Rms.converters.regfma1_p_fdrp_scheme import build_regfma1_p_fdrp_scheme_template
from VeraGridEngine.Templates.Rms.converters.regfma1_q_vdrp import build_regfma1_q_vdrp_template
from VeraGridEngine.Templates.Rms.converters.regfma1_q_vdrp_cntrl_scheme import build_regfma1_q_vdrp_cntrl_scheme_template
from VeraGridEngine.Templates.Rms.converters.regfma1_clamp import build_regfma1_clamp_template
from VeraGridEngine.Templates.Rms.converters.regfma1_clamp_or_virtual_resistor import build_regfma1_clamp_or_virtual_resistor_template
from VeraGridEngine.Templates.Rms.converters.regfma1_no_limit import build_regfma1_no_limit_template
from VeraGridEngine.Templates.Rms.converters.regfma1_clamp_limited_voltage import build_regfma1_clamp_limited_voltage_template
from VeraGridEngine.Templates.Rms.converters.regfma1_current_limit_value import build_regfma1_current_limit_value_template
from VeraGridEngine.Templates.Rms.converters.regfma1_v_re import build_regfma1_v_re_template
from VeraGridEngine.Templates.Rms.converters.regfma1_virtual_resistor_limited_voltage import build_regfma1_virtual_resistor_limited_voltage_template
from VeraGridEngine.Templates.Rms.converters.regfma1_virtual_resistor import build_regfma1_virtual_resistor_template
from VeraGridEngine.Templates.Rms.converters.regfma1_pfdrp_control_scheme_p_lim import build_regfma1_pfdrp_control_scheme_p_lim_template
from VeraGridEngine.Templates.Rms.converters.regfma1_plimiter import build_regfma1_plimiter_template
from VeraGridEngine.Templates.Rms.converters.regfma1_q_vdrp_cntrl_scheme_q_lim import build_regfma1_q_vdrp_cntrl_scheme_q_lim_template
from VeraGridEngine.Templates.Rms.converters.regfma1_qlimiter import build_regfma1_qlimiter_template
from VeraGridEngine.Templates.Rms.converters.regfma1_legacy_pfdrp_control_scheme_p_lim import build_regfma1_legacy_pfdrp_control_scheme_p_lim_template
from VeraGridEngine.Templates.Rms.converters.regfma1_legacy_plimiter import build_regfma1_legacy_plimiter_template
from VeraGridEngine.Templates.Rms.converters.regfma1_legacy_q_vdrp_cntrl_scheme_q_lim import build_regfma1_legacy_q_vdrp_cntrl_scheme_q_lim_template
from VeraGridEngine.Templates.Rms.converters.regfma1_legacy_qlimiter import build_regfma1_legacy_qlimiter_template
from VeraGridEngine.Templates.Rms.renewable_controls.current_limit_logic_reeca import build_current_limit_logic_reeca_template
from VeraGridEngine.Templates.Rms.renewable_controls.current_limit_logic_reecb import build_current_limit_logic_reecb_template
from VeraGridEngine.Templates.Rms.renewable_controls.current_limit_logic_reecc import build_current_limit_logic_reecc_template
from VeraGridEngine.Templates.Rms.renewable_controls.p_iwith_no_variable_limiter import build_p_iwith_no_variable_limiter_template
from VeraGridEngine.Templates.Rms.renewable_controls.p_iwith_variable_limiter import build_p_iwith_variable_limiter_template
from VeraGridEngine.Templates.Rms.renewable_controls.state_of_charge_logic import build_state_of_charge_logic_template
from VeraGridEngine.Templates.Rms.renewable_controls.reecb1 import build_reecb1_template
from VeraGridEngine.Templates.Rms.renewable_controls.reeccu1 import build_reeccu1_template
from VeraGridEngine.Templates.Rms.renewable_controls.lvacm import build_lvacm_template
from VeraGridEngine.Templates.Rms.renewable_controls.lvpl import build_lvpl_template
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_active_power_controller import build_active_power_controller_template
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_reactive_power_support import build_reactive_power_support_template
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_sld_wind_v import build_sld_wind_v_template
from VeraGridEngine.Templates.Rms.solar_pv_generation.pvd1_controller import build_pvd1_controller_template
from VeraGridEngine.Templates.Rms.solar_pv_generation.pvd1_generation_tripping import build_pvd1_generation_tripping_template
from VeraGridEngine.Templates.Rms.solar_pv_generation.pvd1_pq_priority import build_pvd1_pq_priority_template
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_electrical_control import build_ge_type3_electrical_control_template
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_lim_exc_s1 import build_ge_type3_lim_exc_s1_template
from VeraGridEngine.Templates.Rms.wind_generation.psat_type3_elec_blk import build_psat_type3_elec_blk_template
from VeraGridEngine.Templates.Rms.wind_generation.psat_type3_elec_dyn_blk import build_psat_type3_elec_dyn_blk_template
from VeraGridEngine.Templates.Rms.wind_generation.psat_type3_mecha_blk import build_psat_type3_mecha_blk_template
from VeraGridEngine.Templates.Rms.wind_generation.psat_type3_wind_turbine import build_psat_type3_wind_turbine_template
from VeraGridEngine.Templates.Rms.wind_generation.psat_type3_pitch_control import build_psat_type3_pitch_control_template
from VeraGridEngine.Templates.Rms.wind_generation.psat_type3_wind_blk import build_psat_type3_wind_blk_template
from VeraGridEngine.Templates.Rms.wind_generation.wt4_ccl import build_wt4_ccl_template
from VeraGridEngine.Templates.Rms.wind_generation.wt4_hvrcl import build_wt4_hvrcl_template
from VeraGridEngine.Templates.Rms.wind_generation.wt4_lvacl import build_wt4_lvacl_template
from VeraGridEngine.Templates.Rms.wind_generation.wt4_lvpl import build_wt4_lvpl_template


def get_model_builders() -> dict[InternationalStandardModel, object]:
    """Return the constructible control component builders.

    :return: Model identifiers mapped to their native builders.
    """
    return dict((
        (InternationalStandardModel.OpenIPSL_PSAT_FREQUENCY_DEPENDENT_LOAD, build_catalogue_psat_frequency_dependent_template),
        (InternationalStandardModel.OpenIPSL_PSAT_ZIP_LOAD, build_catalogue_psat_zip_template),
        (InternationalStandardModel.OpenIPSL_PSAT_MIXED_LOAD, build_catalogue_psat_mixed_template),
        (InternationalStandardModel.OpenIPSL_PSAT_PQ_LIMITED_LOAD, build_catalogue_psat_pq_limited_template),
        (InternationalStandardModel.OpenIPSL_PSAT_VOLTAGE_DEPENDENT_LOAD, build_catalogue_psat_voltage_dependent_template),
        (InternationalStandardModel.OpenIPSL_PSSE_LOAD, build_catalogue_load_template),
        (InternationalStandardModel.OpenIPSL_PSSE_LOAD_SWITCH, build_catalogue_load_switch_template),
        (InternationalStandardModel.OpenIPSL_PSSE_LOAD_VARIATION, build_catalogue_load_variation_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_WEHGOV, build_wehgov_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_WPIDHY, build_wpidhy_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_WSIEG1, build_wsieg1_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_LIGHT, build_regfma1_light_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_PQ_LIMS, build_regfma1_pq_lims_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1, build_regfma1_regfma1_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_PQ_LIMS_AND_VR, build_regfma1_pq_lims_and_vr_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_PQ_LIMS_AND_FCL, build_regfma1_pq_lims_and_fcl_template),
        (InternationalStandardModel.OpenIPSL_SOLAR_PV_GENERATION_ELM_GENSTAT, build_elm_genstat_template),
        (InternationalStandardModel.OpenIPSL_SOLAR_PV_GENERATION_DIGSILENT_PV_ARRAY, build_pv_array_template),
        (InternationalStandardModel.OpenIPSL_SOLAR_PV_GENERATION_DIGSILENT_PV_PLANT, build_pv_plant_template),
        (InternationalStandardModel.OpenIPSL_SOLAR_PV_GENERATION_STA_VMEA, build_stavmea_template),
        (InternationalStandardModel.OpenIPSL_SOLAR_PV_GENERATION_PICDRO, build_picdro_template),
        (InternationalStandardModel.OpenIPSL_SOLAR_PV_GENERATION_ELM_PHI_PLL, build_elm_phi_pll_template),
        (InternationalStandardModel.OpenIPSL_WIND_GENERATION_GE_TYPE3_CP_FUNCTION, build_ge_type3_cp_function_template),
        (InternationalStandardModel.OpenIPSL_WIND_GENERATION_GE_TYPE3_MULTI_POWERS, build_ge_type3_multi_powers_template),
        (InternationalStandardModel.OpenIPSL_WIND_GENERATION_GE_TYPE3_ROTOR_MODEL, build_ge_type3_rotor_model_template),
        (InternationalStandardModel.OpenIPSL_WIND_GENERATION_GE_TYPE3_TURBINE_MODEL, build_ge_type3_turbine_model_template),
        (InternationalStandardModel.OpenIPSL_WIND_GENERATION_GE_TYPE3_WIND_POWER_MODEL, build_ge_type3_wind_power_model_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_VOLTS_HERTZ_CONTROLLER, build_volts_hertz_controller_template),
        (InternationalStandardModel.OpenIPSL_RENEWABLE_CONTROLS_IRRADIANCE_TO_POWER, build_irradiance_to_power_template),
        (InternationalStandardModel.OpenIPSL_SOLAR_PV_GENERATION_DIGSILENT_CONTROLLER, build_controller_template),
        (InternationalStandardModel.OpenIPSL_SOLAR_PV_GENERATION_DIGSILENT_CURRENT_LIMITER, build_current_limiter_template),
        (InternationalStandardModel.OpenIPSL_SOLAR_PV_GENERATION_DIGSILENT_DC_BUS_BAR, build_dc_bus_bar_template),
        (InternationalStandardModel.OpenIPSL_SOLAR_PV_GENERATION_DIGSILENT_PV_MODULE, build_pv_module_template),
        (InternationalStandardModel.OpenIPSL_EXCITATION_SYSTEMS_AVR_TYPE_I, build_avr_type_i_template),
        (InternationalStandardModel.OpenIPSL_EXCITATION_SYSTEMS_AVR_TYPE_II, build_avr_type_ii_template),
        (InternationalStandardModel.OpenIPSL_EXCITATION_SYSTEMS_AVR_TYPE_III, build_avr_type_iii_template),
        (InternationalStandardModel.OpenIPSL_EXCITATION_LIMITERS_PSAT_FIELD_CURRENT, build_psat_field_current_template),
        (InternationalStandardModel.OpenIPSL_EXCITATION_LIMITERS_PSAT_OEL, build_psat_oel_template),
        (InternationalStandardModel.OpenIPSL_POWER_SYSTEM_STABILIZERS_PSS_TYPE_I, build_pss_type_i_template),
        (InternationalStandardModel.OpenIPSL_POWER_SYSTEM_STABILIZERS_PSS_TYPE_II, build_pss_type_ii_template),
        (InternationalStandardModel.OpenIPSL_POWER_SYSTEM_STABILIZERS_PSS_TYPE_III, build_pss_type_iii_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_TG_TYPE_I, build_tg_type_i_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_TG_TYPE_II, build_tg_type_ii_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_TG_TYPE_III, build_tg_type_iii_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_TG_TYPE_IV, build_tg_type_iv_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_TG_TYPE_V, build_tg_type_v_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_TG_TYPE_VI, build_tg_type_vi_template),
        (InternationalStandardModel.OpenIPSL_VOLTAGE_COMPENSATORS_IEEEVC, build_ieeevc_template),
        (InternationalStandardModel.OpenIPSL_EXCITATION_SYSTEMS_RECTIFIER_COMMUTATION_VOLTAGE_DROP, build_rectifier_commutation_voltage_drop_template),
        (InternationalStandardModel.OpenIPSL_EXCITATION_SYSTEMS_ROTATING_EXCITER, build_rotating_exciter_template),
        (InternationalStandardModel.OpenIPSL_EXCITATION_SYSTEMS_ROTATING_EXCITER_LIMITED, build_rotating_exciter_limited_template),
        (InternationalStandardModel.OpenIPSL_EXCITATION_SYSTEMS_ROTATING_EXCITER_WITH_DEMAGNETIZATION, build_rotating_exciter_with_demagnetization_template),
        (InternationalStandardModel.OpenIPSL_EXCITATION_SYSTEMS_ROTATING_EXCITER_WITH_DEMAGNETIZATION_LIMITED, build_rotating_exciter_with_demagnetization_limited_template),
        (InternationalStandardModel.OpenIPSL_EXCITATION_SYSTEMS_ROTATING_EXCITER_WITH_DEMAGNETIZATION_VAR_LIM, build_rotating_exciter_with_demagnetization_var_lim_template),
        (InternationalStandardModel.OpenIPSL_EXCITATION_SYSTEMS_SELECT_LOGIC, build_select_logic_template),
        (InternationalStandardModel.OpenIPSL_EXCITATION_SYSTEMS_CONSTANT_EXCITATION, build_constant_excitation_template),
        (InternationalStandardModel.OpenIPSL_EXCITATION_SYSTEMS_ESURRY, build_esurry_template),
        (InternationalStandardModel.OpenIPSL_EXCITATION_SYSTEMS_URST5T, build_urst5t_template),
        (InternationalStandardModel.OpenIPSL_EXCITATION_LIMITERS_PSSE_IF_COMPARISOR, build_if_comparisor_template),
        (InternationalStandardModel.OpenIPSL_EXCITATION_LIMITERS_PSSE_OEL, build_oel_template),
        (InternationalStandardModel.OpenIPSL_POWER_SYSTEM_STABILIZERS_DISABLED_PSS, build_disabled_pss_template),
        (InternationalStandardModel.OpenIPSL_PROTECTION_RELAYS_BUS_FREQUENCY, build_bus_frequency_template),
        (InternationalStandardModel.OpenIPSL_PROTECTION_RELAYS_STEP_DETECTOR, build_step_detector_template),
        (InternationalStandardModel.OpenIPSL_PROTECTION_RELAYS_VTGTPAT_STAGE, build_vtgtpat_stage_template),
        (InternationalStandardModel.OpenIPSL_PROTECTION_RELAYS_VOLTAGE_MAGNITUDE, build_voltage_magnitude_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_ACCELERATION_LIMITER, build_acceleration_limiter_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_DM_SELECT, build_dm_select_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_FLAG, build_flag_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_LOAD_LIMITER, build_load_limiter_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_LOAD_LIMITER_DU, build_load_limiter_du_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_PID_GOVERNOR, build_pid_governor_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_PID_GOVERNOR_DU, build_pid_governor_du_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_R_SELECT, build_r_select_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_TURBINE, build_turbine_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_GOVERNOR, build_governor_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_WEHGOV_TURBINE, build_wehgov_turbine_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_CONSTANT_POWER, build_constant_power_template),
        (InternationalStandardModel.OpenIPSL_EXCITATION_SYSTEMS_SIMULINK_EXCITATION_SYSTEM, build_simulink_excitation_system_template),
        (InternationalStandardModel.OpenIPSL_EXCITATION_SYSTEMS_SIMULINK_EXCITATION_SYSTEM_KP0, build_simulink_excitation_system_kp0_template),
        (InternationalStandardModel.OpenIPSL_EXCITATION_LIMITERS_SIMULINK_OEL, build_simulink_oel_template),
        (InternationalStandardModel.OpenIPSL_POWER_SYSTEM_STABILIZERS_SIMULINK_PSS, build_simulink_pss_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_SIMULINK_GOVERNOR, build_simulink_governor_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_SIMULINK_TURBINE_PM, build_simulink_turbine_pm_template),
        (InternationalStandardModel.OpenIPSL_GOVERNORS_SIMULINK_TURBINE_TM, build_simulink_turbine_tm_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_LP_FILTER, build_regfma1_lp_filter_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_P_FDRP, build_regfma1_p_fdrp_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_P_FDRP_SCHEME, build_regfma1_p_fdrp_scheme_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_Q_VDRP, build_regfma1_q_vdrp_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_Q_VDRP_CNTRL_SCHEME, build_regfma1_q_vdrp_cntrl_scheme_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_CLAMP, build_regfma1_clamp_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_CLAMP_OR_VIRTUAL_RESISTOR, build_regfma1_clamp_or_virtual_resistor_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_NO_LIMIT, build_regfma1_no_limit_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_CLAMP_LIMITED_VOLTAGE, build_regfma1_clamp_limited_voltage_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_CURRENT_LIMIT_VALUE, build_regfma1_current_limit_value_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_V_RE, build_regfma1_v_re_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_VIRTUAL_RESISTOR_LIMITED_VOLTAGE, build_regfma1_virtual_resistor_limited_voltage_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_VIRTUAL_RESISTOR, build_regfma1_virtual_resistor_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_PFDRP_CONTROL_SCHEME_P_LIM, build_regfma1_pfdrp_control_scheme_p_lim_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_PLIMITER, build_regfma1_plimiter_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_Q_VDRP_CNTRL_SCHEME_Q_LIM, build_regfma1_q_vdrp_cntrl_scheme_q_lim_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_QLIMITER, build_regfma1_qlimiter_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_LEGACY_PFDRP_CONTROL_SCHEME_P_LIM, build_regfma1_legacy_pfdrp_control_scheme_p_lim_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_LEGACY_PLIMITER, build_regfma1_legacy_plimiter_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_LEGACY_Q_VDRP_CNTRL_SCHEME_Q_LIM, build_regfma1_legacy_q_vdrp_cntrl_scheme_q_lim_template),
        (InternationalStandardModel.OpenIPSL_CONVERTERS_REGFMA1_LEGACY_QLIMITER, build_regfma1_legacy_qlimiter_template),
        (InternationalStandardModel.OpenIPSL_RENEWABLE_CONTROLS_CURRENT_LIMIT_LOGIC_REECA, build_current_limit_logic_reeca_template),
        (InternationalStandardModel.OpenIPSL_RENEWABLE_CONTROLS_CURRENT_LIMIT_LOGIC_REECB, build_current_limit_logic_reecb_template),
        (InternationalStandardModel.OpenIPSL_RENEWABLE_CONTROLS_CURRENT_LIMIT_LOGIC_REECC, build_current_limit_logic_reecc_template),
        (InternationalStandardModel.OpenIPSL_RENEWABLE_CONTROLS_P_IWITH_NO_VARIABLE_LIMITER, build_p_iwith_no_variable_limiter_template),
        (InternationalStandardModel.OpenIPSL_RENEWABLE_CONTROLS_P_IWITH_VARIABLE_LIMITER, build_p_iwith_variable_limiter_template),
        (InternationalStandardModel.OpenIPSL_RENEWABLE_CONTROLS_STATE_OF_CHARGE_LOGIC, build_state_of_charge_logic_template),
        (InternationalStandardModel.OpenIPSL_RENEWABLE_CONTROLS_REECB1, build_reecb1_template),
        (InternationalStandardModel.OpenIPSL_RENEWABLE_CONTROLS_REECCU1, build_reeccu1_template),
        (InternationalStandardModel.OpenIPSL_RENEWABLE_CONTROLS_LVACM, build_lvacm_template),
        (InternationalStandardModel.OpenIPSL_RENEWABLE_CONTROLS_LVPL, build_lvpl_template),
        (InternationalStandardModel.OpenIPSL_SOLAR_PV_GENERATION_DIGSILENT_ACTIVE_POWER_CONTROLLER, build_active_power_controller_template),
        (InternationalStandardModel.OpenIPSL_SOLAR_PV_GENERATION_DIGSILENT_REACTIVE_POWER_SUPPORT, build_reactive_power_support_template),
        (InternationalStandardModel.OpenIPSL_SOLAR_PV_GENERATION_DIGSILENT_SLD_WIND_V, build_sld_wind_v_template),
        (InternationalStandardModel.OpenIPSL_SOLAR_PV_GENERATION_PVD1_CONTROLLER, build_pvd1_controller_template),
        (InternationalStandardModel.OpenIPSL_SOLAR_PV_GENERATION_PVD1_GENERATION_TRIPPING, build_pvd1_generation_tripping_template),
        (InternationalStandardModel.OpenIPSL_SOLAR_PV_GENERATION_PVD1_PQ_PRIORITY, build_pvd1_pq_priority_template),
        (InternationalStandardModel.OpenIPSL_WIND_GENERATION_GE_TYPE3_ELECTRICAL_CONTROL, build_ge_type3_electrical_control_template),
        (InternationalStandardModel.OpenIPSL_WIND_GENERATION_GE_TYPE3_LIM_EXC_S1, build_ge_type3_lim_exc_s1_template),
        (InternationalStandardModel.OpenIPSL_WIND_GENERATION_PSAT_TYPE3_ELEC_BLK, build_psat_type3_elec_blk_template),
        (InternationalStandardModel.OpenIPSL_WIND_GENERATION_PSAT_TYPE3_ELEC_DYN_BLK, build_psat_type3_elec_dyn_blk_template),
        (InternationalStandardModel.OpenIPSL_WIND_GENERATION_PSAT_TYPE3_MECHA_BLK, build_psat_type3_mecha_blk_template),
        (InternationalStandardModel.OpenIPSL_WIND_GENERATION_PSAT_TYPE3_WIND_TURBINE, build_psat_type3_wind_turbine_template),
        (InternationalStandardModel.OpenIPSL_WIND_GENERATION_PSAT_TYPE3_PITCH_CONTROL, build_psat_type3_pitch_control_template),
        (InternationalStandardModel.OpenIPSL_WIND_GENERATION_PSAT_TYPE3_WIND_BLK, build_psat_type3_wind_blk_template),
        (InternationalStandardModel.OpenIPSL_WIND_GENERATION_WT4_CCL, build_wt4_ccl_template),
        (InternationalStandardModel.OpenIPSL_WIND_GENERATION_WT4_HVRCL, build_wt4_hvrcl_template),
        (InternationalStandardModel.OpenIPSL_WIND_GENERATION_WT4_LVACL, build_wt4_lvacl_template),
        (InternationalStandardModel.OpenIPSL_WIND_GENERATION_WT4_LVPL, build_wt4_lvpl_template),
    ))
