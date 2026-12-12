"""Approved DDQ answer library for a FICTIONAL fund.

Everything here is invented for demonstration: "Northbridge Structured Credit Fund", its people,
service providers, figures and policies do not exist. No answer describes a real firm or product.
Service providers are deliberately given made-up names (no real auditors, administrators or agencies).
"""

DDQ_FUND = "Northbridge Structured Credit Fund"
FICTIONAL_NOTICE = (f"{DDQ_FUND} is fictional. Every DDQ answer, person, service provider "
                    "and figure in this library is synthetic demo content.")
APPROVED_BY = "IR & Legal (synthetic)"

# (category, question, approved answer)
ANSWERS = [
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
