#!/usr/bin/env python3
"""
Seed football venues into sportify.db.

Data sourced from a one-time OpenStreetMap Overpass query for London,
embedded here to avoid runtime API dependency.

Usage (run from project root):
    .venv/bin/python fetch_venues.py
"""

import asyncio
import sys

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import app.models  # noqa: F401 — registers all ORM models
from app.models.field import Field
from app.models.field_owner import FieldOwner

DATABASE_URL = "sqlite+aiosqlite:///./sportify.db"

# ---------------------------------------------------------------------------
# Venue data — real London football pitches from OpenStreetMap
# (lat, lng, name, address, price_per_match, available_formats)
# ---------------------------------------------------------------------------
VENUES = [
    # Central / Inner London
    (51.5175, -0.1046, "Market Road Pitches",              "Market Rd, Islington N7 9PL",              20.0,  '["5v5", "7v7"]'),
    (51.5167, -0.2096, "Westway Sports Centre",            "1 Crowthorne Rd, London W10 6RP",          35.0,  '["5v5", "7v7"]'),
    (51.5063, -0.0875, "King Square Games Area",           "King Square, London EC1V 8DS",              20.0,  '["5v5"]'),
    (51.5379, -0.1076, "Whittington Park Football Pitch",  "Yerbury Rd, Islington N19 4RS",             20.0,  '["5v5", "7v7"]'),

    # North London
    (51.5527, -0.0991, "Highbury Fields AstroTurf",        "Highbury Crescent, London N5 1RR",         30.0,  '["5v5", "7v7"]'),
    (51.5646, -0.1097, "Down Lane Football Pitch",         "Down Lane Park, Tottenham N17 6AR",         20.0,  '["5v5", "7v7"]'),
    (51.5881, -0.0700, "Powerleague Tottenham",            "White Hart Lane, London N17 8AZ",           45.0,  '["5v5", "7v7"]'),
    (51.6033, -0.1823, "Wingate & Finchley F.C.",          "Summers Lane, London N12 0PD",              25.0,  '["7v7", "11v11"]'),
    (51.6099, -0.2503, "Football Foundation Grahame Park", "Grahame Park Way, Barnet NW9 5XA",         20.0,  '["5v5", "7v7"]'),
    (51.5962, -0.3355, "Silver Jubilee Park",              "Townsend Lane, Harrow HA3 0XD",            20.0,  '["7v7", "11v11"]'),

    # East London
    (51.5516, -0.0280, "Hackney Marshes Centre",           "Homerton Rd, Hackney E9 5PF",              20.0,  '["5v5", "7v7", "11v11"]'),
    (51.5524, -0.0205, "Mabley Green Astro Turf",          "Mabley Green, Hackney E9 5SJ",             20.0,  '["5v5", "7v7"]'),
    (51.5451,  0.0280, "Old Spotted Dog Ground",           "Upton Lane, Forest Gate E7 9NP",           20.0,  '["7v7", "11v11"]'),
    (51.5451,  0.0105, "Stebondale Sports Pitches",        "Stebondale St, Cubitt Town E14 3AH",       20.0,  '["5v5", "7v7"]'),
    (51.5099,  0.1121, "Three Corners 3G Astroturf",       "Crossway, Thamesmead SE28 0HF",            25.0,  '["5v5", "7v7"]'),
    (51.5831, -0.0197, "Low Hall Sports Ground",           "Lea Bridge Rd, Walthamstow E17 9DS",       20.0,  '["7v7", "11v11"]'),
    (51.5480, -0.0055, "Lyle Park Football Pitch",         "Lyle Park, North Woolwich E16 2LN",        15.0,  '["5v5", "7v7"]'),

    # South London
    (51.4445, -0.0802, "Dulwich Hamlet FC",                "Dog Kennel Hill, East Dulwich SE22 8BN",   25.0,  '["7v7", "11v11"]'),
    (51.4249, -0.0770, "Crystal Palace FC Academy",        "Copers Cope Rd, Beckenham BR3 1NZ",        40.0,  '["7v7", "11v11"]'),
    (51.4217, -0.1866, "AFC Wimbledon",                    "Plough Lane, Wimbledon SW17 0BL",          30.0,  '["7v7", "11v11"]'),
    (51.4248, -0.1855, "Goals Wimbledon",                  "Plough Lane, Wimbledon SW17 0BL",          40.0,  '["5v5", "7v7"]'),
    (51.3979, -0.2199, "Raynes Park Vale FC",              "Grand Drive, Raynes Park SW20 9NA",        25.0,  '["7v7", "11v11"]'),
    (51.4613, -0.1480, "Powerleague Clapham",              "Clapham Common South Side, SW4 9DE",       45.0,  '["5v5", "7v7"]'),
    (51.4329, -0.1507, "Homestall Road Sports Ground",     "Homestall Rd, London SE22 0SQ",            20.0,  '["7v7", "11v11"]'),
    (51.4027, -0.0261, "Goals Soccer Centre Beckenham",    "Eden Park Ave, Beckenham BR3 3JN",         45.0,  '["5v5", "7v7"]'),

    # West London
    (51.5013, -0.2257, "Powerleague Shepherds Bush",       "India Way, Shepherd's Bush W12 7RH",       45.0,  '["5v5", "7v7"]'),
    (51.4847, -0.2244, "St Paul's Sports Ground",          "Lonsdale Rd, Barnes SW13 9QL",             25.0,  '["7v7", "11v11"]'),
    (51.4773, -0.3350, "Goals Gillette Corner",            "The Arena, Isleworth TW7 5QD",             40.0,  '["5v5", "7v7"]'),
    (51.5219, -0.3033, "Hanwell Town F.C.",                "Reynolds Field, Perivale UB6 8TL",         20.0,  '["7v7", "11v11"]'),
    (51.4927, -0.2415, "The Grove Five a Side",            "Dalling Rd, Hammersmith W6 0JA",           30.0,  '["5v5"]'),
    (51.5193, -0.2837, "Warren Sports Pitch",              "Warren Rd, Ealing W5 3EB",                 20.0,  '["7v7", "11v11"]'),

    # Wembley / North-West
    (51.5561, -0.2807, "Goals Soccer Centres (Wembley)",   "Forward Dr, Harrow HA3 8NT",               45.0,  '["5v5", "7v7"]'),
    (51.5638, -0.3000, "Vale Farm Sports Centre",          "Watford Rd, Sudbury HA0 3HG",              35.0,  '["5v5", "7v7", "11v11"]'),
    (51.5559, -0.2828, "AFC Wembley",                      "Wembley, London HA9 0DH",                  20.0,  '["7v7", "11v11"]'),
    (51.6033, -0.2490, "Ainslie Wood Public Football",     "Ainslie Wood Rd, Chingford E4 9DB",        15.0,  '["7v7", "11v11"]'),

    # Outer East
    (51.5815, -0.0162, "Taplow Football Pitch",            "Taplow Rd, Tottenham N17 0JF",             15.0,  '["7v7", "11v11"]'),
    (51.5451, -0.0010, "Ten-Em-Bee Sports Centre",         "Chigwell Rd, Woodford IG8 8DG",            30.0,  '["5v5", "7v7"]'),
    (51.5405,  0.0452, "Lucozade Powerleague (Beckton)",   "Claps Gate Lane, Beckton E6 5LP",          45.0,  '["5v5", "7v7"]'),

    # Miscellaneous inner
    (51.5345, -0.1290, "Dylan Thomas Arena",               "Islip St, Kentish Town NW5 2TH",           20.0,  '["5v5", "7v7"]'),
    (51.5270, -0.1574, "Football Samurai",                 "Regent's Park Rd, London NW1 8UR",         35.0,  '["5v5"]'),
    (51.5440, -0.1041, "The Frederick Knight Ground",      "Tufnell Park Rd, London N7 0PS",           20.0,  '["7v7", "11v11"]'),
    (51.5291, -0.0781, "Highgate Pitch",                   "Highgate Rd, Gospel Oak NW5 1QJ",          20.0,  '["5v5", "7v7"]'),
    (51.5112, -0.0566, "Cruyff Court Aldgate",             "Aldgate, London E1 8DP",                   15.0,  '["5v5"]'),
]


async def seed_venues() -> None:
    engine = create_async_engine(DATABASE_URL)
    Session = async_sessionmaker(engine, expire_on_commit=False)

    async with Session() as db:
        result = await db.execute(select(FieldOwner))
        owners = result.scalars().all()
        if not owners:
            print("❌  No field owners found. Run  .venv/bin/python seed.py  first.")
            sys.exit(1)

        print(f"✓  {len(owners)} field owner(s) found. Inserting {len(VENUES)} venues…\n")

        for i, (lat, lng, name, address, price, formats) in enumerate(VENUES):
            owner = owners[i % len(owners)]
            db.add(Field(
                owner_id=owner.id,
                name=name,
                description=None,
                address=address,
                latitude=lat,
                longitude=lng,
                is_active=True,
                price_per_match=price,
                available_formats=formats,
            ))
            print(f"  + {name}")

        await db.commit()

    await engine.dispose()

    print(f"\n✅  {len(VENUES)} venues inserted into sportify.db.")
    print("\nStart the backend:")
    print("  .venv/bin/uvicorn app.main:app --reload")


if __name__ == "__main__":
    asyncio.run(seed_venues())
