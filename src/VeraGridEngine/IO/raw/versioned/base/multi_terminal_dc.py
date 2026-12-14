"""PSS/E multi-terminal DC RAW and RAWX record types."""

from VeraGridEngine.IO.raw.psse_object import RawObject
from VeraGridEngine.IO.raw.psse_property import PsseProperty


class RawMultiTerminalDC(RawObject):
    """Represent one multi-terminal dc network record."""

    __slots__ = ('NAME', 'NCONV', 'NDCBS', 'NDCLN', 'MDC', 'VCONV', 'VCMOD', 'VCONVN')
    LOCAL_PROPERTIES: tuple[PsseProperty, ...] = (
        PsseProperty(property_name="NAME", rawx_key="name", class_type=str),
        PsseProperty(property_name="NCONV", rawx_key="nconv", class_type=int),
        PsseProperty(property_name="NDCBS", rawx_key="ndcbs", class_type=int),
        PsseProperty(property_name="NDCLN", rawx_key="ndcln", class_type=int),
        PsseProperty(property_name="MDC", rawx_key="mdc", class_type=int),
        PsseProperty(property_name="VCONV", rawx_key="vconv", class_type=int),
        PsseProperty(property_name="VCMOD", rawx_key="vcmod", class_type=float),
        PsseProperty(property_name="VCONVN", rawx_key="vconvn", class_type=int),
    )

    def __init__(self) -> None:
        """Initialize the multi-terminal dc network with RAW defaults.

        :return: None.
        """
        super().__init__("Multi-terminal DC network")
        self.NAME: str = ''
        self.NCONV: int = 0
        self.NDCBS: int = 0
        self.NDCLN: int = 0
        self.MDC: int = 0
        self.VCONV: int = 0
        self.VCMOD: float = 0.0
        self.VCONVN: int = 0

    def get_id(self) -> str:
        """Return the record identity.

        :return: PSS/E identity.
        """
        return self.NAME


class RawMultiTerminalDCConverter(RawObject):
    """Represent one multi-terminal dc converter record."""

    __slots__ = ('NAME', 'IB', 'N', 'ANGMX', 'ANGMN', 'RC', 'XC', 'EBAS', 'TR', 'TAP', 'TPMX', 'TPMN', 'TSTP', 'SETVL', 'DCPF', 'MARG', 'CNVCOD', 'saved_p_mw', 'saved_q_mvar', 'saved_dc_bus_index', 'saved_ac_node')
    LOCAL_PROPERTIES: tuple[PsseProperty, ...] = (
        PsseProperty(property_name="NAME", rawx_key="name", class_type=str),
        PsseProperty(property_name="IB", rawx_key="ib", class_type=int),
        PsseProperty(property_name="N", rawx_key="nbrdg", class_type=int),
        PsseProperty(property_name="ANGMX", rawx_key="angmx", class_type=float),
        PsseProperty(property_name="ANGMN", rawx_key="angmn", class_type=float),
        PsseProperty(property_name="RC", rawx_key="rc", class_type=float),
        PsseProperty(property_name="XC", rawx_key="xc", class_type=float),
        PsseProperty(property_name="EBAS", rawx_key="ebas", class_type=float),
        PsseProperty(property_name="TR", rawx_key="tr", class_type=float),
        PsseProperty(property_name="TAP", rawx_key="tap", class_type=float),
        PsseProperty(property_name="TPMX", rawx_key="tpmx", class_type=float),
        PsseProperty(property_name="TPMN", rawx_key="tpmn", class_type=float),
        PsseProperty(property_name="TSTP", rawx_key="tstp", class_type=float),
        PsseProperty(property_name="SETVL", rawx_key="setvl", class_type=float),
        PsseProperty(property_name="DCPF", rawx_key="dcpf", class_type=float),
        PsseProperty(property_name="MARG", rawx_key="marg", class_type=float),
        PsseProperty(property_name="CNVCOD", rawx_key="cnvcod", class_type=int),
    )

    def __init__(self) -> None:
        """Initialize the multi-terminal dc converter with RAW defaults.

        :return: None.
        """
        super().__init__("Multi-terminal DC converter")
        self.NAME: str = ''
        self.IB: int = 0
        self.N: int = 0
        self.ANGMX: float = 0.0
        self.ANGMN: float = 0.0
        self.RC: float = 0.0
        self.XC: float = 0.0
        self.EBAS: float = 0.0
        self.TR: float = 1.0
        self.TAP: float = 1.0
        self.TPMX: float = 1.5
        self.TPMN: float = 0.51
        self.TSTP: float = 0.00625
        self.SETVL: float = 0.0
        self.DCPF: float = 1.0
        self.MARG: float = 0.0
        self.CNVCOD: int = 1
        self.saved_p_mw: float | None = None
        self.saved_q_mvar: float | None = None
        self.saved_dc_bus_index: int | None = None
        self.saved_ac_node: int | None = None

    def get_id(self) -> str:
        """Return the record identity.

        :return: PSS/E identity.
        """
        return f"{self.NAME}_{self.IB}"


class RawMultiTerminalDCBus(RawObject):
    """Represent one multi-terminal dc bus record."""

    __slots__ = ('NAME', 'IDC', 'IB', 'AREA', 'ZONE', 'DCNAME', 'IDC2', 'RGRND', 'OWNER', 'saved_voltage_kv')
    LOCAL_PROPERTIES: tuple[PsseProperty, ...] = (
        PsseProperty(property_name="NAME", rawx_key="name", class_type=str),
        PsseProperty(property_name="IDC", rawx_key="idc", class_type=int),
        PsseProperty(property_name="IB", rawx_key="ib", class_type=int),
        PsseProperty(property_name="AREA", rawx_key="area", class_type=int),
        PsseProperty(property_name="ZONE", rawx_key="zone", class_type=int),
        PsseProperty(property_name="DCNAME", rawx_key="dcname", class_type=str),
        PsseProperty(property_name="IDC2", rawx_key="idc2", class_type=int),
        PsseProperty(property_name="RGRND", rawx_key="rgrnd", class_type=float),
        PsseProperty(property_name="OWNER", rawx_key="owner", class_type=int),
    )

    def __init__(self) -> None:
        """Initialize the multi-terminal dc bus with RAW defaults.

        :return: None.
        """
        super().__init__("Multi-terminal DC bus")
        self.NAME: str = ''
        self.IDC: int = 0
        self.IB: int = 0
        self.AREA: int = 1
        self.ZONE: int = 1
        self.DCNAME: str = ''
        self.IDC2: int = 0
        self.RGRND: float = 0.0
        self.OWNER: int = 1
        self.saved_voltage_kv: float | None = None

    def get_id(self) -> str:
        """Return the record identity.

        :return: PSS/E identity.
        """
        return f"{self.NAME}_{self.IDC}"


class RawMultiTerminalDCLink(RawObject):
    """Represent one multi-terminal dc link record."""

    __slots__ = ('NAME', 'IDC', 'JDC', 'CKT', 'MET', 'RDC', 'LDC')
    LOCAL_PROPERTIES: tuple[PsseProperty, ...] = (
        PsseProperty(property_name="NAME", rawx_key="name", class_type=str),
        PsseProperty(property_name="IDC", rawx_key="idc", class_type=int),
        PsseProperty(property_name="JDC", rawx_key="jdc", class_type=int),
        PsseProperty(property_name="CKT", rawx_key="dcckt", class_type=str),
        PsseProperty(property_name="MET", rawx_key="met", class_type=int),
        PsseProperty(property_name="RDC", rawx_key="rdc", class_type=float),
        PsseProperty(property_name="LDC", rawx_key="ldc", class_type=float),
    )

    def __init__(self) -> None:
        """Initialize the multi-terminal dc link with RAW defaults.

        :return: None.
        """
        super().__init__("Multi-terminal DC link")
        self.NAME: str = ''
        self.IDC: int = 0
        self.JDC: int = 0
        self.CKT: str = '1'
        self.MET: int = 1
        self.RDC: float = 0.0
        self.LDC: float = 0.0

    def get_id(self) -> str:
        """Return the record identity.

        :return: PSS/E identity.
        """
        return f"{self.NAME}_{self.IDC}_{self.JDC}_{self.CKT}"
