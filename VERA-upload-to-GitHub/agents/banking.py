"""Banking and Financial Justice department."""
from agents.base import COMMON_LIMITS, Department, EvidenceItem, Question

DEPARTMENT = Department(
    key="banking",
    name_en="Financial and Banking Justice",
    name_bn="আর্থিক ও ব্যাংকিং ন্যায়বিচার",
    summary_en="Banking disputes, financial fraud, unfair charges, loans and consumer financial complaints.",
    summary_bn="ব্যাংক বিরোধ, আর্থিক প্রতারণা, অন্যায্য চার্জ, ঋণ এবং আর্থিক ভোক্তা অভিযোগ।",
    topics=[
        ('Unfair banking practices', 'অন্যায্য ব্যাংকিং চর্চা'),
        ('Unlawful or unfair loan refusal concerns', 'বেআইনি বা অন্যায্যভাবে ঋণ প্রত্যাখ্যানের উদ্বেগ'),
        ('Financial misconduct and fraud complaints', 'আর্থিক অসদাচরণ ও প্রতারণার অভিযোগ'),
        ('Consumer financial protection', 'আর্থিক ভোক্তা সুরক্ষা'),
        ('Banking discrimination allegations', 'ব্যাংকিংয়ে বৈষম্যের অভিযোগ'),
        ('Referrals to financial regulators, ombudsmen and dispute resolution bodies', 'আর্থিক নিয়ন্ত্রক, ন্যায়পাল ও বিরোধ নিষ্পত্তি সংস্থায় রেফারেল'),
    ],
    keywords_en=["bank", "loan", "credit card", "debit card", "fraud", "scam", "charges", "fee",
                 "interest", "mortgage", "account", "transfer", "atm", "mobile banking", "bkash",
                 "nagad", "debt", "insurance", "loan refused", "refused a loan", "refused my loan", "banking discrimination", "unauthorised transaction", "unauthorized transaction"],
    keywords_bn=["ব্যাংক", "ঋণ", "লোন", "প্রতারণা", "টাকা কেটে", "চার্জ", "সুদ", "একাউন্ট", "অ্যাকাউন্ট",
                 "বিকাশ", "নগদ", "মোবাইল ব্যাংকিং", "কার্ড", "কিস্তি", "বীমা", "ঋণ দেয়নি", "ঋণ প্রত্যাখ্যান"],
    questions=[
        Question("institution_type", "What type of institution is involved (bank, mobile money, lender, insurer)?",
                 "কোন ধরনের প্রতিষ্ঠান জড়িত (ব্যাংক, মোবাইল মানি, ঋণদাতা, বীমা)?"),
        Question("when", "When did the transaction or problem happen?", "লেনদেন বা সমস্যাটি কবে ঘটেছিল?"),
        Question("amount", "Approximately how much money is involved?", "আনুমানিক কত টাকা জড়িত?"),
        Question("reported", "Have you reported it to the institution? Do you have a complaint reference?",
                 "আপনি কি প্রতিষ্ঠানে জানিয়েছেন? কোনো অভিযোগ নম্বর আছে?"),
        Question("fraud", "Do you think this is fraud or a scam (someone tricked you or used your account)?",
                 "আপনার কি মনে হয় এটি প্রতারণা (কেউ আপনাকে ঠকিয়েছে বা আপনার অ্যাকাউন্ট ব্যবহার করেছে)?"),
    ],
    guidance={
        "general_information": [
            ("If you suspect fraud, contacting your bank or provider quickly is usually important, "
             "so the account can be secured.",
             "প্রতারণার সন্দেহ হলে দ্রুত ব্যাংক বা প্রদানকারীকে জানানো সাধারণত গুরুত্বপূর্ণ, যাতে অ্যাকাউন্ট সুরক্ষিত করা যায়।"),
            ("Most financial institutions have an internal complaints process. If it does not resolve "
             "the issue, an external body (a central bank complaints unit or a financial ombudsman) may help.",
             "বেশিরভাগ আর্থিক প্রতিষ্ঠানের অভ্যন্তরীণ অভিযোগ প্রক্রিয়া থাকে। সমাধান না হলে বাইরের সংস্থা (কেন্দ্রীয় ব্যাংকের অভিযোগ ইউনিট বা আর্থিক ন্যায়পাল) সাহায্য করতে পারে।"),
            ("Never share PINs, passwords or one-time codes with anyone, including people claiming to be from your bank.",
             "পিন, পাসওয়ার্ড বা ওটিপি কাউকে দেবেন না, এমনকি যারা নিজেদের ব্যাংকের লোক বলে দাবি করে তাদেরও না।"),
        ],
        "practical_steps": [
            ("Keep statements, receipts, messages and screenshots of the transaction.",
             "লেনদেনের স্টেটমেন্ট, রসিদ, বার্তা ও স্ক্রিনশট সংরক্ষণ করুন।"),
            ("Make your complaint in writing and note the date and reference number.",
             "লিখিতভাবে অভিযোগ করুন এবং তারিখ ও রেফারেন্স নম্বর লিখে রাখুন।"),
            ("For fraud, consider also reporting to the police.", "প্রতারণার ক্ষেত্রে পুলিশেও জানানোর কথা ভাবুন।"),
        ],
        "limits": COMMON_LIMITS,
    },
    evidence=[
        EvidenceItem("statements", "Bank or account statements", "ব্যাংক বা অ্যাকাউন্ট স্টেটমেন্ট"),
        EvidenceItem("agreement", "Loan or account agreement / terms", "ঋণ বা অ্যাকাউন্ট চুক্তি / শর্তাবলি"),
        EvidenceItem("messages", "SMS, emails or app messages", "এসএমএস, ইমেইল বা অ্যাপ বার্তা"),
        EvidenceItem("complaint_ref", "Complaint reference number", "অভিযোগ রেফারেন্স নম্বর"),
        EvidenceItem("screenshots", "Screenshots of transactions", "লেনদেনের স্ক্রিনশট"),
        EvidenceItem("police_report", "Police report (for fraud)", "পুলিশ রিপোর্ট (প্রতারণার ক্ষেত্রে)"),
    ],
    referral_source_types=["regulator", "ombudsman", "legal_aid", "legislation"],
    complexity_keywords=["court", "lawsuit", "mortgage", "repossession", "মামলা", "নিলাম"],
)
