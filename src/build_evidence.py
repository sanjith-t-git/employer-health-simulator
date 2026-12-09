"""Write data/evidence/effect_sizes.csv. low/high are numeric order; negative dollars = savings.
status: sourced (number read in the cited source), needs_manual_read (blank until read), assumption (no source)."""
import csv
from pathlib import Path
OUT = Path(__file__).resolve().parents[1] / "data" / "evidence" / "effect_sizes.csv"
F = "id strategy measure low mid high unit range_means population follow_up design citation link location status caution".split()
doi = "https://doi.org/"
CI = "95% CI"
R = []
def add(*a): R.append(dict(zip(F, a, strict=True)))
BJ3 = ("Song & Baicker, Health Aff 2021", doi + "10.1377/hlthaff.2020.01808", "Exhibit 3")
bjp = "Employees of a large US warehouse retailer"
add("bj_med_itt", "wellness", "Medical spending, effect of offering the program", -1201, -297.90, 605, "$ per employee per year", CI, bjp, "3 years", "cluster RCT", *BJ3, "sourced", "Not significant (adjusted p=0.91)")
add("bj_med_late", "wellness", "Medical spending, effect of participating", -1656, -457.54, 741, "$ per participant per year", CI, bjp, "3 years", "cluster RCT (LATE)", *BJ3, "sourced", "Not significant")
add("bj_rx_itt", "wellness", "Pharmacy spending, effect of offering the program", -268, 88.78, 446, "$ per employee per year", CI, bjp, "3 years", "cluster RCT", *BJ3, "sourced", "Not significant (adjusted p=0.93)")
BJ1 = ("Song & Baicker, JAMA 2019", doi + "10.1001/jama.2019.3307", "Abstract, Results")
add("bj_exercise", "wellness", "Self-reported regular exercise", 3.9, 8.3, 12.8, "percentage points", CI, bjp, "18 months", "cluster RCT", *BJ1, "sourced", "Self-reported; did not translate into lower spending")
BJT = (BJ1[0], BJ1[1], "Full text, spending and utilization table")
add("bj_med_18mo", "wellness", "Medical spending, effect of offering the program", -1266, -425.57, 415, "$ per employee per year", CI, bjp, "18 months", "cluster RCT", *BJT, "sourced", "Not significant (adjusted p=0.95)")
add("bj_rx_18mo", "wellness", "Pharmacy spending, effect of offering the program", -245, 179.40, 603, "$ per employee per year", CI, bjp, "18 months", "cluster RCT", *BJT, "sourced", "Not significant (adjusted p=0.99)")
iw = "University of Illinois employees"
IW = ("Jones, Molitor & Reif, QJE 2019", doi + "10.1093/qje/qjz023")
SE = "95% CI computed here as estimate +/- 1.96 x published SE"
def se_ci(b, se): return round(b - 1.96 * se, 1), b, round(b + 1.96 * se, 1)
mo = "$ per person per month"
add("iwws_itt_y1", "wellness", "Total medical spending, effect of offering the program", *se_ci(34.9, 36.9), mo, SE, iw, "12 months", "individual RCT", *IW, "Table III, column 3", "sourced", "Not significant; with controls (10.8 without)")
add("iwws_itt_long", "wellness", "Total medical spending, effect of offering the program", *se_ci(-39.7, 47.9), mo, SE, iw, "24-30 months", "individual RCT", *IW, "Table III, column 6", "sourced", "Not significant; with controls (-74.7 without)")
add("iwws_random", "selection_bias", "Effect of participating, randomized estimate", *se_ci(17.7, 79.0), mo, SE, iw, "12 months", "individual RCT (IV)", *IW, "Table IV, column 1", "sourced", "No controls (52.3 with controls)")
add("iwws_naive", "selection_bias", "Participants vs non-participants, naive estimate", *se_ci(-137.3, 68.6), mo, SE, iw, "12 months", "observational (OLS)", *IW, "Table IV, column 3", "sourced", "Biased comparison, shown as a benchmark for Step 5; never use as a program effect (-103.8 with controls)")
add("iwws_cost", "wellness", "Program cost, first year", "", 271, "", "$ per participant", "", iw, "1 year", "RCT", *IW, "Main text", "sourced", "Equals $152 per person offered")
add("iwws_uptake", "wellness", "Completed screening and health assessment", "", 56, "", "percent of those offered", "", iw, "first year", "RCT", *IW, "Main text", "sourced", "Among people who joined the study (39% of eligible employees), so real uptake may be lower")
RF = ("Reif et al., JAMA Intern Med 2020", doi + "10.1001/jamainternmed.2020.1321", "Full text, medical use table")
add("iwws_office", "wellness", "Office or outpatient visits", -.30, .08, .46, "visits per person, cumulative", CI, iw, "24 months", "individual RCT", *RF, "sourced", "Not significant")
add("iwws_ed", "wellness", "Emergency department visits", -.10, -.02, .05, "visits per person, cumulative", CI, iw, "24 months", "individual RCT", *RF, "sourced", "Not significant")

add("dpp_incidence", "diabetes_prevention", "Reduction in new diabetes, lifestyle vs placebo", 48, 58, 66, "percent", CI, "Adults at high risk, mean BMI 34", "2.8 years mean", "RCT", "DPP Research Group, NEJM 2002", doi + "10.1056/NEJMoa012512", "Abstract, Results", "sourced", "Intensive trial program; real programs are lighter")
add("dpp_placebo_rate", "diabetes_prevention", "New diabetes without a program (placebo arm)", "", 11.0, "", "cases per 100 person-years", "", "Adults with prediabetes, mean BMI 34", "2.8 years mean", "RCT", "DPP Research Group, NEJM 2002", doi + "10.1056/NEJMoa012512", "Abstract, Results (read via Europe PMC)", "sourced", "Trial enrolled people with both high fasting and post-load glucose; a typical workforce with prediabetes converts more slowly")
add("dppos_incidence", "diabetes_prevention", "Hazard ratio for diabetes, lifestyle vs placebo", .65, .73, .83, "hazard ratio", CI, "DPP participants", "15 years mean", "RCT follow-up", "DPPOS, Lancet Diabetes Endocrinol 2015", doi + "10.1016/S2213-8587(15)00291-0", "Abstract, Findings", "sourced", "Effect shrinks over time; all arms were offered lifestyle training after the trial")
add("ndpp_weight", "diabetes_prevention", "Average weight loss in real programs", "", 4.2, "", "percent of body weight", "", "14,747 National DPP enrollees", "year-long program", "descriptive, no control", "Ely et al., Diabetes Care 2017", doi + "10.2337/dc16-2099", "Abstract, Results", "sourced", "Median is 3.1%; no comparison group")
NC = ("Diabetes Care 2025, real-world 2-year National DPP study", doi + "10.2337/dc24-1110")
add("ndpp_cost_effect", "diabetes_prevention", "Direct medical cost, enrollees vs non-enrollees, net of program cost", -13231, -4552, 2014, "$ per enrollee over 2 years (2020 $)", CI, "Adults with prediabetes; 575 enrolled", "2 years", "observational, propensity weighted", *NC, "Abstract and Results text", "sourced", "CI includes zero; people chose to enroll, so selection bias may remain")
add("ndpp_program_cost", "diabetes_prevention", "Program cost", "", 518, "", "$ per enrollee", "", "As above", "program", "observational", *NC, "Results text", "sourced", "")
Y = ("Diabetes Care 2019, YMCA DPP as an insurance benefit", doi + "10.2337/dc18-2071")
add("ydpp_net", "diabetes_prevention", "Net health spending, users vs matched non-users", -56.2, -.2, 55.9, "$ per person per quarter", CI, "Commercial plan members with prediabetes", "average over 2 years", "observational, matched", *Y, "Table 2, Year 1 and 2 overall", "sourced", "Includes program cost; multiply by 4 for a yearly figure")
add("ydpp_uptake", "diabetes_prevention", "Uptake among people identified with prediabetes", "", 39.1, "", "percent", "", "As above", "", "observational", *Y, "Abstract, Results", "sourced", "Screening found only 9.7% of the target population")
add("ydpp_cost", "diabetes_prevention", "Program payment", "", 212, "", "$ per user", "", "As above", "", "observational", *Y, "Abstract, Results", "sourced", "2009-2013 prices")

add("step1_weight", "glp1", "Weight change, semaglutide 2.4 mg minus placebo", -13.4, -12.4, -11.5, "percentage points", CI, "BMI 30+ (or 27+ with a condition), no diabetes", "68 weeks", "RCT", "Wilding et al., NEJM 2021 (STEP 1)", doi + "10.1056/NEJMoa2032183", "Abstract, Results", "sourced", "Trial support and adherence exceed real-world use; maker-funded")
add("surmount1_weight", "glp1", "Weight change, tirzepatide", -20.9, -19.5, -15.0, "percent from baseline", "15, 10 and 5 mg doses (not a CI)", "BMI 30+ (or 27+ with a condition), no diabetes", "72 weeks", "RCT", "Jastreboff et al., NEJM 2022 (SURMOUNT-1)", doi + "10.1056/NEJMoa2206038", "Abstract", "sourced", "Not placebo-adjusted; placebo arm lost 3.1%; maker-funded")
add("select_mace", "glp1", "CV death, heart attack or stroke, semaglutide vs placebo", .72, .80, .90, "hazard ratio", CI, "Age 45+, existing cardiovascular disease, BMI 27+, no diabetes", "39.8 months mean", "RCT", "Lincoff et al., NEJM 2023 (SELECT)", doi + "10.1056/NEJMoa2307563", "Abstract, Results", "sourced", "Applies only to people with existing heart disease; absolute risk 8.0% vs 6.5%; maker-funded")
add("surmount1_diabetes", "glp1", "New type 2 diabetes, tirzepatide vs placebo", 0.0, .07, .1, "hazard ratio", CI, "Obesity and prediabetes", "176 weeks", "RCT", "Jastreboff et al., NEJM 2025", doi + "10.1056/NEJMoa2410819", "Abstract, Results", "sourced", "While on treatment; maker-funded")
add("step1_regain", "glp1", "Weight regained one year after stopping semaglutide", "", 11.6, "", "percentage points (of 17.3% lost)", "", "327 STEP 1 participants", "52 weeks off drug", "trial extension", "Wilding et al., Diabetes Obes Metab 2022", doi + "10.1111/dom.14725", "Abstract, Results", "sourced", "About two-thirds of the loss; SD 7.7")
add("surmount4_regain", "glp1", "Weight change after switching tirzepatide to placebo", "", 14.0, "", "percent from week 36", "", "670 randomized after 36 weeks on drug", "52 weeks off drug", "RCT", "Aronne et al., JAMA 2024 (SURMOUNT-4)", doi + "10.1001/jama.2023.24945", "Abstract, Results", "sourced", "Net loss from start was still 9.9%; maker-run")
add("persist_1y", "glp1", "Still on treatment at 1 year", 33.2, "", 60.9, "percent", "2021 starters to first-half-2024 starters (not a CI)", "Commercially insured, no diabetes", "1 year", "claims cohort", "Marshall et al., JMCP 2026", doi + "10.18553/jmcp.2026.32.3.281", "Abstract, Results", "sourced", "Rising fast, partly as shortages ended; requires continuous enrollment, so job leavers are excluded")
PA = ("Marshall et al., Prime Therapeutics poster, 3-year adherence", "https://www.primetherapeutics.com/documents/d/primetherapeutics/evt_ext_261001-d_amcppstr_threeyrrealworldadherence_r3-2", "Results")
for y, v in ((2, 15.1), (3, 8.1)):
    add(f"persist_{y}y", "glp1", f"Still on treatment at {y} years", "", v, "", "percent", "", "Commercially insured, obesity, no diabetes; 2021 to Q1 2022 starters", f"{y} years", "claims cohort", *PA, "sourced", "Older drugs and shortage period; likely too low for today's starters; poster, not peer reviewed")
P3 = ("Tran et al., Prime Therapeutics poster, AMCP April 2026", "https://www.primetherapeutics.com/documents/d/primetherapeutics/EVT_EXT_670100-B_AMCPPstr_RealWld3YrCstImpAsstGLP1_R5-1_Web", "Table 2")
c3 = "Commercially insured, obesity, no diabetes; 10,094 users"
add("glp1_med_y3", "glp1", "Medical spending change vs matched controls, year 3", 411, 930, 1449, "$ per starter per year (2025 $)", CI, c3, "year 3", "observational, matched", *P3, "sourced", "All starters, most of whom stopped; poster from a pharmacy benefit manager")
add("glp1_total_y3", "glp1", "Total cost of care vs matched controls, year 3", 3842, 4490, 5139, "$ per starter per year (2025 $)", CI, c3, "year 3", "observational, matched", *P3, "sourced", "Before manufacturer rebates, so overstates net cost")
add("aom_offset_y2", "glp1", "Total cost excluding the drug, users vs non-users, year 2", -2766, "", -1323, "$ per person per year", "range across 3 obesity classes (not a CI)", "Commercially insured, BMI 30+; anti-obesity drugs 2015-2019", "year 2", "observational, weighted", "JMCP 2022, anti-obesity medication cohort", doi + "10.18553/jmcp.2022.22116", "Abstract, Results", "sourced", "Funded by Novo Nordisk; users needed >112 days of supply, which favors people doing well; mostly older drugs")
IC = ("ICER, Treatments for Obesity Final Report, Dec 2025", "https://icer.org/wp-content/uploads/2025/12/ICER_Obesity_Final-Report_For-Publication_121625-1.pdf", "PDF page 57, Drug Costs")
add("price_sema", "glp1", "Annual net price, injectable semaglutide", "", 6829, "", "$ per year", "", "US payers on average", "2025", "SSR Health estimate", *IC, "sourced", "Real rebates are confidential and vary by employer")
add("price_tirz", "glp1", "Annual net price, tirzepatide", "", 7973, "", "$ per year", "", "US payers on average", "2025", "SSR Health estimate", *IC, "sourced", "Same")
add("price_tirz_direct", "glp1", "Direct-to-employer price, Zepbound", "", 449, "", "$ per month, all doses", "", "Employers using Lilly Employer Connect", "from March 2026", "news report of announced price", "BioPharma Dive, 5 March 2026", "https://www.biopharmadive.com/news/lilly-employer-direct-glp1-obesity-drugs-zepbound/813891/", "Article body", "sourced", "Equals $5,388 a year (449 x 12); administrator fees may be extra")
for i, s, m, c in (("gym_effect", "gym_subsidy", "Effect of a gym subsidy on medical spending", "No source gathered yet"), ("coach_effect", "coaching", "Effect of coaching or a trainer on medical spending", "The wellness trials are the nearest evidence"),
                   ("glp1_limited", "glp1", "Lasting savings from time-limited coverage", "Regain trials suggest most benefit fades"), ("turnover", "all", "Annual employee turnover", "Look up BLS JOLTS by industry in Step 7"),
                   ("nonmedical", "all", "Value of fewer sick days and better retention", "Both wellness trials found no significant effect on absenteeism or productivity/performance")):
    add(i, s, m, "", "", "", "", "", "", "", "", "", "", "", "assumption", c)

if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, F); w.writeheader(); w.writerows(R)
    print(len(R), {s: sum(r["status"] == s for r in R) for s in ("sourced", "needs_manual_read", "assumption")})
