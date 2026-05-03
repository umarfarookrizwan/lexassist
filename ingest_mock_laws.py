import os

data_dir = r"c:\Users\abdul\OneDrive\Documents\lexassist\backend\data"
os.makedirs(data_dir, exist_ok=True)

laws = {
    "IPC_Sec_302": "Indian Penal Code (IPC)\n\nSection 302: Punishment for murder.\n\nWhoever commits murder shall be punished with death, or imprisonment for life, and shall also be liable to fine. Murder is the intentional killing of another person with malice aforethought.",
    "IPC_Sec_420": "Indian Penal Code (IPC)\n\nSection 420: Cheating and dishonestly inducing delivery of property.\n\nWhoever cheats and thereby dishonestly induces the person deceived to deliver any property to any person, or to make, alter or destroy the whole or any part of a valuable security, or anything which is signed or sealed, and which is capable of being converted into a valuable security, shall be punished with imprisonment of either description for a term which may extend to seven years, and shall also be liable to fine.",
    "IPC_Sec_378": "Indian Penal Code (IPC)\n\nSection 378: Theft.\n\nWhoever, intending to take dishonestly any movable property out of the possession of any person without that person's consent, moves that property in order to such taking, is said to commit theft.",
    "CrPC_Sec_154": "Code of Criminal Procedure (CrPC)\n\nSection 154: Information in cognizable cases (FIR).\n\nEvery information relating to the commission of a cognizable offence, if given orally to an officer in charge of a police station, shall be reduced to writing by him or under his direction, and be read over to the informant; and every such information, whether given in writing or reduced to writing as aforesaid, shall be signed by the person giving it, and the substance thereof shall be entered in a book to be kept by such officer in such form as the State Government may prescribe in this behalf.",
    "CrPC_Sec_438": "Code of Criminal Procedure (CrPC)\n\nSection 438: Anticipatory Bail.\n\nDirection for grant of bail to person apprehending arrest. Where any person has reason to believe that he may be arrested on accusation of having committed a non-bailable offence, he may apply to the High Court or the Court of Session for a direction under this section that in the event of such arrest he shall be released on bail.",
    "Evidence_Act_Sec_60": "Indian Evidence Act\n\nSection 60: Oral evidence must be direct.\n\nOral evidence must, in all cases whatever, be direct; that is to say — if it refers to a fact which could be seen, it must be the evidence of a witness who says he saw it; if it refers to a fact which could be heard, it must be the evidence of a witness who says he heard it.",
}

for filename, content in laws.items():
    file_path = os.path.join(data_dir, f"{filename}.txt")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
        
print("Successfully injected dummy legal datasets into the FAISS memory vault!")
