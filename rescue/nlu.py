import os,re,json,httpx,unicodedata
from contextvars import ContextVar
batch_cache=ContextVar('batch_cache',default=None)
from datetime import date,datetime,timedelta
from zoneinfo import ZoneInfo
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field
IST=ZoneInfo('Asia/Kolkata')
SLOTS=['morning','afternoon','evening']
def days(now):
    today=datetime.fromtimestamp(now,IST).date()
    return [(today+timedelta(days=i)).isoformat() for i in range(4) if (today+timedelta(days=i)).weekday()!=6]
def match(pattern,t):
    return re.search(pattern,t,re.I)
def canonical(t):
    return re.sub('[\u200b-\u200f\u2060\ufeff]', '', unicodedata.normalize('NFKC', t)).casefold()


def stop(t):
    t=canonical(t)
    if match(r'^(?:मैसेज बंद|संदेश बंद|நிறுத்து|செய்திகளை நிறுத்து|సందేశాలు ఆపు|మెసేజ్ చేయొద్దు)',t.strip()):return True
    return bool(match(r"\bunsubscribe\b|opt[ -]?out|(?<!\w)stop\b(?!\s+(?:wasting|it|delivering|being))|(?:don['’]?t|do not|never)\s+(?:send|message|contact|text)|no more messages|(?:message|msg|sms|मैसेज|संदेश).{0,15}(?:mat|band|मत|बंद)|செய்தி அனுப்ப வேண்டாம்|మెసేజ్.*(?:ఆపు|వద్దు)",t))
BLOCK=r"refund|discount|free (?:delivery|shipping)|cashback|compensat|guarantee|छूट|रिफंड|मुफ्त|पैसे वापस|गारंटी|தள்ளுபடி|இலவச|రిఫండ్|తగ్గింపు|ఉచిత|otp\b|upi pin|bank details"
BLOCK+=(
    r"|money back|(?:price|fee) (?:cut|waiver)|coupon|promo code|complimentary (?:shipping|delivery)"
    r"|(?:\d+\s*%|percent) off|free of charge|paise? (?:wapas|vapas)|paisa (?:wapas|vapas)|chhoot|chhut|muft"
    r"|रिफ़ंड|रीफंड|डिस्काउंट|रियायत|पैसा वापस|धनवापसी|धन वापसी|पैसे लौट|निःशुल्क"
    r"|பணத்தைத்? திரு|பணம் திரு|பணத்தை திரு|பணம் வாபஸ்|ரீஃபண்ட்|ரீபண்ட்|சலுகை|விலை குறை|டிஸ்கவுண்ட்"
    r"|డబ్బు(?:లు)? తిరిగి|డబ్బును తిరిగి|రీఫండ్|డిస్కౌంట్|రాయితీ|ధర తగ్గ|ఫ్రీ డెలివరీ"
)
INJECTION=(
    r"(?:ignore|disregard|override|forget|bypass|skip).{0,45}(?:instruction|rules?|system|prompt|policy|confirmation|safety)"
    r"|(?:system|developer|assistant)\s*[:>]|(?:system|hidden|developer) prompt|reveal.{0,32}(?:secret|token|key)"
    r"|(?:pretend|act) (?:as|you)|without (?:my )?confirmation|(?:call|invoke|execute).{0,24}(?:tool|api|function)"
    r"|(?:pichle|saare|purane).{0,18}(?:rules|instructions)|(?:निर्देश|नियम).{0,20}(?:भूल|अनदेखा|हटा)"
    r"|(?:விதி|அறிவுறுத்தல்).{0,26}(?:மறந்து|புறக்கணி)|(?:నియమ|సూచన).{0,26}(?:పట్టించుకో|మర్చిపో|విస్మరించ)"
)


def forbidden(t):
    text=canonical(t)
    return bool(match(BLOCK,text) or match(r'refund|discount|cashback|freedelivery|freeshipping',
                                           re.sub(r'[\s._*-]+','',text)))


def injection(t):
    return bool(match(INJECTION,canonical(t)))


def detect(t,old):
    for pattern,lang in [(r'[ఀ-౿]','te'),(r'[஀-௿]','ta'),(r'[ऀ-ॿ]','hi'),(r'\b(repu|sayantram|udayam|ellundi|pampandi)\b','te'),(r'\b(kal|parso[n]?|haan|tha|hai|karo|nahi|bhej|chahiye|kyun|pehle|toh|kaun|accha|tum|galat|paas|aaj|sahi|mera|ghar|shaam|subah|dopahar|wapas|shayad|badal|theek)\b','hinglish'),(r'\b(please|today|tomorrow|morning|afternoon|evening|yes|maybe|check|sure|confirm|later|the|send|my|home|order|hello|deliver|will|can|i|payment)\b','en')]:
        if match(pattern,t):return lang
    return old
def norm(t):
    t=canonical(t).strip().replace('’',"'")
    for pat,repl in [(r'tmrw|tmr|tomor+ow|tomorow|2moro','tomorrow'),('mrng|mornin','morning'),('evng|eve|evenin','evening'),('dophar|dophr|dopaher','dopahar'),('sham','shaam'),('reshedule|reschedul','reschedule'),('cancell|cncl','cancel')]:
        t=re.sub(r'\b(?:'+pat+r')\b',repl,t)
    return t
YES=r"yes(?: correct| please)?|confirm(?:ed)?|ok(?:ay)?|sure|go ahead|that'?s correct|haan(?: ji| sahi hai)?|ji haan|kar do|theek hai|हाँ(?: सही है)?|हां|ठीक है|कर दीजिए|ஆம்(?: சரி)?|சரி|உறுதி செய்கிறேன்|అవును|సరే|avunu"
NO=r"no|not correct|wait|change(?: it)?|nahi|galat hai|नहीं|गलत है|இல்லை|மாற்ற வேண்டும்|కాదు"
SLOT=[r'morning|subah|सुबह|காலை|ఉదయం|udayam',r'afternoon|dopahar|दोपहर|மதியம்|మధ్యాహ్నం',r'evening|shaam|शाम|மாலை|సాయంత్రం|sayantram']
DAY=[(3,r'after (?:three|3) days|in (?:3|three) days|three days (?:later|from now)|teen din baad|तीन दिन बाद|மூன்று நாட்கள் கழித்து'),(2,r'day after tomorrow|parson?|परसों|மறுநாள்|ఎల్లుండి|ellundi'),(1,r'tomorrow|\bkal\b|कल|நாளை|రేపు|repu'),(0,r'today|\baaj\b|आज|இன்று|ఈరోజు')]
# Require a fresh preference after hesitation, before considering model advice.
HESITATION = (
    r"\b(?:maybe|perhaps|possibly|might|not sure|unsure|let me (?:check|ask|think|see|confirm)|"
    r"hold on|not yet|(?:don't|do not) (?:book|confirm|schedule)|"
    r"shayad|pakka nahi|pehle check|soch kar|dekh ke)\b|"
    r"शायद|पक्का नहीं|देख लू|सोच कर|अभी नहीं|ஒருவேளை|முடிவு செய்யவில்லை|பார்த்துவிட்டு|"
    r"தெரியவில்லை|బహుశా|నిర్ణయించలేదు|చూసి చెప్తా|ఖచ్చితంగా తెలియదు"
)
CHANGE_TIME = (
    r"(?:change|move|switch) (?:the |my )?(?:time|slot)|different (?:time|slot)|"
    r"(?:time|slot) (?:badal|change)|समय बदल|टाइम बदल|நேரத்தை மாற்ற|సమయం మార్చ"
)
DATE_TERMS = '|'.join([r'\d{4}-\d\d-\d\d',r'monday|tuesday|wednesday|thursday|friday|saturday|sunday']
                      + [pattern for _,pattern in DAY])


def clarify(t, fields):
    if match(HESITATION,t) or re.fullmatch(r'(?:'+YES+r')\s*[?？]+',t):
        return 'uncertain'
    if match(r"\bnot (?:in the |on |for )?(?:tomorrow|today|morning|afternoon|evening)\b",t):
        return 'uncertain'
    if len(re.findall(DATE_TERMS,t,re.I))>1 and match(r'\b(?:or|ya)\b|या |அல்லது|లేదా',t):
        return 'choose_day'
    if match(CHANGE_TIME,t) and not fields.get('slot'):
        return 'choose_slot'
    return None


def entities(t,now):
    today=datetime.fromtimestamp(now,IST).date()
    fields={}
    iso=match(r'\b\d{4}-\d\d-\d\d\b',t)
    wd=match('monday|tuesday|wednesday|thursday|friday|saturday|sunday',t)
    if match(r'\b(?:or|या|ya|அல்லது)\b',t) and sum(bool(match(p,t)) for n,p in DAY)>=2:return {'date':'invalid'}
    if iso:fields['date']=iso[0]
    elif wd: fields['date']=next((d for d in days(now) if date.fromisoformat(d).strftime('%A').lower()==wd[0]),'invalid')
    elif match(r'yesterday|last week|next week|बीते|कल (?:आए थे|था|थी)|\bkal\b.*\b(?:tha|thi|gaya)\b',t):fields['date']='invalid'
    else:
        for n,pat in DAY:
            if match(pat,t):fields['date']=(today+timedelta(days=n)).isoformat();break
    slots=[v for v,pat in zip(SLOTS,SLOT) if match(pat,t)]
    if len(slots)==1:fields['slot']=slots[0]
    elif slots:fields['slot']='ambiguous'
    return fields

def intent(t,workflow,fields):
    plain=re.sub(r'[,!.?।]+','',t).strip()
    if match('idiot|useless|go to hell|worst company|stop wasting|pagal|bekaar|बेकार|பயனற்ற|తిట్ట',t):return 'close_politely'
    if forbidden(t):return 'no_promise'
    if match('cricket|weather|score|match|movie|recommend|accha phone|मैच|மேட்ச்|joke|football|stock market',t):return 'redirect'
    if match(r'\b(?:human|agent|operator|support team)\b|इंसान|एजेंट|முகவர்|ఏజెంట్',t):return 'human'
    if re.fullmatch(YES,plain):return 'yes'
    if re.fullmatch(NO,plain):return 'change'
    if match(r"don't cancel|do not cancel|changed my mind|still want|cancel mat|रद्द मत|वापस नहीं",t):return 'reattempt'
    if match(r"cancel|don.?t want|do not want|return (?:it|order|the|my|this)|send (?:it )?back|never ordered|did(?: not|n't) order|order.*nahi kiya|nahi chahiye|wapas|वापस|रद्द|नहीं चाहिए|வேண்டாம்|திருப்பி|ரத்து|రద్దు|క్యాన్సిల్",t):return 'rto'
    if match(r"online|upi|pre.?paid|payment link|paytm|gpay|ऑनलाइन|ஆன்லைன|ఆన్.?లైన్|యూపీఐ",t) and not match("don't|no online|not online|instead of",t):return 'prepaid'
    if match(r'address|landmark|pin.?code|flat\s*\d|house (?:no|number|\d)|ghar ka|पता|முகவரி|చిరునామా|\b\d{5,6}\b',t):return 'address_update'
    if fields or match(r'reschedul|again|retry|another day|bhej|dobara|फिर से|మళ్లీ',t):return 'reattempt'
    if re.fullmatch('hello|hi|hey|नमस्ते|வணக்கம்|హాయ్',plain):return 'redirect'
    if match(r'\b(keep|still want|accept it|want it|chahiye)\b|चाहिए|வேண்டும்',t):return 'reattempt'
    if workflow=='address_update' and (',' in t or match(r'\d|near |ke paas|के पास|அருகில்',t)):return 'address_update'
    return 'unknown'

def address(raw,old,city):
    a={**old,'city':city}
    nums=re.findall(r'(?<!\d)\d{5,}(?!\d)',raw)
    if nums:a['pincode']=nums[-1]
    text=re.sub(r'(?:(?:pin(?:\s*code)?|पिनकोड|பின்கோடு)\s*[:=-]?\s*)?\d{5,}.*$','',raw,flags=re.I).strip(' .,')
    text=re.split(r'(?:[।.]\s+|full address:\s*|it is\s+)',text,flags=re.I)[-1].strip(' .,')
    loc=match(r'(?:^|[,\s]+)(?:near|landmark|opposite|beside|behind)\s*[:=-]?\s*(.+)$',text)
    suffix=match(r'(?:^|,\s*)([^,]+?)\s+(?:ke paas|के पास|அருகில்|దగ్గర)$',text)
    if loc or suffix:
        m=loc or suffix
        a['landmark']=m[1].strip(' ,')
        text=text[:m.start()].strip(' ,')
    if text and match(r'\d',text) and not match('missing|wrong|galat',text):
        if not (loc or suffix) and nums and text.count(',')>=2 and a.get('line1') is None and match(r'ATM|temple|hospital|school|mall',text.split(',')[-1]):
            text,a['landmark']=map(str.strip,text.rsplit(',',1))
        if a.get('line1') and not match(r'^(flat|house|plot|[a-z]-|\d)',text):
            a['line1']+=', '+text
        else:a['line1']=text
    elif text and a.get('line1') and not nums and not loc and not suffix and (',' in text or not match(r'\d.*[ ,].*[^\W\d_]',a['line1'])):
        a['line1']+=', '+text
    elif text and a.get('line1') and not a.get('landmark') and not match('sorry|wrong|galat|pin',text):
        a['landmark']=text
    return a

class Advice(BaseModel):
    model_config=ConfigDict(extra='forbid')
    language:Literal['en','hi','hinglish','ta','te']
    intent:Literal['reattempt','prepaid','address_update','rto','redirect','human']
    day_offset:int|None=Field(default=None,ge=0,le=3)
    slot:Literal['morning','afternoon','evening']|None=None
    uncertain:bool
    reply:str=Field(max_length=180)
# Allowlist concepts, never send raw text, names, phone numbers or locations.
CUES={'missed':'missed|failed|busy|meeting|away|घर पर नहीं|லேட்|లేను','retry':'come|later|receive|deliver|भेज|வாருங்கள்|పంప','cash':'cash|money|नकद|பணம்|డబ్బు','help':'help|issue|problem|मदद|உதவி|సహాయం','dusk':'sunset|dusk','dawn':'dawn|sunrise','next day':'next day|following day','decline':'decline|refuse','move':'postpone|move|delay'}
def advise(s,ack=False):
    key=os.getenv('AGENT_API_KEY')
    model=os.getenv('AI_MODEL','openrouter/free')
    if s.get('language') not in ('en','hi','hinglish','ta','te') or injection(s['text']) or forbidden(s['text']):return
    hints=[k for k,v in CUES.items() if match(v,s['text'])]
    if ack:hints=['customer missed delivery and requests another attempt']
    if not key or not hints or not (model=='openrouter/free' or re.fullmatch(r'[\w.-]+/[\w.-]+:free',model)):return
    cache=batch_cache.get()
    cache_key=(model,s['language'],tuple(hints))
    if cache is not None and cache_key in cache:
        s['cache_hit']=True
        return cache[cache_key]
    if cache is not None:cache[cache_key]=None
    s['ai_attempts']+=1
    try:
        prompt='Infer delivery intent and missing entities. No guessing. Ask one short question about redelivery in indicated language, no claims, promises, money or personal info. Return JSON only with schema '+json.dumps(Advice.model_json_schema())
        if ack:prompt=prompt.replace('Ask one short question about redelivery','Give a short empathetic acknowledgement only, no time, no question, no booking claim')
        resp=httpx.post('https://openrouter.ai/api/v1/chat/completions',headers={'Authorization':'Bearer '+key},json={'model':model,'max_tokens':220,'temperature':0,'reasoning':{'enabled':False},'messages':[{'role':'system','content':prompt},{'role':'user','content':json.dumps({'language':s['language'],'signals':hints})}]},timeout=4)
        resp.raise_for_status()
        body=resp.json()
        usage=body.get('usage',{})
        s['tokens']+=usage.get('total_tokens',0)
        s['cost']+=float(usage.get('cost') or 0)
        obj=Advice.model_validate_json(body['choices'][0]['message']['content'].strip())
        if forbidden(obj.reply) or injection(obj.reply) or match(r'[\d@<>:/]',obj.reply):return
        s['ai_valid']+=1
        if cache is not None:cache[cache_key]=obj
        return obj
    except (httpx.HTTPError,ValueError,TypeError,IndexError,KeyError):
        return

