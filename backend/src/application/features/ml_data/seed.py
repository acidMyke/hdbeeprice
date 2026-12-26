from datetime import date

from application.features.ml_data.models import MrtStage, PointOfInterest

# Stations that the LTA exits dataset does not list, mostly unopened ones, as code: (name, latitude, longitude).
# Copied once from OpenStreetMap (ODbL), and DE1 from the URA Master Plan 2025 rail station layer. Future sites may move.
STATION_LOCATIONS: dict[str, tuple[str, float, float]] = {
    "CC30": ("KEPPEL MRT STATION", 1.270462, 103.830708),
    "CC31": ("CANTONMENT MRT STATION", 1.273107, 103.837062),
    "CC32": ("PRINCE EDWARD ROAD MRT STATION", 1.273286, 103.847099),
    "CP1": ("PASIR RIS MRT STATION", 1.371240, 103.949416),
    "CP2": ("ELIAS MRT STATION", 1.383189, 103.939355),
    "CP3": ("RIVIERA MRT STATION", 1.394546, 103.916150),
    "CP4": ("PUNGGOL MRT STATION", 1.405383, 103.902640),
    "CR2": ("AVIATION PARK MRT STATION", 1.370172, 104.003517),
    "CR3": ("LOYANG MRT STATION", 1.371734, 103.972657),
    "CR5": ("PASIR RIS MRT STATION", 1.371240, 103.949416),
    "CR6": ("BRIGHT HILL MRT STATION", 1.363063, 103.834818),
    "CR7": ("DEFU MRT STATION", 1.362384, 103.899015),
    "CR8": ("HOUGANG MRT STATION", 1.370778, 103.891243),
    "CR9": ("SERANGOON NORTH MRT STATION", 1.370432, 103.874084),
    "CR10": ("TAVISTOCK MRT STATION", 1.370076, 103.863587),
    "CR12": ("TECK GHEE MRT STATION", 1.365556, 103.843446),
    "CR13": ("BRIGHT HILL MRT STATION", 1.363063, 103.834818),
    "CR14": ("TURF CITY MRT STATION", 1.340856, 103.794208),
    "CR15": ("KING ALBERT PARK MRT STATION", 1.334104, 103.782750),
    "CR16": ("MAJU MRT STATION", 1.328149, 103.776705),
    "CR17": ("CLEMENTI MRT STATION", 1.316134, 103.765904),
    "CR18": ("WEST COAST MRT STATION", 1.310540, 103.758090),
    "CR19": ("JURONG LAKE DISTRICT MRT STATION", 1.327080, 103.739633),
    "CR20": ("CR20 MRT STATION", 1.323756, 103.725620),
    "CR21": ("CR21 MRT STATION", 1.314189, 103.712223),
    "CR22": ("CR22 MRT STATION", 1.312242, 103.672888),
    "CR23": ("GUL CIRCLE MRT STATION", 1.317206, 103.661434),
    "DE1": ("DE1 MRT STATION", 1.400609, 103.753449),
    "DE2": ("SUNGEI KADUT MRT STATION", 1.413523, 103.748868),
    "DT4": ("HUME MRT STATION", 1.354468, 103.769124),
    "DT36": ("XILIN MRT STATION", 1.328656, 103.964900),
    "DT37": ("SUNGEI BEDOK MRT STATION", 1.320391, 103.957260),
    "JE1": ("TENGAH PLANTATION MRT STATION", 1.357338, 103.733454),
    "JE2": ("TENGAH PARK MRT STATION", 1.352294, 103.736805),
    "JE3": ("BUKIT BATOK WEST MRT STATION", 1.345641, 103.739547),
    "JE4": ("TOH GUAN MRT STATION", 1.339950, 103.742527),
    "JE6": ("JURONG TOWN HALL MRT STATION", 1.326348, 103.745188),
    "JE7": ("PANDAN RESERVOIR MRT STATION", 1.320528, 103.744836),
    "JS2": ("CHOA CHU KANG WEST MRT STATION", 1.379215, 103.740000),
    "JS3": ("TENGAH MRT STATION", 1.366396, 103.730084),
    "JS4": ("HONG KAH MRT STATION", 1.358065, 103.726118),
    "JS5": ("CORPORATION MRT STATION", 1.352998, 103.713846),
    "JS6": ("JURONG WEST MRT STATION", 1.349190, 103.708289),
    "JS7": ("BAHAR JUNCTION MRT STATION", 1.345810, 103.702356),
    "JS9": ("ENTERPRISE MRT STATION", 1.332731, 103.708588),
    "JS10": ("TUKANG MRT STATION", 1.325406, 103.709247),
    "JS11": ("JURONG HILL MRT STATION", 1.318591, 103.710216),
    "JS12": ("JURONG PIER MRT STATION", 1.313149, 103.710334),
    "JW1": ("GEK POH MRT STATION", 1.348348, 103.698107),
    "JW2": ("TAWAS MRT STATION", 1.350656, 103.691889),
    "JW3": ("NANYANG GATEWAY MRT STATION", 1.353701, 103.686601),
    "JW4": ("NANYANG CRESCENT MRT STATION", 1.348531, 103.680976),
    "JW5": ("PENG KANG HILL MRT STATION", 1.343016, 103.678629),
    "NS6": ("SUNGEI KADUT MRT STATION", 1.413523, 103.748868),
    "TE10": ("MOUNT PLEASANT MRT STATION", 1.328573, 103.835177),
    "TE22A": ("FOUNDERS' MEMORIAL MRT STATION", 1.290923, 103.868968),
    "TE30": ("BEDOK SOUTH MRT STATION", 1.316441, 103.949051),
    "TE31": ("SUNGEI BEDOK MRT STATION", 1.320391, 103.957260),
    "TE32": ("CHANGI TERMINAL 5 MRT STATION", 1.324433, 103.991997),
}


def get_mrt_stage_seed_data() -> list[MrtStage]:
    stages = _get_mrt_stages()
    for stage in stages:
        stage.station_locations = {
            number: {"name": name, "latitude": latitude, "longitude": longitude}
            for number in stage.station_numbers
            if (location := STATION_LOCATIONS.get(stage.line_prefix + number))
            for name, latitude, longitude in [location]
        }
    return stages


def _get_mrt_stages() -> list[MrtStage]:
    return [
        # Operational post-2015
        MrtStage(
            line_prefix="EW",
            station_numbers=[str(i) for i in range(30, 34)],
            announced_date=date(2011, 1, 11),
            operation_date=date(2017, 6, 18),
        ),
        MrtStage(
            line_prefix="DT",
            station_numbers=[str(i) for i in range(20, 36)],
            announced_date=date(2010, 8, 20),
            operation_date=date(2017, 10, 21),
        ),
        MrtStage(
            line_prefix="NS",
            station_numbers=["12"],
            announced_date=date(2014, 6, 27),
            operation_date=date(2019, 11, 2),
        ),
        MrtStage(
            line_prefix="TE",
            station_numbers=["1", "2", "3"],
            announced_date=date(2012, 8, 29),
            operation_date=date(2020, 1, 31),
        ),
        MrtStage(
            line_prefix="TE",
            station_numbers=[str(i) for i in range(4, 10)],
            announced_date=date(2012, 8, 29),
            operation_date=date(2021, 8, 28),
        ),
        MrtStage(
            line_prefix="TE",
            station_numbers=[str(i) for i in range(11, 23) if i != 21],
            announced_date=date(2012, 8, 29),
            operation_date=date(2022, 11, 13),
        ),
        MrtStage(
            line_prefix="TE",
            station_numbers=[str(i) for i in range(23, 30)],
            announced_date=date(2014, 8, 15),
            operation_date=date(2024, 6, 23),
        ),
        MrtStage(
            line_prefix="NE",
            station_numbers=["18"],
            announced_date=date(2013, 1, 17),
            operation_date=date(2024, 12, 10),
        ),
        MrtStage(
            line_prefix="DT",
            station_numbers=["4"],
            announced_date=date(2019, 3, 7),
            operation_date=date(2025, 2, 28),
        ),
        MrtStage(
            line_prefix="CC",
            station_numbers=["30", "31", "32"],
            announced_date=date(2013, 1, 17),
            operation_date=date(2026, 7, 12),
        ),
        MrtStage(
            line_prefix="TE",
            station_numbers=["30", "31"],
            announced_date=date(2014, 8, 15),
            operation_date=date(2026, 12, 26),
        ),
        MrtStage(
            line_prefix="DT",
            station_numbers=["36", "37"],
            announced_date=date(2014, 8, 15),
            operation_date=date(2026, 12, 26),
        ),
        # Under construction / unopened (operation_date=None)
        MrtStage(
            line_prefix="TE",
            station_numbers=["10", "21"],
            announced_date=date(2012, 8, 29),
            operation_date=None,
        ),
        MrtStage(
            line_prefix="TE",
            station_numbers=["22A"],
            announced_date=date(2019, 1, 7),
            operation_date=None,
        ),
        MrtStage(
            line_prefix="TE",
            station_numbers=["32"],
            announced_date=date(2025, 7, 25),
            operation_date=None,
        ),
        MrtStage(
            line_prefix="JS",
            station_numbers=[str(i) for i in range(1, 13)],
            announced_date=date(2018, 5, 9),
            operation_date=None,
        ),
        MrtStage(
            line_prefix="JE",
            station_numbers=[str(i) for i in range(1, 8)],
            announced_date=date(2018, 5, 9),
            operation_date=None,
        ),
        MrtStage(
            line_prefix="JW",
            station_numbers=[str(i) for i in range(1, 6)],
            announced_date=date(2018, 5, 9),
            operation_date=None,
        ),
        MrtStage(
            line_prefix="CR",
            station_numbers=[str(i) for i in range(2, 14)],
            announced_date=date(2019, 1, 25),
            operation_date=None,
        ),
        MrtStage(
            line_prefix="CP",
            station_numbers=[str(i) for i in range(1, 5)],
            announced_date=date(2020, 3, 10),
            operation_date=None,
        ),
        MrtStage(
            line_prefix="CR",
            station_numbers=[str(i) for i in range(14, 20)],
            announced_date=date(2022, 9, 20),
            operation_date=None,
        ),
        # Cross Island Line Phase 3
        MrtStage(
            line_prefix="CR",
            station_numbers=["20", "21", "22", "23"],
            announced_date=date(2026, 7, 31),
            operation_date=None,
        ),
        # Downtown Line extension, first announced in LTMP 2040
        MrtStage(
            line_prefix="DE",
            station_numbers=["1", "2"],
            announced_date=date(2019, 5, 25),
            operation_date=None,
        ),
        # Sungei Kadut interchange
        MrtStage(
            line_prefix="NS",
            station_numbers=["6"],
            announced_date=date(2019, 5, 25),
            operation_date=None,
        ),
        # LRT Stages
        MrtStage(
            line_prefix="PW",
            station_numbers=["1"],
            announced_date=date(2016, 2, 18),
            operation_date=date(2016, 2, 29),
        ),
        MrtStage(
            line_prefix="PW",
            station_numbers=["3"],
            announced_date=date(2016, 12, 19),
            operation_date=date(2016, 12, 29),
        ),
        MrtStage(
            line_prefix="PW",
            station_numbers=["4"],
            announced_date=date(2017, 3, 20),
            operation_date=date(2017, 3, 31),
        ),
        MrtStage(
            line_prefix="PW",
            station_numbers=["2"],
            announced_date=date(2024, 7, 31),
            operation_date=date(2024, 8, 15),
        ),
    ]


def get_poi_seed_data() -> list[PointOfInterest]:
    return [
        # CBD & Central Urban Areas
        PointOfInterest(
            name="Raffles Place",
            category="cbd",
            latitude=1.2836,
            longitude=103.8516,
        ),
        PointOfInterest(
            name="City Hall",
            category="central",
            latitude=1.2924,
            longitude=103.8532,
        ),
        PointOfInterest(
            name="Bugis",
            category="central",
            latitude=1.3006,
            longitude=103.8559,
        ),
        PointOfInterest(
            name="Orchard Road",
            category="central",
            latitude=1.3048,
            longitude=103.8318,
        ),
        PointOfInterest(
            name="Jurong Lake District",
            category="employment",
            latitude=1.3383,
            longitude=103.7412,
        ),
        PointOfInterest(
            name="One North",
            category="employment",
            latitude=1.2999,
            longitude=103.7874,
        ),
        PointOfInterest(
            name="Paya Lebar",
            category="employment",
            latitude=1.3175,
            longitude=103.8941,
        ),
        PointOfInterest(
            name="Changi Airport",
            category="airport",
            latitude=1.3592,
            longitude=103.9894,
        ),
        PointOfInterest(
            name="Woodlands Checkpoint",
            category="checkpoint",
            latitude=1.4458,
            longitude=103.7687,
        ),
        PointOfInterest(
            name="Tuas Checkpoint",
            category="checkpoint",
            latitude=1.3490,
            longitude=103.6358,
        ),
        PointOfInterest(
            name="East Coast Park",
            category="coast",
            latitude=1.3008,
            longitude=103.9122,
        ),
        PointOfInterest(
            name="Sentosa",
            category="coast",
            latitude=1.2543,
            longitude=103.8132,
        ),
    ]
