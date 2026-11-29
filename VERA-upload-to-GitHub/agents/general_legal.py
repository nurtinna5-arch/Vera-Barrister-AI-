"""General Legal Help department (also the fallback when no department is clear)."""
from agents.base import COMMON_LIMITS, Department, EvidenceItem, Question

DEPARTMENT = Department(
    key="general_legal",
    name_en="General Legal Assistance",
    name_bn="সাধারণ আইনি সহায়তা",
    summary_en="Contracts, consumer rights, employment information, legal aid and general legal procedures.",
    summary_bn="চুক্তি, ভোক্তা অধিকার, কর্মসংস্থান সংক্রান্ত তথ্য, আইনি সহায়তা এবং সাধারণ আইনি পদ্ধতি।",
    topics=[
        ('Consumer rights', 'ভোক্তা অধিকার'),
        ('Employment-related disputes', 'কর্মসংস্থান সংক্রান্ত বিরোধ'),
        ('Contract disputes', 'চুক্তি সংক্রান্ত বিরোধ'),
        ('Legal aid information', 'আইনি সহায়তার তথ্য'),
        ('Referrals to legal aid and qualified legal professionals', 'আইনি সহায়তা ও যোগ্য আইন পেশাজীবীর কাছে রেফারেল'),
    ],
    keywords_en=["employer", "job", "salary", "wages", "dismissed", "fired", "sacked", "consumer",
                 "refund", "faulty", "shop", "seller", "legal aid", "lawyer", "solicitor", "procedure",
                 "court fee", "workplace", "overtime", "product"],
    keywords_bn=["চাকরি", "বেতন", "মজুরি", "ছাঁটাই", "বরখাস্ত", "মালিক", "ভোক্তা", "দোকান", "পণ্য",
                 "আইনি সহায়তা", "উকিল", "আইনজীবী", "কর্মস্থল"],
    questions=[
        Question("issue_type", "Which best describes your issue: contract, consumer, employment, or other?",
                 "আপনার সমস্যাটি কোনটি: চুক্তি, ভোক্তা, কর্মসংস্থান, নাকি অন্য কিছু?"),
        Question("when", "When did the problem start?", "সমস্যাটি কবে শুরু হয়েছিল?"),
        Question("written", "Is there a written agreement, contract or receipt?", "কোনো লিখিত চুক্তি, কন্ট্রাক্ট বা রসিদ আছে কি?"),
        Question("tried", "What have you already tried to resolve it?", "সমাধানের জন্য আপনি ইতিমধ্যে কী চেষ্টা করেছেন?"),
        Question("outcome", "What outcome would you like?", "আপনি কী ফলাফল চান?"),
    ],
    guidance={
        "general_information": [
            ("Many disputes can be resolved by first raising the issue in writing with the other party.",
             "অনেক বিরোধ প্রথমে অপর পক্ষকে লিখিতভাবে জানিয়ে সমাধান করা যায়।"),
            ("Free or low-cost legal aid may be available depending on your country, income and type of case.",
             "দেশ, আয় ও মামলার ধরন অনুযায়ী বিনামূল্যে বা কম খরচে আইনি সহায়তা পাওয়া যেতে পারে।"),
            ("Courts and tribunals often have strict time limits for starting a claim.",
             "আদালত ও ট্রাইব্যুনালে দাবি দায়েরের জন্য প্রায়ই কঠোর সময়সীমা থাকে।"),
        ],
        "practical_steps": [
            ("Collect contracts, receipts, messages and payslips relating to the issue.",
             "সংশ্লিষ্ট চুক্তি, রসিদ, বার্তা ও বেতন স্লিপ সংগ্রহ করুন।"),
            ("Write a short, factual summary of what happened and when.", "কী ঘটেছে ও কবে, তার একটি সংক্ষিপ্ত তথ্যভিত্তিক বিবরণ লিখুন।"),
            ("Check whether you qualify for official legal aid.", "সরকারি আইনি সহায়তার যোগ্য কিনা যাচাই করুন।"),
        ],
        "limits": COMMON_LIMITS,
    },
    evidence=[
        EvidenceItem("contract", "Contract or written agreement", "চুক্তি বা লিখিত সমঝোতা"),
        EvidenceItem("receipts", "Receipts, invoices or payslips", "রসিদ, ইনভয়েস বা বেতন স্লিপ"),
        EvidenceItem("messages", "Letters, emails and messages", "চিঠি, ইমেইল ও বার্তা"),
        EvidenceItem("timeline", "Written timeline of events", "ঘটনার লিখিত সময়রেখা"),
        EvidenceItem("witnesses", "Details of possible witnesses (keep private)", "সম্ভাব্য সাক্ষীর তথ্য (গোপন রাখুন)"),
    ],
    referral_source_types=["legal_aid", "government", "legislation", "court"],
    complexity_keywords=["court", "tribunal", "lawsuit", "মামলা", "আদালত"],
)
