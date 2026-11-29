"""Housing Justice department."""
from agents.base import COMMON_LIMITS, Department, EvidenceItem, Question

DEPARTMENT = Department(
    key="housing",
    name_en="Housing Justice",
    name_bn="আবাসন ন্যায়বিচার",
    summary_en="Eviction concerns, landlord and tenant disputes, disrepair, deposits and housing complaints.",
    summary_bn="উচ্ছেদ, বাড়িওয়ালা-ভাড়াটিয়া বিরোধ, বাড়ির মেরামত, জামানত এবং আবাসন অভিযোগ।",
    topics=[
        ('Unlawful eviction', 'বেআইনি উচ্ছেদ'),
        ('Unsafe accommodation', 'অনিরাপদ বাসস্থান'),
        ('Landlord misconduct', 'বাড়িওয়ালার অসদাচরণ'),
        ('Housing discrimination', 'আবাসনে বৈষম্য'),
        ('Deposit and tenancy disputes', 'জামানত ও ভাড়া সংক্রান্ত বিরোধ'),
        ('Referrals to housing regulators, local authorities, ombudsmen and tribunals', 'আবাসন নিয়ন্ত্রক, স্থানীয় কর্তৃপক্ষ, ন্যায়পাল ও ট্রাইব্যুনালে রেফারেল'),
    ],
    keywords_en=["landlord", "tenant", "rent", "evict", "eviction", "evicted", "deposit", "flat",
                 "apartment", "tenancy", "lease", "repairs", "disrepair", "damp", "mould", "mold",
                 "housing", "council housing", "locked out", "notice to quit"],
    keywords_bn=["বাড়িওয়ালা", "ভাড়াটিয়া", "ভাড়া", "উচ্ছেদ", "বাসা", "ফ্ল্যাট", "অগ্রিম", "জামানত",
                 "মেরামত", "বাড়ি থেকে বের", "তালা দিয়ে"],
    questions=[
        Question("tenancy", "Do you have a written tenancy agreement?", "আপনার কি লিখিত ভাড়া চুক্তি আছে?"),
        Question("notice", "Have you received any notice to leave? If so, when and in what form?",
                 "আপনি কি বাড়ি ছাড়ার কোনো নোটিশ পেয়েছেন? পেলে, কবে ও কীভাবে?"),
        Question("locked_out", "Have you been locked out or had belongings removed?",
                 "আপনাকে কি তালা দিয়ে বের করে দেওয়া হয়েছে বা জিনিসপত্র সরানো হয়েছে?"),
        Question("issue", "Is the issue about eviction, repairs, deposit, rent or something else?",
                 "সমস্যাটি উচ্ছেদ, মেরামত, জামানত, ভাড়া নাকি অন্য কিছু নিয়ে?"),
        Question("rent_status", "Are you up to date with rent payments?", "আপনার ভাড়া পরিশোধ কি হালনাগাদ আছে?"),
    ],
    guidance={
        "general_information": [
            ("In many places a landlord must follow a legal process to end a tenancy; forcing a tenant "
             "out without that process may be unlawful.",
             "অনেক জায়গায় ভাড়া শেষ করতে বাড়িওয়ালাকে আইনি প্রক্রিয়া মানতে হয়; সেই প্রক্রিয়া ছাড়া ভাড়াটিয়াকে জোর করে বের করা বেআইনি হতে পারে।"),
            ("Deposit and repair rules depend heavily on the country and the type of tenancy.",
             "জামানত ও মেরামতের নিয়ম দেশ ও ভাড়ার ধরনের ওপর অনেকটা নির্ভর করে।"),
            ("Local authorities, housing ombudsman services or legal aid bodies may help with complaints.",
             "স্থানীয় কর্তৃপক্ষ, আবাসন ন্যায়পাল বা আইনি সহায়তা সংস্থা অভিযোগে সাহায্য করতে পারে।"),
        ],
        "practical_steps": [
            ("Keep your tenancy agreement, rent receipts and all messages with the landlord.",
             "ভাড়া চুক্তি, ভাড়ার রসিদ ও বাড়িওয়ালার সাথে সব বার্তা সংরক্ষণ করুন।"),
            ("Photograph disrepair with dates.", "মেরামত-প্রয়োজনীয় অংশের তারিখসহ ছবি তুলুন।"),
            ("If you are being removed today, seek urgent help from the police or an emergency legal advice line.",
             "আজই বের করে দেওয়া হলে পুলিশ বা জরুরি আইনি পরামর্শ সেবার সাহায্য নিন।"),
        ],
        "limits": COMMON_LIMITS,
    },
    evidence=[
        EvidenceItem("tenancy", "Tenancy agreement", "ভাড়া চুক্তি"),
        EvidenceItem("rent_receipts", "Rent receipts or bank transfers", "ভাড়ার রসিদ বা ব্যাংক ট্রান্সফার"),
        EvidenceItem("notices", "Any notices received", "প্রাপ্ত সকল নোটিশ"),
        EvidenceItem("photos", "Dated photos of disrepair", "মেরামত-প্রয়োজনীয় অংশের তারিখযুক্ত ছবি"),
        EvidenceItem("messages", "Messages with landlord or agent", "বাড়িওয়ালা বা এজেন্টের সাথে বার্তা"),
        EvidenceItem("deposit", "Deposit payment proof", "জামানত পরিশোধের প্রমাণ"),
    ],
    referral_source_types=["ombudsman", "legal_aid", "government", "legislation"],
    complexity_keywords=["court", "possession order", "bailiff", "মামলা", "আদালত"],
)
