"""Medical Justice department."""
from agents.base import COMMON_LIMITS, Department, EvidenceItem, Question

DEPARTMENT = Department(
    key="medical",
    name_en="Medical Justice and Doctor Accountability",
    name_bn="চিকিৎসা ন্যায়বিচার ও চিকিৎসকের জবাবদিহিতা",
    summary_en="Concerns about medical treatment, hospital complaints, patient rights and medical records.",
    summary_bn="চিকিৎসা সংক্রান্ত উদ্বেগ, হাসপাতালের বিরুদ্ধে অভিযোগ, রোগীর অধিকার এবং মেডিকেল রেকর্ড।",
    topics=[
        ('Medical negligence and malpractice complaints', 'চিকিৎসায় অবহেলা ও অসদাচরণের অভিযোগ'),
        ('Hospital negligence and patient rights', 'হাসপাতালের অবহেলা ও রোগীর অধিকার'),
        ('Misdiagnosis and inappropriate treatment allegations', 'ভুল রোগনির্ণয় ও অনুপযুক্ত চিকিৎসার অভিযোগ'),
        ('Medical records and evidence organisation', 'মেডিকেল রেকর্ড ও প্রমাণ গুছিয়ে রাখা'),
        ('Referrals to medical regulators, healthcare ombudsmen and disciplinary bodies', 'চিকিৎসা নিয়ন্ত্রক সংস্থা, স্বাস্থ্যসেবা ন্যায়পাল ও শৃঙ্খলা কর্তৃপক্ষে রেফারেল'),
        ('Complaints seeking investigation or professional sanctions - decided only by the regulator after due process', 'তদন্ত বা পেশাগত শাস্তি চেয়ে অভিযোগ - যথাযথ প্রক্রিয়ার পর সিদ্ধান্ত শুধু নিয়ন্ত্রক সংস্থার'),
    ],
    keywords_en=["hospital", "doctor", "nurse", "surgery", "operation", "medical", "clinic",
                 "misdiagnosis", "diagnosis", "treatment", "patient", "medication", "prescription",
                 "negligence", "malpractice", "nhs", "gp", "licence", "license", "medical records", "health"],
    keywords_bn=["হাসপাতাল", "ডাক্তার", "চিকিৎসা", "চিকিৎসক", "অপারেশন", "রোগী", "ক্লিনিক", "ওষুধ",
                 "নার্স", "ভুল চিকিৎসা", "মেডিকেল", "প্রেসক্রিপশন"],
    questions=[
        Question("when", "When did the treatment or incident happen?", "চিকিৎসা বা ঘটনাটি কবে ঘটেছিল?"),
        Question("provider", "Was it a public or private hospital/clinic? (Do not name individuals.)",
                 "এটি কি সরকারি না বেসরকারি হাসপাতাল/ক্লিনিক ছিল? (কোনো ব্যক্তির নাম লিখবেন না।)"),
        Question("harm", "What harm or outcome are you concerned about?", "কোন ক্ষতি বা ফলাফল নিয়ে আপনি উদ্বিগ্ন?"),
        Question("complained", "Have you already complained to the hospital? If so, what was the response?",
                 "আপনি কি ইতিমধ্যে হাসপাতালে অভিযোগ করেছেন? করলে, কী উত্তর পেয়েছেন?"),
        Question("records", "Do you have copies of your medical records?", "আপনার কাছে কি মেডিকেল রেকর্ডের কপি আছে?"),
    ],
    guidance={
        "general_information": [
            ("Patients can usually ask a hospital or clinic for copies of their medical records. "
             "Procedures and any fees depend on the country.",
             "রোগীরা সাধারণত হাসপাতাল বা ক্লিনিকের কাছ থেকে মেডিকেল রেকর্ডের কপি চাইতে পারেন। পদ্ধতি ও ফি দেশভেদে ভিন্ন।"),
            ("Many systems have a complaints stage at the hospital first, then an independent body "
             "(such as an ombudsman) and a separate professional regulator for doctors.",
             "অনেক ব্যবস্থায় প্রথমে হাসপাতালে অভিযোগ, তারপর স্বাধীন সংস্থা (যেমন ন্যায়পাল) এবং চিকিৎসকদের জন্য আলাদা পেশাগত নিয়ন্ত্রক সংস্থা থাকে।"),
            ("A complaint and a compensation claim are different processes. Compensation claims "
             "usually need professional legal advice and may have strict time limits.",
             "অভিযোগ এবং ক্ষতিপূরণ দাবি আলাদা প্রক্রিয়া। ক্ষতিপূরণ দাবিতে সাধারণত পেশাদার আইনি পরামর্শ লাগে এবং কঠোর সময়সীমা থাকতে পারে।"),
        ],
        "practical_steps": [
            ("Write down a timeline of appointments, treatment and symptoms while you remember them.",
             "মনে থাকতে থাকতে অ্যাপয়েন্টমেন্ট, চিকিৎসা ও উপসর্গের একটি সময়রেখা লিখে রাখুন।"),
            ("Request your medical records in writing and keep a copy of your request.",
             "লিখিতভাবে মেডিকেল রেকর্ড চান এবং অনুরোধের একটি কপি রাখুন।"),
            ("Keep receipts for treatment costs and any related expenses.",
             "চিকিৎসা খরচ ও সংশ্লিষ্ট ব্যয়ের রসিদ সংরক্ষণ করুন।"),
        ],
        "limits": [
            ("VERA never decides that a doctor is at fault or should lose their licence. Only the competent regulator "
             "or disciplinary authority can decide that, after due process.",
             "কোনো চিকিৎসক দোষী কিনা বা তাঁর লাইসেন্স বাতিল হওয়া উচিত কিনা, VERA তা কখনও নির্ধারণ করে না। যথাযথ "
             "প্রক্রিয়ার পর শুধু উপযুক্ত নিয়ন্ত্রক বা শৃঙ্খলা কর্তৃপক্ষ সে সিদ্ধান্ত নিতে পারে।"),
        ] + COMMON_LIMITS,
    },
    evidence=[
        EvidenceItem("med_records", "Medical records and test results", "মেডিকেল রেকর্ড ও পরীক্ষার ফলাফল"),
        EvidenceItem("prescriptions", "Prescriptions and discharge papers", "প্রেসক্রিপশন ও ছাড়পত্র"),
        EvidenceItem("receipts", "Bills and receipts", "বিল ও রসিদ"),
        EvidenceItem("timeline", "Written timeline of events", "ঘটনার লিখিত সময়রেখা"),
        EvidenceItem("complaint_letters", "Copies of complaint letters and replies", "অভিযোগপত্র ও উত্তরের কপি"),
        EvidenceItem("photos", "Photos of visible injury (if relevant)", "দৃশ্যমান আঘাতের ছবি (প্রযোজ্য হলে)"),
    ],
    referral_source_types=["regulator", "ombudsman", "legal_aid", "legislation"],
    professional_review_always=False,
    complexity_keywords=["death", "died", "disability", "permanent", "compensation", "মৃত্যু", "ক্ষতিপূরণ", "পঙ্গু"],
)
