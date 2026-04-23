import random

# Seed for reproducibility
random.seed(42)

# Departments and their entitled seats
departments = ["Finance", "HR", "Engineering", "Sales", "Support"]
entitlements = {
    "Finance": 50,
    "HR": 30,
    "Engineering": 60,
    "Sales": 30,
    "Support": 10
}

# Generate 200 installations with realistic distribution
weights = [0.15, 0.10, 0.40, 0.20, 0.15]  # sum to 1
installations = [random.choices(departments, weights)[0] for _ in range(200)]

# Count actual installations per department
actual_counts = {dept: 0 for dept in departments}
for dept in installations:
    actual_counts[dept] += 1

# Compute differences and status per department
dept_report = []
over_licensed_cost = 0
under_licensed_cost = 0
seat_cost = 2000  # annual cost per seat

for dept in departments:
    actual = actual_counts[dept]
    entitled = entitlements[dept]
    diff = actual - entitled
    if diff > 0:
        status = "Over‑licensed"
        over_licensed_cost += diff * seat_cost
    elif diff < 0:
        status = "Under‑licensed"
        under_licensed_cost += (-diff) * seat_cost
    else:
        status = "Compliant"
    dept_report.append((dept, actual, entitled, diff, status))

# Total metrics
total_actual = sum(actual_counts.values())
total_entitled = sum(entitlements.values())
compliance_pct = (total_entitled / total_actual) * 100 if total_actual else 0

# Output report
print("\nOracle Licensing Compliance Report")
print("=" * 40)
print(f"{'Department':<12} {'Actual':>6} {'Entitled':>9} {'Difference':>10} {'Status'}")
print("-" * 40)
for dept, actual, entitled, diff, status in dept_report:
    print(f"{dept:<12} {actual:>6} {entitled:>9} {diff:>10} {status}")

print("\nSummary")
print("-" * 40)
print(f"Total installations deployed: {total_actual}")
print(f"Total licensed seats:        {total_entitled}")
print(f"Compliance percentage:       {compliance_pct:.2f}%")
print(f"Over‑licensed cost impact:   ${over_licensed_cost:,.2f}")
print(f"Under‑licensed cost impact:  ${under_licensed_cost:,.2f}")

print("\nRecommendations")
print("-" * 40)
for dept, actual, entitled, diff, status in dept_report:
    if status == "Over‑licensed":
        print(f"- Reduce {dept} seats by {diff} or reallocate licenses.")
    elif status == "Under‑licensed":
        print(f"- Acquire {abs(diff)} additional seats for {dept}.")
    else:
        print(f"- {dept} is compliant. No action needed.")
print("\nEnd of Report\n")