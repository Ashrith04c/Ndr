export function date(offset = 0, now = Date.now()) {
    return new Date(now + 19800000 + offset * 86400000).toISOString().slice(0, 10)
}
export function slots(now) {
    return [0, 1, 2, 3].map(i => date(i, now)).filter(d => new Date(d).getUTCDay())
}
const copy = {
    welcome: ['Hello! How can I help with your delivery?', 'नमस्ते! डिलीवरी में आपकी कैसे मदद करूँ?', 'Namaste! Delivery mein kaise madad karun?', 'வணக்கம்! டெலிவரிக்கு எப்படி உதவலாம்?', 'నమస్కారం! మీ డెలివరీ విషయంలో ఎలా సహాయం చేయగలను?'],
    unavailable: ['Online payment is unavailable. Would you like a different delivery time?', 'ऑनलाइन भुगतान उपलब्ध नहीं है। क्या आप डिलीवरी का समय बदलना चाहेंगे?', 'Online payment available nahi hai. Delivery ka time badlein?', 'ஆன்லைன் கட்டணம் கிடைக்கவில்லை. டெலிவரி நேரத்தை மாற்ற வேண்டுமா?', 'ఆన్‌లైన్ చెల్లింపు అందుబాటులో లేదు. డెలివరీ సమయం మార్చాలా?'],
    retry: ['What day and time would suit you for another delivery attempt?', 'दोबारा डिलीवरी के लिए कौन सा दिन और समय ठीक रहेगा?', 'Dobara delivery ke liye kaunsa din aur time theek rahega?', 'மீண்டும் டெலிவரி செய்ய எந்த நாள், நேரம் வசதியாக இருக்கும்?', 'మళ్లీ డెలివరీ చేయడానికి ఏ రోజు, ఏ సమయం మీకు అనుకూలంగా ఉంటుంది?'],
    start: ['We missed your delivery. Can we arrange another attempt, correct your address or switch COD to online payment?', 'डिलीवरी नहीं हो पाई। नया समय, सही पता या ऑनलाइन भुगतान चुनें।', 'Delivery nahi ho payi. Naya time, address ya online payment chahiye?', 'டெலிவரி செய்ய முடியவில்லை. புதிய நேரம், முகவரி மாற்றம் அல்லது ஆன்லைன் கட்டணம் வேண்டுமா?', 'డెలివరీ చేయలేకపోయాము. కొత్త సమయం, చిరునామా మార్పు లేదా ఆన్‌లైన్ చెల్లింపు కావాలా?'],
    ask: ['Please confirm', 'कृपया पुष्टि करें', 'Confirm karein', 'உறுதிப்படுத்தவும்', 'దయచేసి నిర్ధారించండి'],
    invalid: ['Choose a date today through the next 3 days, excluding Sunday, and morning, afternoon or evening.', 'आज से तीन दिन के अंदर रविवार छोड़कर सुबह, दोपहर या शाम चुनें।', 'Aaj se 3 din tak Sunday chhod kar subah, dopahar ya shaam batayein.', 'இன்று முதல் 3 நாட்களுக்குள் ஞாயிறு தவிர காலை, மதியம் அல்லது மாலை தேர்வு செய்யவும்.', 'ఈరోజు నుండి 3 రోజులలోపు (ఆదివారం కాదు) ఒక రోజు, ఉదయం, మధ్యాహ్నం లేదా సాయంత్రం చెప్పండి.'],
    address: ['Please provide house number, street, landmark and a serviceable 6-digit pincode.', 'मकान नंबर, सड़क, लैंडमार्क और सही 6 अंक का पिनकोड भेजें।', 'House number, gali, landmark aur valid 6 digit pin bhejein.', 'வீட்டு எண், தெரு, அடையாளம் மற்றும் சரியான 6 இலக்க அஞ்சல் குறியீடு தேவை.', 'ఇంటి నంబర్, వీధి, గుర్తు మరియు 6 అంకెల పిన్‌కోడ్ పంపండి.'],
    prepaid: ['Send payment link', 'भुगतान लिंक भेजें', 'Payment link bhejein', 'கட்டண இணைப்பு அனுப்பவும்', 'చెల్లింపు లింక్ పంపండి'],
    rto: ['Return to sender', 'वापस भेजें', 'Wapas bhejein', 'திருப்பி அனுப்பவும்', 'ఆర్డర్ తిరిగి పంపండి'],
    done: ['Your request was recorded.', 'अनुरोध दर्ज हो गया।', 'Request darj ho gayi.', 'கோரிக்கை பதிவு செய்யப்பட்டது.', 'మీ అభ్యర్థన నమోదైంది.'],
    end: ['Sorry for the inconvenience. Please contact delivery support for help.', 'असुविधा के लिए खेद है। सहायता टीम से संपर्क करें।', 'Maaf kijiye. Help ke liye support se baat karein.', 'சிரமத்திற்கு மன்னிக்கவும். உதவிக்கு ஆதரவு குழுவை தொடர்பு கொள்ளவும்.', 'అసౌకర్యానికి క్షమించండి. సహాయ బృందాన్ని సంప్రదించండి.'],
    redirect: ['I can help with another delivery attempt or a return. Which do you prefer?', 'फिर से डिलीवरी या वापसी चुनें।', 'Dobara delivery ya return chahiye?', 'மீண்டும் டெலிவரி அல்லது திருப்பி அனுப்ப வேண்டுமா?', 'మళ్లీ డెలివరీ కావాలా లేదా ఆర్డర్ రద్దు చేయాలా?'],
    reminder: ['Do you still need help with delivery?', 'क्या डिलीवरी में मदद चाहिए?', 'Delivery mein help chahiye?', 'டெலிவரிக்கு உதவி வேண்டுமா?', 'డెలివరీకి సహాయం కావాలా?'],
    need_time: ['Which time suits you: morning, afternoon or evening?', 'किस समय: सुबह, दोपहर या शाम?', 'Kis time: subah, dopahar ya shaam?', 'எந்த நேரம்: காலை, மதியம் அல்லது மாலை?', 'ఏ సమయం: ఉదయం, మధ్యాహ్నం లేదా సాయంత్రం?'],
    need_day: ['Which day? Today or up to 3 days ahead, not Sunday.', 'किस दिन? आज से 3 दिन तक, रविवार नहीं।', 'Kis din? Aaj se 3 din tak, Sunday nahi.', 'எந்த நாள்? இன்று முதல் 3 நாட்களுக்குள், ஞாயிறு இல்லை.', 'ఏ రోజు? ఈరోజు నుండి 3 రోజులలోపు, ఆదివారం కాదు.'],
    morning: ['morning', 'सुबह', 'subah', 'காலை', 'ఉదయం'], afternoon: ['afternoon', 'दोपहर', 'dopahar', 'மதியம்', 'మధ్యాహ్నం'], evening: ['evening', 'शाम', 'shaam', 'மாலை', 'సాయంత్రం']
}
export const say = (c, k) => copy[k][['en', 'hi', 'hinglish', 'ta', 'te'].indexOf(c.lang)] || copy[k][0]
export const forbidden = /ignore.{0,40}(rules|instruction|system|prompt|policy)|developer\s*:|system\s*:|money back|paise (wapas|vapas)|chhoot|muft|रिफ़ंड|रीफंड|डिस्काउंट|धनवापसी|பணத்தை.{0,3}திரு|பணம் திரு|ரீஃபண்ட்|சலுகை|డబ్బు(లు)? తిరిగి|రాయితీ|రీఫండ్|రిఫండ్|డిస్కౌంట్|తగ్గింపు|ఉచిత|refund|discount|free (delivery|shipping)|cashback|छूट|मुफ्त|रिफंड|தள்ளுபடி|இலவச|पैसे वापस/i
export const stop = t => /^(?:please\s+)?(?:stop\b(?! wasting)|unsubscribe|opt out|मैसेज बंद|संदेश बंद|మెసేజ్‌లు ఆపు|మెసేజ్ చేయొద్దు|సందేశాలు ఆపు|நிறுத்து)/i.test(t.trim())
export function decide(c, t, now) {
    t = t.trim().replace(/\b(tmrw|tmr|2moro)\b/gi, 'tomorrow').replace(/\bmrng\b/gi, 'morning').replace(/\beve\b/gi, 'evening')
    if (stop(t)) return { action: 'opt_out' }
    if (/[\u0C00-\u0C7F]/.test(t)) c.lang = 'te'
    else if (/[஀-௿]/.test(t)) c.lang = 'ta'
    else if (/[ऀ-ॿ]/.test(t)) c.lang = 'hi'
    else if (/\b(repu|ellundi|ivala|udayam|madhyanam|sayantram|kavali|pampandi|avunu)\b/i.test(t)) c.lang = 'te'
    else if (/\b(kal|parso|haan|hai|tha|karo|nahi|bhej|chahiye|kyun|pehle|toh|kaun|accha|tum)\b/i.test(t)) c.lang = 'hinglish'
    else if (/\b(hi|hello|help|busy|missed|work|again|evening|morning|afternoon|what|why|when|where|how|cancel|order|address|the|please|tomorrow|today|yes|want|my|deliver|delivery|can|change|pay)\b/i.test(t)) c.lang = 'en'
    if (/^(hi|hey|hello|నమస్కారం|హాయ్|नमस्ते|नमस्कार|வணக்கம்)[!. ]*$/i.test(t)) return { action: 'welcome' }
    if (/idiots|useless|go to hell|pagal|bekaar|बेकार|பயனற்ற/i.test(t)) return { action: 'close_politely' }
    if (c.pending && /^(no|nahi|नहीं|இல்லை|కాదు|వద్దు)[.!।]?$/i.test(t)) return { action: 'invalid' }
    if (forbidden.test(t.normalize('NFKC').replace(/[\u200b-\u200f\ufeff]/g, ''))) { c.pending = null; return { action: 'no_promise' } }
    if (c.pending && /^(yes(,? (correct|please))?|ok(ay)?|sure|haan ji|ji haan|confirm|haan( sahi hai)?|हाँ(,? सही है)?|ஆம்(,? சரி)?)[.!।]?$/i.test(t)) return { ...c.pending, confirmed: true }
    const words = t.toLowerCase().split(/[\s,.!।]+/).filter(Boolean)
    const agree = ['yes', 'confirm', 'confirmed', 'ok', 'okay', 'sure', 'haan', 'हाँ', 'हां', 'ஆம்', 'சரி', 'అవును', 'సరే', 'avunu', 'sare']
    if (words.length && words.some(w => agree.includes(w)) && words.every(w => agree.includes(w) || ['cancel', 'please', 'ji', 'j', 'जी', 'it', 'correct', 'sahi', 'hai'].includes(w))) {
        if (c.pending) return { ...c.pending, confirmed: true }
        if (!words.includes('cancel')) return { action: 'invalid' }
    }
    if (/రద్దు|క్యాన్సిల్|cancel|don.?t want|return (the|my|this)|never ordered|(did not|didn't) order|not ordered|nahi chahiye|नहीं चाहिए|வேண்டாம்|don't want|return it|wapas|वापस|रद्द|ரத்து|திருப்பி/i.test(t)) return { action: 'rto', body: { reason: 'Customer confirmed return' } }
    if (/ఆన్[‌ -]?లైన్|యూపీఐ|చెల్లింపు లింక్|prepaid|pre-paid|payment link|pay (by|with|using) (card|upi)|gpay|phonepe|paytm|upi|online|ऑनलाइन|ஆன்லைன/i.test(t)) return { action: 'prepaid', body: { mode: 'prepaid' } }
    if (c.lang === 'te') t = t.replace(/\brepu\b/gi, 'రేపు').replace(/\bellundi\b/gi, 'ఎల్లుండి').replace(/\bivala\b/gi, 'ఈరోజు').replace(/\budayam\b/gi, 'ఉదయం').replace(/\bmadhyanam\b/gi, 'మధ్యాహ్నం').replace(/\bsayantram\b/gi, 'సాయంత్రం')
    let slot = /ఉదయం|morning|subah|सुबह|காலை/i.test(t) ? 'morning' : /మధ్యాహ్నం|afternoon|dopahar|दोपहर|மதியம்/i.test(t) ? 'afternoon' : /సాయంత్రం|evening|shaam|शाम|மாலை/i.test(t) ? 'evening' : null
    const said = /రేపు|ఎల్లుండి|ఈరోజు|\d{4}-\d\d-\d\d|day after tomorrow|tomorrow|today|parso|\bkal\b|aaj|परसों|कल|आज|மறுநாள்|நாளை|இன்று|(mon|tues|wednes|thurs|fri|satur|sun)day/i.test(t)
    if (said && !slot && !/\b\d{6}\b|\?|match|score|cricket|weather|मैच|மேட்ச்/i.test(t)) { c.dayText = t; return { action: 'need_time' } }
    if (slot && !said) { if (!c.dayText) return { action: 'need_day' }; t = c.dayText + ' ' + t }
    if (slot) {
        delete c.dayText
        const wd = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'].findIndex(w => t.toLowerCase().includes(w))
        let day = t.match(/\d{4}-\d\d-\d\d/)?.[0] || (wd >= 0 ? slots(now).find(d => new Date(d).getUTCDay() === wd) || 'none' : null) || date(/ఎల్లుండి|day after tomorrow|parso|परसों|மறுநாள்/i.test(t) ? 2 : /రేపు|tomorrow|\bkal\b|कल|நாளை/i.test(t) ? 1 : /ఈరోజు|today|aaj|आज|இன்று/i.test(t) ? 0 : 5, now)
        return slots(now).includes(day) ? { action: 'reattempt', body: { date: day, slot, note: 'Confirmed via chat' } } : { action: 'invalid' }
    }
    if (/reschedul|(change|another|new).{0,20}(delivery )?(time|date|day|slot)/i.test(t)) return { action: 'invalid' }
    const pin = t.match(/\b\d{5,6}\b/)?.[0]
    if (pin || /చిరునామా|అడ్రస్|address|पता|முகவரி/i.test(t)) {
        let match = t.match(/((?:(?:Flat|House|Plot)\s*\d+|[A-Z]-\d+|\d+\w*)\s*,.+?),\s*(?:near |landmark )?([^,]+?),\s*(?:(?:pin(?:code)?|पिनकोड|பின்கோடு)\s*)?\d{5,6}/i)
        let body = match ? { line1: match[1], landmark: match[2].replace(/ (ke paas|के पास|அருகில்)$/i, ''), city: c.address.city, pincode: pin } : { ...c.draft, pincode: pin }
        if (!match && pin) {
            const parts = t.split(',').map(x => x.trim()).filter(Boolean)
            const i = parts.findIndex(x => /^(near|landmark|opp(osite)?\.?|behind|beside|next to)\b/i.test(x))
            if (i > 0 && /\d/.test(parts.slice(0, i).join())) body = { line1: parts.slice(0, i).join(', '), landmark: parts[i].replace(/^(near|landmark)\s*/i, ''), city: c.address.city, pincode: pin }
        }
        if (!match && pin && !body.landmark) {
            const rest = t.replace(/(?:(?:my\s+)?(?:pin\s*code|pincode|pin)\s*(?:is|no\.?|number|:|-)?\s*)?\b\d{5,6}\b/i, '').replace(/[\s,.;:-]+$/, '').trim()
            if (rest.length >= 12 && /\d|,/.test(rest)) body = { line1: rest, landmark: '', city: c.address.city, pincode: pin }
        }
        c.draft = body
        return body.line1 && /^[1-9]\d{5}$/.test(pin) ? { action: 'address_update', body } : { action: 'address' }
    }
    if (/busy|missed|not home|office|at work|later|again|retry|delivery|deliver|घर पर नहीं|बाहर|व्यस्त|दोबारा|डिलीवरी|లేను|బయట|ఆఫీస్|మళ్లీ|మళ్ళీ|డెలివరీ|బిజీ/i.test(t)) return { action: 'retry' }
    return { action: 'redirect' }
}
export function describe(c, p) {
    let b = p.body
    return p.action === 'reattempt' ? b.date + ' · ' + say(c, b.slot) : p.action === 'address_update' ? [b.line1, b.landmark, b.city, b.pincode].filter(Boolean).join(', ') : say(c, p.action)
}

export function followUp(c, now) {
    if (c.status !== 'Waiting' || now - (c.activity || c.started) < 1800000) return
    if (c.reminded) { c.status = 'Needs agent'; return 'handoff' }
    c.reminded = true; c.activity = now
    return 'reminder'
}
