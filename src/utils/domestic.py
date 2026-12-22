"""Mainland-China route detection for flight data source routing.

Domestic (mainland) routes use VariFlight (飞友/飞常准) Aviation MCP.
Everything else (Hong Kong/Macao/Taiwan and international) uses API.SH (Trip.com).
"""

# Mainland China airports (IATA), plus the common city codes below.
_MAINLAND_AIRPORTS = """
PEK PKX SHA PVG CAN SZX CTU TFU CKG HGH NKG WUH XIY KMG CSX TAO XMN TSN CGO SHE
DLC HAK SYX HRB CGQ SJW TNA TYN LHW INC HET XNN URC LXA KWE NNG KWL FOC KHN HFE
WNZ NGB WUX CZX NTG YTY XUZ LYG YNZ HIA YIW HSN HYN TXN AQG FUG LYI WEF WEH YNT
RIZ DOY JNG HZA TVS ZQZ HDG BAV DSN CIF HLD HLH XIL RLK WUA RHT NDG MDG JMU DQA
LDS HEK OHE JXA YNJ NBS TNH DBC JNZ DDG YKH CHG AOG LYA NNY XAI HQQ CHQ YIH XFN
ENH SHS WDS HPG DYG CGD HNY HJJ LLF WGN YYG HCZ KOW JDZ JIU JGS SQD YIC JJN WUS
LCX SQJ ZUH SWA ZHA HUZ FUO MXZ HSC BAR LZH BHY AEB WUZ HCJ ZYI TEN ACX AVA HZH
BFJ LPF LJG DLU JHG LUM TCZ BSD ZAT WNH DIG LNJ SYM MIG LZO YBP DZH NAO XIC PZI
GYS BZX DCY JZH KGT AHJ WXN JIQ ENY UYN HZG AKA DNH JGN IQN YZY THQ JIC GXH ZHY
GYU GOQ YUS GMQ HXD KHG YIN KRL AKU HTN KCA HMI TLQ KRY AAT TCG BPL NLT FYN IQM
QSZ TWC ACF SHF LZY RKZ BPX NGQ DAT YCU CIU LFQ LLV WUT JUZ JUH BZU
""".split()

# City codes (三字码) for mainland cities that travellers commonly type.
_MAINLAND_CITIES = """
BJS SHA CAN CTU CKG HGH NKG WUH SIA KMG CSX TAO XMN TSN CGO SHE DLC HAK SYX HRB
CGQ SJW TNA TYN LHW INC HET XNN URC LXA KWE NNG KWL FOC KHN HFE WNZ NGB WUX CZX
NTG YTY XUZ LYG YNZ HIA YIW HSN HYN YNT RIZ JNG LYA NNY YIH XFN DYG ENH ZUH SWA
ZHA JJN ZYI LJG DLU JHG MIG LZO YBP DZH NAO XIC PZI UYN DNH JGN YZY KHG YIN KRL
AKU HTN KCA HMI DAT YCU LZH BHY HLD BAV DSN CIF TVS HDG ZQZ TNH DBC JNZ DDG
""".split()

# Airport -> city code, for the price tool that expects city triples.
AIRPORT_TO_CITY = {
    "PEK": "BJS", "PKX": "BJS",
    "SHA": "SHA", "PVG": "SHA",
    "CTU": "CTU", "TFU": "CTU",
    "TSN": "TSN", "CKG": "CKG",
    "CGO": "CGO", "WUH": "WUH",
}

MAINLAND_SET = {c.upper() for c in _MAINLAND_AIRPORTS} | {c.upper() for c in _MAINLAND_CITIES}

# Hong Kong / Macao / Taiwan are region routes: not domestic for this routing.
REGION_SET = {"HKG", "MFM", "TPE", "TSA", "KHH", "RMQ", "TNN", "HUN", "TTT", "KNH"}


def is_mainland(code: str | None) -> bool:
    return bool(code) and code.strip().upper() in MAINLAND_SET


def is_domestic_route(origin: str, destination: str) -> bool:
    """True only when both endpoints are mainland China airports/cities."""
    return is_mainland(origin) and is_mainland(destination) and not (
        origin.upper() in REGION_SET or destination.upper() in REGION_SET
    )


def to_city_code(iata: str) -> str:
    code = iata.strip().upper()
    return AIRPORT_TO_CITY.get(code, code)
