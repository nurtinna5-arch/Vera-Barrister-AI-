"""Women Protection department."""
from agents.base import COMMON_LIMITS, Department, EvidenceItem, Question

DEPARTMENT = Department(
    key="women_protection",
    name_en="Women's Protection and Justice",
    name_bn="নারী সুরক্ষা ও ন্যায়বিচার",
    summary_en="Domestic abuse support, harassment, discrimination, safeguarding and protective remedies.",
    summary_bn="পারিবারিক নির্যাতনে সহায়তা, হয়রানি, বৈষম্য, সুরক্ষা এবং প্রতিরক্ষামূলক আইনি প্রতিকার।",
    topics=[
        ('Domestic violence and abuse', 'পারিবারিক সহিংসতা ও নির্যাতন'),
        ('Harassment and discrimination', 'হয়রানি ও বৈষম্য'),
        ('Sexual violence support and reporting routes', 'যৌন সহিংসতায় সহায়তা ও অভিযোগের পথ'),
        ('Workplace exploitation', 'কর্মক্ষেত্রে শোষণ'),
        ("Women's legal rights and protection orders", 'নারীর আইনি অধিকার ও সুরক্ষা আদেশ'),
        ('Referrals to police, protection services, commissions and equality bodies', 'পুলিশ, সুরক্ষা সেবা, কমিশন ও সমতা সংস্থায় রেফারেল'),
    ],
    keywords_en=["domestic abuse", "domestic violence", "husband", "abusive", "harassment", "harass",
                 "stalking", "dowry", "sexual", "assault", "discrimination", "forced marriage",
                 "protection order", "restraining order", "safeguarding", "wife", "in-laws", "rape"],
    keywords_bn=["স্বামী", "নির্যাতন", "যৌতুক", "হয়রানি", "শ্বশুরবাড়ি", "মারধর", "ধর্ষণ", "যৌন",
                 "বাল্যবিবাহ", "জোরপূর্বক বিয়ে", "বৈষম্য", "তালাক", "ইভটিজিং"],
    questions=[
        Question("safe_now", "Are you safe right now?", "আপনি কি এই মুহূর্তে নিরাপদ?"),
        Question("children", "Are any children affected or at risk?", "কোনো শিশু কি ক্ষতিগ্রস্ত বা ঝুঁকিতে আছে?"),
        Question("type", "What kind of harm is happening (physical, verbal, financial, online, other)?",
                 "কী ধরনের ক্ষতি হচ্ছে (শারীরিক, মৌখিক, আর্থিক, অনলাইন, অন্যান্য)?"),
        Question("reported", "Have you told the police or a support service?", "আপনি কি পুলিশ বা কোনো সহায়তা সংস্থাকে জানিয়েছেন?"),
        Question("safe_contact", "Is it safe for you to receive messages or letters?", "আপনার কাছে বার্তা বা চিঠি পাঠানো কি নিরাপদ?"),
    ],
    guidance={
        "general_information": [
            ("Abuse can be physical, emotional, sexual, financial or online. You do not have to face it alone.",
             "নির্যাতন শারীরিক, মানসিক, যৌন, আর্থিক বা অনলাইন হতে পারে। আপনাকে একা মোকাবিলা করতে হবে না।"),
            ("Many legal systems provide protection or restraining orders. A lawyer or support service can explain options.",
             "অনেক আইনি ব্যবস্থায় সুরক্ষা আদেশ বা নিষেধাজ্ঞা আদেশের সুযোগ আছে। আইনজীবী বা সহায়তা সংস্থা বিকল্পগুলো ব্যাখ্যা করতে পারে।"),
            ("If you are in immediate danger, contact emergency services first.",
             "তাৎক্ষণিক বিপদে থাকলে প্রথমে জরুরি সেবায় যোগাযোগ করুন।"),
        ],
        "practical_steps": [
            ("Think about a safety plan: a safe place to go, important documents, and a trusted contact.",
             "একটি নিরাপত্তা পরিকল্পনা ভাবুন: যাওয়ার নিরাপদ জায়গা, জরুরি কাগজপত্র এবং একজন বিশ্বস্ত মানুষ।"),
            ("Keep evidence somewhere the other person cannot access.", "প্রমাণ এমন জায়গায় রাখুন যেখানে অপর ব্যক্তি পৌঁছাতে পারে না।"),
            ("Use a safe device. You can clear this session from Privacy and Settings.",
             "নিরাপদ ডিভাইস ব্যবহার করুন। গোপনীয়তা ও সেটিংস থেকে এই সেশন মুছে ফেলতে পারেন।"),
        ],
        "limits": COMMON_LIMITS,
    },
    evidence=[
        EvidenceItem("medical", "Medical reports of injuries", "আঘাতের মেডিকেল রিপোর্ট"),
        EvidenceItem("photos", "Photos of injuries or damage (stored safely)", "আঘাত বা ক্ষতির ছবি (নিরাপদে সংরক্ষিত)"),
        EvidenceItem("messages", "Threatening messages or call logs", "হুমকিমূলক বার্তা বা কল লগ"),
        EvidenceItem("diary", "Dated diary of incidents", "ঘটনার তারিখভিত্তিক ডায়েরি"),
        EvidenceItem("police", "Police reports or GD numbers", "পুলিশ রিপোর্ট বা জিডি নম্বর"),
        EvidenceItem("documents", "ID, marriage and children's documents (keep safe)", "পরিচয়পত্র, বিয়ে ও সন্তানের কাগজপত্র (নিরাপদে রাখুন)"),
    ],
    referral_source_types=["government", "legal_aid", "human_rights", "legislation"],
    professional_review_always=True,
)
