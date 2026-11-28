#!/usr/bin/env python3
"""Find small local contractors that are registered to sell to the federal
government but have won few or no federal contracts.

Everything comes from two free, official, public sources:

  1. SBA Small Business Search   https://search.certifications.sba.gov/
     Who is registered, where they are, and what trade they list.
  2. USAspending.gov             https://www.usaspending.gov/
     How many federal prime contracts each business has actually received.

No logins, API keys or paid data are used. Contact details are left out of
the output on purpose; each row links to the business's public SBA profile.

Usage:
    python3 find_contractors.py AL                 # one state
    python3 find_contractors.py AL TN GA --max 60  # check up to 60 per state
"""
import argparse
import csv
import datetime
import time

import requests

SBA_SEARCH = "https://search.certifications.sba.gov/_api/v2/search"
SBA_PROFILE = "https://search.certifications.sba.gov/profile/{uei}/{cage}"
USASPENDING = "https://api.usaspending.gov/api/v2/search/spending_by_award/"

STATES = {"AL": "Alabama", "GA": "Georgia", "TN": "Tennessee"}  # add more as "XX": "State name"

# The trades to look for, by primary NAICS code.
TRADES = {
    "561621": "Security systems",
    "238210": "Electrical / low voltage",
    "238220": "HVAC / plumbing",
    "561720": "Janitorial",
    "561730": "Landscaping",
    "541512": "IT systems design",
    "541519": "Other IT services",
    "236220": "Construction / renovation",
}
MAX_AWARDS = 3  # "few or no" federal contracts

FIELDS = ["legal_business_name", "city", "state", "trade", "primary_naics", "uei",
          "federal_contract_count", "federal_contract_total_usd", "sba_profile_url", "checked_utc"]


def sba_search(state):
    """Ask the SBA search for every active registrant in one state."""
    name = STATES[state]
    payload = {
        "searchProfiles": {"searchTerm": ""},
        "location": {"states": [{"label": f"{state} - {name}", "value": f"{state} - {name}",
                                 "originalLabel": name, "originalValue": name}],
                     "zipCodes": [], "counties": [], "districts": [], "msas": []},
        "sbaCertifications": {"activeCerts": [], "isPreviousCert": False, "operatorType": "Or"},
        "naics": {"codes": [], "isPrimary": False, "operatorType": "Or"},
        "selfCertifications": {"certifications": [], "operatorType": "Or"},
        "keywords": {"list": [], "operatorType": "Or"},
        "lastUpdated": {"date": {"label": "Anytime", "value": "anytime"}},
        "samStatus": {"isActiveSAM": True},
        "qualityAssuranceStandards": {"qas": []},
        "bondingLevels": {"constructionIndividual": "", "constructionAggregate": "",
                          "serviceIndividual": "", "serviceAggregate": ""},
        "businessSize": {"relationOperator": "at-least", "numberOfEmployees": ""},
        "annualRevenue": {"relationOperator": "at-least", "annualGrossRevenue": ""},
        "entityDetailId": "",
    }
    response = requests.post(SBA_SEARCH, json=payload, timeout=120)
    response.raise_for_status()
    return response.json()["results"]


def is_candidate(record, state):
    """Active registration, in this state, small in one of the target trades."""
    naics = record.get("naics_primary")
    return (record.get("state") == STATES[state]
            and record.get("sam_extract_code") == "A"
            and naics in TRADES
            and naics in (record.get("naics_small_codes") or []))


def federal_contracts(uei):
    """Count prime contracts for one business. Returns (count, total) or (None, None)
    when the answer is incomplete, so an unfinished search is never read as zero."""
    payload = {
        "filters": {"award_type_codes": ["A", "B", "C", "D"], "recipient_search_text": [uei]},
        "fields": ["Award ID", "Recipient UEI", "Award Amount"],
        "page": 1, "limit": 100, "sort": "Award Amount", "order": "desc", "subawards": False,
    }
    for attempt in range(3):
        response = requests.post(USASPENDING, json=payload, timeout=45)
        if response.status_code == 200:
            body = response.json()
            if body.get("page_metadata", {}).get("hasNext") is not False:
                return None, None  # more pages exist: not a "few awards" business
            awards = [a for a in body.get("results", []) if a.get("Recipient UEI") == uei]
            return len(awards), round(sum(a.get("Award Amount") or 0 for a in awards), 2)
        time.sleep(2 * (attempt + 1))
    return None, None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("states", nargs="+", choices=sorted(STATES), help="state codes to search")
    parser.add_argument("--max", type=int, default=40, help="businesses to check per state (default 40)")
    parser.add_argument("--out", default="contractors.csv")
    args = parser.parse_args()

    rows = []
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    for state in args.states:
        records = sba_search(state)
        seen, candidates = set(), []
        for record in sorted(records, key=lambda r: r["legal_business_name"]):
            if is_candidate(record, state) and record["uei"] not in seen:
                seen.add(record["uei"])
                candidates.append(record)
        print(f"{state}: {len(records)} active registrants, {len(candidates)} in the target trades")

        kept = unknown = 0
        for record in candidates[: args.max]:
            count, total = federal_contracts(record["uei"])
            if count is None:
                unknown += 1
                continue
            if count > MAX_AWARDS:
                continue
            kept += 1
            rows.append({
                "legal_business_name": record["legal_business_name"],
                "city": record.get("city") or "UNKNOWN",
                "state": state,
                "trade": TRADES[record["naics_primary"]],
                "primary_naics": record["naics_primary"],
                "uei": record["uei"],
                "federal_contract_count": count,
                "federal_contract_total_usd": total,
                "sba_profile_url": SBA_PROFILE.format(uei=record["uei"], cage=record.get("cage_code", "")),
                "checked_utc": now,
            })
        print(f"{state}: checked {min(args.max, len(candidates))}, kept {kept} with {MAX_AWARDS} or fewer "
              f"federal contracts, {unknown} left out as incomplete")

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {args.out}")


if __name__ == "__main__":
    main()
