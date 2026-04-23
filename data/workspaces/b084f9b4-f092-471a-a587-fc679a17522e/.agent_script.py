#!/usr/bin/env python3
import sys

def main():
    # Sample deployment data: product, installations, entitlements
    deployments = [
        {'product': 'Microsoft', 'installations': 120, 'entitlements': 100},
        {'product': 'Microsoft', 'installations': 80,  'entitlements': 90},
        {'product': 'IBM',        'installations': 50,  'entitlements': 60},
        {'product': 'IBM',        'installations': 70,  'entitlements': 65},
        {'product': 'Oracle',     'installations': 30,  'entitlements': 25},
        {'product': 'Oracle',     'installations': 40,  'entitlements': 45},
    ]

    # Cost per license for each product
    cost_per_license = {
        'Microsoft': 200,
        'IBM':       150,
        'Oracle':    250,
    }

    # Aggregate totals per product
    totals = {}
    for d in deployments:
        prod = d['product']
        if prod not in totals:
            totals[prod] = {'installations': 0, 'entitlements': 0}
        totals[prod]['installations'] += d['installations']
        totals[prod]['entitlements'] += d['entitlements']

    # Prepare report data
    report_rows = []
    for prod, data in totals.items():
        inst = data['installations']
        ent = data['entitlements']
        compliant = inst <= ent
        over_license = max(0, ent - inst)
        under_license = max(0, inst - ent)
        potential_savings = over_license * cost_per_license.get(prod, 0)
        report_rows.append({
            'product': prod,
            'installations': inst,
            'entitlements': ent,
            'compliant': compliant,
            'over_license': over_license,
            'under_license': under_license,
            'potential_savings': potential_savings,
        })

    # Print audit report
    print("\n=== Licensing Compliance Audit Report ===\n")
    header = f"{'Product':<10} {'Installs':>8} {'Entitlements':>12} {'Compliance':>10} {'Over-License':>13} {'Under-License':>13} {'Potential Savings':>18}"
    print(header)
    print("-" * len(header))
    for row in report_rows:
        comp_str = "Compliant" if row['compliant'] else "Non-Compliant"
        print(f"{row['product']:<10} {row['installations']:>8} {row['entitlements']:>12} {comp_str:>10} {row['over_license']:>13} {row['under_license']:>13} ${row['potential_savings']:>17,.2f}")

    # Optimization recommendations
    print("\n=== Optimization Recommendations ===\n")
    for row in report_rows:
        if row['over_license'] > 0:
            print(f"- Reduce {row['product']} entitlements by {row['over_license']} licenses to save ${row['potential_savings']:,.2f}.")
        if row['under_license'] > 0:
            print(f"- Acquire {row['under_license']} additional {row['product']} licenses to achieve compliance.")
    print("\nEnd of report.\n")

if __name__ == "__main__":
    main()