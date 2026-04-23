#!/usr/bin/env python3
import datetime
import math

# -----------------------------
# Demo deployment data
# -----------------------------
deployments = [
    {'software': 'IBM DB2', 'environment': 'dev',  'installations': 10, 'users': 10},
    {'software': 'IBM DB2', 'environment': 'test', 'installations': 5,  'users': 5},
    {'software': 'IBM DB2', 'environment': 'prod', 'installations': 20, 'users': 20},
    {'software': 'IBM Watson', 'environment': 'dev',  'installations': 8,  'users': 8},
    {'software': 'IBM Watson', 'environment': 'test', 'installations': 4,  'users': 4},
    {'software': 'IBM Watson', 'environment': 'prod', 'installations': 12, 'users': 12},
    {'software': 'IBM Cloud', 'environment': 'dev',  'installations': 15, 'users': 15},
    {'software': 'IBM Cloud', 'environment': 'test', 'installations': 10, 'users': 10},
    {'software': 'IBM Cloud', 'environment': 'prod', 'installations': 30, 'users': 30},
]

# -----------------------------
# Entitlement data
# -----------------------------
entitlements = {
    'IBM DB2': {
        'licensed_seats': 50,
        'cost_per_seat_month': 200.0,
        'subscription_start': '2023-01-01',
        'subscription_end':   '2024-12-31',
    },
    'IBM Watson': {
        'licensed_seats': 30,
        'cost_per_seat_month': 500.0,
        'subscription_start': '2023-06-01',
        'subscription_end':   '2025-05-31',
    },
    'IBM Cloud': {
        'licensed_seats': 100,
        'cost_per_seat_month': 150.0,
        'subscription_start': '2022-01-01',
        'subscription_end':   '2023-12-31',
    },
}

# -----------------------------
# Helper functions
# -----------------------------
def parse_date(date_str):
    return datetime.datetime.strptime(date_str, '%Y-%m-%d').date()

def months_remaining(end_date, today):
    if end_date < today:
        return 0
    delta_days = (end_date - today).days
    return math.ceil(delta_days / 30)

def format_currency(value):
    return f"${value:,.2f}"

# -----------------------------
# Compute deployment totals per software
# -----------------------------
software_totals = {}
for dep in deployments:
    sw = dep['software']
    software_totals.setdefault(sw, {'users': 0, 'installations': 0})
    software_totals[sw]['users'] += dep['users']
    software_totals[sw]['installations'] += dep['installations']

# -----------------------------
# Analysis
# -----------------------------
today = datetime.date.today()
report_rows = []
over_licensed_count = 0
under_licensed_count = 0
compliant_count = 0

for sw, totals in software_totals.items():
    ent = entitlements.get(sw)
    if not ent:
        continue
    licensed = ent['licensed_seats']
    deployed = totals['users']
    diff = deployed - licensed
    status = ''
    cost_impact = 0.0
    months_left = months_remaining(parse_date(ent['subscription_end']), today)
    if diff > 0:
        status = 'OVER-LICENSED'
        over_licensed_count += 1
        cost_impact = diff * ent['cost_per_seat_month'] * months_left
    elif diff < 0:
        status = 'UNDER-LICENSED'
        under_licensed_count += 1
        cost_impact = diff * ent['cost_per_seat_month'] * months_left  # negative savings
    else:
        status = 'COMPLIANT'
        compliant_count += 1
    report_rows.append({
        'software': sw,
        'deployed': deployed,
        'licensed': licensed,
        'diff': diff,
        'status': status,
        'cost_impact': cost_impact,
        'months_left': months_left,
    })

# -----------------------------
# Output
# -----------------------------
print("\nIBM Licensing Compliance Audit Report")
print("=" * 50)
print(f"Report generated on: {today.isoformat()}\n")

print("{:<12} {:>10} {:>10} {:>10} {:>15} {:>15}".format(
    "Software", "Deployed", "Licensed", "Diff", "Status", "Cost Impact"
))
print("-" * 80)

for row in report_rows:
    print("{:<12} {:>10} {:>10} {:>10} {:>15} {:>15}".format(
        row['software'],
        row['deployed'],
        row['licensed'],
        row['diff'],
        row['status'],
        format_currency(row['cost_impact'])
    ))

print("\nCompliance Summary")
print("-" * 80)
print(f"Total software items audited: {len(report_rows)}")
print(f"Compliant: {compliant_count}")
print(f"Over-licensed: {over_licensed_count}")
print(f"Under-licensed: {under_licensed_count}\n")

print("Recommended Actions")
print("-" * 80)
for row in report_rows:
    sw = row['software']
    diff = row['diff']
    months_left = row['months_left']
    ent = entitlements[sw]
    if diff > 0:
        # Over-licensed
        print(f"- {sw}: Over-licensed by {diff} seats.")
        print(f"  • Additional seats needed: {diff}")
        print(f"  • Estimated additional cost over remaining subscription ({months_left} months): {format_currency(row['cost_impact'])}")
        print(f"  • Recommended action: Purchase {diff} additional seats or reallocate existing seats.")
    elif diff < 0:
        # Under-licensed
        savings = -row['cost_impact']
        print(f"- {sw}: Under-licensed by {abs(diff)} seats.")
        print(f"  • Potential savings over remaining subscription ({months_left} months): {format_currency(savings)}")
        print(f"  • Recommended action: Consider decommissioning or reallocating unused seats to reduce cost.")
    else:
        print(f"- {sw}: Compliant. No action required.")
    print()
print("End of Report\n")