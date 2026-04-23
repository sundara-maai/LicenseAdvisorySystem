#!/usr/bin/env python3
import sys

# Demo data: list of servers
servers = [
    {"id": 1, "name": "PHYS-01", "type": "physical"},
    {"id": 2, "name": "PHYS-02", "type": "physical"},
    {"id": 3, "name": "PHYS-03", "type": "physical"},
    {"id": 4, "name": "PHYS-04", "type": "physical"},
    {"id": 5, "name": "PHYS-05", "type": "physical"},
    {"id": 6, "name": "PHYS-06", "type": "physical"},
    {"id": 7, "name": "PHYS-07", "type": "physical"},
    {"id": 8, "name": "PHYS-08", "type": "physical"},
    {"id": 9, "name": "PHYS-09", "type": "physical"},
    {"id":10, "name": "PHYS-10", "type": "physical"},
    {"id":11, "name": "VIRT-01", "type": "virtual"},
    {"id":12, "name": "VIRT-02", "type": "virtual"},
    {"id":13, "name": "VIRT-03", "type": "virtual"},
    {"id":14, "name": "VIRT-04", "type": "virtual"},
    {"id":15, "name": "VIRT-05", "type": "virtual"},
    {"id":16, "name": "VIRT-06", "type": "virtual"},
    {"id":17, "name": "VIRT-07", "type": "virtual"},
    {"id":18, "name": "VIRT-08", "type": "virtual"},
    {"id":19, "name": "VIRT-09", "type": "virtual"},
    {"id":20, "name": "VIRT-10", "type": "virtual"},
    {"id":21, "name": "VIRT-11", "type": "virtual"},
    {"id":22, "name": "VIRT-12", "type": "virtual"},
]

# License entitlements: count and cost per license
license_entitlements = {
    "physical": {"count": 8, "cost": 1000},
    "virtual":  {"count": 10, "cost": 500},
}

# Count servers by type
server_counts = {"physical": 0, "virtual": 0}
for srv in servers:
    server_counts[srv["type"]] += 1

# Determine compliance per type
compliance_info = {}
for srv_type in ("physical", "virtual"):
    srv_count = server_counts[srv_type]
    lic_count = license_entitlements[srv_type]["count"]
    if srv_count > lic_count:
        compliance_info[srv_type] = {
            "status": "under-licensed",
            "difference": srv_count - lic_count,
            "required_licenses": srv_count - lic_count,
            "cost_needed": (srv_count - lic_count) * license_entitlements[srv_type]["cost"],
        }
    elif srv_count < lic_count:
        compliance_info[srv_type] = {
            "status": "over-licensed",
            "difference": lic_count - srv_count,
            "unused_licenses": lic_count - srv_count,
            "cost_savings": (lic_count - srv_count) * license_entitlements[srv_type]["cost"],
        }
    else:
        compliance_info[srv_type] = {
            "status": "compliant",
            "difference": 0,
        }

# Assign status to each server
# For under-licensed types, mark first lic_count servers as compliant, rest as under-licensed
status_counters = {"physical": 0, "virtual": 0}
for srv in servers:
    srv_type = srv["type"]
    lic_count = license_entitlements[srv_type]["count"]
    if compliance_info[srv_type]["status"] == "under-licensed":
        if status_counters[srv_type] < lic_count:
            srv["status"] = "compliant"
        else:
            srv["status"] = "under-licensed"
        status_counters[srv_type] += 1
    else:
        srv["status"] = "compliant"

# Print compliance report
print("=== Licensing Compliance Report ===\n")
print("{:<5} {:<10} {:<10} {:<15}".format("ID", "Name", "Type", "Status"))
print("-" * 45)
for srv in servers:
    print("{:<5} {:<10} {:<10} {:<15}".format(srv["id"], srv["name"], srv["type"], srv["status"]))
print("\n--- Summary ---")
total_servers = len(servers)
total_licenses = sum(license_entitlements[t]["count"] for t in license_entitlements)
print(f"Total servers deployed: {total_servers}")
print(f"Total licenses purchased: {total_licenses}\n")

for srv_type in ("physical", "virtual"):
    info = compliance_info[srv_type]
    print(f"{srv_type.capitalize()} servers:")
    print(f"  Deployed: {server_counts[srv_type]}")
    print(f"  Licenses: {license_entitlements[srv_type]['count']}")
    print(f"  Status: {info['status']}")
    if info["status"] == "under-licensed":
        print(f"  Licenses needed: {info['required_licenses']}")
        print(f"  Additional cost: ${info['cost_needed']:,}")
    elif info["status"] == "over-licensed":
        print(f"  Unused licenses: {info['unused_licenses']}")
        print(f"  Potential savings: ${info['cost_savings']:,}")
    print()

# Overall compliance
overall_status = "compliant"
for info in compliance_info.values():
    if info["status"] != "compliant":
        overall_status = "non-compliant"
        break
print(f"Overall compliance status: {overall_status}")
if overall_status == "non-compliant":
    print("Please acquire additional licenses to meet deployment requirements.")
else:
    print("All deployments are within licensed limits.")