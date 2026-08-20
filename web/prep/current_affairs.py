"""SSC-style current affairs notes for the last 6 months (original, not a coaching PDF)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CaMonth:
    slug: str
    label: str
    period: str
    minutes: str
    intro: str
    sections: tuple[tuple[str, tuple[str, ...]], ...]


MONTHS: tuple[CaMonth, ...] = (
    CaMonth(
        slug="february-2026",
        label="February 2026",
        period="Budget + Padma list",
        minutes="20 min",
        intro="Union Budget week plus the Padma list announced on Republic Day eve. SSC loves these numbers.",
        sections=(
            (
                "Economy / Budget",
                (
                    "Union Budget 2026-27 was presented on 1 February 2026 by Finance Minister Nirmala Sitharaman — her 9th consecutive Budget.",
                    "Economic Survey 2025-26 was tabled on 29 January 2026. It is prepared under Chief Economic Adviser V. Anantha Nageswaran.",
                    "Survey: real GDP growth estimated at about 7.4% in FY26; FY27 projected in the 6.8–7.2% range.",
                    "Budget theme stressed Yuva Shakti, domestic manufacturing, infrastructure, and Atmanirbhar Bharat.",
                    "A tax holiday for cloud service providers was announced, extending up to 2047.",
                ),
            ),
            (
                "Awards (revise with Budget month)",
                (
                    "Padma Awards 2026 were announced on 25 January 2026 (Republic Day eve) by the Ministry of Home Affairs.",
                    "Total 131 Padma awards: 5 Padma Vibhushan, 13 Padma Bhushan, 113 Padma Shri (2 duo cases counted as one).",
                    "19 women; 16 posthumous; 6 Foreigners / NRI / PIO / OCI.",
                    "Padma Vibhushan: Dharmendra (posthumous, Art), V.S. Achuthanandan (posthumous, Public Affairs), K.T. Thomas, N. Rajam, P. Narayanan.",
                    "Padma is India’s second-highest civilian honour after Bharat Ratna. Conferred by the President at Rashtrapati Bhavan.",
                    "Padma Shri sports names to remember: Rohit Sharma, Harmanpreet Kaur, Savita Punia.",
                    "Padma Bhushan sports/art names: Vijay Amritraj (tennis), Mammootty, Alka Yagnik, Uday Kotak.",
                ),
            ),
            (
                "Sports backdrop",
                (
                    "ICC Men’s T20 World Cup 2026 ran 7 February–8 March 2026. Co-hosts: India and Sri Lanka. 20 teams.",
                    "India entered as defending champions (won 2024).",
                ),
            ),
        ),
    ),
    CaMonth(
        slug="march-2026",
        label="March 2026",
        period="T20 World Cup",
        minutes="20 min",
        intro="If SSC asks one sports question from 2026, this is the most likely set.",
        sections=(
            (
                "ICC Men’s T20 World Cup 2026",
                (
                    "India won the ICC Men’s T20 World Cup 2026, beating New Zealand in the final on 8 March 2026.",
                    "Venue: Narendra Modi Stadium, Ahmedabad.",
                    "Margin: 96 runs. India 255/5, New Zealand 159 in 19 overs.",
                    "255/5 is the highest total in a T20 World Cup final.",
                    "India became the first team to win three T20 World Cups, the first to defend the title, and the first to win it at home.",
                    "Jasprit Bumrah: 4/15 in the final (Man of the Match). Axar Patel: 3/27.",
                    "Player of the Series: Sanju Samson. Most wickets (tied): Jasprit Bumrah and Varun Chakravarthy (14 each).",
                    "This was the 10th edition of the men’s T20 World Cup.",
                ),
            ),
            (
                "Also remember",
                (
                    "T20 World Cup 2026 co-hosts: India and Sri Lanka.",
                    "President of India (2026): Droupadi Murmu. Prime Minister: Narendra Modi.",
                    "Vice-President (2026): C.P. Radhakrishnan (present at Padma investiture later in the year).",
                ),
            ),
        ),
    ),
    CaMonth(
        slug="april-2026",
        label="April 2026",
        period="Defence appointments + INS Aridhaman",
        minutes="20 min",
        intro="SSC often picks one submarine / one Army appointment from this month.",
        sections=(
            (
                "Defence",
                (
                    "INS Aridhaman (S4) was commissioned on 3 April 2026 at Visakhapatnam. Defence Minister: Rajnath Singh.",
                    "It is India’s 3rd indigenously built Arihant-class nuclear-powered ballistic missile submarine (SSBN).",
                    "SSBNs are part of India’s nuclear triad (land, air, sea).",
                    "Lt Gen Dhiraj Seth assumed charge as Vice Chief of the Army Staff (VCOAS) on 1 April 2026 (Armoured Corps, NDA alumnus).",
                    "1 April 2026 Army command changes: Lt Gen Sandeep Jain — Southern Command; Lt Gen V.M.B. Krishnan — Eastern Command; Lt Gen Pushpendra Pal Singh — Western Command.",
                    "Lt Gen Pushpendra Pal Singh had been VCOAS before taking Western Command.",
                ),
            ),
            (
                "Days / misc",
                (
                    "Siachen Day is observed on 13 April (Operation Meghdoot, 1984).",
                    "World Health Day: 7 April. Earth Day: 22 April. World Book Day: 23 April.",
                ),
            ),
        ),
    ),
    CaMonth(
        slug="may-2026",
        label="May 2026",
        period="New CDS and Navy Chief",
        minutes="20 min",
        intro="Top defence posts changed at the end of May. Learn the names and who they replaced.",
        sections=(
            (
                "Appointments",
                (
                    "General N.S. Raja Subramani assumed charge as Chief of Defence Staff (CDS) on 31 May 2026.",
                    "He succeeded General Anil Chauhan. CDS also functions as Secretary, Department of Military Affairs.",
                    "Vice Admiral Krishna Swaminathan assumed charge as Chief of the Naval Staff on 31 May 2026.",
                    "He succeeded Admiral Dinesh Kumar Tripathi. He had been Flag Officer Commanding-in-Chief, Western Naval Command.",
                    "1 May 2026: Ravi K assumed charge as CMD of Hindustan Aeronautics Limited (HAL).",
                    "1 May 2026: Anugraha Narayana Das took charge as Controller General of Defence Accounts (CGDA).",
                    "1 May 2026: Vishvajit Sahay assumed charge as Secretary (Defence Finance).",
                ),
            ),
            (
                "Awards",
                (
                    "Civil Investiture Ceremony-I for Padma Awards 2026: 25 May 2026 at Rashtrapati Bhavan. President Droupadi Murmu conferred the awards.",
                    "Padma Vibhushan to Dharmendra (posthumous) was received by Hema Malini.",
                ),
            ),
        ),
    ),
    CaMonth(
        slug="june-2026",
        label="June 2026",
        period="BRICS, IB chief, Navratna, ISRO",
        minutes="20 min",
        intro="Dense SSC month: BRICS (India’s presidency), new IB chief, a new Navratna, and an ISRO engine test.",
        sections=(
            (
                "International / BRICS",
                (
                    "India holds the BRICS Presidency in 2026.",
                    "BRICS National Security Advisers’ Meeting: 22–23 June 2026, New Delhi, chaired by NSA Ajit Doval.",
                    "11th BRICS Energy Ministers’ Meeting: 25–26 June 2026, Gurugram. Theme: Sarveshaam Urjam (Energy for All).",
                ),
            ),
            (
                "Appointments",
                (
                    "Mahesh Dixit (1993-batch IPS, Andhra Pradesh / Telangana cadre) was appointed Director, Intelligence Bureau.",
                    "He succeeded Tapan Kumar Deka. Tenure: 2 years from assumption of charge (around 30 June 2026).",
                    "IB is India’s internal intelligence agency (Ministry of Home Affairs). R&AW is the external agency (Cabinet Secretariat).",
                    "Tushar Mehta was reappointed Solicitor General of India for 3 years from 1 July 2026 (ACC approval).",
                ),
            ),
            (
                "Economy / Science",
                (
                    "Chennai Petroleum Corporation Ltd (CPCL) became India’s 28th Navratna Central Public Sector Enterprise (CPSE).",
                    "ISRO conducted a hot test of the SE2000 semi-cryogenic engine power head on 24 June 2026 at IPRC, Mahendragiri (~175 tonne thrust).",
                    "SE2000 is meant to replace the L110 core stage of LVM3.",
                ),
            ),
            (
                "Awards",
                (
                    "Civil Investiture Ceremony-II: 23 June 2026 at Rashtrapati Bhavan (remaining Padma Awards 2026).",
                ),
            ),
        ),
    ),
    CaMonth(
        slug="july-2026",
        label="July 2026",
        period="Cabinet schemes",
        minutes="20 min",
        intro="Three Cabinet decisions — farmers, floating solar, sports. Learn the names and outlays.",
        sections=(
            (
                "Government schemes",
                (
                    "Union Cabinet extended PM-KISAN (Pradhan Mantri Kisan Samman Nidhi) from 2026-27 to 2030-31.",
                    "PM-KISAN outlay for this period: Rs 3.15 lakh crore.",
                    "PM-KISAN: Rs 6,000 per year to eligible landholding farmer families, in 3 instalments, via DBT. Launched February 2019.",
                    "Cabinet approved Pradhan Mantri Surya Sarovar Yojana (PM-SSY) for floating solar (FSPV).",
                    "PM-SSY target: 5,000 MW floating solar in 5 years (from about 700 MW now).",
                    "Cabinet also expanded Khelo India plus assistance to National Sports Federations — combined outlay about Rs 36,441 crore for 2026-27 to 2030-31.",
                ),
            ),
            (
                "Also remember",
                (
                    "Solicitor General Tushar Mehta’s fresh 3-year term began 1 July 2026.",
                    "Khelo India aims at talent identification, coaching, and a path to the Target Olympic Podium Scheme (TOPS).",
                ),
            ),
        ),
    ),
    CaMonth(
        slug="august-2026",
        label="August 2026",
        period="Sports awards + Khelo India notify",
        minutes="15 min",
        intro="This month is still running (notes till mid-August). Read if your Tier-1 is in late August or September.",
        sections=(
            (
                "Sports / schemes",
                (
                    "Khelo India Scheme 2026-27 to 2030-31 was notified on 10 August 2026. Outlay: Rs 29,054 crore.",
                    "National Sports Awards 2025 were announced on 18 August 2026 (17 Arjuna Awards).",
                    "No Major Dhyan Chand Khel Ratna for this cycle — only the 3rd blank year after 2008 and 2014.",
                    "Arjuna names to know: Divya Deshmukh (chess), Vidit Gujrathi (chess), Tejaswin Shankar (athletics / high jump).",
                    "Arjuna (Lifetime): I. Arumainayagam (football).",
                    "Rashtriya Khel Protsahan Puraskar: Army Paralympic Node, Pune.",
                    "President approved 78 gallantry awards ahead of Independence Day (including 9 Kirti Chakras and 19 Shaurya Chakras).",
                ),
            ),
            (
                "Independence Day extras",
                (
                    "Independence Day: 15 August. Prime Minister addresses the nation from the Red Fort.",
                    "National Sports Day in India: 29 August (Major Dhyan Chand’s birth anniversary).",
                ),
            ),
        ),
    ),
)

MONTH_BY_SLUG = {m.slug: m for m in MONTHS}

# Six full months for CGL (Feb–Jul). August is extra / current.
CORE_SLUGS = (
    "february-2026",
    "march-2026",
    "april-2026",
    "may-2026",
    "june-2026",
    "july-2026",
)


def core_months() -> list[CaMonth]:
    return [MONTH_BY_SLUG[s] for s in CORE_SLUGS]


def all_months() -> list[CaMonth]:
    return list(MONTHS)


def get_month(slug: str) -> CaMonth | None:
    return MONTH_BY_SLUG.get(slug)


def one_liners(month: CaMonth) -> list[str]:
    rows: list[str] = []
    for _title, facts in month.sections:
        rows.extend(facts)
    return rows
