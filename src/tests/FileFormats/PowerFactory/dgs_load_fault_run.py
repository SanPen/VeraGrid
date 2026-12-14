# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Run a native ElmLod export through a terminal fault in VeraGrid RMS.

Shared by the native-export tests that use it; the validation lab keeps its own command-line copy.
"""
import numpy as np
import VeraGridEngine.api as gce
from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Events.rms_event import RmsEvent
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Templates.Rms.buses.shunt_template import get_shunt_template
from VeraGridEngine.enumerations import DynamicSimulationMode, VarPowerFlowReferenceType as Ref, RmsInitializationMethod
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration


def run(path,step):
    logger=Logger()
    grid=dgs_to_circuit(str(path),use_dynamic_information=True,dynamic_simulation_mode=DynamicSimulationMode.RMS,logger_=logger)
    load=next(d for d in grid.loads if d.name=='ElmLod bench')
    if not load.active or load.rms_template is None: raise ValueError('Missing active native load model')
    fault=gce.Shunt(name='ElmLod fault',G=0.,B=0.);grid.add_shunt(load.bus,fault)
    fault.rms_template=get_shunt_template(grid.var_factory,name='ElmLod fault',phasor=False)
    b=next(v for block in fault.rms_model.get_all_blocks() for v in block.event_dict if v.name=='b')
    group=RmsEventsGroup(name='ElmLod fault');grid.add_rms_events_group(group)
    for instant,value in [(.1,-load.bus.Vnom**2/grid.Sbase/50.),(.2,0.)]:
        grid.add_rms_event(RmsEvent(device=fault,parameter=b,time=instant,value=value,group=group,force_step_alignment=True))
    pf=gce.power_flow(grid,options=gce.PowerFlowOptions(tolerance=1e-9,max_iter=100,use_stored_guess=False))
    if not pf.converged:raise ValueError('Load flow failed')
    options=RmsOptions(time_step=step,simulation_time=.4,max_iter=100,tolerance=1e-8,initialization_method=RmsInitializationMethod.Explicit)
    problem=RmsProblemDae(grid=grid,options=options,pf_results=pf,logger=logger);problem.set_events_group(group)
    solver=BackEulerImplicitIntegration(problem=problem,t0=0.,t_end=.4,h=step,max_iter=100,tolerance=1e-8)
    times,values,initialized,converged=solver.simulate()
    if not initialized or not converged or not np.isfinite(values).all() or times[-1]<.4-1e-9:raise ValueError('Truncated or failed RMS trajectory')
    trace={'time_s':times}
    for key,ref,scale in [('load_p_mw',Ref.P,-grid.Sbase),('load_q_mvar',Ref.Q,-grid.Sbase),('voltage_pu',Ref.Vm,1.)]:
        v=load.rms_model.external_mapping[ref];trace[key]=values[:,problem.uid2idx_vars[v.uid]]*scale
    for block in load.rms_model.get_all_blocks():
        for v in block.state_vars:
            trace['state_'+v.name]=values[:,problem.uid2idx_vars[v.uid]]
    return trace,{'initialized':bool(initialized),'converged':bool(converged),'states':problem.get_states_number(),
                  'diagnostics':[{'message':e.msg,'device':str(e.device),'value':str(e.value)} for e in logger.entries]}
