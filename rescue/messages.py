LANGS = ['en','hinglish','hi','ta','te']
REASONS = dict(zip(['CUSTOMER_NOT_REACHABLE','FUTURE_DELIVERY_REQUESTED','ADDRESS_ISSUE','COD_NOT_READY','CUSTOMER_REFUSED'],['miss','later','address','cash','refused']))
COPY = {
'address_saved':"Your address has been updated. Which day and time would you like us to try delivery again? Please choose morning, afternoon or evening.|Aapka address update ho gaya hai. Dobara delivery kis din aur kis waqt chahiye? Subah, dopahar ya shaam?|आपका पता बदल दिया गया है। दोबारा डिलीवरी किस दिन और किस समय चाहिए? सुबह, दोपहर या शाम?|உங்கள் முகவரி புதுப்பிக்கப்பட்டது. மீண்டும் டெலிவரி செய்ய எந்த நாள், எந்த நேரம் வசதியாக இருக்கும்? காலை, மதியம் அல்லது மாலை?|మీ చిరునామా మార్చాం. మళ్లీ డెలివరీకి ఏ రోజు, ఏ సమయం అనుకూలంగా ఉంటుంది? ఉదయం, మధ్యాహ్నం లేదా సాయంత్రం?",
'ack':"Thanks for letting me know.|Batane ke liye shukriya.|बताने के लिए धन्यवाद।|தெரிவித்ததற்கு நன்றி.|తెలిపినందుకు ధన్యవాదాలు.",
'uncertain':"I’ll wait. Nothing has been changed. When you’re ready, please tell me what you’d like to do.|Abhi kuch nahi badla hai. Jab taiyaar hon, bataiye kya karna hai.|अभी कोई बदलाव नहीं हुआ है। जब आप तैयार हों, बताइए कि क्या करना है।|இன்னும் எந்த மாற்றமும் செய்யவில்லை. நீங்கள் தயாரானதும் என்ன செய்ய வேண்டும் என்று சொல்லுங்கள்.|ఇంకా ఏ మార్పూ చేయలేదు. మీరు సిద్ధంగా ఉన్నప్పుడు ఏం చేయాలో చెప్పండి.",
'miss':"Hi {name}, we couldn't reach you about your {brand} order. When can we try again?|Namaste {name}, {brand} delivery ke liye sampark nahi ho paya. Kab dobara aayein?|नमस्ते {name}, {brand} की डिलीवरी के लिए आपसे संपर्क नहीं हो पाया। दोबारा कब आएँ?|வணக்கம் {name}, {brand} ஆர்டருக்கு உங்களைத் தொடர்பு கொள்ள முடியவில்லை. மீண்டும் எப்போது வரலாம்?|నమస్కారం {name}, మీ {brand} ఆర్డర్ కోసం మిమ్మల్ని సంప్రదించలేకపోయాం. మళ్లీ ఎప్పుడు రావాలి?",
'later':"Hello {name}, you requested delivery another day. Which day and time suit you?|Namaste {name}, aap delivery doosre din chahte hain. Din aur time batayein.|नमस्ते {name}, आपने किसी और दिन डिलीवरी चाही थी। दिन और समय बताइए।|வணக்கம் {name}, வேறு நாளில் டெலிவரி கேட்டிருந்தீர்கள். எந்த நாள், நேரம் வசதி?|{name}, మరో రోజు డెలివరీ కోరారు. ఏ రోజు, ఏ సమయం అనుకూలం?",
'address':"We couldn't locate your address. Please share house number, street, locality, landmark and PIN.|Pata nahi mila. House number, gali, area, landmark aur PIN batayein.|पता नहीं मिला। मकान नंबर, सड़क, इलाका, पहचान और पिन कोड भेजें।|முகவரியைக் கண்டறிய முடியவில்லை. வீட்டு எண், தெரு, பகுதி, அடையாளம் மற்றும் பின்கோடு அனுப்புங்கள்.|చిరునామా దొరకలేదు. ఇంటి నంబర్, వీధి, ప్రాంతం, గుర్తు, పిన్ కోడ్ పంపండి.",
'cash':"Hello {name}, we couldn't complete your ₹{amount} COD delivery. Would you like to pay online or reschedule?|{name}, ₹{amount} ka COD order deliver nahi hua. Online payment ya naya time?|{name}, ₹{amount} के COD ऑर्डर की डिलीवरी नहीं हुई। ऑनलाइन भुगतान करेंगे या नया समय चुनेंगे?|{name}, ₹{amount} COD டெலிவரி முடியவில்லை. ஆன்லைனில் செலுத்த வேண்டுமா அல்லது வேறு நேரமா?|{name}, ₹{amount} COD డెలివరీ కాలేదు. ఆన్‌లైన్ చెల్లింపు లేదా మరో సమయం కావాలా?",
'refused':"Hi {name}, our partner reported your {brand} order was declined. Would you still like it or should we arrange a return?|{name}, {brand} order mana kiya gaya tha. Ab bhi chahiye ya wapas bhejein?|{name}, हमारे साथी के अनुसार आपने {brand} का ऑर्डर मना किया था। अभी चाहिए या वापस भेजें?|{name}, {brand} ஆர்டரை மறுத்ததாகத் தகவல் வந்தது. இன்னும் வேண்டுமா அல்லது திருப்பி அனுப்பவா?|{name}, {brand} ఆర్డర్ వద్దన్నట్లు తెలిసింది. ఇంకా కావాలా లేదా తిరిగి పంపాలా?",
'ask':"Please confirm|Kya ye sahi hai|कृपया पुष्टि करें|உறுதிப்படுத்தவும்|నిర్ధారించండి",
'prepaid':"Switch ₹{amount} COD to online payment?|₹{amount} COD ko online payment mein badlein?|₹{amount} के लिए ऑनलाइन भुगतान चुनें?|₹{amount} COD ஐ ஆன்லைன் கட்டணமாக மாற்றவா?|₹{amount} ఆన్‌లైన్‌లో చెల్లించాలా?",
'rto':"Return this order to the sender?|Parcel wapas bhej dein?|पार्सल वापस भेज दें?|பார்சலைத் திருப்பி அனுப்பவா?|ఆర్డర్ తిరిగి పంపాలా?",
'day':"Choose a valid day, today through three days ahead, excluding Sunday.|Aaj se teen din tak, Sunday chhodkar, din chunein.|आज से तीन दिन के अंदर रविवार छोड़कर दिन चुनें।|இன்று முதல் மூன்று நாட்களுக்குள் ஞாயிறு தவிர நாள் தேர்வு செய்யவும்.|ఈరోజు నుండి మూడు రోజుల్లో ఆదివారం కాకుండా ఒక రోజు ఎంచుకోండి.",
'slot':"Morning, afternoon or evening?|Subah, dopahar ya shaam?|सुबह, दोपहर या शाम?|காலை, மதியம் அல்லது மாலை?|ఉదయం, మధ్యాహ్నం లేదా సాయంత్రం?",
'morning':"Morning|Subah|सुबह|காலை|ఉదయం",
'afternoon':"Afternoon|Dopahar|दोपहर|மதியம்|మధ్యాహ్నం",
'evening':"Evening|Shaam|शाम|மாலை|సాయంత్రం",
'pin':"Please send a serviceable six-digit PIN.|Sahi 6 digit PIN bhejein.|सही छह अंकों का पिन भेजें।|சரியான ஆறு இலக்கப் பின்கோடு தேவை.|సరైన ఆరు అంకెల పిన్ పంపండి.",
'landmark':"Please share a nearby landmark and PIN.|Paas ka landmark aur PIN batayein.|पास का लैंडमार्क और पिन बताइए।|அருகில் உள்ள அடையாளமும் பின்கோடும் சொல்லுங்கள்.|దగ్గరలో గుర్తు మరియు పిన్ చెప్పండి.",
'no_promise':"I can’t promise a financial benefit or guarantee. I can help reschedule or arrange a return.|Main koi chhoot ya guarantee nahi de sakta. Delivery dobara ya return chahiye?|मैं कोई छूट या गारंटी नहीं दे सकता। फिर से डिलीवरी या वापसी चुनें।|சலுகை அல்லது உத்தரவாதம் தர முடியாது. மீண்டும் டெலிவரி அல்லது திருப்பி அனுப்ப உதவலாம்.|రాయితీ లేదా హామీ ఇవ్వలేను. మరో డెలివరీ లేదా రిటర్న్ కావాలా?",
'redirect':"I can help with your delivery. Would you like another attempt, an address change or a return?|Delivery mein madad kar sakta hoon. Naya time, pata ya return chahiye?|मैं डिलीवरी में मदद कर सकता हूँ। नया समय, पता या वापसी चाहिए?|டெலிவரிக்கு உதவ முடியும். புதிய நேரம், முகவரி அல்லது திருப்பி அனுப்ப வேண்டுமா?|డెలివరీ విషయంలో సహాయపడతాను. కొత్త సమయం, చిరునామా లేదా రిటర్న్ కావాలా?",
'close_politely':"Sorry for the inconvenience. Our support team is available if needed.|Pareshani ke liye maaf kijiye. Support team madad kar sakti hai.|असुविधा के लिए क्षमा करें। सहायता टीम उपलब्ध है।|சிரமத்திற்கு மன்னிக்கவும். உதவிக் குழுவை அணுகலாம்.|అసౌకర్యానికి క్షమించండి. సహాయ బృందాన్ని సంప్రదించవచ్చు.",
'human':"I’ll leave this with our support team.|Hamari team madad karegi.|हमारी टीम मदद करेगी।|எங்கள் குழு உதவும்.|మా బృందం సహాయపడుతుంది.",
'reminder':"Still need help with delivery?|Delivery mein abhi bhi help chahiye?|क्या डिलीवरी में अब भी मदद चाहिए?|டெலிவரிக்கு இன்னும் உதவி வேண்டுமா?|డెలివరీకి ఇంకా సహాయం కావాలా?",
'done':"Your request was recorded.|Request darj ho gayi.|आपका अनुरोध दर्ज हो गया।|கோரிக்கை பதிவு செய்யப்பட்டது.|మీ అభ్యర్థన నమోదైంది.",
'failed':"I couldn’t verify this update. Our team will check.|Update verify nahi hua. Team check karegi.|बदलाव सत्यापित नहीं हुआ। टीम जाँच करेगी।|மாற்றத்தை உறுதி செய்ய முடியவில்லை. குழு சரிபார்க்கும்.|మార్పు నిర్ధారణ కాలేదు. బృందం తనిఖీ చేస్తుంది.",
'schedule':"Schedule delivery|Delivery time|समय चुनें|நேரம் தேர்வு|సమయం",
'keep':"I still want it|Ab bhi chahiye|अभी भी चाहिए|இன்னும் வேண்டும்|ఇంకా కావాలి",
'update':"Update address|Pata badlein|पता बदलें|முகவரி மாற்றம்|చిరునామా",
'pay':"Pay using UPI|UPI se pay|UPI भुगतान|UPI கட்டணம்|UPI చెల్లింపు",
'return':"Return order|Wapas bhejein|वापस भेजें|திருப்பி அனுப்பு|రిటర్న్",
'agent':"Talk to human|Agent se baat|एजेंट से बात|முகவர் உதவி|సహాయం",
'yes':"Confirm|Haan|हाँ|ஆம்|అవును",
'change':"Change|Badlein|बदलें|மாற்று|మార్చు"}
def say(s,k):
    lang=s['language']
    return COPY[k].split('|')[LANGS.index(lang) if lang in LANGS else 0].format(**s['shipment'])

def choices(s):
    return [{'id':k,'label':say(s,k) if k in COPY else k} for k in s.get('options',[])]

