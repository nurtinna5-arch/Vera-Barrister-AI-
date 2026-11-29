"""Human Rights and Illegal Arrest department."""
from agents.base import COMMON_LIMITS, Department, EvidenceItem, Question

DEPARTMENT = Department(
    key="human_rights",
    name_en="Human Rights and Illegal Arrest",
    name_bn="মানবাধিকার ও অবৈধ গ্রেপ্তার",
    summary_en="Arrest and detention concerns, access to a lawyer, police complaints and urgent escalation.",
    summary_bn="গ্রেপ্তার ও আটক সংক্রান্ত উদ্বেগ, আইনজীবীর সহায়তা পাওয়া, পুলিশের বিরুদ্ধে অভিযোগ এবং জরুরি পদক্ষেপ।",
    topics=[
        ('Alleged unlawful arrest and detention', 'অভিযুক্ত বেআইনি গ্রেপ্তার ও আটক'),
        ('Abuse of power', 'ক্ষমতার অপব্যবহার'),
        ('Police misconduct', 'পুলিশের অসদাচরণ'),
        ('Discrimination', 'বৈষম্য'),
        ('Violations of fundamental rights', 'মৌলিক অধিকার লঙ্ঘন'),
        ('Referrals to police oversight bodies, human rights commissions, ombudsmen and courts', 'পুলিশ তদারকি সংস্থা, মানবাধিকার কমিশন, ন্যায়পাল ও আদালতে রেফারেল'),
    ],
    keywords_en=["arrest", "arrested", "detained", "detention", "police", "custody", "bail", "warrant",
                 "human rights", "torture", "missing", "police station", "remand", "charged",
                 "police misconduct", "freedom of speech", "protest"],
    keywords_bn=["গ্রেপ্তার", "গ্রেফতার", "আটক", "পুলিশ", "থানা", "জামিন", "হেফাজত", "মানবাধিকার",
                 "রিমান্ড", "নিখোঁজ", "গুম", "ওয়ারেন্ট", "নির্যাতন করেছে পুলিশ"],
    questions=[
        Question("who", "Is the person arrested yourself or someone else (do not give names)?",
                 "গ্রেপ্তারকৃত ব্যক্তি কি আপনি নিজে নাকি অন্য কেউ (নাম দেবেন না)?"),
        Question("when_where", "When were they taken, and do you know where they are held?",
                 "কখন নিয়ে যাওয়া হয়েছে, এবং কোথায় রাখা হয়েছে জানেন কি?"),
        Question("reason", "Was a reason or warrant given?", "কোনো কারণ বা ওয়ারেন্ট দেখানো হয়েছিল কি?"),
        Question("lawyer", "Have they been able to speak to a lawyer?", "তারা কি কোনো আইনজীবীর সাথে কথা বলতে পেরেছেন?"),
        Question("court", "Have they been brought before a court?", "তাদের কি আদালতে হাজির করা হয়েছে?"),
    ],
    guidance={
        "general_information": [
            ("Many legal systems give an arrested person rights such as being told the reason for arrest "
             "and access to a lawyer. The details depend on the country.",
             "অনেক আইনি ব্যবস্থায় গ্রেপ্তারকৃত ব্যক্তির গ্রেপ্তারের কারণ জানা এবং আইনজীবীর সহায়তা পাওয়ার মতো অধিকার থাকে। বিস্তারিত দেশভেদে ভিন্ন।"),
            ("If someone is detained, contacting a criminal defence lawyer or official legal aid quickly is usually important.",
             "কাউকে আটক করা হলে দ্রুত একজন ফৌজদারি আইনজীবী বা সরকারি আইনি সহায়তার সাথে যোগাযোগ সাধারণত গুরুত্বপূর্ণ।"),
            ("Complaints about police conduct can usually be made to an independent body or a human rights commission.",
             "পুলিশের আচরণ নিয়ে অভিযোগ সাধারণত স্বাধীন সংস্থা বা মানবাধিকার কমিশনে করা যায়।"),
        ],
        "practical_steps": [
            ("Write down the time, place, officers' badge numbers or unit (if known) and any witnesses.",
             "সময়, স্থান, কর্মকর্তাদের ব্যাজ নম্বর বা ইউনিট (জানা থাকলে) এবং সাক্ষীদের তথ্য লিখে রাখুন।"),
            ("Contact a lawyer or legal aid service as soon as possible.", "যত দ্রুত সম্ভব আইনজীবী বা আইনি সহায়তা সংস্থার সাথে যোগাযোগ করুন।"),
            ("Keep copies of any documents given by the police or court.", "পুলিশ বা আদালতের দেওয়া সব কাগজের কপি রাখুন।"),
        ],
        "limits": COMMON_LIMITS,
    },
    evidence=[
        EvidenceItem("arrest_details", "Time, place and circumstances of arrest", "গ্রেপ্তারের সময়, স্থান ও পরিস্থিতি"),
        EvidenceItem("documents", "Warrant, charge sheet or police papers", "ওয়ারেন্ট, অভিযোগপত্র বা পুলিশের কাগজ"),
        EvidenceItem("witnesses", "Witness details (keep private)", "সাক্ষীর তথ্য (গোপন রাখুন)"),
        EvidenceItem("medical", "Medical evidence of injuries (if any)", "আঘাতের মেডিকেল প্রমাণ (যদি থাকে)"),
        EvidenceItem("court_dates", "Court case number and dates", "মামলার নম্বর ও তারিখ"),
    ],
    referral_source_types=["human_rights", "legal_aid", "regulator", "court"],
    professional_review_always=True,
)
