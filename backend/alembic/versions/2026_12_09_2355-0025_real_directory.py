"""real directory content: hide the demo entries and Aman 1021, load the checked Karachi list

Revision ID: 0025
Revises: 0024
Create Date: 2026-12-09 23:55:00
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from app.seed.directory_real_2026_12 import REAL_ORGANIZATIONS, REAL_PROVIDERS

revision: str = "0025"
down_revision: Union[str, None] = "0024"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _apply(conn) -> None:
    """Hide (never delete) the demo entries and Aman 1021, then load the real rows. Safe to run twice."""
    conn.execute(sa.text("UPDATE healthcare_organizations SET is_active = false WHERE is_sample"))
    conn.execute(sa.text("UPDATE healthcare_organizations SET is_active = false WHERE name = 'Aman Ambulance' AND city = 'Nationwide'"))
    conn.execute(sa.text("UPDATE home_care_providers SET is_active = false WHERE is_sample"))
    for name, typ, phone, lat, lng, address, city, services, open_24h, is_sample in REAL_ORGANIZATIONS:
        conn.execute(
            sa.text(
                "INSERT INTO healthcare_organizations (name, type, phone, lat, lng, address, city, services, open_24h, is_active, is_sample) "
                "VALUES (:name, :type, :phone, :lat, :lng, :address, :city, :services, :open_24h, true, :is_sample) "
                "ON CONFLICT ON CONSTRAINT uq_healthcare_organizations_name_city DO UPDATE SET "
                "type = EXCLUDED.type, phone = EXCLUDED.phone, lat = EXCLUDED.lat, lng = EXCLUDED.lng, address = EXCLUDED.address, "
                "services = EXCLUDED.services, open_24h = EXCLUDED.open_24h, is_active = true, is_sample = EXCLUDED.is_sample"
            ),
            dict(name=name, type=typ, phone=phone, lat=lat, lng=lng, address=address, city=city, services=services, open_24h=open_24h, is_sample=is_sample),
        )
    for name, spec, charge, unit, contact, bio, city, years, is_sample in REAL_PROVIDERS:
        conn.execute(
            sa.text(
                "INSERT INTO home_care_providers (name, specialization, service_charge, charge_unit, contact, bio, city, experience_years, is_active, is_sample) "
                "VALUES (:name, :spec, :charge, :unit, :contact, :bio, :city, :years, true, :is_sample) "
                "ON CONFLICT ON CONSTRAINT uq_home_care_providers_name_contact DO UPDATE SET "
                "specialization = EXCLUDED.specialization, service_charge = EXCLUDED.service_charge, charge_unit = EXCLUDED.charge_unit, "
                "bio = EXCLUDED.bio, city = EXCLUDED.city, experience_years = EXCLUDED.experience_years, is_active = true, is_sample = EXCLUDED.is_sample"
            ),
            dict(name=name, spec=spec, charge=charge, unit=unit, contact=contact, bio=bio, city=city, years=years, is_sample=is_sample),
        )


def _revert(conn) -> None:
    """Remove only the rows this migration added (and only what no booking points at); show the demo entries and Aman 1021 again."""
    for name, _typ, _phone, _lat, _lng, _address, city, *_rest in REAL_ORGANIZATIONS:
        conn.execute(sa.text("DELETE FROM healthcare_organizations WHERE name = :n AND city = :c"), {"n": name, "c": city})
    for name, _spec, _charge, _unit, contact, *_rest in REAL_PROVIDERS:
        conn.execute(
            sa.text(
                "DELETE FROM home_care_providers p WHERE p.name = :n AND p.contact = :c "
                "AND NOT EXISTS (SELECT 1 FROM booking_requests b WHERE b.provider_id = p.provider_id)"
            ),
            {"n": name, "c": contact},
        )
    conn.execute(sa.text("UPDATE healthcare_organizations SET is_active = true WHERE is_sample"))
    conn.execute(sa.text("UPDATE healthcare_organizations SET is_active = true WHERE name = 'Aman Ambulance' AND city = 'Nationwide'"))
    conn.execute(sa.text("UPDATE home_care_providers SET is_active = true WHERE is_sample"))


def upgrade() -> None:
    _apply(op.get_bind())


def downgrade() -> None:
    _revert(op.get_bind())
