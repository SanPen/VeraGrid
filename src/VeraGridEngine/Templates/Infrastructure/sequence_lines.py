# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Built-in sequence lines catalogue."""

from VeraGridEngine.Devices.Branches.sequence_line_type import SequenceLineType


def get_sequence_lines_catalogue() -> list[SequenceLineType]:
    """Create the built-in sequence lines catalogue.

    :return: Independent catalogue objects.
    """
    return [
        SequenceLineType(name='line-1circuit 66 ree-pl', Vnom=66, Imax=99999, R=0.08502216, X=0.4189726, B=2.730109, R0=0.2956837, X0=1.050646, B0=1.74242),
        SequenceLineType(name='line-2circuit 66 ree-pl', Vnom=66, Imax=99999, R=0.08513718, X=0.3952022, B=2.914192, R0=0.2918894, X0=1.106744, B0=1.762037),
        SequenceLineType(name='line-1circuit 132 ree-pl', Vnom=132, Imax=99999, R=0.08502153, X=0.4189725, B=2.725914, R0=0.2954152, X0=1.051309, B0=1.680524),
        SequenceLineType(name='line-2circuit 132 ree-pl', Vnom=132, Imax=99999, R=0.08513653, X=0.3952021, B=2.91155, R0=0.2916124, X0=1.107409, B0=1.729161),
        SequenceLineType(name='line-1circuit 220 ree-pl', Vnom=220, Imax=99999, R=0.06962962, X=0.4130883, B=2.761275, R0=0.280965, X0=1.043308, B0=1.645389),
        SequenceLineType(name='line-2circuit 220 ree-pl', Vnom=220, Imax=99999, R=0.06988352, X=0.4031183, B=2.853631, R0=0.2736479, X0=1.079605, B0=1.775892),
        SequenceLineType(name='line 400 ree-pl', Vnom=400, Imax=99999, R=0.02576, X=0.27664, B=4.159625, R0=0.27808, X0=0.884, B0=2.21025),
        SequenceLineType(name='cable-1circuit 66 ree-pl', Vnom=66, Imax=99999, R=0.0260000000018278, X=0.158795023182825, B=111.8, R0=0.114924972972772, X0=0.052853751529279, B0=111.8),
        SequenceLineType(name='cable-2circuit 66 ree-pl', Vnom=66, Imax=99999, R=0.0260902138098056, X=0.15842562643925, B=111.8, R0=0.112606547757052, X0=0.0603664308381978, B0=111.8),
        SequenceLineType(name='cable-1circuit 132 ree-pl', Vnom=132, Imax=99999, R=0.0212000000073736, X=0.14759535650638, B=91.97, R0=0.112363388418319, X0=0.0568240152757576, B0=91.97),
        SequenceLineType(name='cable-2circuit 132 ree-pl', Vnom=132, Imax=99999, R=0.0212996152072688, X=0.14721413948451, B=91.97, R0=0.109618264659964, X0=0.0650947534447471, B0=91.97),
        SequenceLineType(name='cable-1circuit 220 ree-pl', Vnom=220, Imax=99999, R=0.0148200009809731, X=0.168985574109163, B=78.4958340425946, R0=0.101768426874426, X0=0.0640180160842273, B0=78.4958340425946),
        SequenceLineType(name='cable-2circuit 220 ree-pl', Vnom=220, Imax=99999, R=0.0149474357510004, X=0.168265901187744, B=78.4958340425946, R0=0.100129229819734, X0=0.0719390739723967, B0=78.4958340425946),
    ]
