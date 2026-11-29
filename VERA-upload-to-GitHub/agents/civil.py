"""Civil Justice department."""
from agents.base import COMMON_LIMITS, Department, EvidenceItem, Question

DEPARTMENT = Department(
    key="civil",
    name_en="Civil Justice",
    name_bn="দেওয়ানি ন্যায়বিচার",
    summary_en="Compensation, property disputes, contract claims, civil procedure and evidence organisation.",
    summary_bn="ক্ষতিপূরণ, সম্পত্তি বিরোধ, চুক্তিভিত্তিক দাবি, দেওয়ানি পদ্ধতি এবং প্রমাণ সংগঠন।",
    topics=[
        ('Civil disputes', 'দেওয়ানি বিরোধ'),
        ('Contractual disputes', 'চুক্তি সংক্রান্ত বিরোধ'),
        ('Compensation and property claims', 'ক্ষতিপূরণ ও সম্পত্তি সংক্রান্ত দাবি'),
        ('Court and tribunal procedure guidance', 'আদালত ও ট্রাইব্যুনালের পদ্ধতি সংক্রান্ত নির্দেশনা'),
        ('Legal document preparation', 'আইনি নথি প্রস্তুত'),
        ('Evidence organisation', 'প্রমাণ গুছিয়ে রাখা'),
    ],
    keywords_en=["compensation", "property", "land", "boundary", "inheritance", "will", "damages",
                 "civil claim", "small claim", "sue", "lawsuit", "neighbour", "neighbor", "title deed",
                 "breach of contract", "injury", "accident"],
    keywords_bn=["জমি", "সম্পত্তি", "দলিল", "ক্ষতিপূরণ", "উত্তরাধিকার", "ওয়ারিশ", "সীমানা", "দখল",
                 "মামলা", "প্রতিবেশী", "দুর্ঘটনা", "খতিয়ান", "নামজারি"],
    questions=[
        Question("claim_type", "Is this about property/land, compensation, a contract or something else?",
                 "এটি কি জমি/সম্পত্তি, ক্ষতিপূরণ, চুক্তি নাকি অন্য কিছু নিয়ে?"),
        Question("when", "When did the dispute start?", "বিরোধটি কবে শুরু হয়েছে?"),
        Question("documents", "What documents do you have (deeds, agreements, receipts)?",
                 "আপনার কাছে কী কী নথি আছে (দলিল, চুক্তি, রসিদ)?"),
        Question("court", "Is there already a court case? Any upcoming dates?", "ইতিমধ্যে কোনো মামলা আছে কি? সামনে কোনো তারিখ আছে?"),
        Question("value", "What is the approximate value involved?", "আনুমানিক কত মূল্যের বিষয় জড়িত?"),
    ],
    guidance={
        "general_information": [
            ("Civil disputes are usually between private parties and may be resolved by negotiation, "
             "mediation or a court claim.",
             "দেওয়ানি বিরোধ সাধারণত ব্যক্তিগত পক্ষগুলোর মধ্যে হয় এবং আলোচনা, মধ্যস্থতা বা মামলার মাধ্যমে নিষ্পত্তি হতে পারে।"),
            ("Courts generally expect claims to be supported by documents and evidence.",
             "আদালত সাধারণত দাবির পক্ষে নথি ও প্রমাণ আশা করে।"),
            ("Limitation periods (deadlines to start a claim) can apply. Get advice early.",
             "দাবি দায়েরের সময়সীমা (তামাদি) প্রযোজ্য হতে পারে। আগেভাগে পরামর্শ নিন।"),
        ],
        "practical_steps": [
            ("Organise documents in date order and keep originals safe.", "নথিগুলো তারিখ অনুযায়ী সাজান এবং মূল কপি নিরাপদে রাখুন।"),
            ("Write down what loss you have suffered and how you calculated it.", "আপনার কী ক্ষতি হয়েছে এবং কীভাবে হিসাব করেছেন তা লিখুন।"),
            ("Consider whether mediation is available.", "মধ্যস্থতার সুযোগ আছে কিনা বিবেচনা করুন।"),
        ],
        "limits": COMMON_LIMITS,
    },
    evidence=[
        EvidenceItem("deeds", "Title deeds / land records", "দলিল / ভূমি রেকর্ড"),
        EvidenceItem("agreements", "Agreements and contracts", "চুক্তি ও সমঝোতা"),
        EvidenceItem("receipts", "Receipts and proof of loss", "রসিদ ও ক্ষতির প্রমাণ"),
        EvidenceItem("court_papers", "Any court papers or notices", "আদালতের কাগজ বা নোটিশ"),
        EvidenceItem("timeline", "Written timeline of events", "ঘটনার লিখিত সময়রেখা"),
        EvidenceItem("photos", "Photos or maps (for property)", "ছবি বা নকশা (সম্পত্তির ক্ষেত্রে)"),
    ],
    referral_source_types=["court", "legal_aid", "legislation", "government"],
    professional_review_always=True,
    complexity_keywords=["court", "appeal", "inheritance", "মামলা", "আপিল"],
)
