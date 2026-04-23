#!/usr/bin/env python3
"""
Generate realistic sample PDF license contracts for demo purposes.
Run: python scripts/generate_sample_pdfs.py
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from fpdf import FPDF
from datetime import date

OUTPUT_DIR = Path(__file__).parent.parent / "sample_data"
OUTPUT_DIR.mkdir(exist_ok=True)


def make_pdf(filename: str, title: str, sections: list[tuple[str, str]]):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_margins(20, 20, 20)

    # Header
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_fill_color(13, 17, 23)
    pdf.set_text_color(88, 166, 255)
    pdf.cell(0, 12, title, ln=True, align="C")
    pdf.ln(4)

    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 6, f"Document Date: {date.today().strftime('%B %d, %Y')}", ln=True, align="C")
    pdf.cell(0, 6, "CONFIDENTIAL - For Internal Use Only", ln=True, align="C")
    pdf.ln(8)

    # Sections
    for heading, body in sections:
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(30, 30, 30)
        pdf.set_fill_color(240, 248, 255)
        pdf.cell(0, 8, heading, ln=True, fill=True)
        pdf.ln(2)

        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(50, 50, 50)
        pdf.multi_cell(0, 6, body)
        pdf.ln(4)

    out_path = OUTPUT_DIR / filename
    pdf.output(str(out_path))
    print(f"Generated: {out_path}")


# Microsoft Enterprise Agreement
make_pdf(
    "microsoft_ea_contract.pdf",
    "Microsoft Enterprise Agreement - License Contract",
    [
        ("1. Agreement Overview", (
            "This Enterprise Agreement (EA) is entered into between Acme Corporation "
            "and Microsoft Corporation. Agreement Number: EA-2024-ACM-001.\n"
            "Enrollment Period: January 1, 2024 to December 31, 2025 (24 months).\n"
            "Total Contract Value: USD 2,450,000 annually."
        )),
        ("2. Licensed Products and Quantities", (
            "Microsoft 365 E3 - 500 User Subscription Licenses @ USD 36.00/user/month\n"
            "  Includes: Office 365, Teams, Exchange Online, SharePoint, Intune, Entra ID P1\n"
            "  Coverage: 1 user = up to 5 PCs/Macs + 5 mobile devices\n\n"
            "Microsoft 365 E5 - 100 User Subscription Licenses @ USD 57.00/user/month\n"
            "  Includes: All E3 features + Defender, Purview, Power BI Pro, Phone System\n\n"
            "Microsoft SQL Server 2022 Enterprise - Per Core (2-core pack)\n"
            "  4 x 2-core packs purchased = 8 cores licensed\n"
            "  License Type: Perpetual with Software Assurance\n\n"
            "Microsoft Windows Server 2022 Datacenter - Per Core (2-core pack)\n"
            "  48 x 2-core packs purchased = 96 cores licensed\n"
            "  Includes: Unlimited Windows Server VMs per licensed host"
        )),
        ("3. License Assignment Rules", (
            "3.1 Microsoft 365 licenses must be assigned to individual named users.\n"
            "3.2 Each M365 E3/E5 user may install on up to 5 devices simultaneously.\n"
            "3.3 SQL Server per-core licenses cover all users and devices accessing the server.\n"
            "3.4 Windows Server Datacenter licenses cover the physical host and all VMs.\n"
            "3.5 Azure Hybrid Benefit: Existing SQL Server and Windows Server licenses "
            "with active Software Assurance may be used on Azure at reduced rates."
        )),
        ("4. Compliance Requirements", (
            "4.1 Customer must maintain accurate records of all license assignments.\n"
            "4.2 Annual True-Up: Customer must report actual usage by December 1 each year.\n"
            "4.3 Microsoft reserves the right to conduct an audit with 30 days notice.\n"
            "4.4 Unlicensed use may result in penalties up to 3x the license list price."
        )),
        ("5. Cost Optimisation Notes", (
            "5.1 Frontline Worker licenses (F3 at USD 8/user/month) available for workers "
            "without dedicated PCs - significant savings for manufacturing/retail staff.\n"
            "5.2 Microsoft 365 Business Premium (USD 22/user/month) available for teams "
            "under 300 users who do not require E3 advanced compliance features.\n"
            "5.3 Azure Hybrid Benefit can reduce Azure VM costs by up to 40% for "
            "customers with active Windows Server and SQL Server SA coverage."
        )),
    ]
)

# IBM Passport Advantage Agreement
make_pdf(
    "ibm_passport_advantage.pdf",
    "IBM Passport Advantage - Software License Agreement",
    [
        ("1. Agreement Overview", (
            "IBM Passport Advantage Agreement between Acme Corporation and IBM Corporation.\n"
            "Customer Number: PA-2024-ACM-7842\n"
            "Agreement Period: September 1, 2023 to August 31, 2024 (Annual Subscription)\n"
            "Total Annual Value: USD 1,820,000"
        )),
        ("2. Licensed Products - PVU Entitlements", (
            "IBM WebSphere Application Server Network Deployment v9.0\n"
            "  License Metric: Processor Value Unit (PVU)\n"
            "  Entitlement: 5,600 PVU\n"
            "  Annual Subscription + Support: USD 980,000\n\n"
            "IBM Db2 Advanced Edition v11.5\n"
            "  License Metric: Processor Value Unit (PVU)\n"
            "  Entitlement: 4,480 PVU\n"
            "  Annual Subscription + Support: USD 560,000\n\n"
            "IBM MQ Advanced v9.3\n"
            "  License Metric: Processor Value Unit (PVU)\n"
            "  Entitlement: 2,240 PVU\n"
            "  Annual Subscription + Support: USD 280,000"
        )),
        ("3. PVU Calculation Rules", (
            "3.1 PVU values are assigned per processor core based on the IBM PVU table.\n"
            "    Intel Xeon processors: 70 PVU per core\n"
            "    IBM POWER processors: 120 PVU per core\n"
            "    AMD EPYC processors: 70 PVU per core\n\n"
            "3.2 Full Capacity Licensing: All cores on the physical server must be counted "
            "unless the customer qualifies for Sub-Capacity licensing.\n\n"
            "3.3 Sub-Capacity Licensing: Customer may count only the cores where IBM "
            "software is deployed, provided:\n"
            "    a) IBM License Metric Tool (ILMT) is deployed on all systems\n"
            "    b) ILMT reports are generated quarterly\n"
            "    c) Customer retains ILMT reports for 2 years minimum\n\n"
            "3.4 Virtualisation: IBM software deployed in a VM counts only the virtual "
            "cores allocated to that VM (not the full physical host) when ILMT is deployed."
        )),
        ("4. Compliance and Audit", (
            "4.1 IBM may request a software audit with 30 days written notice.\n"
            "4.2 Customer must provide ILMT reports within 10 business days of request.\n"
            "4.3 Shortfall in PVU entitlement will be charged at current list price.\n"
            "4.4 IBM Cloud Pak bundles may offer significant cost savings for customers "
            "using multiple IBM products - contact IBM for bundle pricing."
        )),
    ]
)

# Oracle License and Services Agreement
make_pdf(
    "oracle_lsa_contract.pdf",
    "Oracle License and Services Agreement (OLSA)",
    [
        ("1. Agreement Overview", (
            "Oracle License and Services Agreement between Acme Corporation and Oracle Corporation.\n"
            "CSI Number: 12345678\n"
            "Agreement Date: November 1, 2020\n"
            "Support Renewal: November 1, 2025"
        )),
        ("2. Licensed Products", (
            "Oracle Database Enterprise Edition\n"
            "  License Metric: Processor\n"
            "  Quantity: 6 Processor Licenses\n"
            "  License Type: Perpetual\n"
            "  Annual Support (22%): USD 57,000/year\n\n"
            "Oracle Java SE Universal Subscription\n"
            "  License Metric: Per Employee\n"
            "  Quantity: 500 employees\n"
            "  Annual Subscription: USD 90,000/year\n"
            "  Note: Covers all Java SE versions for all employees"
        )),
        ("3. Processor License Calculation Rules", (
            "3.1 Core Factor Table:\n"
            "    Intel Xeon (multi-core): 0.5 core factor\n"
            "    AMD (multi-core): 0.5 core factor\n"
            "    IBM POWER: 1.0 core factor\n"
            "    SPARC: 0.25 core factor\n\n"
            "3.2 Processor licenses = Physical cores x Core Factor\n"
            "    Example: 32-core Intel Xeon server = 32 x 0.5 = 16 processor licenses\n\n"
            "3.3 CRITICAL: VMware, Hyper-V, and other soft partitioning technologies "
            "do NOT limit Oracle license scope. The entire physical host must be licensed "
            "regardless of how many VMs are running Oracle.\n\n"
            "3.4 Hard Partitioning (Oracle VM, IBM LPARs, Solaris Zones) DOES limit scope "
            "to the partition where Oracle software is deployed."
        )),
        ("4. Java SE Licensing (Post-2023)", (
            "4.1 As of January 2023, Oracle Java SE requires a Universal Subscription.\n"
            "4.2 Metric: Per employee (anyone who could potentially use Java).\n"
            "4.3 This includes all full-time, part-time, and temporary employees.\n"
            "4.4 OpenJDK remains free but Oracle Java SE requires a subscription.\n"
            "4.5 Organisations using Java SE without a subscription are at significant "
            "audit risk - Oracle has been actively auditing for Java compliance."
        )),
    ]
)

print("\nAll sample PDF contracts generated successfully!")
print(f"Location: {OUTPUT_DIR}")
