"""Load and deduplicate the untouched source Excel workbooks per Field Guide rules."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parent.parent
ATTENDEE_XLSX = ROOT_DIR / "Attendee Dataset.xlsx"
SPONSOR_XLSX = ROOT_DIR / "Sponsor Dataset (1).xlsx"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"


@dataclass
class DeduplicationRecord:
    table: str
    raw_rows: int
    unique_rows: int
    duplicates_removed: int
    id_column: str


def _dedup(df: pd.DataFrame, id_col: str, table_name: str, log: list[DeduplicationRecord]) -> pd.DataFrame:
    raw_n = len(df)
    clean = df.drop_duplicates(subset=[id_col], keep="first").copy()
    uniq_n = len(clean)
    log.append(
        DeduplicationRecord(
            table=table_name,
            raw_rows=raw_n,
            unique_rows=uniq_n,
            duplicates_removed=raw_n - uniq_n,
            id_column=id_col,
        )
    )
    return clean


def load_attendee_dataset(xlsx_path: Path = ATTENDEE_XLSX) -> tuple[Dict[str, pd.DataFrame], list[DeduplicationRecord]]:
    """Load and deduplicate all operational tables in Attendee Dataset.xlsx."""
    if not xlsx_path.exists():
        raise FileNotFoundError(f"Attendee workbook not found: {xlsx_path}")

    log: list[DeduplicationRecord] = []
    xl = pd.ExcelFile(xlsx_path)

    event = xl.parse("Event")
    targets = xl.parse("Targets")
    targets["effective_at"] = pd.to_datetime(targets["effective_at"])

    campaigns = _dedup(xl.parse("Campaigns"), "campaign_id", "Campaigns", log)
    daily = _dedup(xl.parse("Daily Marketing"), "activity_id", "Daily Marketing", log)
    daily["activity_date"] = pd.to_datetime(daily["activity_date"])

    people = _dedup(xl.parse("People"), "person_id", "People", log)
    people["first_seen_at"] = pd.to_datetime(people["first_seen_at"])

    engagement = _dedup(xl.parse("Interest and Engagement"), "interaction_id", "Interest and Engagement", log)
    engagement["occurred_at"] = pd.to_datetime(engagement["occurred_at"])

    registrations = _dedup(xl.parse("Registrations"), "registration_id", "Registrations", log)
    registrations["registered_at"] = pd.to_datetime(registrations["registered_at"])

    reg_history = _dedup(xl.parse("Registration History"), "history_id", "Registration History", log)
    reg_history["effective_at"] = pd.to_datetime(reg_history["effective_at"])

    checkins = _dedup(xl.parse("Check-ins"), "event_id", "Check-ins", log)
    checkins["occurred_at"] = pd.to_datetime(checkins["occurred_at"])

    tables = {
        "event": event,
        "targets": targets,
        "campaigns": campaigns,
        "daily_marketing": daily,
        "people": people,
        "engagement": engagement,
        "registrations": registrations,
        "registration_history": reg_history,
        "checkins": checkins,
    }
    return tables, log


def load_sponsor_dataset(xlsx_path: Path = SPONSOR_XLSX) -> tuple[Dict[str, pd.DataFrame], list[DeduplicationRecord]]:
    """Load and deduplicate all operational tables in Sponsor Dataset (1).xlsx."""
    if not xlsx_path.exists():
        raise FileNotFoundError(f"Sponsor workbook not found: {xlsx_path}")

    log: list[DeduplicationRecord] = []
    xl = pd.ExcelFile(xlsx_path)

    event = xl.parse("Event")
    targets = xl.parse("Targets")
    targets["effective_at"] = pd.to_datetime(targets["effective_at"])

    brands = _dedup(xl.parse("Brands"), "brand_id", "Brands", log)
    contacts = _dedup(xl.parse("Sponsor contacts"), "contact_id", "Sponsor contacts", log)
    campaigns = _dedup(xl.parse("Sponsor campaigns"), "sponsor_campaign_id", "Sponsor campaigns", log)
    interactions = _dedup(xl.parse("Sponsor interactions"), "interaction_id", "Sponsor interactions", log)
    interactions["occurred_at"] = pd.to_datetime(interactions["occurred_at"])

    brand_qual = _dedup(xl.parse("Brand qualification"), "history_id", "Brand qualification", log)
    brand_qual["effective_at"] = pd.to_datetime(brand_qual["effective_at"])

    opportunities = _dedup(xl.parse("Partner opportunities"), "opportunity_id", "Partner opportunities", log)
    opp_history = _dedup(xl.parse("Opportunity history"), "history_id", "Opportunity history", log)
    opp_history["effective_at"] = pd.to_datetime(opp_history["effective_at"])

    activations = _dedup(xl.parse("Sponsor activations"), "activation_id", "Sponsor activations", log)

    tables = {
        "event": event,
        "targets": targets,
        "brands": brands,
        "contacts": contacts,
        "campaigns": campaigns,
        "interactions": interactions,
        "brand_qualification": brand_qual,
        "opportunities": opportunities,
        "opportunity_history": opp_history,
        "activations": activations,
    }
    return tables, log


def export_processed_csvs(output_dir: Path = PROCESSED_DIR) -> None:
    """Export deduplicated, separated CSV copies for Challenge A and Challenge B."""
    att_dir = output_dir / "attendee"
    spo_dir = output_dir / "sponsor"
    att_dir.mkdir(parents=True, exist_ok=True)
    spo_dir.mkdir(parents=True, exist_ok=True)

    att_tables, _ = load_attendee_dataset()
    for name, df in att_tables.items():
        df.to_csv(att_dir / f"{name}.csv", index=False)

    spo_tables, _ = load_sponsor_dataset()
    for name, df in spo_tables.items():
        df.to_csv(spo_dir / f"{name}.csv", index=False)


if __name__ == "__main__":
    export_processed_csvs()
    print("Exported processed CSVs to", PROCESSED_DIR)
