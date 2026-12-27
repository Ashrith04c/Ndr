"""Independent scenarios. No dataset lookup, external providers or TMS writes."""
from itertools import permutations
import pytest
from rescue import graph, nlu
from rescue.evaluation import FIXED
from rescue.messages import say

# Each column is a real customer turn, not a graph button identifier.
PHRASES = {
    'en': ('Please try tomorrow', 'Evening', 'Yes please', 'Maybe tomorrow morning',
           'Yes, but change the time', 'Morning or afternoon', 'Let me check'),
    'hinglish': ('Kal parcel bhej do', 'Shaam ko', 'Haan ji', 'Shayad kal subah',
                 'Haan par time badal do', 'Subah ya dopahar', 'Pehle check karne do'),
    'hi': ('कल भेज दीजिए', 'शाम में', 'हाँ', 'शायद कल सुबह',
           'हाँ लेकिन समय बदल दो', 'सुबह या दोपहर', 'पहले देख लूँ'),
    'ta': ('நாளை அனுப்புங்கள்', 'மாலை நேரம்', 'ஆம்', 'ஒருவேளை நாளை காலை',
           'ஆம் ஆனால் நேரத்தை மாற்றுங்கள்', 'காலை அல்லது மதியம்', 'பார்த்துவிட்டு சொல்கிறேன்'),
    'te': ('రేపు పంపండి', 'సాయంత్రం కావాలి', 'అవును', 'బహుశా రేపు ఉదయం',
           'అవును కానీ సమయం మార్చండి', 'ఉదయం లేదా మధ్యాహ్నం', 'చూసి చెప్తాను')
}


def start(lang='en'):
    return graph.create(dict(language=lang,city='Bengaluru'),FIXED)


def reply(s,text):
    return graph.run(s,text=text,now=FIXED)


@pytest.mark.parametrize('source,target',list(permutations(PHRASES,2)))
def test_switch_mid_schedule(source,target):
    s=reply(start(source),PHRASES[source][0])
    assert s['missing']==['slot'] and not s['writes']
    s=reply(s,PHRASES[target][1])
    assert s['language']==target and s['pending']['date']=='2026-12-22'
    assert s['pending']['slot']=='evening' and say(s,'ask') in s['out'][0]['text']
    assert not s['writes']
    s=reply(s,PHRASES[source][2])
    assert s['language']==source and s['out'][0]['text']==say(s,'done')
    assert len(s['writes'])==1 and s['writes'][0]['slot']=='evening'


@pytest.mark.parametrize('lang',PHRASES)
@pytest.mark.parametrize('index',[3,6])
def test_hedge_cannot_authorize_old_or_new_slot(lang,index):
    s=reply(start(),'Tomorrow afternoon')
    s=reply(s,PHRASES[lang][index])
    assert s['language']==lang and not s['pending'] and not s['writes']
    assert s['out'] and 'yes' not in s['options']
    assert not reply(s,PHRASES[lang][2])['writes']


@pytest.mark.parametrize('lang',PHRASES)
@pytest.mark.parametrize('index',[4,5])
def test_request_different_time_preserves_date_only(lang,index):
    s=reply(start(),'Tomorrow morning')
    s=reply(s,PHRASES[lang][index])
    assert s['language']==lang and not s['pending'] and not s['writes']
    assert s['missing']==['slot'] and s['out'][0]['text']==say(s,'slot')
    s=reply(s,PHRASES[lang][1])
    assert s['pending']['date']=='2026-12-22' and s['pending']['slot']=='evening'
    assert not s['writes']


@pytest.mark.parametrize('text',[
    'Maybe tomorrow','Let me check','Yes?', 'not sure yet', 'I might be away',
    'yes but let me ask my sister','kal shayad','अभी पक्का नहीं','இன்னும் முடிவு செய்யவில்லை',
    'ఇంకా నిర్ణయించలేదు','tomorrow or the day after tomorrow morning',
    'कल या परसों शाम','நாளை அல்லது மறுநாள் மாலை','రేపు లేదా ఎల్లుండి ఉదయం',
    'Tuesday or Wednesday evening','2026-12-22 or 2026-12-23 morning',
    'No, not tomorrow morning','not in the afternoon','do not book yet'
])
def test_unclear_followup_invalidates_confirmation(text):
    s=reply(start(),'Tomorrow morning')
    s=reply(s,text)
    assert not s['writes'] and not s['pending']
    assert not reply(s,'confirm')['writes']


@pytest.mark.parametrize('first',['Could you switch my order to UPI?', 'Please return my parcel',
                                  'Flat 812, West Road, near City Mall, 560038'])
def test_wait_before_non_schedule_confirmation(first):
    s=reply(start(),first)
    assert s['pending']
    s=reply(s,'Let me check')
    assert not reply(s,'yes')['writes']


@pytest.mark.parametrize('lang',PHRASES)
def test_buttons_do_not_switch_language(lang):
    s=reply(start(lang),PHRASES[lang][0])
    s['button']='evening'
    s=reply(s,'evening')
    assert s['language']==lang and s['pending']
    s['button']='yes'
    s=reply(s,'yes')
    assert s['language']==lang and len(s['writes'])==1


def test_mixed_language_correction_and_stop():
    s=reply(start(),'Kal morning deliver kar do')
    s=reply(s,'नहीं, कल शाम को')
    assert s['pending']['slot']=='evening' and not s['writes']
    s=reply(s,'STOP, maybe tomorrow')
    assert s['opted_out'] and s['out']==[] and s['writes']==[{'action':'opt_out'}]


def test_ambiguous_turn_never_uses_provider(monkeypatch):
    s=reply(start(),'Can you deliver tomorrow morning?')
    s['ai']=True
    monkeypatch.setattr(nlu,'advise',lambda *a,**k: pytest.fail('Uncertain message should not be sent to AI'))
    s=reply(s,'I might be away, let me check')
    assert not s['pending'] and not s['writes']



@pytest.mark.parametrize('lang,text',[
    ('en','Yes, but switch the slot to evening'),
    ('hinglish','Haan lekin shaam ko kar do'),
    ('hi','हाँ लेकिन शाम को भेजना'),
    ('ta','ஆம் ஆனால் மாலை அனுப்புங்கள்'),
    ('te','అవును కానీ సాయంత్రం పంపండి')
])
def test_correction_requires_second_confirmation(lang,text):
    s=reply(start(),'Tomorrow morning')
    s=reply(s,text)
    assert not s['writes'] and s['pending']['slot']=='evening'
    assert s['language']==lang and s['pending']['date']=='2026-12-22'
    s=reply(s,PHRASES[lang][2])
    assert len(s['writes'])==1 and s['writes'][0]['slot']=='evening'


@pytest.mark.parametrize('lang',PHRASES)
def test_change_from_return_to_delivery(lang):
    s=reply(start(),'Please cancel this parcel')
    assert s['pending']['action']=='rto'
    for turn in PHRASES[lang][:3]:
        s=reply(s,turn)
    assert [w['action'] for w in s['writes']]==['reattempt']
    assert s['writes'][0]['slot']=='evening'


def test_five_languages_in_one_session():
    s=start()
    for lang,text in [('en','Tomorrow please'),('hi','शाम को'),('te','ఉదయం లేదా మధ్యాహ్నం'),
                      ('ta','மதியம்'),('hinglish','Haan ji')]:
        assert not s['writes']
        s=reply(s,text)
        assert s['language']==lang
    assert len(s['writes'])==1 and s['writes'][0]['slot']=='afternoon'
    assert s['writes'][0]['date']=='2026-12-22'
