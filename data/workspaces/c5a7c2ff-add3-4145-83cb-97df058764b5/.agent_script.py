import random

# Seed for reproducibility
random.seed(42)

# Define business units and products
business_units = ["Finance", "HR", "IT", "Sales", "Operations"]
products = ["IBM DB2", "IBM WebSphere", "IBM MQ"]

# Entitlement data: number of licenses purchased per product
entitlements = {
    "IBM DB2": 80,
    "IBM WebSphere": 70,
    "IBM MQ": 30
}

# Cost and penalty parameters
cost_per_license = {
    "IBM DB2": 2000,
    "IBM WebSphere": 1500,
    "IBM MQ": 1000
}
penalty_per_missing = {
    "IBM DB2": 500,
    "IBM WebSphere": 500,
    "IBM MQ": 500
}
savings_per_unused = {
    "IBM DB2": 200,
    "IBM WebSphere": 200,
    "IBM MQ": 200
}

# Generate 200 installations across 5 business units
installations = []
for _ in range(200):
    product = random.choice(products)
    unit = random.choice(business_units)
    installations.append({"product": product, "unit": unit})

# Count installations per product
install_counts = {p: 0 for p in products}
# Count installations per unit per product
unit_counts = {u: {p: 0 for p in products} for u in business_units}

for inst in installations:
    prod = inst["product"]
    unit = inst["unit"]
    install_counts[prod] += 1
    unit_counts[unit][prod] += 1

# Compute compliance metrics
report_lines = []
total_savings = 0
total_penalty = 0
critical_gaps = []

report_lines.append("=== Licensing Compliance Report ===\n")
report_lines.append("Product Summary:")
report_lines.append("{:<15} {:>12} {:>12} {:>10} {:>12} {:>12}".format(
    "Product", "Installed", "Entitled", "Usage %", "Diff (Lic)", "Status"))
report_lines.append("-" * 80)

for prod in products:
    installed = install_counts[prod]
    entitled = entitlements[prod]
    usage_pct = (installed / entitled * 100) if entitled else 0
    diff = entitled - installed
    if diff > 0:
        status = "Over‑licensed"
        savings = diff * savings_per_unused[prod]
        penalty = 0
    elif diff < 0:
        status = "Under‑licensed"
        savings = 0
        penalty = (-diff) * penalty_per_missing[prod]
        critical_gaps.append(prod)
    else:
        status = "Compliant"
        savings = 0
        penalty = 0
    total_savings += savings
    total_penalty += penalty
    report_lines.append("{:<15} {:>12} {:>12} {:>9.1f}% {:>12} {:>12}".format(
        prod, installed, entitled, usage_pct, diff, status))

report_lines.append("\nUnit Summary:")
report_lines.append("{:<12} {:>12} {:>12} {:>12}".format(
    "Unit", "DB2", "WebSphere", "MQ"))
report_lines.append("-" * 60)
for unit in business_units:
    db2 = unit_counts[unit]["IBM DB2"]
    ws = unit_counts[unit]["IBM WebSphere"]
    mq = unit_counts[unit]["IBM MQ"]
    report_lines.append("{:<12} {:>12} {:>12} {:>12}".format(
        unit, db2, ws, mq))

report_lines.append("\nCompliance Gaps:")
if critical_gaps:
    for prod in critical_gaps:
        installed = install_counts[prod]
        entitled = entitlements[prod]
        missing = installed - entitled
        report_lines.append(f"- {prod}: {missing} license(s) missing (under‑licensed)")
else:
    report_lines.append("No critical gaps detected. All products are compliant.")

report_lines.append("\nFinancial Impact:")
report_lines.append(f"Potential Savings from Unused Licenses: ${total_savings:,.2f}")
report_lines.append(f"Potential Penalties from Missing Licenses: ${total_penalty:,.2f}")

report_lines.append("\nRecommendations:")
if critical_gaps:
    report_lines.append("- Purchase additional licenses for the under‑licensed products.")
else:
    report_lines.append("- Consider reallocating unused licenses to other units or products.")
report_lines.append("- Monitor license usage regularly to maintain compliance.")
report_lines.append("- Review licensing agreements for cost optimization opportunities.")

# Output the report
for line in report_lines:
    print(line)