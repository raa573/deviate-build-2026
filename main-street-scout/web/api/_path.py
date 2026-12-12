"""Deviate's restaurant launch path: 21 ordered steps for opening a restaurant or cafe
in Cook County, with the local people and offices to call at each step.

This is the verified library that both the page and Ask Deviate read. Rules for editing:
- A helper's "checked" date means a teammate (or the build) confirmed the name, link and
  phone against a public source on that date. Leave "checked" as None until someone does.
- Costs are planning estimates unless the official source states the figure. Say so.
- No contractions, no em dashes, straight quotes (team copy rules).
"""

CHECKED = "2026-12-12"

# Local people and offices. Each step points at these by key.
HELPERS = {
    "bacp_sbc": {
        "name": "City of Chicago Small Business Center (BACP)",
        "what": "Free business consultants who walk you through licenses, zoning and the Restaurant Start-up Worksheet. Book an appointment before you sign a lease.",
        "phone": "312-744-6249 (312-74-GOBIZ)",
        "url": "https://www.chicago.gov/city/en/depts/bacp/sbc.html",
        "where": "chicago",
        "checked": CHECKED,
    },
    "nbdc": {
        "name": "Your Neighborhood Business Development Center",
        "what": "City-funded local groups (often the neighborhood chamber) that help owners in their own community area, many in Spanish and other languages.",
        "phone": None,
        "url": "https://www.chicago.gov/nbdc",
        "where": "chicago",
        "checked": CHECKED,
    },
    "village_hall": {
        "name": "Your village or city hall (business licensing and building department)",
        "what": "In suburban Cook County, the town issues the business license, zoning approval and building permits. Ask for the business licensing desk.",
        "phone": None,
        "url": None,
        "where": "suburb",
        "checked": None,
    },
    "score": {
        "name": "SCORE Chicago",
        "what": "Free, unlimited one-on-one mentoring from experienced business owners, online or in person at 332 South Michigan Avenue.",
        "phone": None,
        "url": "https://www.score.org/chicago",
        "where": "both",
        "checked": CHECKED,
    },
    "sbdc": {
        "name": "Illinois Small Business Development Center (nearest center)",
        "what": "Free, confidential advising on business plans, budgets and loan applications. Chicago centers include the Chicagoland Chamber, the Rogers Park Business Alliance and the Polsky Center at the University of Chicago.",
        "phone": "1-800-252-2923 (State business information line)",
        "url": "https://sbdc.illinois.gov/find-a-center.html",
        "where": "both",
        "checked": CHECKED,
    },
    "wbdc": {
        "name": "Women's Business Development Center",
        "what": "Counseling, training and small business loans, headquartered at 8 South Michigan Avenue. Serves all founders, with a focus on women.",
        "phone": None,
        "url": "https://www.wbdc.org",
        "where": "both",
        "checked": CHECKED,
    },
    "cc_source": {
        "name": "Cook County Small Business Source",
        "what": "Free one-on-one advising across Cook County through partner organizations, in several languages, plus monthly free webinars. Reach them at info@cookcountysmallbiz.org.",
        "phone": None,
        "url": "https://www.cookcountysmallbiz.org",
        "where": "both",
        "checked": CHECKED,
    },
    "accion": {
        "name": "Allies for Community Business (formerly Accion Chicago)",
        "what": "Chicago nonprofit lender at 135 N. Kedzie Ave. It runs the City of Chicago Good Food Fund and offers low-interest loans and free coaching, in English and Spanish. Confirm current loan sizes and rates directly.",
        "phone": "312-275-3000",
        "url": "https://a4cb.org",
        "where": "both",
        "checked": CHECKED,
    },
    "hatchery": {
        "name": "The Hatchery Chicago (East Garfield Park)",
        "what": "Nonprofit food and beverage incubator at 135 N. Kedzie Ave, with private and shared kitchens, coaching and classes. Useful for testing a menu before committing to a lease.",
        "phone": "312-283-5723",
        "url": "https://thehatcherychicago.org",
        "where": "both",
        "checked": CHECKED,
    },
    "cdph_food": {
        "name": "Chicago Department of Public Health, Food Protection",
        "what": "Reviews your floor plan and equipment, and runs the license inspection before your Retail Food Establishment license is issued. Office at 2133 W. Lexington; email cdphfood@cityofchicago.org.",
        "phone": "312-746-8030",
        "url": "https://www.chicago.gov/city/en/depts/cdph/provdrs/food_safety.html",
        "where": "chicago",
        "checked": CHECKED,
    },
    "ccdph": {
        "name": "Cook County Department of Public Health, Environmental Health",
        "what": "Food plan review and retail food permits for unincorporated Cook County only (areas outside any city or village; plan review fee $300). If your space is inside a village or city, such as Evanston or Skokie, call that town's health office instead.",
        "phone": "708-836-8600",
        "url": "https://cookcountypublichealth.org/contact-us/permits-and-licenses/retail-food-establishment-application/",
        "where": "suburb",
        "checked": CHECKED,
    },
    "kennedy_king": {
        "name": "Kennedy-King College (City Colleges of Chicago) food sanitation course",
        "what": "One of the approved course providers for the City of Chicago Food Service Sanitation Manager Certificate. The City publishes the full list of approved providers.",
        "phone": None,
        "url": "https://chicago.gov/city/en/depts/cdph/provdrs/food_safety/svcs/enroll_in_a_foodsanitationcertificationcourse.html",
        "where": "chicago",
        "checked": CHECKED,
    },
    "dob": {
        "name": "Chicago Department of Buildings",
        "what": "Building permits for any build-out: walls, plumbing, electrical, ventilation hoods and grease traps.",
        "phone": None,
        "url": "https://www.chicago.gov/city/en/depts/bldgs.html",
        "where": "chicago",
        "checked": None,
    },
    "sponsored_bank": {
        "name": "Community bank partner (sponsored slot, open)",
        "what": "Reserved for a local bank or credit union that sponsors the money steps. Always labeled sponsored and never ranked above an official step.",
        "phone": None,
        "url": None,
        "where": "both",
        "checked": None,
        "sponsored": True,
    },
    "sponsored_insurance": {
        "name": "Local independent insurance agent (sponsored slot, open)",
        "what": "Reserved for a Cook County agent who writes restaurant policies. Always labeled sponsored.",
        "phone": None,
        "url": None,
        "where": "both",
        "checked": None,
        "sponsored": True,
    },
}

PHASES = [
    "Shape the restaurant",
    "Make it a real company",
    "Fund it",
    "Lock in the space",
    "Licenses and inspection",
    "Open the doors",
]

# The 21 steps, in the order to complete them. "chicago" and "suburb" hold the office
# and any difference for that location. "learn" links are official or primary sources.
STEPS = [
    {
        "n": 1, "phase": 0, "title": "Define the concept, the customer and the menu",
        "why": "Every later choice (space, equipment, license type, budget) follows from what you serve and to whom. Changing the concept after a lease is the most expensive mistake.",
        "do": [
            "Write one sentence: what you serve, for whom, at what price per person.",
            "Draft a short first menu and list the equipment each dish needs.",
            "Decide counter service, table service, or carry-out only.",
            "Decide now whether you will serve alcohol. It changes the license path at step 18.",
        ],
        "cost": "Free",
        "time": "1 to 2 weeks",
        "helpers": ["score", "hatchery"],
        "learn": [["SBA: plan your business", "https://www.sba.gov/business-guide/plan-your-business"]],
        "watch": "Equipment drives cost. A fryer or open flame means a ventilation hood, which can be the largest single build-out cost.",
    },
    {
        "n": 2, "phase": 0, "title": "Read your neighborhood market",
        "why": "You need proof that the block wants what you serve before you commit money. Food Scout's live brief does the first pass in about 20 seconds.",
        "do": [
            "Build your Food Scout brief for your neighborhood (form at the top of this page).",
            "Visit the three closest competitors at their busiest hour and note prices and lines.",
            "Read their reviews for the complaints you can fix.",
            "Count foot traffic at your target corner at lunch and dinner.",
        ],
        "cost": "Free",
        "time": "1 to 2 weeks",
        "helpers": ["nbdc", "cc_source"],
        "learn": [["Chicago Neighborhood Business Development Centers", "https://www.chicago.gov/nbdc"]],
        "watch": "Friends and family will say they love the idea. Count paying strangers, not compliments.",
    },
    {
        "n": 3, "phase": 0, "title": "Write the business plan and startup budget",
        "why": "Every lender and most grants ask for it, and the budget tells you how much space and build-out you can afford before you go looking.",
        "do": [
            "List one-time costs: deposit, build-out, equipment, permits, opening inventory.",
            "List monthly costs: rent, payroll, food cost, utilities, insurance.",
            "Add a reserve of several months of operating costs (a common planning rule, not a requirement).",
            "Book a free session to have an advisor check the numbers.",
        ],
        "cost": "Free with an advisor",
        "time": "2 to 4 weeks",
        "helpers": ["sbdc", "score", "wbdc"],
        "learn": [["SBA: write your business plan", "https://www.sba.gov/business-guide/plan-your-business/write-your-business-plan"]],
        "watch": "Most first budgets leave out the months between signing a lease and the first paying customer, when rent is due and nothing is coming in.",
    },
    {
        "n": 4, "phase": 0, "title": "Meet a free City business consultant",
        "why": "One meeting maps every license, permit and inspection for your exact concept and address, in the right order, before you spend money.",
        "chicago": "Book a free consultant at the City Small Business Center and bring the Restaurant Start-up Worksheet.",
        "suburb": "Call your village or city hall business licensing desk and ask for the steps to open a restaurant.",
        "do": [
            "Bring your concept, menu and two or three candidate addresses.",
            "Ask which license type applies and whether your addresses are zoned for it.",
            "Leave with a written list of the permits and inspections you will need.",
        ],
        "cost": "Free",
        "time": "1 appointment",
        "helpers": ["bacp_sbc", "village_hall"],
        "learn": [
            ["Chicago: Restaurants, cafes, grocery stores and markets", "https://chicago.gov/city/en/sites/chicago-business-licensing/home/restaurantscafesgrocerystoresandmarkets.html"],
            ["Chicago: Business license application steps", "https://chicago.gov/city/en/sites/chicago-business-licensing/home/license-application-requirements.html"],
        ],
        "watch": "Skipping this meeting is how owners end up with a lease on a space that cannot legally hold a restaurant.",
    },
    {
        "n": 5, "phase": 1, "title": "Choose a business structure",
        "why": "A limited liability company (LLC) keeps the restaurant's debts and lawsuits separate from your house and savings, and you need the structure before you register.",
        "do": [
            "Compare sole proprietorship, LLC and corporation with an advisor.",
            "If partners are involved, write down who owns what and who decides what.",
            "Ask a free legal clinic or attorney to review an operating agreement.",
        ],
        "cost": "Free advice",
        "time": "1 week",
        "helpers": ["sbdc", "wbdc"],
        "learn": [["SBA: choose a business structure", "https://www.sba.gov/business-guide/launch-your-business/choose-business-structure"]],
        "watch": "Running the restaurant as a sole proprietor means a slip-and-fall lawsuit can reach your personal assets.",
    },
    {
        "n": 6, "phase": 1, "title": "Register the company with the Illinois Secretary of State",
        "why": "The license, bank account, lease and loans must all be in the company's legal name, so this comes before any of them.",
        "do": [
            "Check that your business name is available.",
            "File Articles of Organization for an LLC online.",
            "Save the approved filing. You will upload it again and again.",
        ],
        "cost": "State filing fee: $150 for an LLC (ilsos.gov)",
        "time": "Days, online",
        "helpers": ["sbdc"],
        "learn": [["Illinois Secretary of State: business services", "https://www.ilsos.gov/departments/business_services/home.html"]],
        "watch": "Paid filing services charge extra for a form you can file yourself in under an hour.",
    },
    {
        "n": 7, "phase": 1, "title": "Get your free federal tax ID (EIN)",
        "why": "The Employer Identification Number from the Internal Revenue Service (IRS) is the company's tax number. Banks, payroll and the State all ask for it.",
        "do": ["Apply online at irs.gov. It is free and issued the same day."],
        "cost": "Free",
        "time": "Same day",
        "helpers": ["sbdc"],
        "learn": [["IRS: get an Employer Identification Number", "https://www.irs.gov/businesses/small-businesses-self-employed/get-an-employer-identification-number"]],
        "watch": "Never pay a website to get an EIN. The IRS issues it free.",
    },
    {
        "n": 8, "phase": 1, "title": "Register for State and local taxes",
        "why": "A restaurant collects sales tax on every meal from day one, so the tax accounts must exist before opening.",
        "chicago": "Register with the Illinois Department of Revenue, and ask the City about the Chicago restaurant tax collected on food and drink.",
        "suburb": "Register with the Illinois Department of Revenue, and ask your town whether it charges a local food and beverage tax.",
        "do": [
            "Register on MyTax Illinois for sales tax.",
            "Confirm which local taxes apply at your address.",
            "Put every filing due date on one calendar.",
        ],
        "cost": "Free to register",
        "time": "1 to 2 weeks",
        "helpers": ["sbdc", "bacp_sbc"],
        "learn": [["MyTax Illinois", "https://mytax.illinois.gov"]],
        "watch": "Sales tax you collect is never your money. Owners who spend it fall behind fast.",
    },
    {
        "n": 9, "phase": 1, "title": "Open a business bank account and set up bookkeeping",
        "why": "Keeping business money separate protects the LLC, and lenders will ask for business bank statements.",
        "do": [
            "Open a checking account in the company name with your filing and EIN.",
            "Pick a point-of-sale system and a bookkeeping tool that connect to each other.",
            "Track every startup expense from today.",
        ],
        "cost": "Varies by bank",
        "time": "1 day",
        "helpers": ["sponsored_bank", "sbdc"],
        "learn": [["SBA: open a business bank account", "https://www.sba.gov/business-guide/launch-your-business/open-business-bank-account"]],
        "watch": "Mixing personal and business spending weakens the liability protection the LLC gives you.",
    },
    {
        "n": 10, "phase": 2, "title": "Line up the money: savings, loans and grants",
        "why": "You need the funding committed before you sign a lease, because the lease starts the clock on rent.",
        "chicago": "Ask about City programs such as the Neighborhood Opportunity Fund and the Small Business Improvement Fund, which can reimburse build-out in eligible areas.",
        "suburb": "Ask Cook County Small Business Source and your town about local grants and loan funds.",
        "do": [
            "Total what you can put in yourself.",
            "Get a loan pre-qualification from a nonprofit or community lender.",
            "List the grants you qualify for, with deadlines.",
            "Have an advisor review every loan offer before you sign.",
        ],
        "cost": "Interest and fees vary by lender",
        "time": "1 to 3 months",
        "helpers": ["accion", "wbdc", "cc_source", "sponsored_bank"],
        "learn": [
            ["Chicago Small Business Improvement Fund", "https://www.chicago.gov/city/en/sites/small-business-improvement-fund/home.html"],
            ["SBA: fund your business", "https://www.sba.gov/business-guide/plan-your-business/fund-your-business"],
        ],
        "watch": "Fast online loans with daily repayments can drain a new restaurant's cash. Compare them against nonprofit lenders first.",
    },
    {
        "n": 11, "phase": 3, "title": "Confirm zoning before you sign anything",
        "why": "A retail food license can only be issued at a properly zoned, non-residential address. Zoning is checked by address, so check every candidate space.",
        "chicago": "Look up each address on the Chicago zoning map, then confirm with your City business consultant.",
        "suburb": "Ask the village zoning office to confirm in writing that a restaurant is allowed at the address.",
        "do": [
            "Check the zoning for each candidate address.",
            "Ask whether the space was a restaurant before. Existing hoods and grease traps save money.",
            "Get the answer in writing before the lease.",
        ],
        "cost": "Free to look up",
        "time": "Days",
        "helpers": ["bacp_sbc", "village_hall", "nbdc"],
        "learn": [["Chicago zoning map", "https://gisapps.chicago.gov/ZoningMapWeb/"]],
        "watch": "Never sign a lease on a landlord's word that the space is fine for a restaurant.",
    },
    {
        "n": 12, "phase": 3, "title": "Negotiate and sign the lease",
        "why": "The lease is usually the largest commitment you make. Its terms decide whether a permit delay is your cost or the landlord's.",
        "do": [
            "Ask for free rent during build-out.",
            "Ask for a clause that lets you exit if licenses or permits are denied.",
            "Confirm who pays for the hood, grease trap and fire systems.",
            "Have an attorney or legal clinic review it before you sign.",
        ],
        "cost": "Deposit plus rent; attorney review varies",
        "time": "2 to 6 weeks",
        "helpers": ["sbdc", "score"],
        "learn": [["SBA: pick your business location", "https://www.sba.gov/business-guide/launch-your-business/pick-your-business-location"]],
        "watch": "Personal guarantees put your own assets back on the line. Negotiate the length and the cap.",
    },
    {
        "n": 13, "phase": 3, "title": "Get your floor plan and equipment reviewed by the health department",
        "why": "The health department approves the kitchen layout and equipment before you build. Building first and fixing later is expensive.",
        "chicago": "Submit plans for review to the Chicago Department of Public Health, Food Protection.",
        "suburb": "Submit plans to your town's health office. The Cook County Department of Public Health handles plan review only in unincorporated Cook County.",
        "do": [
            "Prepare a floor plan with every sink, cooler and piece of equipment.",
            "Include equipment specification sheets.",
            "Submit and wait for written approval before building.",
        ],
        "cost": "Plan review fees vary; Cook County charges $300 in unincorporated areas",
        "time": "2 to 6 weeks",
        "helpers": ["cdph_food", "ccdph"],
        "learn": [["Chicago: understand health code requirements", "https://chicago.gov/city/en/depts/cdph/provdrs/food_safety/svcs/understand_healthcoderequirementsforfoodestablishments.html"]],
        "watch": "Hand sinks, a three-compartment sink and a mop sink are the items most often missing from first plans.",
    },
    {
        "n": 14, "phase": 3, "title": "Pull building permits and build out the space",
        "why": "Walls, plumbing, electrical and ventilation work need permits and inspections of their own, separate from the health inspection.",
        "chicago": "Your licensed contractor pulls permits with the Chicago Department of Buildings.",
        "suburb": "Your licensed contractor pulls permits with the village building department.",
        "do": [
            "Get at least three bids from licensed contractors who have built restaurants.",
            "Confirm the contractor pulls every permit in writing.",
            "Schedule the building, plumbing, electrical and fire inspections.",
        ],
        "cost": "The largest variable cost; get written bids",
        "time": "1 to 4 months",
        "helpers": ["dob", "village_hall", "sbdc"],
        "learn": [["Chicago Department of Buildings", "https://www.chicago.gov/city/en/depts/bldgs.html"]],
        "watch": "Unpermitted work can block your license and force you to open walls back up.",
    },
    {
        "n": 15, "phase": 4, "title": "Earn the Food Service Sanitation Manager Certificate",
        "why": "Chicago requires at least one certified person on site at all times, and the license application asks for proof.",
        "chicago": "Take an approved course and pass the exam for the City of Chicago Food Service Sanitation Manager Certificate.",
        "suburb": "Ask your health department which food manager certificate it requires.",
        "do": [
            "Enroll in an approved course for yourself and at least one manager.",
            "Post the certificate where customers can see it.",
        ],
        "cost": "Course fee varies by provider",
        "time": "1 to 2 days of class",
        "helpers": ["kennedy_king"],
        "learn": [["Chicago: food service sanitation certificates", "https://chicago.gov/city/en/depts/cdph/provdrs/food_safety/svcs/enroll_in_a_foodsanitationcertificationcourse.html"]],
        "watch": "One certified person is not enough if they cannot be there every hour you are open.",
    },
    {
        "n": 16, "phase": 4, "title": "Apply for the Retail Food Establishment license",
        "why": "This is the license that lets you sell food to the public. It is applied for once the space, plans and certificate are ready.",
        "chicago": "Apply with the Department of Business Affairs and Consumer Protection. The license runs two years. The fee is $660 for spaces up to 1,000 square feet and rises by size to $1,650.",
        "suburb": "Apply for the town business license and the food permit from the health department that covers your town.",
        "do": [
            "Gather the company filing, EIN, lease, sanitation certificate and floor plan.",
            "Apply online and pay the fee.",
            "Request the health inspection.",
        ],
        "cost": "Chicago: $660 to $1,650 for a two-year license, by size; suburban fees vary",
        "time": "Weeks, including inspection",
        "helpers": ["bacp_sbc", "village_hall"],
        "learn": [["Chicago: Retail Food Establishment license", "https://www.chicago.gov/city/en/depts/bacp/supp_info/retailfoodestablishment0.html"]],
        "watch": "The license is tied to the address and the company. Moving or changing owners means a new license.",
    },
    {
        "n": 17, "phase": 4, "title": "Pass the health inspection",
        "why": "The license is not issued until the health department inspects the finished space and it passes.",
        "do": [
            "Walk through the City's readiness checklist a week before.",
            "Have the certified manager on site, hot water running and coolers at temperature.",
            "Fix anything flagged and request a re-inspection quickly.",
        ],
        "cost": "Included; re-inspections may add time",
        "time": "1 visit, plus any re-inspection",
        "helpers": ["cdph_food", "ccdph"],
        "learn": [["Chicago: retail food license readiness checklist", "https://Chicago.gov/content/dam/city/depts/cdph/FoodProtection/RETAIL_FOOD_LICENSE_READINESS_CHECKLIST_102522.pdf"]],
        "watch": "Coolers that are not cold yet and a missing thermometer are common reasons to fail on the first visit.",
    },
    {
        "n": 18, "phase": 4, "title": "Add the extra licenses: liquor, signs, sidewalk seating, music",
        "why": "Each is a separate approval with its own timeline. Liquor in particular takes longer and should start as early as allowed.",
        "chicago": "Ask your City consultant which apply: a liquor license (City plus State), a sign permit, a sidewalk cafe permit, or a public place of amusement license for entertainment.",
        "suburb": "Ask the village which apply; suburban liquor licenses are often capped in number.",
        "do": [
            "List every extra you plan: alcohol, outdoor seating, signs, live music.",
            "Apply for each in the order your consultant recommends.",
        ],
        "cost": "Varies; liquor is the largest",
        "time": "Weeks to months",
        "helpers": ["bacp_sbc", "village_hall"],
        "learn": [["Illinois Liquor Control Commission", "https://ilcc.illinois.gov"]],
        "watch": "Hanging a sign without a permit can bring a fine during your opening week.",
    },
    {
        "n": 19, "phase": 5, "title": "Get insured",
        "why": "Landlords and lenders require insurance before you open, and workers' compensation is required by Illinois law once you have employees.",
        "do": [
            "Get quotes for general liability and property insurance.",
            "Add workers' compensation before your first hire.",
            "Add liquor liability if you serve alcohol.",
            "Send certificates to your landlord and lender.",
        ],
        "cost": "Varies; get at least three quotes",
        "time": "1 to 2 weeks",
        "helpers": ["sponsored_insurance", "sbdc"],
        "learn": [["SBA: get business insurance", "https://www.sba.gov/business-guide/launch-your-business/get-business-insurance"]],
        "watch": "A policy that does not name the landlord as required by your lease can put you in breach.",
    },
    {
        "n": 20, "phase": 5, "title": "Hire your team and register as an employer",
        "why": "Before the first paycheck you must register for State unemployment insurance, verify work eligibility and post the required notices.",
        "chicago": "Chicago sets its own minimum wage and paid leave rules, which are higher than the State's.",
        "suburb": "Follow the Illinois minimum wage and paid leave rules, and ask whether your town adds its own.",
        "do": [
            "Register with the Illinois Department of Employment Security.",
            "Complete federal I-9 forms for every new hire.",
            "Set up payroll with tax withholding.",
            "Hang the required federal, State and City workplace posters.",
        ],
        "cost": "Payroll service fees vary",
        "time": "2 to 4 weeks before opening",
        "helpers": ["sbdc", "cc_source"],
        "learn": [
            ["Illinois Department of Employment Security", "https://ides.illinois.gov"],
            ["SBA: hire and manage employees", "https://www.sba.gov/business-guide/manage-your-business/hire-manage-employees"],
        ],
        "watch": "Paying staff as contractors when they work set shifts under your direction can bring back taxes and penalties.",
    },
    {
        "n": 21, "phase": 5, "title": "Soft-open, launch, and stay compliant",
        "why": "A soft opening finds problems while stakes are low, and the renewals and filings start the day you open.",
        "do": [
            "Run a friends-and-neighbors soft opening for a few days.",
            "Claim your free business listings on map and review sites.",
            "Ask your chamber for a ribbon cutting and join local events.",
            "Put every renewal, annual report and tax due date on one calendar.",
        ],
        "cost": "Marketing budget is your choice",
        "time": "Opening week, then ongoing",
        "helpers": ["nbdc", "score", "cc_source"],
        "learn": [["Illinois Secretary of State: LLC annual report", "https://www.ilsos.gov/departments/business_services/home.html"]],
        "watch": "Missing the LLC annual report can dissolve your company, which can affect your license.",
    },
]


def for_page() -> dict:
    """What the page draws: phases, steps and helpers."""
    return {"phases": PHASES, "steps": STEPS, "helpers": HELPERS}


def library_text(where: str) -> str:
    """The whole path as compact text for Ask Deviate's instructions."""
    side = "suburb" if where == "suburb" else "chicago"
    out = []
    for s in STEPS:
        lines = [f"STEP {s['n']} ({PHASES[s['phase']]}): {s['title']}", f"Why now: {s['why']}"]
        if s.get(side):
            lines.append(f"Here: {s[side]}")
        lines.append("To do: " + " | ".join(s["do"]))
        lines.append(f"Cost: {s['cost']}. Time: {s['time']}.")
        lines.append(f"Common mistake: {s['watch']}")
        for key in s["helpers"]:
            h = HELPERS[key]
            if h["where"] not in ("both", side):
                continue
            tag = " [SPONSORED SLOT, NOT YET FILLED]" if h.get("sponsored") else ""
            check = f"checked {h['checked']}" if h["checked"] else "NOT YET VERIFIED"
            contact = ", ".join(x for x in (h["phone"], h["url"]) if x) or "no contact on file"
            lines.append(f"Local helper{tag}: {h['name']} ({check}): {h['what']} Contact: {contact}")
        for title, url in s["learn"]:
            lines.append(f"Learn more: {title} <{url}>")
        out.append("\n".join(lines))
    return "\n\n".join(out)
