export const REPO = 'https://github.com/sanjith-t-git/employer-health-simulator';
export const STATES = { US: 'Whole country', AL: 'Alabama', AK: 'Alaska', AZ: 'Arizona', AR: 'Arkansas', CA: 'California', CO: 'Colorado', CT: 'Connecticut', DE: 'Delaware', DC: 'Washington, DC', FL: 'Florida', GA: 'Georgia', HI: 'Hawaii', ID: 'Idaho', IL: 'Illinois', IN: 'Indiana', IA: 'Iowa', KS: 'Kansas', KY: 'Kentucky', LA: 'Louisiana', ME: 'Maine', MD: 'Maryland', MA: 'Massachusetts', MI: 'Michigan', MN: 'Minnesota', MS: 'Mississippi', MO: 'Missouri', MT: 'Montana', NE: 'Nebraska', NV: 'Nevada', NH: 'New Hampshire', NJ: 'New Jersey', NM: 'New Mexico', NY: 'New York', NC: 'North Carolina', ND: 'North Dakota', OH: 'Ohio', OK: 'Oklahoma', OR: 'Oregon', PA: 'Pennsylvania', RI: 'Rhode Island', SC: 'South Carolina', SD: 'South Dakota', TN: 'Tennessee', TX: 'Texas', UT: 'Utah', VT: 'Vermont', VA: 'Virginia', WA: 'Washington', WV: 'West Virginia', WI: 'Wisconsin', WY: 'Wyoming' };
// simulator name: [short name, what it is, what "in the program" means]
export const PROGRAMS = {
  'Diabetes prevention program': ['Diabetes prevention', 'A year of coaching for people close to getting diabetes.', 'have taken the course'],
  'Wellness program': ['Wellness program', 'Health screening, online lessons and small rewards.', 'take part'],
  'Gym subsidy': ['Gym membership help', 'Pays part of a gym membership.', 'use it'],
  'Coaching or trainer': ['Personal coaching', 'One-to-one sessions with a coach or trainer.', 'use it'],
  'GLP-1: higher-risk only': ['Weight-loss drugs, higher risk only', 'Covers drugs like Wegovy for people at the highest health risk.', 'took the drug'],
  'GLP-1: all eligible': ['Weight-loss drugs, everyone eligible', 'Covers drugs like Wegovy for anyone who meets the usual weight rules.', 'took the drug'],
  'GLP-1: lifestyle program first': ['Weight-loss drugs after a course', 'The same drugs, but people finish a lifestyle course first.', 'took the drug'],
  'GLP-1: time-limited (2 years)': ['Weight-loss drugs, two years at most', 'The same drugs, paid for up to two years.', 'took the drug'],
  'Mix: diabetes prevention + GLP-1 higher-risk': ['Diabetes course plus drugs', 'The diabetes course for some, drugs for people at the highest risk.', 'are in one of the two'],
};
export const PLAIN = { // short labels for the inputs most likely to be moved
  glp_start: 'Eligible people who start the drug each year', glp_price: 'Yearly price of the drug', glp_persist1: 'Still on the drug after one year', glp_persist2: 'Still on it, each year after that',
  glp_offset: 'Change in medical bills per person on the drug', glp_stop_frac: 'Share of a year paid for people who stop', drug_share: 'Share of the drug price the employer pays', glp_hr_mult: 'Extra savings for higher-risk people',
  lifestyle_uptake: 'Starters when a course comes first', lifestyle_persist: 'Extra people who stay on after a course', turnover: 'Employees who leave each year', plan_share: 'Share of medical bills the employer pays',
  well_part: 'Employees who take part', well_cost: 'Yearly cost per person taking part', well_effect: 'Change in medical bills per person taking part', gym_part: 'Employees who use it', gym_cost: 'Yearly cost per person', gym_new: 'Inactive members who become active',
  part_inactive: 'How inactive the people who join are', coach_part: 'Employees who use it', coach_cost: 'Yearly cost per person', coach_new: 'Inactive people who become active', active_effect: 'Change in medical bills from becoming active',
  dpp_prediab: 'Share close to getting diabetes', dpp_enroll: 'Of those, how many sign up', dpp_cost: 'Cost per person, once', dpp_incidence: 'New diabetes cases each year without it', dpp_rr: 'Cases the course prevents', diab_cost: 'Yearly cost of diabetes', diab_new_factor: 'Cost of a new case compared with an average one',
};
