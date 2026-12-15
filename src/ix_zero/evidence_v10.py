"""Evidence-first adapter for the unchanged v9 finite binary inquiry.

A direct observation or an entailed value survives grammar refutation.
Model-dependent proposals remain separate. No inferred authorization.
"""
from .integrated_v9 import IntegratedInquiry


def readout(session,channel,x):
    if not isinstance(session,IntegratedInquiry):raise ValueError('integrated session required')
    support=session.inspect_support(channel,x)
    conditional=session.forecast(channel,x)
    measured={r.value[session.embodiment.channels.index(channel)] for r in session.embodiment.receipts
              if not r.denied and r.calibrated and session.encode(r.pair)==x}
    status=support['status'];known=support['evidence_only_value']
    if status=='contradictory_calibrated_constraints' or len(measured)>1:
        value,kind=None,'contradictory_evidence'
    elif known is not None:
        value,kind=known,'observed' if measured else 'entailed_under_declared_contract'
    else:
        value,kind=None,'underdetermined' if support['unrestricted_assignments'] else 'no_calibrated_evidence'
    return {'value':value,'status':kind,'conditional_proposal':conditional['value'],
            'conditional_status':conditional['status'],'support':support,'authorization':False,
            'scope':'host-declared finite binary contract; calibration not independently established'}
