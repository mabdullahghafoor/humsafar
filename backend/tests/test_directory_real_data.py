"""
Real directory content (migration 0025): the data fits the database rules, and the migration hides the demo entries
and Aman 1021, loads the real rows, and is safe to run twice.
"""

import importlib.util
from pathlib import Path

from app.models import HealthcareOrganization as Org, HomeCareProvider as Prov
from app.seed.directory_data import ORGANIZATIONS, PROVIDERS
from app.seed.directory_real_2026_12 import REAL_ORGANIZATIONS, REAL_PROVIDERS

ORG_ARGS = ("name", "type", "phone", "lat", "lng", "address", "city", "services", "open_24h", "is_sample")


def migration():
    path = next((Path(__file__).resolve().parents[1] / "alembic" / "versions").glob("*-0025_real_directory.py"))
    spec = importlib.util.spec_from_file_location("migration_0025", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def add_old_content(db):
    for row in ORGANIZATIONS:
        db.add(Org(**dict(zip(ORG_ARGS, row))))
    for name, spec, charge, unit, contact, bio, city, years, sample in PROVIDERS:
        db.add(Prov(name=name, specialization=spec, service_charge=charge, charge_unit=unit, contact=contact, bio=bio, city=city, experience_years=years, is_sample=sample))
    db.commit()


def test_the_real_rows_fit_the_database_rules(db):
    for row in REAL_ORGANIZATIONS:
        db.add(Org(**dict(zip(ORG_ARGS, row))))
    for name, spec, charge, unit, contact, bio, city, years, sample in REAL_PROVIDERS:
        db.add(Prov(name=name, specialization=spec, service_charge=charge, charge_unit=unit, contact=contact, bio=bio, city=city, experience_years=years, is_sample=sample))
    db.commit()  # the database checks every rule here (type, phone length, coordinates together)
    assert db.query(Org).count() == len(REAL_ORGANIZATIONS) == 19
    assert db.query(Prov).count() == len(REAL_PROVIDERS) == 2
    assert not any(o.is_sample for o in db.query(Org)) and all(p.service_charge is None for p in db.query(Prov))
    memon = db.query(Org).filter(Org.name.like("Memon%")).one()
    assert memon.type == "hospital" and "pharmacy" in memon.services


def test_the_migration_hides_demo_and_aman_and_loads_the_real_rows(db):
    add_old_content(db)
    migration()._apply(db.connection())
    db.commit()
    db.expire_all()
    active = {o.name for o in db.query(Org).filter(Org.is_active.is_(True))}
    assert not any(o.is_active for o in db.query(Org).filter(Org.is_sample.is_(True)))  # demo entries are hidden, not deleted
    assert db.query(Org).filter(Org.is_sample.is_(True)).count() == sum(1 for r in ORGANIZATIONS if r[-1])
    assert "Aman Ambulance" not in active
    for kept in ("Edhi Foundation Ambulance", "Chhipa Welfare Ambulance", "Rescue 1122", "Police Emergency", "Fire Brigade"):
        assert kept in active  # the national numbers stay
    assert {r[0] for r in REAL_ORGANIZATIONS} <= active
    assert not any(p.is_active for p in db.query(Prov).filter(Prov.is_sample.is_(True)))
    assert {p.name for p in db.query(Prov).filter(Prov.is_active.is_(True))} == {r[0] for r in REAL_PROVIDERS}


def test_running_the_migration_twice_adds_nothing(db):
    add_old_content(db)
    m = migration()
    m._apply(db.connection())
    m._apply(db.connection())
    db.commit()
    assert db.query(Org).count() == len(ORGANIZATIONS) + len(REAL_ORGANIZATIONS)
    assert db.query(Prov).count() == len(PROVIDERS) + len(REAL_PROVIDERS)


def test_downgrade_removes_the_real_rows_and_shows_the_demo_entries_again(db):
    add_old_content(db)
    m = migration()
    m._apply(db.connection())
    m._revert(db.connection())
    db.commit()
    db.expire_all()
    assert db.query(Org).count() == len(ORGANIZATIONS) and db.query(Prov).count() == len(PROVIDERS)
    assert all(o.is_active for o in db.query(Org)) and all(p.is_active for p in db.query(Prov))
