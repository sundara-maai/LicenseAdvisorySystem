import csv
import json

def main():
    # Sample deployment dataset
    deployments = [
        {
            'software_name': 'OfficeSuite',
            'department': 'Finance',
            'installed_count': 120,
            'entitled_license_count': 100,
            'license_cost': 200.0
        },
        {
            'software_name': 'OfficeSuite',
            'department': 'HR',
            'installed_count': 30,
            'entitled_license_count': 50,
            'license_cost': 200.0
        },
        {
            'software_name': 'DesignTool',
            'department': 'Marketing',
            'installed_count': 25,
            'entitled_license_count': 20,
            'license_cost': 500.0
        },
        {
            'software_name': 'DesignTool',
            'department': 'Engineering',
            'installed_count': 40,
            'entitled_license_count': 35,
            'license_cost': 500.0
        },
        {
            'software_name': 'DevIDE',
            'department': 'Engineering',
            'installed_count': 80,
            'entitled_license_count': 70,
            'license_cost': 300.0
        },
        {
            'software_name': 'DevIDE',
            'department': 'IT',
            'installed_count': 15,
            'entitled_license_count': 20,
            'license_cost': 300.0
        }
    ]

    # Compute compliance metrics
    total_over_licensed = 0
    total_under_licensed = 0
    total_unused = 0
    total_potential_savings = 0.0
    total_potential_penalty = 0.0

    recommendations = []

    for d in deployments:
        installed = d['installed_count']
        entitled = d['entitled_license_count']
        cost = d['license_cost']

        over_licensed = max(0, entitled - installed)   # unused licenses
        under_licensed = max(0, installed - entitled)   # missing licenses
        unused = over_licensed

        potential_savings = over_licensed * cost
        potential_penalty = under_licensed * cost * 1.5  # assume 1.5x penalty

        d['over_licensed'] = over_licensed
        d['under_licensed'] = under_licensed
        d['unused'] = unused
        d['potential_savings'] = potential_savings
        d['potential_penalty'] = potential_penalty

        total_over_licensed += over_licensed
        total_under_licensed += under_licensed
        total_unused += unused
        total_potential_savings += potential_savings
        total_potential_penalty += potential_penalty

        if under_licensed > 0:
            recommendations.append(
                f"Acquire {under_licensed} additional license(s) for {d['software_name']} in {d['department']} "
                f"to avoid a penalty of ${potential_penalty:,.2f}."
            )
        if over_licensed > 0:
            recommendations.append(
                f"Reduce {over_licensed} license(s) for {d['software_name']} in {d['department']} "
                f"to save ${potential_savings:,.2f}."
            )

    # Output detailed table
    print("\n=== Licensing Compliance Audit Report ===\n")
    header = (
        f"{'Software':<12} {'Dept':<12} {'Installed':<10} {'Entitled':<10} "
        f"{'Cost':<8} {'Over':<6} {'Under':<6} {'Unused':<7} "
        f"{'Savings':<10} {'Penalty':<10}"
    )
    print(header)
    print("-" * len(header))
    for d in deployments:
        print(
            f"{d['software_name']:<12} {d['department']:<12} {d['installed_count']:<10} "
            f"{d['entitled_license_count']:<10} ${d['license_cost']:<7.2f} "
            f"{d['over_licensed']:<6} {d['under_licensed']:<6} {d['unused']:<7} "
            f"${d['potential_savings']:<9.2f} ${d['potential_penalty']:<9.2f}"
        )

    # Output totals
    print("\n--- Totals ---")
    print(f"Total over‑licensed (unused) licenses: {total_over_licensed}")
    print(f"Total under‑licensed (missing) licenses: {total_under_licensed}")
    print(f"Total unused licenses: {total_unused}")
    print(f"Total potential savings: ${total_potential_savings:,.2f}")
    print(f"Total potential penalty: ${total_potential_penalty:,.2f}")

    # Output recommendations
    print("\n--- Recommendations ---")
    if recommendations:
        for rec in recommendations:
            print(f"- {rec}")
    else:
        print("All departments are in compliance. No action required.")

    # Write CSV report
    csv_file = "audit_report.csv"
    fieldnames = [
        'software_name', 'department', 'installed_count', 'entitled_license_count',
        'license_cost', 'over_licensed', 'under_licensed', 'unused',
        'potential_savings', 'potential_penalty'
    ]
    with open(csv_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for d in deployments:
            writer.writerow({
                'software_name': d['software_name'],
                'department': d['department'],
                'installed_count': d['installed_count'],
                'entitled_license_count': d['entitled_license_count'],
                'license_cost': d['license_cost'],
                'over_licensed': d['over_licensed'],
                'under_licensed': d['under_licensed'],
                'unused': d['unused'],
                'potential_savings': d['potential_savings'],
                'potential_penalty': d['potential_penalty']
            })
    print(f"\nCSV report written to {csv_file}")

if __name__ == "__main__":
    main()