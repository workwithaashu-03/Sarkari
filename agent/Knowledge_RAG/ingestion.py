# agent/Knowledge_RAG/ingestion.py
# Knowledge ingestion and grounding retrieval for Gujarat General & Nursing Exams.

from __future__ import annotations

from typing import Any, Dict, List, Optional
from agent.Knowledge_RAG.qdrant_client import vector_store
from config.logger import logger

DEFAULT_GROUNDING_CORPUS: List[Dict[str, Any]] = [
    # ── General Gujarat Exams Grounding ─────────────────────────────────────────
    {
        "exam_id": "gpsc_class_1_2",
        "subject": "Gujarat History",
        "topic": "Solanki Dynasty",
        "language": "gu",
        "text": "સોલંકી વંશનો સ્થાપક મૂળરાજ પહેલો હતો (ઇ.સ. ૯૪૨). સિદ્ધરાજ જયસિંહના સમયમાં હેમચંદ્રાચાર્ય દ્વારા 'સિદ્ધહેમ શબ્દાનુશાસન' વ્યાકરણ ગ્રંથ રચાયો. કુમારપાળને 'ગુજરાતના અશોક' તરીકે ઓળખવામાં આવે છે. પાટણમાં રાણકી વાવ રાણી ઉદયમતિએ ભીમદેવ પહેલાની સ્મૃતિમાં બંધાવી હતી."
    },
    {
        "exam_id": "gpsc_class_1_2",
        "subject": "Cultural Heritage",
        "topic": "Architecture & Stepwells",
        "language": "gu",
        "text": "અડાલજની વાવ ગાંધીનગર નજીક આવેલી છે, જેનું નિર્માણ રાણી રૂડાબાઈએ વીરસિંહ વાઘેલાની સ્મૃતિમાં ઇ.સ. ૧૪૯૯ માં કરાવ્યું હતું. તેમાં પાંચ માળ છે અને તે જયા પ્રકારની વાવ છે. મોઢેરાનું સૂર્યમંદિર પુષ્પાવતી નદી કિનારે આવેલું છે, જે ભીમદેવ પહેલાએ ૧૦૨૬ માં બંધાવ્યું હતું."
    },
    {
        "exam_id": "gpssb_talati",
        "subject": "General Knowledge & Panchayati Raj",
        "topic": "Gujarat Panchayat Act",
        "language": "gu",
        "text": "ગુજરાતમાં ત્રિસ્તરીય પંચાયતી રાજની ભલામણ બળવંતરાય મહેતા સમિતિએ કરી હતી. ગુજરાત પંચાયત અધિનિયમ ૧૯૯૩ મુજબ ગ્રામ પંચાયતના વડા સરપંચ હોય છે અને વહીવટી વડા તલાટી કમ મંત્રી હોય છે. વર્ષમાં ઓછામાં ઓછી ચાર ગ્રામસભા યોજવી ફરજિયાત છે."
    },
    {
        "exam_id": "gsssb_cce_group_ab",
        "subject": "Gujarati Language",
        "topic": "Gujarati Grammar",
        "language": "gu",
        "text": "અલંકાર: ઉપમા (જેવા, સમો, જેવી), રૂપક (એકરૂપતા), ઉત્પ્રેક્ષા (જાણે, રખે, શકે), અનન્વય (ગાંધીજી એટલે ગાંધીજી). છંદ: શિખરિણી (ય મ ન સ ભ લ ગા - ૧૭ અક્ષર), પૃથ્વી (જ સ જ સ ય લ ગા - ૧૭ અક્ષર), મંદાક્રાંતા (મ ભ ન ત ત ગા ગા - ૧૭ અક્ષર)."
    },

    # ── Gujarat Nursing Grounding Corpus (Staff Nurse, FHW, AMC, GPSC Tutor) ──
    {
        "exam_id": "gsssb_staff_nurse",
        "subject": "Fundamentals of Nursing, Ethics & First Aid",
        "topic": "BMWM 2016 Guidelines",
        "language": "en",
        "text": "Biomedical Waste Management (BMWM 2016) Color Coding: Yellow Bin for anatomical waste, placenta, soiled dressings, expired drugs; Red Bin for contaminated plastics, IV bottles, catheters, gloves, tubings; White Puncture-Proof Container for sharps, needles, scalpels; Blue Bin for glassware, medicine vials, ampoules."
    },
    {
        "exam_id": "gsssb_staff_nurse",
        "subject": "Medical-Surgical Nursing & Critical Care",
        "topic": "Burns Management",
        "language": "en",
        "text": "Wallace Rule of Nines for Burns: Head & Neck = 9%, Each Upper Limb = 9% (18% total), Anterior Trunk = 18%, Posterior Trunk = 18%, Each Lower Limb = 18% (36% total), Perineum = 1%. Parkland Formula: 4 mL × Body Weight (kg) × % Total Body Surface Area Burned, where 50% is infused in first 8 hours, and 50% in next 16 hours."
    },
    {
        "exam_id": "gsssb_staff_nurse",
        "subject": "Obstetrics & Gynaecological Nursing (Midwifery)",
        "topic": "High Risk Pregnancy & Labor",
        "language": "en",
        "text": "Stages of Labor: Stage 1 = Cervical dilation (0 to 10 cm); Stage 2 = Full dilation to birth of baby; Stage 3 = Birth of baby to placenta expulsion; Stage 4 = Observation for 1-2 hours post-delivery (monitoring for Postpartum Hemorrhage). Drug of choice for Eclampsia is Magnesium Sulfate (MgSO4); antidote for MgSO4 toxicity is Calcium Gluconate (10%)."
    },
    {
        "exam_id": "gpssb_fhw_anm",
        "subject": "Gujarat State Flagship Health Welfare Schemes",
        "topic": "Gujarat Health Schemes Overview",
        "language": "gu",
        "text": "ગુજરાત સરકારની મુખ્ય આરોગ્ય યોજનાઓ:\n1. PMJAY-MA યોજના: વાર્ષિક કુટુંબ દીઠ ₹૧૦ લાખ સુધીની કેશલેસ સારવાર.\n2. ચિરંજીવી યોજના: BPL અને ગરીબ સગર્ભા મહિલાઓ માટે અધિકૃત ખાનગી હોસ્પિટલોમાં મફત સંસ્થાકીય સુવાવડ.\n3. બાલસખા યોજના: બીપીએલ નવજાત શિશુઓની ખાનગી બાળરોગ નિષ્ણાત પાસે મફત સઘન સારવાર.\n4. કસ્તૂરબા પોષણ સહાય યોજના (KPSY): સગર્ભા અને ધાત્રી માતાઓને ૩ હપ્તામાં ₹૬,૦૦૦ ની નાણાકીય પોષણ સહાય.\n5. TeCHO+ એપ્લિકેશન: ફિલ્ડ સ્ટાફ (FHW/ASHA) દ્વારા સગર્ભા, બાળકો અને રસીકરણના રિયલ-ટાઇમ ટ્રેકિંગ માટેનું ડિજિટલ પ્લેટફોર્મ (જેણે e-Mamta નું સ્થાન લીધું છે).\n6. મમતા દિવસ: દર બુધવારે/મહિને આંગણવાડી સ્તરે યોજાતો વિલેજ હેલ્થ એન્ડ ન્યુટ્રિશન ડે (VHND)."
    },
    {
        "exam_id": "gpssb_fhw_anm",
        "subject": "Child Health, Immunization (UIP) & Nutrition",
        "topic": "Universal Immunization Programme",
        "language": "gu",
        "text": "રાષ્ટ્રીય રસીકરણ સમયપત્રક (UIP Schedule):\n- જન્મ સમયે: BCG (ડાબા ખભા પર ID 0.05ml), OPV-0 (૨ ટીપાં), Hepatitis B-0 (IM 0.5ml).\n- ૬, ૧૦, ૧૪ અઠવાડિયે: Pentavalent (DPT+HepB+Hib), Rotavirus (RVV - ૫ ટીપાં), fIPV (Intradermal), PCV (Pneumococcal).\n- ૯ પૂરા મહિને: MR-1 (Measles-Rubella SC 0.5ml), PCV Booster, Vitamin A (૧ લાખ IU).\n- ૧૬-૨૪ મહિને: MR-2, DPT-1st Booster, OPV Booster, Vitamin A (૨ લાખ IU).\n- ૫-૬ વર્ષે: DPT-2nd Booster.\n- ૧૦ અને ૧૬ વર્ષે: TD (Tetanus-Diphtheria)."
    },
    {
        "exam_id": "amc_smc_staff_nurse",
        "subject": "Medical-Surgical & Critical Care Nursing",
        "topic": "Emergency Triage & CPR",
        "language": "en",
        "text": "Glasgow Coma Scale (GCS): Total Score ranges from 3 to 15 (Eye response 1-4, Verbal response 1-5, Motor response 1-6). Score <= 8 indicates severe brain injury/coma requiring intubation. Adult BLS/CPR Ratio: 30 compressions to 2 ventilations with depth 2-2.4 inches (5-6 cm) and rate 100-120 per minute."
    },
    {
        "exam_id": "gpsc_nursing_tutor",
        "subject": "Nursing Education, Curriculum & Bloom's Evaluation",
        "topic": "Bloom's Taxonomy & Clinical Evaluation",
        "language": "en",
        "text": "Bloom's Taxonomy Revised: 1. Remember, 2. Understand, 3. Apply, 4. Analyze, 5. Evaluate, 6. Create. In clinical nursing education, OSCE (Objective Structured Clinical Examination) and OSPE (Objective Structured Practical Examination) provide standardized evaluation of student psychomotor and communication skills across timed active clinical stations."
    }
]

# Pre-populate store
vector_store.add_documents(DEFAULT_GROUNDING_CORPUS)

async def retrieve_grounding_context(
    exam_id: str,
    subject: str,
    topic: str,
    language: str = "gu",
    top_k: int = 2
) -> str:
    """Retrieves grounding text to inject into the question generator prompt."""
    query = f"{subject} {topic}"
    docs = await vector_store.search(
        query=query,
        exam_id=exam_id,
        subject=subject,
        topic=topic,
        language=language,
        top_k=top_k
    )
    if not docs:
        return ""

    snippets = [d.get("text", "") for d in docs if d.get("text")]
    return "\n---\n".join(snippets)
