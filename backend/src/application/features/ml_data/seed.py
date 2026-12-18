from datetime import date

from application.features.ml_data.models import MrtStage, PointOfInterest


def get_mrt_stage_seed_data() -> list[MrtStage]:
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
