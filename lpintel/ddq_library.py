"""Approved DDQ answer library for the whole (FICTIONAL) firm.

Everything here is invented for demonstration: Northbridge Partners, its funds, people, service
providers, track record figures and policies do not exist. No answer describes a real firm or product.
Service providers are deliberately given made-up names (no real auditors, administrators or agencies).

Each answer has a scope: "Firm" (applies to every fund) or one fund, named here and resolved to its
fund_id when the library is seeded. Answer IDs are stable and grouped by scope:
  DDQ-001..042  Northbridge Structured Credit Fund I (the original single-fund library)
  DDQ-101..     Firm-level
  DDQ-201.. / 301.. / 401.. / 501..   funds 1-4 in seed.FUNDS
"""

FIRM = "Firm"
FIRM_NAME = "Northbridge Partners"
FICTIONAL_NOTICE = ("Northbridge Partners, its funds and every DDQ answer, person, service provider and "
                    "figure in this library are fictional synthetic demo content.")

# The structured credit fund the original library described, added to the funds table as fund 5.
# Closed (2024 vintage), so it does not appear as a 0%-raised fund on fundraising pages.
SC_FUND = dict(name="Northbridge Structured Credit Fund I", strategy="Structured Credit",
               vintage=2024, target_musd=1500.0, status="Closed")

# ======================= Structured Credit Fund I (DDQ-001..042) =======================
# (category, question, approved answer)
SC_ANSWERS = [
    # ---------------- Team ----------------
    ("Team", "Who are the key investment professionals responsible for the fund?",
     "The fund is managed by a six-person investment committee led by CIO Helena Marsh (22 years in "
     "structured credit) and Co-Head of CLO Investing Rafael Ortiz (17 years). They are supported by "
     "four portfolio managers and a team of nine credit analysts organized by industry sector."),
    ("Team", "How large is the investment team and how is it organized?",
     "The structured credit team has 21 professionals: 6 investment committee members, 9 sector credit "
     "analysts, 3 CLO structuring specialists and 3 portfolio analytics staff. Analysts cover industries "
     "end to end across loans and CLO tranches, so every credit has a single accountable owner."),
    ("Team", "Describe key person provisions in the fund documents.",
     "A key person event occurs if both Helena Marsh and Rafael Ortiz, or any three of the six investment "
     "committee members, cease to devote substantially all of their business time to the fund. On a key "
     "person event the investment period is suspended automatically until LPs holding a majority of "
     "commitments vote to reinstate it."),
    ("Team", "What has team turnover been over the past five years?",
     "Over the last five years two senior professionals left the structured credit team, one retirement and "
     "one departure to a non-competing role. Both were replaced through internal promotion. No investment "
     "committee member has departed since the strategy launched."),
    ("Team", "How is the investment team compensated and aligned with investors?",
     "Investment professionals receive a base salary, an annual bonus tied to risk-adjusted performance "
     "and compliance ratings, and a share of carried interest that vests over five years. Senior team "
     "members have committed a combined $25M of personal capital to the fund alongside LPs."),

    # ---------------- Strategy ----------------
    ("Strategy", "What is the fund's investment strategy?",
     "The fund invests primarily in mezzanine and equity tranches of broadly syndicated CLOs, with a "
     "smaller allocation to senior secured loans and CLO warehouse facilities. The objective is current "
     "income and total returns from manager selection, structural analysis and relative value across "
     "CLO vintages."),
    ("Strategy", "What is the target return and how is it generated?",
     "The fund targets a net IRR of 12-15% over a full cycle, generated mainly from quarterly CLO tranche "
     "distributions. Additional return comes from purchasing tranches below par, participating in CLO "
     "refinancings and resets, and rotating across vintages as spreads move. Targets are not guaranteed."),
    ("Strategy", "What are the portfolio construction limits and concentration guidelines?",
     "No single CLO tranche may exceed 7% of fund NAV, no single CLO manager may exceed 15%, and CLO equity "
     "is capped at 60% of NAV. Underlying loan exposure to any one obligor across all holdings is "
     "monitored on a look-through basis and limited to 2% of NAV."),
    ("Strategy", "How do you source investment opportunities?",
     "Opportunities come from primary CLO issuance through relationships with more than 40 CLO managers, "
     "secondary trading desks, and warehouse partnerships where the fund provides first-loss capital. "
     "Roughly half of deployment has historically come from the primary market."),
    ("Strategy", "Does the fund use leverage?",
     "The fund may use a subscription credit line for up to 120 days to bridge capital calls and may "
     "employ asset-level financing of up to 0.5x NAV against senior tranches. Fund-level leverage is "
     "reported to LPs quarterly and is currently below 0.2x NAV."),
    ("Strategy", "What is the fund term, investment period and expected deployment pace?",
     "The fund has an eight-year term with two one-year extensions at the GP's discretion, and a "
     "three-year investment period. Capital is expected to be about 70% deployed within 18 months of the "
     "first close."),

    # ---------------- CLO risk management ----------------
    ("CLO risk management", "How do you manage risk in your CLO portfolio?",
     "Risk is managed at three levels: CLO manager selection and ongoing review, tranche-level structural "
     "analysis, and portfolio-level look-through monitoring of underlying loans. An independent risk team "
     "reporting to the Chief Risk Officer runs daily exposure reports and weekly stress tests."),
    ("CLO risk management", "How do you select and monitor CLO managers?",
     "Managers are scored on a proprietary scorecard covering default and recovery history, trading "
     "discipline, team stability, documentation terms and alignment. Approved managers are reviewed "
     "annually with an on-site visit, and any manager on the watchlist is reviewed monthly."),
    ("CLO risk management", "Describe your stress testing and scenario analysis.",
     "Every position is run through base, downside and severe scenarios that vary default rates (up to "
     "10% annually), recovery rates (down to 40%) and prepayment speeds. Portfolio-level results are "
     "reviewed weekly by the risk committee and shared with the LP advisory committee quarterly."),
    ("CLO risk management", "How do you monitor exposure to the underlying loans?",
     "Loan-level data from trustee reports is loaded into a look-through system that aggregates obligor, "
     "industry and rating exposure across all CLO holdings. Overlap between CLOs is flagged automatically "
     "so concentration in a single borrower is visible before new purchases."),
    ("CLO risk management", "How do you manage liquidity risk?",
     "The fund holds a liquidity buffer of at least 5% of NAV in cash or senior CLO tranches that trade "
     "actively. Because the fund is closed-end with no redemption rights, liquidity risk relates mainly "
     "to meeting capital calls on warehouse commitments, which are capped at 10% of commitments."),
    ("CLO risk management", "How do you hedge interest rate and currency risk?",
     "CLO tranches are floating rate, so interest rate exposure is limited. Non-USD positions, which are "
     "capped at 25% of NAV, are hedged back to US dollars using rolling three-month forwards, targeting a "
     "hedge ratio of 90-105%."),
    ("CLO risk management", "What is your process when a CLO position deteriorates?",
     "Positions are placed on a watchlist when a CLO's junior overcollateralization cushion falls below "
     "2% or the manager's CCC bucket exceeds 7.5%. Watchlist names are reviewed weekly, and the team "
     "may engage with the CLO manager, sell the position, or hold if the recovery analysis supports it."),

    # ---------------- Coverage tests ----------------
    ("Coverage tests", "How do you monitor overcollateralization (OC) tests?",
     "OC test results are taken from monthly trustee reports for every CLO held and compared with our "
     "own recalculation using loan-level marks. The system tracks the cushion to each OC trigger and "
     "projects it forward under the stress scenarios, alerting the team when a cushion falls below 2%."),
    ("Coverage tests", "How do you monitor interest coverage (IC) tests?",
     "Interest coverage ratios are tracked monthly from trustee data and recalculated independently. "
     "Because rising loan defaults reduce interest proceeds, IC cushions are stressed alongside OC "
     "cushions, and any CLO within 5% of an IC trigger is escalated to the risk committee."),
    ("Coverage tests", "What happens to your positions if a CLO fails a coverage test?",
     "When an OC or IC test fails, cash that would flow to junior tranches is diverted to pay down senior "
     "notes until the test is cured. For equity and mezzanine positions this pauses distributions. Our "
     "models estimate the cure period and the resulting impact on returns before and after each purchase."),
    ("Coverage tests", "How many coverage test failures has the portfolio experienced?",
     "Across the strategy's history, 3 of more than 140 CLOs held have breached a junior OC test, and all "
     "three cured within two quarterly payment dates. No CLO held has breached a senior OC or IC test."),
    ("Coverage tests", "How do you treat CCC-rated loans in coverage test calculations?",
     "Most CLO documents haircut CCC-rated loans above a 7.5% bucket to market value in the OC test. We "
     "model this excess CCC haircut explicitly for each CLO, since rating downgrades can reduce OC "
     "cushions even without defaults."),
    ("Coverage tests", "Do you run your own calculations or rely on trustee reports?",
     "Both. Trustee reports are the official record, but the portfolio analytics team recalculates OC and "
     "IC tests independently each month. Differences above 0.25% are reconciled with the trustee or CLO "
     "manager and logged."),

    # ---------------- Valuation ----------------
    ("Valuation", "What is your valuation policy and how often are investments valued?",
     "Investments are valued monthly at fair value under a board-approved valuation policy consistent "
     "with ASC 820. Valuations are prepared by the operations team, not the investment team, and are "
     "approved by a valuation committee chaired by the CFO."),
    ("Valuation", "What pricing sources do you use for CLO tranches?",
     "The primary source is an independent third-party pricing service. Where a price is unavailable or "
     "stale, the team uses broker quotes from at least two dealers, and failing that an internal "
     "discounted cash-flow model reviewed by the valuation committee."),
    ("Valuation", "How do you value illiquid or Level 3 positions?",
     "Level 3 positions, mainly CLO equity and warehouse interests, are valued using a discounted "
     "cash-flow model with documented assumptions for defaults, recoveries, prepayments and discount rates. "
     "Each quarter an independent valuation firm, Calder Valuation Advisors, reviews a sample of at least "
     "25% of Level 3 positions by value."),
    ("Valuation", "Who is responsible for final valuation approval?",
     "The valuation committee approves all marks. It is chaired by the CFO and includes the Chief Risk "
     "Officer and the Head of Fund Operations. Investment professionals can provide market input but have "
     "no vote, which separates valuation from portfolio management."),
    ("Valuation", "How are valuation overrides or price challenges handled?",
     "Any override of a third-party price requires written justification and valuation committee approval, "
     "and is reported to the LP advisory committee. Overrides have affected less than 1% of NAV in each "
     "of the last three years."),

    # ---------------- Operations ----------------
    ("Operations", "Who are the fund's key service providers?",
     "The fund administrator is Calder Fund Services, the auditor is Harrow & Lane LLP, the custodian is "
     "Westmark Trust Company and fund counsel is Pell, Ashby & Rowe. These are fictional names used for "
     "this demo library."),
    ("Operations", "Describe the fund administrator's role and independence.",
     "Calder Fund Services independently calculates NAV each month, maintains the books and records, "
     "processes capital calls and distributions, and performs investor onboarding including AML checks. "
     "NAV is struck by the administrator and reconciled to internal records before release."),
    ("Operations", "How are cash movements and wire transfers controlled?",
     "All wires require dual authorization from two officers, with one from outside the investment team. "
     "New payee instructions are verified by call-back to a known number, and the administrator "
     "independently reviews every outgoing payment against fund documents."),
    ("Operations", "What cybersecurity and data protection controls are in place?",
     "The firm follows a written information security program aligned to the NIST Cybersecurity Framework, "
     "with multi-factor authentication, endpoint monitoring, quarterly phishing tests and an annual "
     "external penetration test. Critical systems are backed up daily to a separate region."),
    ("Operations", "Describe your business continuity and disaster recovery plan.",
     "The business continuity plan is tested twice a year and covers loss of office, systems or key staff. "
     "All staff can work remotely on firm-managed devices, and core trading and portfolio systems can be "
     "restored within four hours from secondary infrastructure."),
    ("Operations", "What reporting do investors receive and how often?",
     "LPs receive monthly NAV estimates, quarterly reports with look-through loan exposures, coverage "
     "test cushions and stress test results, and annual audited financial statements within 120 days of "
     "year end. Capital account statements are available through a secure investor portal."),

    # ---------------- Compliance ----------------
    ("Compliance", "Is the firm registered with regulators?",
     "The fictional manager is described as a registered investment adviser with a dedicated Chief "
     "Compliance Officer. In this demo library, regulatory status is illustrative only and does not "
     "describe any real registration."),
    ("Compliance", "Describe the firm's compliance program and Chief Compliance Officer.",
     "The compliance program is overseen by Chief Compliance Officer Dana Whitlock, who reports to the "
     "managing partner and has direct access to the LP advisory committee. Policies are reviewed annually "
     "and all employees certify compliance with the code of ethics each year."),
    ("Compliance", "How do you manage conflicts of interest and cross-trades?",
     "Conflicts are logged in a conflicts register reviewed quarterly by the compliance committee. "
     "Cross-trades between the fund and other firm vehicles are prohibited unless pre-approved by the CCO "
     "and the LP advisory committee, and are executed at an independently sourced price."),
    ("Compliance", "How do you allocate investment opportunities across funds and accounts?",
     "Opportunities are allocated pro rata to available capacity under a written allocation policy, "
     "adjusted only for documented investment guidelines. Every allocation is recorded and reviewed "
     "monthly by compliance, and exceptions require CCO sign-off."),
    ("Compliance", "What is your personal trading policy?",
     "Employees must pre-clear personal trades in any credit instrument and hold positions for at least "
     "30 days. Trading in issuers on the firm's restricted list is prohibited, and all brokerage accounts "
     "are reported to compliance for quarterly review."),
    ("Compliance", "Do you have an ESG or responsible investment policy?",
     "The responsible investment policy excludes CLOs with material exposure to controversial weapons and "
     "thermal coal. ESG factors are assessed as part of CLO manager due diligence, and look-through "
     "exposure to excluded sectors is reported to LPs annually."),
    ("Compliance", "Has the firm been subject to any litigation or regulatory action?",
     "There is no pending or past litigation or regulatory enforcement action against the fictional "
     "manager or its principals. This statement is part of the synthetic demo library and describes no "
     "real firm."),
]

# Owners for the structured credit answers, by category
_SC_OWNERS = {
    "Team": "R. Ortiz (Structured Credit)", "Strategy": "R. Ortiz (Structured Credit)",
    "CLO risk management": "K. Brennan (Risk)", "Coverage tests": "K. Brennan (Risk)",
    "Valuation": "M. Hale (Finance)", "Operations": "T. Nwosu (Fund Operations)",
    "Compliance": "D. Whitlock (Compliance)",
}

# ======================= Firm-level (DDQ-101..) =======================
# (category, question, answer, owner, days since last review)
FIRM_ANSWERS = [
    ("Firm overview", "Provide an overview of the firm.",
     "Northbridge Partners is an independent private markets firm founded in 2004 that manages buyout, "
     "growth equity, life sciences, private credit and structured credit funds for institutional investors. "
     "The firm employs about 180 people, including 70 investment professionals.",
     "E. Voss (Managing Partner)", 45),
    ("Firm overview", "What are the firm's total assets under management?",
     "As of 30 June 2026 the firm managed approximately $18.4B of committed capital across 14 active funds "
     "and related co-investment vehicles.", "M. Hale (Finance)", 160),
    ("Firm overview", "Where are the firm's offices located?",
     "The firm is headquartered in Boston with investment offices in London and Singapore. All three offices "
     "operate on shared systems, policies and investment committee processes.", "E. Voss (Managing Partner)", 90),
    ("Ownership", "Describe the ownership structure of the firm.",
     "The firm is 100% owned by 14 active partners. No partner holds more than 20%, and there is no outside "
     "or institutional ownership of the management company or the general partners.",
     "E. Voss (Managing Partner)", 120),
    ("Ownership", "Do you have a succession plan for senior leadership?",
     "A succession plan for the managing partner, CIOs and heads of each strategy is reviewed annually by the "
     "management committee. Ownership has been broadened at each fund cycle, with five partners promoted "
     "since 2020.", "E. Voss (Managing Partner)", 200),
    ("Compliance", "Describe the firm-wide compliance program.",
     "The firm-wide compliance program is led by Chief Compliance Officer Dana Whitlock and covers every fund "
     "and office. Policies are reviewed annually, an annual compliance review is tested by an outside "
     "consultant, and all staff certify to the code of ethics each year.", "D. Whitlock (Compliance)", 60),
    ("Compliance", "Describe your anti-money laundering and know-your-customer procedures.",
     "Investor onboarding, including AML and KYC screening against sanctions lists, is performed by the fund "
     "administrator and reviewed by compliance. Investors are rescreened at each capital call and whenever "
     "sanctions lists change.", "D. Whitlock (Compliance)", 75),
    ("Compliance", "Describe your whistleblower and complaint-handling policy.",
     "Employees can report concerns anonymously through an externally hosted hotline that reports directly "
     "to the Chief Compliance Officer and the chair of the audit committee. Retaliation is prohibited and "
     "every report is logged and investigated.", "D. Whitlock (Compliance)", 110),
    ("Cybersecurity", "Describe the firm's cybersecurity program.",
     "The firm's information security program follows the NIST Cybersecurity Framework and is overseen by "
     "Chief Technology Officer Sam Okafor. Controls include multi-factor authentication, endpoint detection "
     "and response, quarterly phishing tests and an annual external penetration test.",
     "S. Okafor (Technology)", 50),
    ("Cybersecurity", "Have you experienced any material cybersecurity incidents?",
     "The firm has not experienced a cybersecurity incident that resulted in loss of investor data or funds. "
     "All incidents are logged and reviewed by the technology risk committee, and investors would be "
     "notified of any material incident.", "S. Okafor (Technology)", 95),
    ("Cybersecurity", "How do you manage cybersecurity risk at third-party vendors?",
     "Critical vendors complete a security questionnaire before onboarding and annually thereafter, and must "
     "provide an independent controls report where available. Vendor access is limited to what each service "
     "requires and is reviewed quarterly.", "S. Okafor (Technology)", 140),
    ("Business continuity", "Describe the firm's business continuity and disaster recovery plan.",
     "The firm-wide business continuity plan is tested twice a year and covers loss of an office, systems or "
     "key staff. All staff can work remotely on firm-managed devices, and critical systems can be restored "
     "within four hours from secondary cloud infrastructure.", "S. Okafor (Technology)", 30),
    ("Business continuity", "When was the business continuity plan last tested and what were the results?",
     "The last full business continuity test was a simulated loss of the Boston office. All critical "
     "functions were restored within the four-hour target, and two minor remediation items were closed "
     "within 30 days.", "S. Okafor (Technology)", 430),
    ("Valuation policy", "Describe the firm-wide valuation policy and governance.",
     "All funds are valued at fair value under a firm-wide valuation policy consistent with ASC 820. "
     "Valuations are approved by a valuation committee chaired by CFO Marcus Hale, on which investment "
     "professionals have no vote.", "M. Hale (Finance)", 80),
    ("Valuation policy", "Do you use independent third parties in the valuation process?",
     "An independent valuation firm, Calder Valuation Advisors, reviews a rotating sample of Level 3 "
     "investments across all funds every quarter, and the auditor tests valuations as part of each annual "
     "audit.", "M. Hale (Finance)", 100),
    ("ESG", "Describe the firm's ESG and responsible investment policy.",
     "The firm's responsible investment policy applies to every fund and integrates ESG factors into due "
     "diligence, investment committee materials and ongoing monitoring. The policy is overseen by an ESG "
     "committee chaired by Head of ESG Lena Brandt.", "L. Brandt (ESG)", 70),
    ("ESG", "How do you report on climate risk and ESG performance to investors?",
     "Investors receive an annual ESG report covering portfolio-level climate metrics, diversity data and "
     "progress on engagement priorities. Portfolio company emissions are estimated where reported data is "
     "unavailable.", "L. Brandt (ESG)", 560),
    ("Operations", "Who are the firm's key service providers?",
     "Across its funds the firm uses Calder Fund Services as administrator, Harrow & Lane LLP as auditor, "
     "Westmark Trust Company as custodian and Pell, Ashby & Rowe as fund counsel. These are fictional names "
     "used for this demo library.", "T. Nwosu (Fund Operations)", 55),
    ("Operations", "How are cash movements and wire transfers controlled?",
     "All wires across the firm require dual authorization, with at least one approver outside the deal team. "
     "New or changed payment instructions are verified by call-back to a known number, and the administrator "
     "independently reviews every outgoing payment.", "T. Nwosu (Fund Operations)", 65),
    ("Operations", "What reporting do investors receive across the firm's funds?",
     "Investors in every fund receive quarterly reports with portfolio updates and capital account statements, "
     "annual audited financial statements within 120 days of year end, and access to a secure investor "
     "portal.", "T. Nwosu (Fund Operations)", 85),
]

# ======================= Fund-specific (funds 1-4 in seed.FUNDS) =======================
# fund name -> (first answer number, [(category, question, answer, owner, days since review)])
FUND_ANSWERS = {
    "Northbridge Buyout Fund VIII": (201, [
        ("Strategy", "What is the fund's investment strategy?",
         "The fund makes control buyouts of North American and European mid-market companies with enterprise "
         "values of $250M-$1.5B in business services, industrial technology and consumer sectors, creating value "
         "through operational improvement and add-on acquisitions.", "J. Calloway (Buyout)", 40),
        ("Strategy", "What are the fund's portfolio construction and concentration limits?",
         "The fund expects 12-15 platform investments. No single investment may exceed 15% of commitments, and "
         "investments outside North America and Europe are capped at 10%.", "J. Calloway (Buyout)", 40),
        ("Team", "Who are the key investment professionals responsible for the fund?",
         "The fund is led by Co-Heads of Buyout James Calloway and Ines Moreau, who have worked together for "
         "14 years, supported by 6 partners, 18 investment professionals and a 9-person operating team.",
         "J. Calloway (Buyout)", 60),
        ("Team", "Describe key person provisions in the fund documents.",
         "A key person event occurs if James Calloway or Ines Moreau, or any two of the six buyout partners, "
         "cease to devote substantially all of their business time to the fund, suspending the investment "
         "period until a majority-in-interest of LPs votes to reinstate it.", "J. Calloway (Buyout)", 60),
        ("Track record", "What is the track record of the prior funds in this strategy?",
         "Across Buyout Funds I-VII the strategy has invested $9.8B in 86 companies, generating a 2.1x gross "
         "MOIC and 22% gross IRR on realized and unrealized investments as of 30 June 2026 (fictional figures).",
         "M. Hale (Finance)", 470),
        ("Track record", "What is the loss ratio across prior funds?",
         "Across Buyout Funds I-VII, 6% of invested capital has been realized below cost, and 2% of invested "
         "capital has been a total loss (fictional figures).", "M. Hale (Finance)", 120),
        ("Risk management", "How do you manage risk in the portfolio?",
         "Each investment has a 100-day plan and quarterly operating review. Leverage at entry is capped at "
         "6.0x EBITDA, and the portfolio is reviewed monthly for sector, geography and covenant exposure.",
         "J. Calloway (Buyout)", 90),
        ("Risk management", "Does the fund use leverage at the fund level?",
         "The fund may use a subscription credit facility for up to 180 days to bridge capital calls, capped at "
         "20% of commitments. It does not use NAV-based fund-level leverage.", "M. Hale (Finance)", 90),
        ("Terms", "What are the management fee and carried interest terms?",
         "The management fee is 1.75% of commitments during the investment period and 1.25% of invested capital "
         "thereafter. Carried interest is 20% over an 8% preferred return with a full catch-up.",
         "IR team", 30),
        ("Terms", "What is the fund term and investment period?",
         "The fund has a ten-year term with two one-year extensions and a five-year investment period. The "
         "target size is $4.5B with a $5.0B hard cap.", "IR team", 30),
    ]),
    "Northbridge Credit Opportunities III": (301, [
        ("Strategy", "What is the fund's investment strategy?",
         "The fund provides senior secured and unitranche loans to sponsor-backed North American middle-market "
         "companies with $20M-$100M of EBITDA, targeting floating-rate income with strong covenant protection.",
         "N. Iyer (Private Credit)", 35),
        ("Strategy", "What are the fund's portfolio construction and concentration limits?",
         "The fund expects 50-70 loans. No single borrower may exceed 4% of commitments, no industry may exceed "
         "15%, and second-lien loans are capped at 10%.", "N. Iyer (Private Credit)", 35),
        ("Team", "Who are the key investment professionals responsible for the fund?",
         "The fund is led by Head of Private Credit Nikhil Iyer and Portfolio Manager Clara Jensen, supported by "
         "4 managing directors, 14 investment professionals and a dedicated 5-person workout team.",
         "N. Iyer (Private Credit)", 50),
        ("Team", "Describe key person provisions in the fund documents.",
         "A key person event occurs if Nikhil Iyer and Clara Jensen both cease to devote substantially all of "
         "their business time to the fund, suspending new investments until LPs vote to continue.",
         "N. Iyer (Private Credit)", 50),
        ("Track record", "What is the track record of the prior funds in this strategy?",
         "Credit Opportunities I and II invested $3.6B across 112 loans, generating a 10.4% net IRR with an "
         "annualized loss rate of 0.3% as of 30 June 2026 (fictional figures).", "M. Hale (Finance)", 150),
        ("Track record", "What is the default and recovery history?",
         "Across Funds I and II, 5 of 112 loans defaulted, with a weighted average recovery of 78% of par "
         "(fictional figures).", "M. Hale (Finance)", 150),
        ("Risk management", "How do you manage risk in the portfolio?",
         "Every loan is risk-rated quarterly on a 1-8 scale. Loans rated 6 or worse move to the watchlist, "
         "are reviewed monthly by the credit committee and, if needed, are transferred to the workout team.",
         "N. Iyer (Private Credit)", 80),
        ("Risk management", "Does the fund use leverage at the fund level?",
         "The fund may use asset-based leverage of up to 1.0x debt-to-equity through a revolving credit "
         "facility, plus a subscription line for up to 120 days.", "M. Hale (Finance)", 80),
        ("Terms", "What are the management fee and carried interest terms?",
         "The management fee is 1.25% of invested capital. Carried interest is 15% over a 7% preferred return "
         "with a full catch-up.", "IR team", 25),
        ("Terms", "What is the fund term and investment period?",
         "The fund has a seven-year term with two one-year extensions and a three-year investment period. "
         "The target size is $2.5B.", "IR team", 25),
    ]),
    "Northbridge Tech Growth II": (401, [
        ("Strategy", "What is the fund's investment strategy?",
         "The fund makes minority and structured growth investments of $40M-$150M in profitable or near-"
         "profitable software and tech-enabled services companies with at least $30M of annual recurring "
         "revenue.", "A. Lindqvist (Growth)", 20),
        ("Strategy", "What are the fund's portfolio construction and concentration limits?",
         "The fund expects 15-20 investments. No single investment may exceed 12% of commitments, and "
         "investments outside North America and Europe are capped at 15%.", "A. Lindqvist (Growth)", 20),
        ("Team", "Who are the key investment professionals responsible for the fund?",
         "The fund is led by Head of Growth Equity Anders Lindqvist and Partner Maya Russo, supported by 3 "
         "principals, 8 investment professionals and a go-to-market advisory team.",
         "A. Lindqvist (Growth)", 400),
        ("Team", "Describe key person provisions in the fund documents.",
         "A key person event occurs if Anders Lindqvist or Maya Russo ceases to devote substantially all of "
         "their business time to the fund, suspending the investment period until LPs vote to reinstate it.",
         "A. Lindqvist (Growth)", 400),
        ("Track record", "What is the track record of the prior funds in this strategy?",
         "Tech Growth I invested $1.1B in 17 companies and has generated a 1.8x gross MOIC and 24% gross IRR as "
         "of 30 June 2026, with 4 realizations (fictional figures).", "M. Hale (Finance)", 110),
        ("Track record", "How have prior investments performed after realization?",
         "Tech Growth I's four realized investments returned a 2.6x gross MOIC, through two strategic sales, "
         "one sponsor sale and one IPO (fictional figures).", "M. Hale (Finance)", 110),
        ("Risk management", "How do you manage risk in the portfolio?",
         "Investments include minority protections such as board seats, consent rights and liquidation "
         "preferences. Portfolio companies report monthly KPIs, and burn rate is reviewed quarterly against "
         "plan.", "A. Lindqvist (Growth)", 70),
        ("Risk management", "Does the fund use leverage at the fund level?",
         "The fund uses a subscription credit facility only, for up to 90 days, and does not use fund-level "
         "or NAV-based leverage.", "M. Hale (Finance)", 70),
        ("Terms", "What are the management fee and carried interest terms?",
         "The management fee is 2.0% of commitments during the investment period and 1.5% of invested capital "
         "thereafter. Carried interest is 20% over an 8% preferred return.", "IR team", 15),
        ("Terms", "What is the fund term and investment period?",
         "The fund has a ten-year term with two one-year extensions and a five-year investment period. The "
         "target size is $2.5B.", "IR team", 15),
    ]),
    "Northbridge Life Sciences IV": (501, [
        ("Strategy", "What is the fund's investment strategy?",
         "The fund invests in clinical-stage therapeutics and medical device companies, typically leading or "
         "co-leading Series B-D rounds of $25M-$75M, with a focus on oncology, immunology and rare disease.",
         "P. Adeyemi (Life Sciences)", 100),
        ("Strategy", "What are the fund's portfolio construction and concentration limits?",
         "The fund expects 18-22 companies. No single company may exceed 10% of commitments, and no more than "
         "30% may be invested in pre-clinical companies.", "P. Adeyemi (Life Sciences)", 100),
        ("Team", "Who are the key investment professionals responsible for the fund?",
         "The fund is led by Managing Partner Dr. Priya Adeyemi, a former biotech chief medical officer, and "
         "Partner Tom Hargreaves, supported by 5 scientific principals and an advisory board of 8 clinicians.",
         "P. Adeyemi (Life Sciences)", 130),
        ("Team", "Describe key person provisions in the fund documents.",
         "A key person event occurs if Dr. Priya Adeyemi ceases to devote substantially all of their business "
         "time to the fund, suspending new investments until LPs vote to continue.",
         "P. Adeyemi (Life Sciences)", 130),
        ("Track record", "What is the track record of the prior funds in this strategy?",
         "Life Sciences I-III invested $1.9B in 58 companies, generating a 2.3x gross MOIC and 19% gross IRR as "
         "of 30 June 2026, including 11 company acquisitions and 9 IPOs (fictional figures).",
         "M. Hale (Finance)", 140),
        ("Track record", "What is the loss ratio across prior funds?",
         "Across Life Sciences I-III, 22% of invested capital was realized below cost, reflecting clinical "
         "trial risk, and 14% was a total loss (fictional figures).", "M. Hale (Finance)", 140),
        ("Risk management", "How do you manage risk in the portfolio?",
         "Clinical and regulatory risk is managed through staged financing tied to trial milestones, "
         "independent scientific diligence on every investment, and diversification across therapeutic "
         "areas and development stages.", "P. Adeyemi (Life Sciences)", 90),
        ("Risk management", "Does the fund use leverage at the fund level?",
         "The fund uses a subscription credit facility for up to 90 days to bridge capital calls and does not "
         "use any other fund-level leverage.", "M. Hale (Finance)", 90),
        ("Terms", "What are the management fee and carried interest terms?",
         "The management fee is 2.0% of commitments during the investment period and 1.5% of invested capital "
         "thereafter. Carried interest is 20% over an 8% preferred return.", "IR team", 650),
        ("Terms", "What is the fund term and investment period?",
         "The fund has a ten-year term with two one-year extensions and a five-year investment period. The "
         "fund closed at $1.2B.", "IR team", 650),
    ]),
}


def library_rows() -> list[dict]:
    """The full library as rows. `scope_fund` is None for firm-level answers, else a fund name.

    `reviewed_days_ago` is converted to a last_reviewed date at seed time.
    """
    rows = [dict(answer_id=f"DDQ-{i:03d}", scope_fund=SC_FUND["name"], category=c, question=q, answer=a,
                 owner=_SC_OWNERS[c], reviewed_days_ago=20 + (i * 37) % 220)   # all within the last ~8 months
            for i, (c, q, a) in enumerate(SC_ANSWERS, start=1)]
    rows += [dict(answer_id=f"DDQ-{101 + i:03d}", scope_fund=None, category=c, question=q, answer=a,
                  owner=o, reviewed_days_ago=d) for i, (c, q, a, o, d) in enumerate(FIRM_ANSWERS)]
    for fund, (start, answers) in FUND_ANSWERS.items():
        rows += [dict(answer_id=f"DDQ-{start + i:03d}", scope_fund=fund, category=c, question=q, answer=a,
                      owner=o, reviewed_days_ago=d) for i, (c, q, a, o, d) in enumerate(answers)]
    return rows
