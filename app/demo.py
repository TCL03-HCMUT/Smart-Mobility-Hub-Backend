"""Initialize and seed the local SQLite demo database."""
import argparse

from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.utils import utc_now_iso, uuid_id
from app.core.security import hash_password
from app.database import Base, engine
from app.models.entities import (
    ChargingPoint, DemoCredential, DemoDataset, HubResource, MobilityHub, ParkingSpace,
    FleetParking, PrivateVehicle, PublicVehicle, SensorTelemetry, User, Vehicle,
)

DEMO_DATASET = "gogreen-demo-v1"
SHOWCASE_DATASET = "gogreen-showcase-v1"
SHOWCASE_PASSWORD = "12345678"
DEMO_PASSWORD = "gogreen-demo"
DEMO_ACCOUNTS = (
    ("student-anh", "anh@demo.example", "Nguyễn Minh Anh", "STUDENT"),
    ("student-bao", "bao@demo.example", "Trần Gia Bảo", "STUDENT"),
    ("operator-nam", "nam@demo.example", "Lê Hoàng Nam", "OPERATOR"),
)
DEMO_HUBS = (
    ("north", "Dormitory Hub"), ("library", "Central Library Hub"),
    ("science", "University Campus Hub"), ("metro", "Metro Interchange Hub"),
)
SHOWCASE_HUBS = (
    ("north", "Dormitory A Hub", 18, 10, 10),
    ("dormitory-b", "Dormitory B Hub", 20, 12, 12),
    ("library", "Central Library Hub", 16, 10, 10),
    ("science", "University Campus Hub", 18, 10, 10),
    ("metro", "Metro Interchange Hub", 16, 10, 10),
)


def demo_vehicle_ids(session):
    if session.get(DemoDataset, SHOWCASE_DATASET):
        counts = [(hub_id, fleet) for hub_id, _, _, _, fleet in SHOWCASE_HUBS]
    elif session.get(DemoDataset, DEMO_DATASET):
        counts = [(hub_id, 2) for hub_id, _ in DEMO_HUBS]
    else:
        return
    for hub_id, fleet in counts:
        for i in range(1, fleet + 1):
            yield f"{hub_id}-ev{i}"


def seed(session: Session, *, showcase: bool = False) -> bool:
    dataset = SHOWCASE_DATASET if showcase else DEMO_DATASET
    if session.get(DemoDataset, dataset):
        return False
    for table in Base.metadata.sorted_tables:
        if session.execute(select(1).select_from(table).limit(1)).first() is not None:
            raise ValueError("Use an empty database for demo seed. Set DATABASE_URL to a new SQLite file.")
    password = SHOWCASE_PASSWORD if showcase else DEMO_PASSWORD
    for user_id, email, name, role in DEMO_ACCOUNTS:
        if showcase:
            email = email.replace("@demo.example", "@gmail.com")
        session.add(User(
            user_id=user_id, email=email, sso_subject=email, display_name=name,
            user_type=role, status="ACTIVE",
        ))
        session.flush()
        session.add(DemoCredential(user_id=user_id, password_hash=hash_password(password)))
    observed = utc_now_iso()
    hubs = SHOWCASE_HUBS if showcase else [
        (hub_id, label, 4, 1, 2) for hub_id, label in DEMO_HUBS
    ]
    for hub_id, label, parking, charging, fleet in hubs:
        # Approximate demo pin beside the Dormitory B campus.
        coordinates = (
            {"latitude": "10.88268", "longitude": "106.78346"}
            if hub_id == "dormitory-b" else {}
        )
        session.add(MobilityHub(
            hub_id=hub_id, name=label, hub_type="CAMPUS", status="ACTIVE",
            max_parking_capacity=parking, max_charging_capacity=charging,
            **coordinates,
        ))
        session.flush()
        spaces = [
            HubResource(resource_id=f"{hub_id}-p{i}", hub_id=hub_id, code=f"P{i}", resource_type="PARKING_SPACE")
            for i in range(1, parking + 1)
        ]
        points = [
            HubResource(resource_id=f"{hub_id}-c{i}", hub_id=hub_id, code=f"C{i}", resource_type="CHARGING_POINT")
            for i in range(1, charging + 1)
        ]
        session.add_all(spaces + points)
        session.flush()
        session.add_all(ParkingSpace(resource_id=space.resource_id) for space in spaces)
        session.add_all(
            ChargingPoint(resource_id=point.resource_id, connector_type="DEMO", max_power_kw=3.6)
            for point in points
        )
        for i in range(1, fleet + 1):
            vehicle_type = "e-bike" if i % 2 else "e-motorcycle"
            battery = 90 if i % 2 else 65
            vehicle_id = f"{hub_id}-ev{i}"
            session.add(Vehicle(
                vehicle_id=vehicle_id, license_plate=f"DEMO-{hub_id.upper()}-{i}",
                current_hub_id=hub_id, vehicle_type=vehicle_type, ownership_type="PUBLIC",
                battery_pct=battery, status="AVAILABLE",
            ))
            session.flush()
            session.add(PublicVehicle(vehicle_id=vehicle_id))
            session.add(FleetParking(vehicle_id=vehicle_id, parking_space_id=f"{hub_id}-p{i}"))
            session.add(SensorTelemetry(
                sensor_id=uuid_id(), vehicle_id=vehicle_id, metric_name="battery_pct",
                metric_value=battery, timestamp=observed, is_simulated=1,
            ))
    for owner, *_ in DEMO_ACCOUNTS[:2]:
        vehicle_id = f"{owner}-private"
        session.add(Vehicle(
            vehicle_id=vehicle_id, license_plate=vehicle_id, vehicle_type="e-bike",
            ownership_type="PRIVATE", battery_pct=40, status="AVAILABLE",
        ))
        session.flush()
        session.add(PrivateVehicle(vehicle_id=vehicle_id, owner_id=owner))
    session.add(DemoDataset(dataset_id=dataset))
    return True


def run(command: str):
    if engine.dialect.name != "sqlite" or not engine.url.database or engine.url.database == ":memory:":
        raise ValueError("Demo commands require a file-backed SQLite DATABASE_URL.")
    showcase = command == "seed-showcase"
    with engine.begin() as connection:
        # Explicit BEGIN keeps SQLite DDL and seed data in one transaction.
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        if command == "reset":
            if not inspect(connection).has_table(DemoDataset.__tablename__):
                raise ValueError("Reset is restricted to a database marked by demo seed.")
            with Session(connection) as session:
                showcase = session.get(DemoDataset, SHOWCASE_DATASET) is not None
                if not showcase and not session.get(DemoDataset, DEMO_DATASET):
                    raise ValueError("Reset is restricted to a database marked by demo seed.")
            if showcase and get_settings().environment != "development":
                raise ValueError("The showcase dataset is for local development only.")
            Base.metadata.drop_all(connection)
        elif showcase and get_settings().environment != "development":
            raise ValueError("The showcase dataset is for local development only.")
        Base.metadata.create_all(connection)
        if command == "init":
            return "SQLite schema ready."
        with Session(connection) as session:
            created = seed(session, showcase=showcase)
            session.flush()
        return "Demo data seeded." if created else "Demo data already present."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("init", "seed", "seed-showcase", "reset"))
    parser.add_argument("--yes", action="store_true", help="Confirm reset of the configured demo database.")
    args = parser.parse_args()
    if args.command == "reset" and not args.yes:
        parser.error("Stop the server and pass --yes to reset the demo database.")
    try:
        print(run(args.command))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
