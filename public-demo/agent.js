
// Only these fixed signals cross the provider boundary. Never include raw chat or shipment fields.
const signals = {
 missed:/missed|failed|छूट|नहीं मिला|మిస్|రాలేదు|కుదరలేదు|தவற/i,
 unavailable:/busy|at work|away|office|meeting|not home|बाहर|व्यस्त|घर पर नहीं|లేను|బయట|ఆఫీస్|బిజీ|வேலை/i,
 retry:/again|another|retry|come|later|deliver|दोबारा|फिर से|भेज|मिलेगा|डिलीवरी|మళ్ళీ|మళ్లీ|పంప|డెలివరీ|రండి|మరలా|மீண்டும்/i,
 timing:/when|time|date|slot|late|कब|समय|कितने बजे|ఎప్పుడు|సమయం|ఎన్ని గంట|எப்போது/i,
 cash:/cash|money|card|pay|नकद|पैसे|भुगतान|డబ్బు|నగదు|చెల్లి|క్యాష్|பணம்/i,
 help:/help|problem|issue|confused|मदद|दिक्कत|समस्या|సహాయం|సమస్య|ఉதவி/i,
 refusal:/refuse|reject|decline|नहीं लेना|వద్దు|వద్దనుకుంటున్నాను/i,
 delay:/waiting|delayed|still|late|इंतजार|देरी|ఆలస్యం|ఎదురు/i
}
const languageNames={en:'English',hi:'Hindi in Devanagari',te:'Telugu in Telugu script',hinglish:'Hinglish in Roman script',ta:'Tamil in Tamil script'}
const scripts={en:/[a-z]/i,hi:/[ऀ-ॿ]/,te:/[ఀ-౿]/,ta:/[஀-௿]/,hinglish:/[a-z]/i}
const sampleQuestions={
 en:'Which day and time would work for another delivery attempt?',
 hi:'दोबारा डिलीवरी के लिए कौन सा दिन और समय ठीक रहेगा?',
 te:'మళ్లీ డెలివరీ చేయడానికి ఏ రోజు, ఏ సమయం మీకు అనుకూలంగా ఉంటుంది?',
 ta:'மீண்டும் டெலிவரி செய்ய எந்த நாள், நேரம் வசதியாக இருக்கும்?',
 hinglish:'Dobara delivery ke liye kaunsa din aur time theek rahega?'
}
function safeQuestion(text,lang){
 if(typeof text!=='string'||text.length>220||!scripts[lang].test(text)||!/[?？]$/.test(text))return false
 if(/money back|coupon|paise (wapas|vapas)|chhoot|muft|रिफ़ंड|रीफंड|डिस्काउंट|धनवापसी|பணத்தை.{0,3}திரு|பணம் திரு|ரீஃபண்ட்|சலுகை|డబ్బు(లు)? తిరిగి|రాయితీ/i.test(text))return false
 if(/[0-9@<>:/\n]|https|otp|pin|bank|refund|discount|free|cashback|guarantee|booked|confirmed|cancelled|scheduled|promise|रिफंड|छूट|मुफ्त|बुक|पक्का|गारंटी|पैसे वापस|ఉచిత|రిఫండ్|రీఫండ్|తగ్గింపు|ఖాయం|హామీ|బుక్|தள்ளுபடி|இலவச/i.test(text))return false
 return !Object.entries(scripts).some(([code,re])=>!['en','hinglish',lang].includes(code)&&re.test(text))
}
export async function assist(env,text,language,report=()=>{}){
 const key=env.AGENT_API_KEY,model=env.AI_MODEL?.trim()||'openrouter/free'
 if(!key||!(model==='openrouter/free'||/^[\w.-]+\/[\w.-]+:free$/.test(model))){report('missing key or non-free model');return null}
 const lang=Object.hasOwn(languageNames,language)?language:'en'
 const hints=Object.keys(signals).filter(k=>signals[k].test(text))
 if(!hints.length)return null
 const example=sampleQuestions[lang]
 const prompt='You are a failed-delivery chat assistant. Write one short natural question in '+languageNames[lang]+'. Only ask which day or time suits a retry, whether the customer wants online payment, or what delivery help they need. No claims about shipment status, promises, refunds, discounts, links, personal details, dates or numbers. End with ?. Output only the question. When the customer missed delivery or was unavailable, use this exact question: '+example
 try{
 const r=await fetch('https://openrouter.ai/api/v1/chat/completions',{method:'POST',signal:AbortSignal.timeout(3500),headers:{Authorization:'Bearer '+key,'Content-Type':'application/json'},body:JSON.stringify({model,temperature:0.2,max_tokens:120,reasoning:{enabled:false},messages:[{role:'system',content:prompt},{role:'user',content:JSON.stringify({hints})}]})})
 if(!r.ok){report('HTTP '+r.status);return null}
 const reply=(await r.json()).choices?.[0]?.message?.content?.trim()
 if(!safeQuestion(reply,lang)||lang==='te'&&!/డెలివరీ|చెల్లి|సహాయ|సమయం|రోజు/.test(reply)){report('invalid response');return null}
 report('OpenRouter')
 return sampleQuestions[lang]
 }catch(e){report('provider unavailable');return null}
}

