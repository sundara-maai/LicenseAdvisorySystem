import random

# Seed for reproducibility
random.seed(42)

# Define products with entitlements and cost per license
products = [
    {"id": 1, "name": "Product A", "cost": 100.0, "entitlement": 80},
    {"id": 2, "name": "Product B", "cost": 150.0, "entitlement": 50},
    {"id": 3, "name": "Product C", "cost": 200.0, "entitlement": 30},
]

# Generate sample deployments for 200 users
deployments = []
for user_id in range(1, 201):
    # Each user may have 0-3 products installed
    num_installs = random.randint(0, 3)
    installed_products = random.sample([p["id"] for p in products], k=num_installs)
    for pid in installed_products:
        deployments.append({"user_id": user_id, "product_id": pid})

# Count installations per product
install_counts = {p["id"]: 0 for p in products}
for d in deployments:
    install_counts[d["product_id"]] += 1

# Build product compliance report
product_report = []
for p in products:
    used = install_counts[p["id"]]
    entitlement = p["entitlement"]
    over = used - entitlement if used > entitlement else 0
    under = entitlement - used if used < entitlement else 0
    status = "Over-licensed" if over > 0 else ("Under-licensed" if under > 0 else "Fully licensed")
    product_report.append({
        "id": p["id"],
        "name": p["name"],
        "used": used,
        "entitlement": entitlement,
        "over": over,
        "under": under,
        "status": status,
        "cost": p["cost"],
    })

# Compute overall compliance metrics
total_used = sum(pr["used"] for pr in product_report)
total_entitlements = sum(pr["entitlement"] for pr in product_report)
unused_licenses = sum(pr["under"] for pr in product_report)
overage_licenses = sum(pr["over"] for pr in product_report)

cost_savings = sum(pr["under"] * pr["cost"] for pr in product_report)
penalty_cost = sum(pr["over"] * pr["cost"] for pr in product_report)

# Identify high-risk products (>10% over-deployment)
high_risk = [pr for pr in product_report if pr["over"] > 0.1 * pr["entitlement"]]

# Output compliance report
print("=== Licensing Compliance Report ===\n")
print("{:<10} {:<12} {:>8} {:>12} {:>8} {:>8} {:>15}".format(
    "Product", "Status", "Used", "Entitlement", "Over", "Under", "Cost Impact"))
for pr in product_report:
    cost_impact = pr["over"] * pr["cost"] if pr["over"] > 0 else pr["under"] * pr["cost"]
    print("{:<10} {:<12} {:>8} {:>12} {:>8} {:>8} ${:>13.2f}".format(
        pr["name"], pr["status"], pr["used"], pr["entitlement"],
        pr["over"], pr["under"], cost_impact
    ))
print()

print("=== Summary ===")
print(f"Total licenses used: {total_used}")
print(f"Total licenses entitlements: {total_entitlements}")
print(f"Unused licenses: {unused_licenses}")
print(f"Over-deployed licenses: {overage_licenses}")
print(f"Potential cost savings (unused licenses): ${cost_savings:.2f}")
print(f"Potential penalty cost (over-deployed licenses): ${penalty_cost:.2f}")
print()

if high_risk:
    print("=== High-Risk Products (Over-deployment >10%) ===")
    for pr in high_risk:
        percent_over = pr["over"] / pr["entitlement"] * 100
        print(f"- {pr['name']}: {pr['over']} over-deployed licenses ({percent_over:.1f}% over entitlement).")
        print(f"  Recommendation: Reduce installations or purchase additional licenses.")
else:
    print("No high-risk products detected.")
print()

print("=== Recommendations ===")
for pr in product_report:
    if pr["over"] > 0:
        print(f"- {pr['name']}: Over-licensed by {pr['over']} licenses. Consider reducing usage or purchasing additional licenses.")
    elif pr["under"] > 0:
        print(f"- {pr['name']}: Under-licensed by {pr['under']} licenses. Consider purchasing additional licenses to fully utilize entitlements.")
    else:
        print(f"- {pr['name']}: Fully licensed. No action needed.")