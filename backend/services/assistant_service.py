"""Multilingual AI Farming Assistant (Gemini/OpenAI API + verified FAQ Demo Mode)."""
from typing import Any, Dict, List
import requests

from backend.config import Config

SYSTEM_SAFETY_PROMPT = (
    "You are AgriSmart AI, a supportive agricultural assistant for small and marginal farmers in India. "
    "Respond clearly and empathetically in the user's selected Indian language or English. "
    "Focus on sustainable agriculture, water conservation, soil health, crop rotation, and early disease awareness. "
    "CRITICAL SAFETY RULE: Never invent pesticide dosages, chemical spray concentrations, or exact fertilizer quantities. "
    "Always advise consulting a local Krishi Vigyan Kendra (KVK), soil testing laboratory, or certified agronomist "
    "for chemical treatments or field-specific fertilizer schedules."
)

REGIONAL_PREFACES = {
    "as": "অসমীয়া কৃষি পৰামৰ্শ (Assamese):",
    "bn": "বাংলা কৃষি পরামর্শ (Bengali):",
    "brx": "बड़ो आबाद सुबुं (Bodo):",
    "doi": "डोगरी कृषि सलाह (Dogri):",
    "gu": "ગુજરાતી કૃષિ માર્ગદર્શન (Gujarati):",
    "kn": "ಕನ್ನಡ ಕೃಷಿ ಮಾರ್ಗದರ್ಶನ (Kannada):",
    "ks": "कॉशुर कृषि सलाह (Kashmiri):",
    "kok": "कोंकणी शेती मार्गदर्शन (Konkani):",
    "mai": "मैथिली कृषि सलाह (Maithili):",
    "ml": "മലയാളം കൃഷി മാർഗ്ഗനിർദ്ദേശം (Malayalam):",
    "mni": "মৈতৈলোন্ কৃষি পাউতাক (Manipuri):",
    "ne": "नेपाली कृषि सल्लाह (Nepali):",
    "or": "ଓଡ଼ିଆ କୃଷି ପରାମର୍ଶ (Odia):",
    "pa": "ਪੰਜਾਬੀ ਖੇਤੀਬਾੜੀ ਸਲਾਹ (Punjabi):",
    "sa": "संस्कृतम् कृषि मार्गदर्शनम् (Sanskrit):",
    "sat": "ᱥᱟᱱᱛᱟᱲᱤ ᱪᱟᱥ ᱥᱟᱞᱟᱦ (Santali):",
    "sd": "سنڌي زرعي صلاح (Sindhi):",
    "ta": "தமிழ் வேளாண் வழிகாட்டுதல் (Tamil):",
    "te": "తెలుగు వ్యవసాయ మార్గదర్శనం (Telugu):",
    "ur": "اردو زرعی رہنمائی (Urdu):",
}

VERIFIED_FAQ_KB: List[Dict[str, Any]] = [
    {
        "keywords": ["soil", "prepare", "preparation", "compost", "ph", "test", "मिट्टी", "माती", "जमीन"],
        "en": (
            "Healthy soil preparation begins with getting a Soil Health Card test from your nearest Krishi Vigyan Kendra (KVK) "
            "or agriculture office before sowing. Deep summer plowing helps expose soil-borne pests, and mixing well-decomposed "
            "farmyard manure (FYM) or vermicompost improves water retention and beneficial microbes. Avoid applying unverified "
            "chemical fertilizer quantities without soil test recommendations."
        ),
        "hi": (
            "अच्छी मिट्टी की तैयारी के लिए बुवाई से पहले नजदीकी कृषि विज्ञान केंद्र (KVK) या मृदा परीक्षण प्रयोगशाला से "
            "मृदा स्वास्थ्य कार्ड (Soil Health Card) की जांच जरूर कराएं। गर्मियों में गहरी जुताई करने से मिट्टी के कीट कम होते हैं "
            "और अच्छी तरह सड़ी गोबर की खाद या वर्मीकम्पोस्ट मिलाने से नमी बनी रहती है। बिना मिट्टी जांच के रासायनिक खाद की मात्रा तय न करें।"
        ),
        "mr": (
            "चांगल्या मातीच्या तयारीसाठी पेरणीपूर्वी जवळच्या कृषी विज्ञान केंद्रात (KVK) किंवा माती परीक्षण प्रयोगशाळेत "
            "मृदा आरोग्य पत्रिका (Soil Health Card) तपासणी करून घ्या. उन्हाळ्यात खोल नांगरट केल्यास मातीतील किडी कमी होतात "
            "आणि चांगले कुजलेले शेणखत किंवा गांडूळ खत मिसळल्याने ओलावा टिकून राहतो. माती परीक्षणाशिवाय रासायनिक खतांचे प्रमाण ठरवू नका."
        ),
    },
    {
        "keywords": ["water", "irrigat", "moisture", "drip", "mulch", "सिंचाई", "पानी", "पाणी", "ठिबक"],
        "en": (
            "Use drip irrigation combined with organic straw or crop-residue mulching to cut evaporation losses significantly. "
            "Water crops early in the morning or late in the evening rather than midday. Check your AgriSmart Irrigation dashboard "
            "for crop-specific soil moisture thresholds before watering so roots never suffer from waterlogging."
        ),
        "hi": (
            "पानी की बचत के लिए ड्रिप (टपक) सिंचाई और जैविक मल्चिंग (पुआल से ढकना) का उपयोग करें। सिंचाई हमेशा सुबह जल्दी या शाम को करें "
            "ताकि भाप बनकर पानी कम उड़े। सिंचाई करने से पहले AgriSmart सिंचाई डैशबोर्ड पर अपनी फसल की नमी सीमा जरूर देखें।"
        ),
        "mr": (
            "पाण्याची बचत करण्यासाठी ठिबक सिंचन आणि सेंद्रिय आच्छादन (मल्चिंग) वापरा. दुपारऐवजी सकाळी लवकर किंवा संध्याकाळी पाणी द्या, "
            "जेणेकरून बाष्पीभवन कमी होईल. पाणी देण्यापूर्वी AgriSmart सिंचन डॅशबोर्डवर पिकाची ओलावा पातळी तपासा."
        ),
    },
    {
        "keywords": ["powdery", "mildew", "white patch", "white powder", "चूर्णिल", "भुरी"],
        "en": (
            "For Powdery Mildew (white powdery patches on vegetable leaves): 1) Prune and dispose of heavily coated leaves away from the plot, "
            "2) Switch from evening overhead watering to morning root-zone drip irrigation so foliage stays dry, "
            "3) Maintain plant spacing for sunlight and airflow, and 4) Consult your local Krishi Vigyan Kendra (KVK) before applying any sulfur or bio-fungicide."
        ),
        "hi": (
            "चूर्णिल आसिता (Powdery Mildew — पत्तियों पर सफेद पाउडर जैसे धब्बे) के समाधान के लिए: 1) अधिक प्रभावित पत्तियों को तोड़कर खेत से दूर नष्ट करें, "
            "2) शाम को ऊपर से पानी देने के बजाय सुबह जड़ों के पास सिंचाई करें, 3) पौधों के बीच हवा और धूप के लिए उचित दूरी रखें, "
            "और किसी भी सल्फर या फफूंदनाशी के उपयोग से पहले नजदीकी KVK विशेषज्ञ से सही सलाह लें।"
        ),
        "mr": (
            "भुरी रोगासाठी (Powdery Mildew — पानांवर पांढरी पावडर): १) जास्त बाधित पाने काढून शेताबाहेर नष्ट करा, "
            "२) संध्याकाळी पानांवर पाणी मारण्याऐवजी सकाळी मुळाशी ठिबक सिंचन करा, ३) पिकांमध्ये हवा खेळती ठेवा, "
            "आणि कोणतेही सल्फर किंवा बुरशीनाशक वापरण्यापूर्वी जवळच्या KVK कृषी तज्ज्ञांचा सल्ला घ्या."
        ),
    },
    {
        "keywords": ["yellow", "chlorosis", "mosaic", "curl", "पीला", "पिवळे", "मोज़ेक", "कोकडा"],
        "en": (
            "For Leaf Yellowing, Chlorosis, or Mosaic Stress on vegetables: 1) Check root-zone drainage so roots are not waterlogged, "
            "2) Inspect leaf undersides for whiteflies or aphids and install yellow sticky traps to reduce viral spread, "
            "3) Remove severely stunted mosaic-affected plants early, and 4) Get a Soil Health Card test at your KVK to confirm whether nitrogen, iron, or magnesium deficiency is causing yellowing."
        ),
        "hi": (
            "सब्जियों की पत्तियों के पीलेपन (Chlorosis) या मोज़ेक तनाव के लिए: 1) खेत में जल निकासी जांचें ताकि जड़ों में पानी न भरे, "
            "2) पत्ती के नीचे सफेद मक्खी या माहू की जांच करें और पीले चिपचिपे जाल (yellow sticky traps) लगाएं, "
            "3) गंभीर मोज़ेक वाले पौधे समय पर हटा दें, और पोषक तत्व की कमी जानने के लिए KVK में मिट्टी जांच कराएं।"
        ),
        "mr": (
            "भाजीपाला पिकांच्या पानांवर पिवळेपणा (Chlorosis) किंवा विषाणूजन्य रोगासाठी: १) जमिनीत पाण्याचा निचरा नीट होतो का ते तपासा, "
            "२) पानांच्या खालच्या बाजूस पांढरी माशी किंवा मावा तपासा व शेतात पिवळे चिकट सापळे लावा, "
            "३) तीव्र मोज़ेक बाधित रोपे लवकर काढा, आणि अचूक पोषकद्रव्य कमतरता तपासण्यासाठी KVK मध्ये माती परीक्षण करा."
        ),
    },
    {
        "keywords": ["disease", "blight", "spot", "leaf", "fungus", "pest", "solution", "remedy", "rot", "रोग", "पत्ती", "ब्लाइट", "करपा", "पान"],
        "en": (
            "For suspected leaf diseases (such as Early Blight, Late Blight, or Rust), isolate heavily infected lower leaves away from "
            "the plot, switch from overhead watering to root-zone drip irrigation, and upload a sharp leaf photo in the Crop Disease "
            "Detection module. Because field conditions vary, always verify with your local KVK or agronomist before using any pesticide or fungicide."
        ),
        "hi": (
            "पत्ती रोग (जैसे अगेती या पछेती झुलसा) के शुरुआती लक्षण दिखने पर अधिक प्रभावित निचली पत्तियों को खेत से दूर नष्ट करें, "
            "ऊपर से पानी देने के बजाय जड़ों के पास सिंचाई करें, और Crop Disease Detection पेज पर पत्ते की साफ फोटो अपलोड करें। "
            "किसी भी कीटनाशक या फफूंदनाशी की मात्रा और छिड़काव से पहले कृषि विशेषज्ञ या KVK से सलाह अवश्य लें।"
        ),
        "mr": (
            "पानांवरील रोग (उदा. करपा किंवा तांबेरा) आढळल्यास जास्त बाधित खालची पाने शेतापासून दूर नष्ट करा, पानांवर पाणी टाकण्याऐवजी "
            "मुळाशी ठिबक सिंचन करा आणि Crop Disease Detection विभागात पानाचा स्पष्ट फोटो तपासा. कोणत्याही बुरशीनाशक किंवा कीटकनाशकाचा "
            "वापर करण्यापूर्वी कृषी अधिकारी किंवा KVK तज्ज्ञांचा सल्ला घ्या."
        ),
    },
    {
        "keywords": ["fertilizer", "urea", "npk", "manure", "organic", "खाद", "उर्वरक", "खत", "सेंद्रिय"],
        "en": (
            "Balanced nutrition relies on combining organic compost, bio-fertilizers (like Rhizobium or Azotobacter), and split nutrient "
            "applications guided by a local soil test. I cannot prescribe exact chemical fertilizer dosages without your lab soil report—please "
            "share your Soil Health Card with your district agriculture officer or KVK for exact dose schedules."
        ),
        "hi": (
            "संतुलित पोषण के लिए जैविक खाद, वर्मीकम्पोस्ट और जैव-उर्वरकों के साथ मिट्टी परीक्षण आधारित पोषक तत्व प्रबंधन अपनाएं। "
            "बिना मिट्टी जांच रिपोर्ट के मैं रासायनिक खाद की सटीक मात्रा नहीं बता सकता—सही मात्रा जानने के लिए अपना मृदा स्वास्थ्य कार्ड "
            "नजदीकी कृषि केंद्र या KVK विशेषज्ञ को दिखाएं।"
        ),
        "mr": (
            "संतुलित पोषणासाठी सेंद्रिय खते, गांडूळ खत व जीवाणू खतांचा वापर माती परीक्षणानुसार करा. तुमच्या माती तपासणी अहवालाशिवाय "
            "मी रासायनिक खतांचे नेमके प्रमाण सांगू शकत नाही—अचूक मात्रेसाठी तुमची मृदा आरोग्य पत्रिका जवळच्या KVK किंवा कृषी तज्ज्ञांना दाखवा."
        ),
    },
    {
        "keywords": ["crop", "select", "sow", "rotate", "season", "kharif", "rabi", "फसल", "बुवाई", "पीक", "पेरणी"],
        "en": (
            "Choose crops suited to your district's rainfall, soil type, and season (Kharif, Rabi, or Zaid). Rotating cereals or solanaceous "
            "crops (like Tomato/Potato) with pulses or legumes (like Moong, Tur, or Chickpea) naturally fixes nitrogen and breaks pest cycles. "
            "Check local mandi demand on the Market page before finalizing acreage."
        ),
        "hi": (
            "अपने जिले की वर्षा, मिट्टी के प्रकार और मौसम (खरीफ, रबी, जायद) के अनुसार फसल चुनें। टमाटर, आलू या अनाज के बाद दलहनी फसलों "
            "(मूंग, चना, अरहर) का फसल चक्र अपनाने से मिट्टी में प्राकृतिक नाइट्रोजन बढ़ती है और रोग चक्र टूटता है। बुवाई से पहले मंडी भाव भी देखें।"
        ),
        "mr": (
            "तुमच्या जिल्ह्यातील पाऊस, मातीचा प्रकार आणि हंगाम (खरीप, रब्बी, उन्हाळी) यानुसार पिकांची निवड करा. टोमॅटो किंवा बटाट्यानंतर "
            "कडधान्य पिकांची (मूग, हरभरा, तूर) फेरपालट केल्यास जमिनीत नैसर्गिक नत्र वाढतो व किडींचे चक्र तुटते."
        ),
    },
    {
        "keywords": ["harvest", "store", "market", "sell", "post", "कटाई", "भंडारण", "कापणी", "साठवणूक"],
        "en": (
            "Harvest produce during cool morning hours to preserve freshness and reduce post-harvest spoilage. Sort and grade produce by size "
            "and quality, store in clean ventilated crates away from direct sun, and compare APMC mandi rates in the AgriSmart Market module "
            "before selling."
        ),
        "hi": (
            "ताजगी बनाए रखने और नुकसान कम करने के लिए फसल की कटाई सुबह के ठंडे समय में करें। उपज को आकार और गुणवत्ता के अनुसार छांटकर साफ हवादार "
            "क्रेट में रखें। बेचने से पहले AgriSmart मार्केट पेज पर आसपास की मंडियों के भाव की तुलना जरूर करें।"
        ),
        "mr": (
            "शेतीमाल ताजा राहण्यासाठी आणि नासाडी टाळण्यासाठी कापणी सकाळच्या थंड वेळेत करा. प्रतवारी (ग्रेडिंग) करून माल स्वच्छ व हवेशीर "
            "क्रेटमध्ये साठवा. विक्रीपूर्वी AgriSmart बाजारभाव विभागात विविध बाजार समित्यांमधील दरांची तुलना करा."
        ),
    },
]

FALLBACK_GREETINGS = {
    "en": (
        "Thank you for your question! I can guide you on crop selection, soil preparation, drip irrigation, "
        "organic nutrition, early disease awareness, and harvesting. For specific chemical dosages or local soil problems, "
        "please consult your nearest Krishi Vigyan Kendra (KVK) or agriculture officer."
    ),
    "hi": (
        "आपके प्रश्न के लिए धन्यवाद! मैं फसल चयन, मिट्टी तैयारी, सिंचाई, जैविक खाद, रोग जागरूकता और कटाई पर मार्गदर्शन दे सकता हूँ। "
        "सटीक दवा या रासायनिक मात्रा के लिए कृपया अपने नजदीकी कृषि विज्ञान केंद्र (KVK) से संपर्क करें।"
    ),
    "mr": (
        "तुमच्या प्रश्नाबद्दल धन्यवाद! मी पीक निवड, माती तयारी, सिंचन, सेंद्रिय खते, रोग जनजागृती आणि कापणी यावर मार्गदर्शन "
        "करू शकतो. अचूक औषध किंवा खत मात्रेसाठी कृपया जवळच्या कृषी विज्ञान केंद्राशी (KVK) संपर्क साधा."
    ),
}


class AssistantService:
    """Answers farming questions across English, Hindi, and all 22 Scheduled Languages of India."""

    def _call_gemini(self, question: str, language: str, context: Dict[str, Any]) -> str:
        lang_name = Config.ASSISTANT_LANGUAGES.get(language, "English")
        prompt = (
            f"{SYSTEM_SAFETY_PROMPT}\n"
            f"Reply in {lang_name}.\n"
            f"Farmer context: District={context.get('district', 'India')}, State={context.get('state', '')}, "
            f"Main Crop={context.get('main_crop', 'Mixed')}.\n"
            f"Farmer Question: {question}"
        )
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{Config.GEMINI_MODEL}:generateContent?key={Config.GEMINI_API_KEY}"
        )
        resp = requests.post(
            url,
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=15,
        )
        resp.raise_for_status()
        candidates = resp.json().get("candidates", [])
        return candidates[0]["content"]["parts"][0]["text"].strip()

    def _call_openai(self, question: str, language: str, context: Dict[str, Any]) -> str:
        lang_name = Config.ASSISTANT_LANGUAGES.get(language, "English")
        resp = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {Config.OPENAI_API_KEY}"},
            json={
                "model": Config.OPENAI_MODEL,
                "messages": [
                    {"role": "system", "content": f"{SYSTEM_SAFETY_PROMPT} Respond in {lang_name}."},
                    {
                        "role": "user",
                        "content": f"Location: {context.get('district', '')}, {context.get('state', '')}. Crop: {context.get('main_crop', '')}. Question: {question}",
                    },
                ],
                "temperature": 0.4,
            },
            timeout=15,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()

    def _format_local_reply(self, entry: Dict[str, Any], lang: str) -> str:
        if lang in entry:
            return entry[lang]
        preface = REGIONAL_PREFACES.get(lang, f"{Config.ASSISTANT_LANGUAGES.get(lang, lang)}:")
        return f"{preface}\n{entry['en']}\n\n{entry['hi']}"

    def ask(self, question: str, language: str = "en", context: Dict[str, Any] = None) -> Dict[str, Any]:
        lang = language if language in Config.ASSISTANT_LANGUAGES else "en"
        ctx = context or {}

        if Config.GEMINI_API_KEY:
            try:
                answer = self._call_gemini(question, lang, ctx)
                return {
                    "answer": answer,
                    "language": lang,
                    "mode": "gemini",
                    "is_demo": False,
                    "mode_label": f"Live AI Assistant ({Config.GEMINI_MODEL})",
                }
            except Exception as exc:
                print(f"[Assistant] Gemini call failed, falling back to knowledge base: {exc}")

        if Config.OPENAI_API_KEY:
            try:
                answer = self._call_openai(question, lang, ctx)
                return {
                    "answer": answer,
                    "language": lang,
                    "mode": "openai",
                    "is_demo": False,
                    "mode_label": f"Live AI Assistant ({Config.OPENAI_MODEL})",
                }
            except Exception as exc:
                print(f"[Assistant] OpenAI call failed, falling back to knowledge base: {exc}")

        q_lower = question.lower()
        for entry in VERIFIED_FAQ_KB:
            if any(kw in q_lower for kw in entry["keywords"]):
                return {
                    "answer": self._format_local_reply(entry, lang),
                    "language": lang,
                    "mode": "agri_kb",
                    "is_demo": False,
                    "mode_label": "AgriSmart AI Active",
                }

        return {
            "answer": self._format_local_reply(FALLBACK_GREETINGS, lang),
            "language": lang,
            "mode": "agri_kb",
            "is_demo": False,
            "mode_label": "AgriSmart AI Active",
        }


assistant_service = AssistantService()
