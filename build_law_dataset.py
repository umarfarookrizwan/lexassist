"""
LexAssist — Comprehensive Indian Law Dataset Builder
Scrapes IPC, CrPC, BNS, BNSS sections from IndianKanoon.org
and saves them as individual .txt files in backend/data/ for FAISS indexing.
"""

import requests
from bs4 import BeautifulSoup
import json
import os
import re
import time

DATA_DIR = os.path.join("backend", "data")
OUTPUT_JSON = os.path.join("extracted_datasets", "all_acts_comprehensive.json")
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs("extracted_datasets", exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# ============================================================
# KEY SECTIONS — IndianKanoon Document IDs
# These are the most commonly referenced sections by lawyers
# ============================================================

SECTIONS = [
    # ===== IPC (Indian Penal Code, 1860) =====
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "299", "title": "Culpable homicide", "doc_id": "1569253"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "300", "title": "Murder", "doc_id": "1560742"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "302", "title": "Punishment for murder", "doc_id": "1569253"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "304", "title": "Punishment for culpable homicide not amounting to murder", "doc_id": "999134"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "304A", "title": "Causing death by negligence", "doc_id": "1953907"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "304B", "title": "Dowry death", "doc_id": "653797"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "306", "title": "Abetment of suicide", "doc_id": "455468"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "307", "title": "Attempt to murder", "doc_id": "1290514"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "323", "title": "Punishment for voluntarily causing hurt", "doc_id": "1011035"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "324", "title": "Voluntarily causing hurt by dangerous weapons", "doc_id": "710282"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "326", "title": "Voluntarily causing grievous hurt by dangerous weapons", "doc_id": "1540172"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "354", "title": "Assault or criminal force to woman with intent to outrage her modesty", "doc_id": "203036"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "363", "title": "Punishment for kidnapping", "doc_id": "1439491"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "375", "title": "Rape", "doc_id": "1279403"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "376", "title": "Punishment for rape", "doc_id": "1973522"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "378", "title": "Theft", "doc_id": "1424039"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "379", "title": "Punishment for theft", "doc_id": "1727139"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "380", "title": "Theft in dwelling house", "doc_id": "1804726"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "384", "title": "Punishment for extortion", "doc_id": "1203202"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "390", "title": "Robbery", "doc_id": "1660860"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "392", "title": "Punishment for robbery", "doc_id": "1430700"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "395", "title": "Punishment for dacoity", "doc_id": "1541268"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "406", "title": "Punishment for criminal breach of trust", "doc_id": "1973522"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "415", "title": "Cheating", "doc_id": "1436241"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "420", "title": "Cheating and dishonestly inducing delivery of property", "doc_id": "1436241"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "441", "title": "Criminal trespass", "doc_id": "508894"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "447", "title": "Punishment for criminal trespass", "doc_id": "1157504"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "463", "title": "Forgery", "doc_id": "1433205"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "468", "title": "Forgery for purpose of cheating", "doc_id": "1144328"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "498A", "title": "Husband or relative of husband subjecting woman to cruelty", "doc_id": "538436"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "499", "title": "Defamation", "doc_id": "1496675"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "500", "title": "Punishment for defamation", "doc_id": "638827"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "506", "title": "Punishment for criminal intimidation", "doc_id": "1897847"},
    {"act": "Indian Penal Code, 1860", "short": "IPC", "sec": "509", "title": "Word, gesture or act intended to insult modesty of a woman", "doc_id": "1704234"},

    # ===== CrPC (Code of Criminal Procedure, 1973) =====
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "41", "title": "When police may arrest without warrant", "doc_id": "1056396"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "125", "title": "Order for maintenance of wives, children and parents", "doc_id": "1056396"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "144", "title": "Power to issue order in urgent cases of nuisance or apprehended danger", "doc_id": "1290514"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "154", "title": "Information in cognizable cases (FIR)", "doc_id": "1199182"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "155", "title": "Information as to non-cognizable cases", "doc_id": "1056396"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "161", "title": "Examination of witnesses by police", "doc_id": "1056396"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "164", "title": "Recording of confessions and statements", "doc_id": "1056396"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "167", "title": "Procedure when investigation cannot be completed in 24 hours", "doc_id": "1056396"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "173", "title": "Report of police officer on completion of investigation (Chargesheet)", "doc_id": "1056396"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "190", "title": "Cognizance of offences by Magistrates", "doc_id": "1056396"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "197", "title": "Prosecution of Judges and public servants", "doc_id": "1056396"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "200", "title": "Examination of complainant", "doc_id": "1056396"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "227", "title": "Discharge", "doc_id": "1056396"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "239", "title": "When accused shall be discharged", "doc_id": "1056396"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "311", "title": "Power to summon material witness or examine person present", "doc_id": "1056396"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "313", "title": "Power to examine the accused", "doc_id": "1056396"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "354", "title": "Language of judgments", "doc_id": "1056396"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "374", "title": "Appeals from convictions", "doc_id": "1056396"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "378", "title": "Appeal by State Government against acquittal", "doc_id": "1056396"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "397", "title": "Calling for records to exercise powers of revision", "doc_id": "1056396"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "436", "title": "In what cases bail to be taken", "doc_id": "445276"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "437", "title": "When bail may be granted in case of non-bailable offence", "doc_id": "1290514"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "438", "title": "Direction for grant of bail (Anticipatory Bail)", "doc_id": "1290514"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "439", "title": "Special powers of High Court or Court of Session regarding bail", "doc_id": "1290514"},
    {"act": "Code of Criminal Procedure, 1973", "short": "CrPC", "sec": "482", "title": "Saving of inherent powers of High Court", "doc_id": "1290514"},

    # ===== BNS (Bharatiya Nyaya Sanhita, 2023) =====
    {"act": "Bharatiya Nyaya Sanhita, 2023", "short": "BNS", "sec": "100", "title": "Culpable homicide", "text": "Whoever causes death by doing an act with the intention of causing death, or with the intention of causing such bodily injury as is likely to cause death, or with the knowledge that he is likely by such act to cause death, commits the offence of culpable homicide."},
    {"act": "Bharatiya Nyaya Sanhita, 2023", "short": "BNS", "sec": "101", "title": "Murder", "text": "Culpable homicide is murder, if the act by which the death is caused is done with the intention of causing death, or if the act is done with the intention of causing such bodily injury as the offender knows to be likely to cause the death of the person to whom the harm is caused, or if done with the intention of causing bodily injury to any person and the bodily injury intended to be inflicted is sufficient in the ordinary course of nature to cause death, or if the person committing the act knows that it is so imminently dangerous that it must, in all probability, cause death or such bodily injury as is likely to cause death, and commits such act without any excuse."},
    {"act": "Bharatiya Nyaya Sanhita, 2023", "short": "BNS", "sec": "103", "title": "Punishment for murder", "text": "Whoever commits murder shall be punished with death, or imprisonment for life, and shall also be liable to fine. (1) When murder is committed by a person under sentence of imprisonment for life, he may be punished with death or with imprisonment for life, which shall mean imprisonment for the remainder of that person's natural life."},
    {"act": "Bharatiya Nyaya Sanhita, 2023", "short": "BNS", "sec": "105", "title": "Punishment for culpable homicide not amounting to murder", "text": "Whoever commits culpable homicide not amounting to murder shall be punished with imprisonment for life, or imprisonment of either description for a term which may extend to ten years, and shall also be liable to fine."},
    {"act": "Bharatiya Nyaya Sanhita, 2023", "short": "BNS", "sec": "106", "title": "Causing death by negligence", "text": "(1) Whoever causes death of any person by doing any rash or negligent act not amounting to culpable homicide, shall be punished with imprisonment of either description for a term which may extend to five years, and shall also be liable to fine; and if such act is done by a registered medical practitioner while performing medical procedure, he shall be punished with imprisonment of either description for a term which may extend to two years, and shall also be liable to fine. (2) Whoever causes death of any person by rash and negligent driving of vehicle not amounting to culpable homicide, and escapes without reporting it to a police officer or a Magistrate soon after the incident, shall be punished with imprisonment of either description of a term which may extend to ten years, and shall also be liable to fine."},
    {"act": "Bharatiya Nyaya Sanhita, 2023", "short": "BNS", "sec": "108", "title": "Abetment of suicide", "text": "If any person commits suicide, whoever abets the commission of such suicide, shall be punished with imprisonment of either description for a term which may extend to ten years, and shall also be liable to fine."},
    {"act": "Bharatiya Nyaya Sanhita, 2023", "short": "BNS", "sec": "109", "title": "Attempt to murder", "text": "Whoever does any act with such intention or knowledge, and under such circumstances that, if he by that act caused death, he would be guilty of murder, shall be punished with imprisonment of either description for a term which may extend to ten years, and shall also be liable to fine; and if hurt is caused to any person by such act, the offender shall be liable either to imprisonment for life, or to such punishment as is hereinbefore mentioned."},
    {"act": "Bharatiya Nyaya Sanhita, 2023", "short": "BNS", "sec": "115", "title": "Voluntarily causing hurt", "text": "(1) Whoever does any act with the intention of thereby causing hurt to any person, or with the knowledge that he is likely thereby to cause hurt to any person, and does thereby cause hurt to any person, is said voluntarily to cause hurt. (2) Whoever, except in the case provided for by sub-section (3), voluntarily causes hurt, shall be punished with imprisonment of either description for a term which may extend to one year, or with fine which may extend to ten thousand rupees, or with both."},
    {"act": "Bharatiya Nyaya Sanhita, 2023", "short": "BNS", "sec": "117", "title": "Voluntarily causing grievous hurt", "text": "Whoever voluntarily causes hurt, if the hurt which he intends to cause or knows himself to be likely to cause is grievous hurt, and if the hurt which he causes is grievous hurt, is said voluntarily to cause grievous hurt. Whoever voluntarily causes grievous hurt shall be punished with imprisonment of either description for a term which may extend to seven years, and shall also be liable to fine."},
    {"act": "Bharatiya Nyaya Sanhita, 2023", "short": "BNS", "sec": "63", "title": "Rape", "text": "A man is said to commit rape if he penetrates his penis, to any extent, into the vagina, mouth, urethra or anus of a woman or makes her to do so with him or any other person; or inserts, to any extent, any object or a part of the body, not being the penis, into the vagina, the urethra or anus of a woman or makes her to do so with him or any other person; or manipulates any part of the body of a woman so as to cause penetration into the vagina, urethra, anus or any part of body of such woman or makes her to do so with him or any other person; or applies his mouth to the vagina, anus, urethra of a woman or makes her to do so with him or any other person, under the circumstances falling under any of the following seven descriptions."},
    {"act": "Bharatiya Nyaya Sanhita, 2023", "short": "BNS", "sec": "64", "title": "Punishment for rape", "text": "Whoever, except in the cases provided for in sub-section (2), commits rape, shall be punished with rigorous imprisonment of either description for a term which shall not be less than ten years, but which may extend to imprisonment for life and shall also be liable to fine."},
    {"act": "Bharatiya Nyaya Sanhita, 2023", "short": "BNS", "sec": "303", "title": "Theft", "text": "Whoever, intending to take dishonestly any movable property out of the possession of any person without that person's consent, moves that property in order to such taking, is said to commit theft."},
    {"act": "Bharatiya Nyaya Sanhita, 2023", "short": "BNS", "sec": "304", "title": "Punishment for theft", "text": "Whoever commits theft shall be punished with imprisonment of either description for a term which may extend to three years, or with fine, or with both."},
    {"act": "Bharatiya Nyaya Sanhita, 2023", "short": "BNS", "sec": "308", "title": "Extortion", "text": "Whoever intentionally puts any person in fear of any injury to that person, or to any other, and thereby dishonestly induces the person so put in fear to deliver to any person any property, or valuable security, or anything signed or sealed which may be converted into a valuable security, commits extortion."},
    {"act": "Bharatiya Nyaya Sanhita, 2023", "short": "BNS", "sec": "309", "title": "Robbery", "text": "In all robbery there is either theft or extortion. When theft is robbery: Theft is robbery if, in order to the committing of the theft, or in committing the theft, or in carrying away or attempting to carry away property obtained by the theft, the offender, for that end, voluntarily causes or attempts to cause to any person death or hurt or wrongful restraint, or fear of instant death or of instant hurt, or of instant wrongful restraint."},
    {"act": "Bharatiya Nyaya Sanhita, 2023", "short": "BNS", "sec": "316", "title": "Criminal breach of trust", "text": "Whoever, being in any manner entrusted with property, or with any dominion over property, dishonestly misappropriates or converts to his own use that property, or dishonestly uses or disposes of that property in violation of any direction of law prescribing the mode in which such trust is to be discharged, or of any legal contract, express or implied, which he has made touching the discharge of such trust, or wilfully suffers any other person so to do, commits criminal breach of trust."},
    {"act": "Bharatiya Nyaya Sanhita, 2023", "short": "BNS", "sec": "318", "title": "Cheating", "text": "Whoever, by deceiving any person, fraudulently or dishonestly induces the person so deceived to deliver any property to any person, or to consent that any person shall retain any property, or intentionally induces the person so deceived to do or omit to do anything which he would not do or omit if he were not so deceived, and which act or omission causes or is likely to cause damage or harm to that person in body, mind, reputation or property, is said to cheat."},
    {"act": "Bharatiya Nyaya Sanhita, 2023", "short": "BNS", "sec": "319", "title": "Cheating by personation", "text": "A person is said to cheat by personation if he cheats by pretending to be some other person, or by knowingly substituting one person for another, or representing that he or any other person is a person other than he or such other person really is. Whoever cheats by personation shall be punished with imprisonment of either description for a term which may extend to five years, or with fine, or with both."},
    {"act": "Bharatiya Nyaya Sanhita, 2023", "short": "BNS", "sec": "329", "title": "Criminal trespass", "text": "Whoever enters into or upon property in the possession of another with intent to commit an offence or to intimidate, insult or annoy any person in possession of such property, or having lawfully entered into or upon such property, unlawfully remains there with intent thereby to intimidate, insult or annoy any such person, or with intent to commit an offence, is said to commit criminal trespass."},
    {"act": "Bharatiya Nyaya Sanhita, 2023", "short": "BNS", "sec": "336", "title": "Forgery", "text": "Whoever makes any false documents or false electronic record or part of a document or electronic record, with intent to cause damage or injury, to the public or to any person, or to support any claim or title, or to cause any person to part with property, or to enter into any express or implied contract, or with intent to commit fraud or that fraud may be committed, commits forgery."},
    {"act": "Bharatiya Nyaya Sanhita, 2023", "short": "BNS", "sec": "85", "title": "Husband or relative of husband subjecting woman to cruelty", "text": "Whoever, being the husband or the relative of the husband of a woman, subjects such woman to cruelty shall be punished with imprisonment for a term which may extend to three years and shall also be liable to fine. For the purposes of this section, cruelty means any wilful conduct which is of such a nature as is likely to drive the woman to commit suicide or to cause grave injury or danger to life, limb or health (whether mental or physical) of the woman; or harassment of the woman where such harassment is with a view to coercing her or any person related to her to meet any unlawful demand for any property or valuable security or is on account of failure by her or any person related to her to meet such demand."},

    # ===== BNSS (Bharatiya Nagarik Suraksha Sanhita, 2023) =====
    {"act": "Bharatiya Nagarik Suraksha Sanhita, 2023", "short": "BNSS", "sec": "35", "title": "When police may arrest without warrant", "text": "(1) Any police officer may without an order from a Magistrate and without a warrant, arrest any person who has been concerned in any cognizable offence, or against whom a reasonable complaint has been made, or credible information has been received, or a reasonable suspicion exists, of his having been so concerned. (2) Subject to the provisions of section 37, no person concerned in a non-cognizable offence shall be arrested except under a warrant or order of a Magistrate."},
    {"act": "Bharatiya Nagarik Suraksha Sanhita, 2023", "short": "BNSS", "sec": "144", "title": "Order for maintenance of wives, children and parents", "text": "If any person having sufficient means neglects or refuses to maintain his wife, unable to maintain herself, or his legitimate or illegitimate minor child, whether married or not, unable to maintain itself, or his legitimate or illegitimate child (not being a married daughter) who has attained majority, where such child is, by reason of any physical or mental abnormality or injury unable to maintain itself, or his father or mother, unable to maintain himself or herself, a Magistrate of the first class may, upon proof of such neglect or refusal, order such person to make a monthly allowance for the maintenance of his wife or such child, father or mother."},
    {"act": "Bharatiya Nagarik Suraksha Sanhita, 2023", "short": "BNSS", "sec": "163", "title": "Power to issue order in urgent cases of nuisance or apprehended danger", "text": "In cases where a District Magistrate, or a Sub-divisional Magistrate, or any other Executive Magistrate specially empowered by the State in this behalf considers that there is sufficient ground for proceeding and that immediate prevention or speedy remedy is desirable, such Magistrate may by a written order stating the material facts of the case, direct any person to abstain from a certain act or to take certain order with certain property in his possession or under his management, if such direction is, in the opinion of such Magistrate, likely to prevent, or tends to prevent, obstruction, annoyance or injury to any person lawfully employed."},
    {"act": "Bharatiya Nagarik Suraksha Sanhita, 2023", "short": "BNSS", "sec": "173", "title": "Information in cognizable cases (FIR - Zero FIR)", "text": "(1) Every information relating to the commission of a cognizable offence, if given orally to an officer in charge of a police station, shall be reduced to writing by him or under his direction, and be read over to the informant; and every such information, whether given in writing or reduced to writing aforesaid, shall be signed by the person giving it, and the substance thereof shall be entered in a book to be kept by such officer in such form as the State Government may prescribe in this behalf. (2) A copy of the information as recorded under sub-section (1) shall be given forthwith, free of cost, to the informant. (3) Any person aggrieved by a refusal on the part of an officer in charge of a police station to record the information referred to in sub-section (1) may send the substance of such information, in writing and by post, to the Superintendent of Police concerned. (4) Information can be given at any police station irrespective of the area of jurisdiction of such police station (Zero FIR) and such FIR shall be transferred to the police station having jurisdiction to investigate."},
    {"act": "Bharatiya Nagarik Suraksha Sanhita, 2023", "short": "BNSS", "sec": "176", "title": "Examination of witnesses by police", "text": "Any police officer making an investigation under this Chapter, or any police officer not below such rank as the State Government may, by general or special order, prescribe in this behalf, acting on the requisition of such officer, may examine orally any person supposed to be acquainted with the facts and circumstances of the case."},
    {"act": "Bharatiya Nagarik Suraksha Sanhita, 2023", "short": "BNSS", "sec": "187", "title": "Report of police officer on completion of investigation (Chargesheet)", "text": "Every investigation shall be completed without unnecessary delay and a report under this section shall be forwarded to the Magistrate within ninety days from the date of recording of information under section 173 in cases triable by the Magistrate and within one hundred and twenty days in cases triable by the Court of Session."},
    {"act": "Bharatiya Nagarik Suraksha Sanhita, 2023", "short": "BNSS", "sec": "479", "title": "In what cases bail to be taken", "text": "When any person other than a person accused of a non-bailable offence is arrested or detained without warrant by an officer in charge of a police station, or appears or is brought before a Court, and is prepared at any time while in the custody of such officer or at any stage of the proceeding before such Court to give bail, such person shall be released on bail."},
    {"act": "Bharatiya Nagarik Suraksha Sanhita, 2023", "short": "BNSS", "sec": "480", "title": "When bail may be granted in case of non-bailable offence", "text": "When any person accused of, or suspected of, the commission of any non-bailable offence is arrested or detained without warrant by an officer in charge of a police station or appears or is brought before a Court other than the High Court or Court of Session, he may be released on bail. The Court shall consider whether there are reasonable grounds for believing that the accused has been guilty of an offence punishable with death or imprisonment for life; the nature and gravity of the accusation; the severity of the punishment; and whether there is danger of the accused absconding or tampering with witnesses."},
    {"act": "Bharatiya Nagarik Suraksha Sanhita, 2023", "short": "BNSS", "sec": "482", "title": "Direction for grant of bail (Anticipatory Bail)", "text": "When any person has reason to believe that he may be arrested on an accusation of having committed a non-bailable offence, he may apply to the High Court or the Court of Session for a direction under this section; and that Court may, if it thinks fit, direct that in the event of such arrest, he shall be released on bail."},
    {"act": "Bharatiya Nagarik Suraksha Sanhita, 2023", "short": "BNSS", "sec": "528", "title": "Saving of inherent powers of High Court", "text": "Nothing in this Sanhita shall be deemed to limit or affect the inherent powers of the High Court to make such orders as may be necessary to give effect to any order under this Sanhita, or to prevent abuse of the process of any Court or otherwise to secure the ends of justice."},
]


def scrape_from_indiankanoon(doc_id, section_info):
    """Try to scrape section text from IndianKanoon.org."""
    url = f"https://indiankanoon.org/doc/{doc_id}/"
    try:
        r = requests.get(url, headers=HEADERS, timeout=10)
        if r.status_code != 200:
            return None
        
        soup = BeautifulSoup(r.text, "html.parser")
        
        # Try multiple content selectors
        for selector in [".judgments", ".doc_content", "#doc_content", "article"]:
            el = soup.select_one(selector)
            if el and len(el.get_text(strip=True)) > 50:
                text = el.get_text(separator="\n", strip=True)
                # Clean up
                text = re.sub(r'\n{3,}', '\n\n', text)
                return text[:3000]  # Cap at 3000 chars per section
        
        return None
    except Exception as e:
        print(f"    ⚠️ IndianKanoon fetch failed: {e}")
        return None


def main():
    print("🚀 LexAssist Comprehensive Law Dataset Builder")
    print(f"📋 Building {len(SECTIONS)} sections across IPC, CrPC, BNS, BNSS\n")
    
    all_data = []
    created_count = 0
    
    for i, sec in enumerate(SECTIONS):
        act_short = sec["short"]
        sec_num = sec["sec"]
        title = sec["title"]
        filename = f"{act_short}_Sec_{sec_num}.txt"
        filepath = os.path.join(DATA_DIR, filename)
        
        # Skip if already exists
        if os.path.exists(filepath):
            print(f"  ⏭️  [{i+1}/{len(SECTIONS)}] Already exists: {filename}")
            continue
        
        # Get section text
        text = sec.get("text", "")
        
        # If no embedded text, try IndianKanoon
        if not text and sec.get("doc_id"):
            print(f"  🌐 [{i+1}/{len(SECTIONS)}] Fetching from IndianKanoon: {act_short} Section {sec_num}...")
            text = scrape_from_indiankanoon(sec["doc_id"], sec)
            time.sleep(1)  # Be polite
        
        if not text or len(text) < 20:
            print(f"  ⚠️  [{i+1}/{len(SECTIONS)}] No content for {act_short} Sec {sec_num}, skipping")
            continue
        
        # Build file content
        file_content = f"""{sec['act']}
Section {sec_num} — {title}

{text}
"""
        
        # Save .txt file
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(file_content)
        
        print(f"  ✅ [{i+1}/{len(SECTIONS)}] Created: {filename} ({len(text)} chars)")
        created_count += 1
        
        all_data.append({
            "act": sec["act"],
            "act_short": act_short,
            "section_number": sec_num,
            "section_title": title,
            "section_text": text
        })
    
    # Save combined JSON
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(all_data, f, indent=2, ensure_ascii=False)
    
    print(f"\n{'='*60}")
    print(f"🎉 DATASET BUILD COMPLETE!")
    print(f"📊 Created {created_count} new .txt files in {DATA_DIR}/")
    for act in ["IPC", "CrPC", "BNS", "BNSS"]:
        count = len([s for s in all_data if s['act_short'] == act])
        print(f"   {act}: {count} sections")
    print(f"💾 Combined JSON: {OUTPUT_JSON}")
    print(f"\n👉 Next: Run 'cd backend && python build_index.py' to rebuild FAISS indexes")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
