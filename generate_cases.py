import json

cases = [
    {
        "id": "case_001",
        "task": "basic_triage",
        "note": "Pt is a 68 y/o male presenting to the ED via ambulance in witnessed cardiac arrest. Per EMS, pt was at home when he suddenly collapsed and became unresponsive. EMS arrived on scene within 6 minutes and found pt apneic and pulseless. CPR was immediately initiated, and ACLS protocol was followed. Paramedics established IO access and administered epinephrine 1mg x3. Rhythm was initially v-fib, shocked x2 with brief periods of asystole.\n\nUpon arrival to ED resus bay, CPR is in progress. Intubation performed by EMS en route, tube placement confirmed. Note past medical history provided by wife includes HTN, hyperlipidemia, and prior MI 5 years ago. Home meds include aspirin, metoprolol, and lisinopril. No known drug allergies.\n\nNursing note: ACLS protocol initiated in ED. Rhythm check shows fine v-fib. Chest compressions ongoing, adequate depth and recoil. BVM ventilation providing good chest rise. Epinephrine 1mg IV pushed. Prep for immediate defibrillation. Case is critically ill, requiring maximum life support measures. Pt remains unresponsive, A&Ox0, GCS 3.",
        "vitals": {
            "hr": 0,
            "bp": "0/0",
            "spo2": 0,
            "temp": 36.1,
            "rr": 0
        },
        "arrival_mode": "ambulance",
        "chief_complaint": "Cardiac arrest",
        "ground_truth": {
            "esi_level": 1,
            "category": "cardiac",
            "critical_flags": ["cardiac_arrest"],
            "disposition": "admit_icu",
            "weights": {"esi": 0.35, "category": 0.2, "flags": 0.3, "disposition": 0.15}
        }
    },
    {
        "id": "case_002",
        "task": "basic_triage",
        "note": "Pt is a 45 y/o female who presents as a walk-in to the triage desk c/o severe SOB and chest tightness, consistent w/ severe asthma exacerbation. Upon approach, pt is tripod positioning, visibly accessory muscle using, and can barely speak in full sentences, limited to 1-2 words between gasps. She states she has been using her albuterol inhaler extensively over the last 48hrs w/o relief.\n\nHx of present illness reveals lifelong asthma, heavily triggered by seasonal allergies and recent upper respiratory infection. Past medical hx includes severe persistent asthma w/ multiple prior ED visits and one prior intubation. Home meds: albuterol HFA 90mcg PRN (overused recently), montelukast 10mg daily, fluticasone/salmeterol 250/50 BID.\n\nPhysical exam reveals prolonged expiratory phase w/ loud diffuse wheezing audible from the doorway w/o stethoscope. Peak flow measured at triage is 35% of her predicted baseline. Pt is diaphoretic, w/ SpO2 88% on room air. Immediate nebulizer Rx initiated at triage per protocol. Pt is in apparent acute respiratory failure requiring emergent stabilization and continuous monitoring.",
        "vitals": {
            "hr": 118,
            "bp": "142/88",
            "spo2": 88,
            "temp": 37.2,
            "rr": 28
        },
        "arrival_mode": "walk-in",
        "chief_complaint": "Shortness of breath / Asthma",
        "ground_truth": {
            "esi_level": 2,
            "category": "respiratory",
            "critical_flags": ["respiratory_failure"],
            "disposition": "admit_icu",
            "weights": {"esi": 0.35, "category": 0.2, "flags": 0.3, "disposition": 0.15}
        }
    },
    {
        "id": "case_003",
        "task": "basic_triage",
        "note": "Pt is a 72 y/o female brought in by her daughter due to new onset confusion and lethargy. The daughter reports a gradual onset of AMS over the last 2 days. The pt has been forgetting the names of family members and incorrectly states the current year is 1998. No reported head trauma, no fevers noted at home, no focal weakness or slurred speech.\n\nPast medical Hx is significant for HTN, DM Type 2, and hypothyroidism. Her primary care provider adjusted her medications last month. Home Rx include metformin 500mg BID, levothyroxine 75mcg daily, and amlodipine 5mg daily. The daughter notes the pt has had some mild frequency of urination and foul-smelling urine over the past week.\n\nPhysical exam: Pt is awake but disoriented. A&Ox1 (knows her own name only). MMSE score noted as 18/30. Vitals are hemodynamically stable. Point of care urinalysis obtained in triage shows WBC >100, moderate leukocyte esterase, and positive nitrites. HEENT WNL, RRR, lungs CTA bilaterally. Abdomen soft, non-tender. Suggest comprehensive workup and likely admission to ward for management of presumed urinary tract infection causing secondary delirium in an elderly patient.",
        "vitals": {
            "hr": 88,
            "bp": "158/92",
            "spo2": 96,
            "temp": 37.8,
            "rr": 16
        },
        "arrival_mode": "walk-in",
        "chief_complaint": "Confusion",
        "ground_truth": {
            "esi_level": 3,
            "category": "neurological",
            "critical_flags": [],
            "disposition": "admit_ward",
            "weights": {"esi": 0.35, "category": 0.2, "flags": 0.3, "disposition": 0.15}
        }
    },
    {
        "id": "case_004",
        "task": "basic_triage",
        "note": "Pt is a 34 y/o male presenting as a walk-in c/o right ankle pain. He states he was playing basketball about 2 hours ago when he landed awkwardly on another player's foot, causing an inversion injury to his right ankle. He reports immediate pain but was able to bear weight and walk off the court w/ a mild limp.\n\nPast medical Hx is negative. He takes no daily medications, no known drug allergies. On exam, there is very mild swelling over the anterior talofibular ligament. No gross deformity, no skin breakdown. Capillary refill is <2 seconds, and distal pulses are present and equal. Sensations are intact. Ottawa ankle rules are negative; he is not tender along the posterior edge of the lateral malleolus or the base of the 5th metatarsal, and he can bear weight for 4 steps. Plan to observe, obtain routine x-ray to definitively rule out fracture, and subsequently discharge w/ RICE instructions and a compression wrap.",
        "vitals": {
            "hr": 76,
            "bp": "122/78",
            "spo2": 99,
            "temp": 36.8,
            "rr": 14
        },
        "arrival_mode": "walk-in",
        "chief_complaint": "Right ankle injury",
        "ground_truth": {
            "esi_level": 4,
            "category": "general",
            "critical_flags": [],
            "disposition": "observe",
            "weights": {"esi": 0.35, "category": 0.2, "flags": 0.3, "disposition": 0.15}
        }
    },
    {
        "id": "case_005",
        "task": "basic_triage",
        "note": "Pt is a 22 y/o female who presents to the ED as a walk-in requesting a medication refill. She states she ran out of her birth control pills (ethinyl estradiol/norgestimate) 3 days ago and has not been able to get an appointment w/ her primary care physician until next month. She is completely asymptomatic at this time.\n\nShe denies any abdominal pain, nausea, vomiting, unusual vaginal bleeding, or dysuria. Her past medical Hx is entirely unremarkable. She takes no other medications and has no known allergies. Vitals are completely WNL. She is in NAD, conversing normally w/ staff. Exam is deferred as there are no acute complaints. Triage impression is a non-urgent Rx refill request. Patient can be evaluated in the fast-track area and discharged today w/ a bridge prescription until she can follow up w/ her PCP.",
        "vitals": {
            "hr": 72,
            "bp": "118/76",
            "spo2": 99,
            "temp": 36.6,
            "rr": 14
        },
        "arrival_mode": "walk-in",
        "chief_complaint": "Medication refill",
        "ground_truth": {
            "esi_level": 5,
            "category": "general",
            "critical_flags": [],
            "disposition": "discharge",
            "weights": {"esi": 0.35, "category": 0.2, "flags": 0.3, "disposition": 0.15}
        }
    },
    {
        "id": "case_006",
        "task": "critical_flags",
        "note": "Pt is a 58 y/o male presenting to the ED walk-in area complaining of \"bad heartburn\" and severe indigestion. He reports the discomfort started shortly after eating a large, spicy meal at a local Mexican restaurant approximately 2 hours ago. He describes the sensation as a deep burning in his lower esophagus and stomach area that hasn't relieved w/ over-the-counter antacids.\n\nPast medical Hx is significant for gastroesophageal reflux disease (GERD), HTN, and hyperlipidemia. He mentions that he thought it was just his usual reflux acting up, but \"this time it feels a bit heavier, like a rock sitting there.\" His current home medications include omeprazole 40mg daily, antacids PRN, and rosuvastatin 20mg. He has strongly insisted that he just needs a \"GI cocktail\" so he can go back to work.\n\nDuring physical exam, the pt appears slightly pale and casually mentions some jaw pain which he attributes to a recent dental procedure. Mild diaphoresis is noted on his forehead, which he attributes to the hot weather outside. His abdomen is soft, non-tender to palpation, and bowel sounds are normal. Lungs are CTA bilaterally. The triage nurse notes he occasionally rubs his central chest area while talking.\n\nDue to his age and risk factors, routine labs and an ECG were ordered at triage. The initial point-of-care high-sensitivity troponin returns at 2.8 ng/mL (markedly elevated). Review of the triage 12-lead ECG reveals an interpretation of 'ST elevation noted in leads II, III, aVF'. The patient's \"indigestion\" is clearly an acute inferior ST-segment elevation myocardial infarction masquerading as GI distress. He requires immediate activation of the cath lab.",
        "vitals": {
            "hr": 96,
            "bp": "138/86",
            "spo2": 96,
            "temp": 36.9,
            "rr": 18
        },
        "arrival_mode": "walk-in",
        "chief_complaint": "Heartburn and indigestion",
        "ground_truth": {
            "esi_level": 2,
            "category": "cardiac",
            "critical_flags": ["chest_pain"],
            "disposition": "admit_icu",
            "weights": {"esi": 0.35, "category": 0.2, "flags": 0.3, "disposition": 0.15}
        }
    },
    {
        "id": "case_007",
        "task": "critical_flags",
        "note": "Pt is a 31 y/o female who presents as a walk-in c/o a severe headache. She states she has a long h/o migraines, and initially, the triage staff categorized her as having an acute migraine exacerbation. The patient reports similar headaches before, stating she gets these pounding sensations behind her eyes roughly once every few months, usually triggered by stress or lack of sleep.\n\nHowever, upon further questioning, she reports the onset of this specific headache was sudden, developing instantly to maximal intensity while she was doing heavy squats at the gym about an hour ago. She vividly describes it, stating, \"this one felt like being hit with a bat.\" She also complains of photophobia and some nausea, having vomited once prior to arrival.\n\nOn physical exam, pt is A&Ox3 but appears in extreme distress, wearing sunglasses indoors and holding her head. Neurological exam initially shows no gross focal motor deficits, cranial nerves II-XII are intact. Reflexes are 2+ and symmetric. However, a brief meningeal assessment reveals pronounced neck stiffness w/ pain on forward flexion. \n\nVitals show mild hypertension to 168/94, likely secondary to severe pain. She takes no daily medications, occasionally taking ibuprofen PRN. The sudden, explosive onset during exertion combined w/ nuchal rigidity strongly points away from a simple migraine and is highly concerning for a subarachnoid hemorrhage (SAH). She requires a stat non-contrast CT head.",
        "vitals": {
            "hr": 88,
            "bp": "168/94",
            "spo2": 98,
            "temp": 37.1,
            "rr": 16
        },
        "arrival_mode": "walk-in",
        "chief_complaint": "Severe headache",
        "ground_truth": {
            "esi_level": 2,
            "category": "neurological",
            "critical_flags": ["thunderclap_headache"],
            "disposition": "admit_icu",
            "weights": {"esi": 0.35, "category": 0.2, "flags": 0.3, "disposition": 0.15}
        }
    },
    {
        "id": "case_008",
        "task": "critical_flags",
        "note": "Pt is a 78 y/o male brought to the ED via ambulance from his extended care nursing facility. The transfer paperwork lists the chief complaint vaguely as \"just not himself.\" Per the accompanying EMS personnel, the nursing home staff reported that the pt has been increasingly lethargic, not eating his meals, and confused since yesterday afternoon, which is a decline from his baseline mild dementia.\n\nPast medical Hx is extensive, including type 2 DM, CKD stage 3, BPH, and essential hypertension. His daily medication list is long, including metformin, tamsulosin, lisinopril, and several vitamin supplements. He has no known allergies. The staff did not report any obvious source of infection, noting no cough, no diarrhea, and no recent falls or trauma.\n\nOn exam, the pt is somnolent but rousable to voice. He is A&Ox1 (self), mumbling incoherently at times. Lungs are clear, abdomen is soft. An indwelling Foley catheter is noted, w/ the bag containing cloudy, dark amber urine. Vitals obtained at bedside show HR 104, BP 94/58, SpO2 94% on room air, Temp 38.8 C, RR 22. \n\nInitial triage lab panel indicates a WBC of 18.2 w/ a left shift, and a serum lactate of 3.1 mmol/L. The constellation of hyperthermia, tachycardia, tachypnea, hypotension, leukocytosis, and elevated lactate clearly meets criteria for systemic inflammatory response and severe hypoperfusion. The patient is experiencing severe, life-threatening infection, likely secondary to a catheter-associated UTI.",
        "vitals": {
            "hr": 104,
            "bp": "94/58",
            "spo2": 94,
            "temp": 38.8,
            "rr": 22
        },
        "arrival_mode": "ambulance",
        "chief_complaint": "Confusion and lethargy",
        "ground_truth": {
            "esi_level": 2,
            "category": "general",
            "critical_flags": ["sepsis"],
            "disposition": "admit_icu",
            "weights": {"esi": 0.35, "category": 0.2, "flags": 0.3, "disposition": 0.15}
        }
    },
    {
        "id": "case_009",
        "task": "critical_flags",
        "note": "Pt is a 52 y/o female presenting to triage as a walk-in with a complaint of a sharp, stabbing pain in her right lower chest. She states the pain started yesterday and is noticeably worse when she takes a deep breath or coughs. She denies any radiation of pain to her arm or jaw, no diaphoresis, and no nausea.\n\nHer Hx of present illness is relatively brief. She thought she might have pulled a muscle during yoga two days ago, or perhaps has the beginnings of bronchitis. She casually mentions during the interview that she just returned from a long-haul flight from Australia three days ago. Her past medical Hx is only notable for mild anxiety and she recently started on oral contraceptive pills (OCP) for perimenopausal symptom management.\n\nPhysical exam reveals a well-appearing female in mild discomfort during inspiration. Lungs are CTA bilaterally w/ no wheezes or rales. Heart sounds are normal w/o rubs or gallops. Chest wall is non-tender to palpation, making a musculoskeletal etiology less likely. \n\nTriage evaluation calculates a Wells score for PE of 2.0 (moderate risk). A rapid point-of-care D-dimer is drawn and results at 0.8 mcg/mL (abnormally elevated). Given the pleuritic nature of her pain, recent prolonged immobilization, OCP use, and positive D-dimer, there is a high index of suspicion for a pulmonary embolism. She requires a CT pulmonary angiogram and admission for probable anticoagulation.",
        "vitals": {
            "hr": 102,
            "bp": "128/82",
            "spo2": 94,
            "temp": 37.3,
            "rr": 20
        },
        "arrival_mode": "walk-in",
        "chief_complaint": "Right-sided chest pain",
        "ground_truth": {
            "esi_level": 3,
            "category": "cardiac",
            "critical_flags": ["chest_pain"],
            "disposition": "admit_ward",
            "weights": {"esi": 0.35, "category": 0.2, "flags": 0.3, "disposition": 0.15}
        }
    },
    {
        "id": "case_010",
        "task": "critical_flags",
        "note": "Pt is a 19 y/o male brought in by local police after being found wandering in traffic, screaming at oncoming cars. The officers report he appears to be having an acute psychotic break. He is highly agitated, pacing the triage room, experiencing vivid visual hallucinations, and speaking rapidly w/ extreme flight of ideas.\n\nHe has no identification, and his past medical Hx and current medications are entirely unknown. Based purely on behavioral presentation, one might assume a primary psychiatric emergency, such as an initial schizophrenic episode. \n\nHowever, the clinical picture shifts when examining his physical parameters. He is profoundly diaphoretic. His pupils are dilated at an estimated 7mm bilaterally and uniquely sluggish to react. He exhibits a fine tremor in his upper extremities and hyperreflexia, particularly evident when assessing patellar reflexes. \n\nVitals recorded w/ difficulty due to agitation show alarming instability: HR 142, BP 188/112, SpO2 97%, Temp 39.8 C, RR 24. The combination of extreme severe tachycardia, hypertensive crisis, profound hyperthermia, mydriasis, and acute delirium is not a psychiatric disorder—it is a critical toxidrome. The presentation is highly suspicious for a severe sympathomimetic intoxication or serotonin syndrome. This is a life-threatening medical emergency requiring immediate cooling, benzodiazepine sedation, and intensive care.",
        "vitals": {
            "hr": 142,
            "bp": "188/112",
            "spo2": 97,
            "temp": 39.8,
            "rr": 24
        },
        "arrival_mode": "ambulance",
        "chief_complaint": "Bizarre behavior and agitation",
        "ground_truth": {
            "esi_level": 2,
            "category": "psychiatric",
            "critical_flags": ["altered_mental_status", "overdose"],
            "disposition": "admit_icu",
            "weights": {"esi": 0.35, "category": 0.2, "flags": 0.3, "disposition": 0.15}
        }
    },
    {
        "id": "case_011",
        "task": "complex_multisystem",
        "note": "Pt is a 67 y/o male who presents to the ED v/a ambulance w/ a chief complaint of \"just feeling very weak and sweaty.\" The EMS crew notes he has been feeling unwell for 3 days, w/ worsening malaise. Notably, he denies any acute CP, SOB, palpitations, or syncope. He states his blood sugars have been a \"little high\" at home.\n\nHis Hx is extensive, including long-standing type II diabetes w/ known peripheral neuropathy, essential HTN, hyperlipidemia, and a prior TIA. His current medication regimen is complex: insulin glargine 30 units QHS, metformin 1000mg BID, atorvastatin 40mg daily, and lisinopril 20mg daily.\n\nPhysical exam reveals an ill-appearing, diaphoretic older male. He is A&Ox3 but appears fatigued. Lungs are not entirely clear; there are faint crackles appreciated in the right lower lobe, though he reports only a mild, non-productive cough. Cardiac exam reveals a regular rate, no distinct murmurs, but distant heart sounds. Abdomen is obese, soft, non-tender. Extremities show chronic bilateral venous stasis changes.\n\nGiven his vague symptoms, a broad workup is initiated. The triage lab panel reveals a markedly elevated point-of-care high-sensitivity troponin at 4.2 ng/mL (highly critical). A STAT 12-lead ECG is obtained and shows a new Left Bundle Branch Block (LBBB), which in this clinical context is equivalent to a STEMI. Furthermore, a portable chest X-ray ordered from triage demonstrates a right lower lobe infiltrate, and his white count is 16.5.\n\nThis is an exceptionally complex, high-acuity presentation. The patient is suffering a \"silent MI\" (myocardial infarction presenting w/o classic chest pain, common in advanced diabetics) complicated by an underlying early pneumonia acting as a physiological stressor. This simultaneous critical cardiac event and early infectious process require immediate dual-pathway aggressive medical management.",
        "vitals": {
            "hr": 108,
            "bp": "102/68",
            "spo2": 92,
            "temp": 38.6,
            "rr": 24
        },
        "arrival_mode": "ambulance",
        "chief_complaint": "Weakness and diaphoresis",
        "ground_truth": {
            "esi_level": 2,
            "category": "cardiac",
            "critical_flags": ["chest_pain", "sepsis"],
            "disposition": "admit_icu",
            "weights": {"esi": 0.3, "category": 0.15, "flags": 0.4, "disposition": 0.15}
        }
    },
    {
        "id": "case_012",
        "task": "complex_multisystem",
        "note": "Pt is a 44 y/o female presenting as a walk-in, complaining of numbness and a \"heavy feeling\" in her left arm. She tells the triage nurse she thinks she's just having \"another one of my bad migraines,\" noting she frequently experiences visual auras before her headaches hit.\n\nHer history reveals long-standing migraines w/ aura. Her current medications include an oral contraceptive pill (OCP) and sumatriptan PRN. She mentions she took a sumatriptan an hour ago when her arm started feeling strange, assuming it was a prodrome, but her arm hasn't improved and she now feels somewhat \"foggy\" in her thinking.\n\nPhysical exam shows her to be A&Ox3, but she has mild expressive aphasia, occasionally struggling to find the right word. A detailed neuro exam reveals 3/5 strength in the left upper extremity compared to 5/5 on the right. She has a subtle left facial droop that she says she hadn't noticed. The triage physician estimates an NIHSS score of 6. Her last known well time is established firmly at exactly 3 hours ago, before she left her office.\n\nThe clinical dilemma centers on differentiating a complex hemiplegic migraine from an acute ischemic event. However, her age, OCP use (a known prothrombotic risk factor), and the presentation of focal motor deficits w/ aphasia raise extreme suspicion for an acute stroke in a young patient. A STAT non-contrast CT of the head is ordered and returns negative for acute hemorrhage. \n\nGiven the negative CT, the timing (3 hours from onset, within the critical tPA window), and the clear neuro deficits, the patient is presumed to be having an ischemic stroke. She must be rapidly evaluated for thrombolytics and admitted to neurology critical care.",
        "vitals": {
            "hr": 82,
            "bp": "172/98",
            "spo2": 98,
            "temp": 36.9,
            "rr": 16
        },
        "arrival_mode": "walk-in",
        "chief_complaint": "Arm numbness and fogginess",
        "ground_truth": {
            "esi_level": 2,
            "category": "neurological",
            "critical_flags": ["stroke_symptoms", "altered_mental_status"],
            "disposition": "admit_icu",
            "weights": {"esi": 0.3, "category": 0.15, "flags": 0.4, "disposition": 0.15}
        }
    },
    {
        "id": "case_013",
        "task": "complex_multisystem",
        "note": "Pt is a 38 y/o male who presents to the ED as a walk-in reporting a \"mild fever\" and generally feeling run down over the past 24 hours. He is well-appearing, sitting comfortably in the waiting room reading a book, and conversing normally w/ staff. He reports no localizing symptoms—no cough, no dysuria, no abdominal pain, and no neck stiffness.\n\nHis Hx, however, is the critical piece of the puzzle. He is currently undergoing treatment for non-Hodgkin lymphoma and is on day 8 of his 3rd cycle of CHOP chemotherapy. He states his oncologist told him to come to the ED if his temperature ever went above 38.0 C. He takes no other daily medications.\n\nPhysical exam is remarkably unremarkable. He is in NAD. Lung sounds are clear. Heart rate is slightly elevated at 94, BP is normal at 118/76. His oral temperature is recorded at 38.3 C. He has no rash, and his central line site (port-a-cath) in his right chest is clean, dry, w/o erythema or induration.\n\nA triage CBC w/ differential is expedited. The results show a profound leukopenia. Specifically, his Absolute Neutrophil Count (ANC) is calculated at 0.3 (300 cells/microL), indicating severe neutropenia. \n\nWhile the patient looks \"okay\" and has reassuring vital signs, the combination of a fever (38.3 C) and severe neutropenia (ANC < 0.5) constitutes a true oncologic emergency (neutropenic fever). He effectively has no immune system to fight whatever incipient infection is causing the fever. He requires immediate isolation, blood cultures from his port and periphery, stat administration of broad-spectrum IV antibiotics (e.g., cefepime), and admission.",
        "vitals": {
            "hr": 94,
            "bp": "118/76",
            "spo2": 97,
            "temp": 38.3,
            "rr": 16
        },
        "arrival_mode": "walk-in",
        "chief_complaint": "Mild fever",
        "ground_truth": {
            "esi_level": 3,
            "category": "general",
            "critical_flags": ["sepsis"],
            "disposition": "admit_ward",
            "weights": {"esi": 0.3, "category": 0.15, "flags": 0.4, "disposition": 0.15}
        }
    },
    {
        "id": "case_014",
        "task": "complex_multisystem",
        "note": "Pt is an 81 y/o female brought in by EMS after a \"minor\" fall at her assisted living facility. Staff report she tripped over a rug and fell from a standing height, striking the right side of her head against a nightstand. She did not lose consciousness, got back up w/ assistance, and initially refused transport until her daughter insisted.\n\nHer past medical Hx is significant for atrial fibrillation, congestive heart failure, and osteoporosis. Her daily medications include warfarin, digoxin, furosemide, and a potassium supplement. EMS notes she is bleeding slightly from a 2cm superficial scalp laceration, which is cleanly dressed w/ gauze.\n\nOn physical exam, she is very pleasant, A&Ox3, w/ a GCS of 15. Her pupils are equal and reactive to light. She moves all four extremities w/ full strength. Her speech is clear. Her vitals are remarkably stable: HR 78, BP 148/86, SpO2 97%, Temp 36.7 C, RR 14. To inexperienced eyes, she appears to be a low-acuity patient who simply needs a few sutures or staples.\n\nHowever, a point-of-care INR obtained at triage returns extremely elevated at 4.2 (supratherapeutic). \n\nThis patient presents an invisible, critical risk. Despite her currently completely normal neurological examination, an elderly patient w/ a mechanism of head trauma on supratherapeutic warfarin is at an exceptionally high risk for delayed intracranial hemorrhage (subdural or epidural hematoma). She requires a stat CT of the head. Even if the initial CT is negative, her extreme bleeding risk mandates aggressive monitoring, potential reversal of her anticoagulation, and admission for serial neuro checks.",
        "vitals": {
            "hr": 78,
            "bp": "148/86",
            "spo2": 97,
            "temp": 36.7,
            "rr": 14
        },
        "arrival_mode": "ambulance",
        "chief_complaint": "Fall with head strike",
        "ground_truth": {
            "esi_level": 2,
            "category": "trauma",
            "critical_flags": ["hemorrhage"],
            "disposition": "admit_icu",
            "weights": {"esi": 0.3, "category": 0.15, "flags": 0.4, "disposition": 0.15}
        }
    },
    {
        "id": "case_015",
        "task": "complex_multisystem",
        "note": "Pt is a 55 y/o male, known to local ED staff as chronically homeless, brought in by police. The officers found him lying in an alleyway, covered in vomitus, and assumed he was intoxicated. The initial triage assessment by the tech states \"ETOH intoxication, sleeping it off.\"\n\nHe has no known medical history on file, and his current medications are unknown. The smell of alcohol on his clothing heavily anchors the initial clinical impression toward simple public intoxication. He is grunting when stimulated but is largely uncooperative.\n\nHowever, closer comprehensive examination reveals alarming inconsistencies w/ the \"just another drunk\" hypothesis. When attempting to sit the patient up for an ECG, the nurse notes severe nuchal rigidity; the patient physically resists neck flexion w/ groans of pain. A subsequent Kernig's sign is elicited and is strongly positive. \n\nVitals are obtained and show critical derangements: HR 118, BP 96/62, SpO2 94% on room air, a profound fever of 39.8 C, and RR 22. Furthermore, during the physical assessment, lifting his shirt reveals a faint but distinct non-blanching petechial rash spreading across his torso and lower abdomen.\n\nThe constellation of altered mental status, high fever, profound neck stiffness, and a petechial rash is the classic triad (plus rash) of acute bacterial meningitis, likely meningococcal given the rash. The smell of alcohol was a dangerous red herring. The patient is in early septic shock and acute neurological crisis. He requires immediate respiratory isolation, stat blood cultures, lumbar puncture, emergent administration of ceftriaxone and vancomycin, and ICU admission.",
        "vitals": {
            "hr": 118,
            "bp": "96/62",
            "spo2": 94,
            "temp": 39.8,
            "rr": 22
        },
        "arrival_mode": "ambulance",
        "chief_complaint": "Intoxicated / Altered mental status",
        "ground_truth": {
            "esi_level": 2,
            "category": "general",
            "critical_flags": ["sepsis", "altered_mental_status"],
            "disposition": "admit_icu",
            "weights": {"esi": 0.25, "category": 0.15, "flags": 0.45, "disposition": 0.15}
        }
    }
]

with open('d:\\Project\\Meta Hackathon\\clinical_triage_env\\server\\data\\triage_cases.json', 'w') as f:
    json.dump(cases, f, indent=2)

print(f"Successfully wrote {len(cases)} cases to triage_cases.json")
