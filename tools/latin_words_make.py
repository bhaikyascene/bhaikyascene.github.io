import json,sys
from indic_transliteration import sanscript as S
DEV={'donkey':'डॉन्की','x':'एक्स','youtube':'यूट्यूब','spotify':'स्पॉटिफ़ाई','netflix':'नेटफ़्लिक्स','instamart':'इन्स्टामार्ट',
'responsibilty':'रिस्पॉन्सिबिलिटी','responsibility':'रिस्पॉन्सिबिलिटी','arrovo':'एरोवो','openai':'ओपन एआई','mrbeast':'मिस्टर बीस्ट','kg':'किलो',
'absolute':'एब्सोल्यूट','chatgpt':'चैट जीपीटी','jahn':'जान','boat':'बोट','akrixx':'एक्रिक्स','father':'फ़ादर','mother':'मदर','r':'आर',
'wallstreetbets':'वॉल स्ट्रीट बेट्स','purplle':'पर्पल','ophiorrhiza':'ओफ़ियोराइज़ा','pemae':'पेमाए','arirang':'अरिरंग','foundation':'फ़ाउन्डेशन',
'fandation':'फ़ाउन्डेशन','dinner':'डिनर','your':'योर','way':'वे','shorts':'शॉर्ट्स','wrapped':'रैप्ड','dogecoin':'डॉजकॉइन','com':'डॉट कॉम',
'nascar':'नैस्कार','swiggy':'स्विगी','ezhuthachan':'एळुत्तच्चन','washington':'वॉशिंगटन','whatsapp':'वॉट्सऐप','taiwania':'ताइवानिया',
'ml':'मिलीलीटर','youtuber':'यूट्यूबर','stan':'स्टैन','tweeter':'ट्वीटर','indian':'इन्डियन','rolling':'रोलिंग','loud':'लाउड','scary':'स्केरी',
'picture':'पिक्चर','kurkure':'कुरकुरे','koffee':'कॉफ़ी','with':'विद','karan':'करण','s':'एस','got':'गॉट','latent':'लेटेन्ट','aura':'ऑरा',
'tour':'टूर','megaverse':'मेगावर्स','pm':'पीएम','man':'मैन','sports':'स्पोर्ट्स','citroen':'सिट्रोएन','basalt':'बसाल्ट','km':'किलोमीटर',
'g':'जी','ebay':'ईबे','influencer':'इन्फ़्लुएन्सर','awards':'अवॉर्ड्स','cyber':'साइबर','park':'पार्क','comedy':'कॉमेडी','circus':'सर्कस',
'rd':'आरडी','runway':'रनवे','morung':'मोरुंग','super':'सुपर','deluxe':'डीलक्स','handsome':'हैन्डसम','flux':'फ़्लक्स','theory':'थ्योरी',
'unhype':'अनहाइप','eagles':'ईगल्स','panthers':'पैन्थर्स','last':'लास्ट','stands':'स्टैन्ड्स','open':'ओपन','house':'हाउस','swingers':'स्विंगर्स',
'galaxy':'गैलेक्सी','india':'इन्डिया','home':'होम','wifi':'वाईफ़ाई',
'kerala':'केरला','riding':'राइडिंग','a':'ए','enthusiast':'एन्थूज़ियास्ट','in':'इन','of':'ऑफ़','bombay':'बॉम्बे','just':'जस्ट',
'things':'थिंग्स','raja':'राजा','svanberg':'स्वानबर्ग','undercoveroliviaa':'अन्डरकवर ओलिविया',
'gaphel':'गाफेल','tsering':'छेरिंग','thevoiceofvarsha':'द वॉइस ऑफ़ वर्षा','iampriyankadey':'आई एम प्रियंका डे','assam':'असम','enquiry':'इन्क्वायरी','iit':'आईआईटी','the':'द','ai':'एआई','waitformine':'वेट फ़ॉर माइन','kbc':'केबीसी','ians':'आईएएनएस','gen':'जेन','z':'ज़ी','act':'ऐक्ट','pti':'पीटीआई','irctc':'आईआरसीटीसी','e':'ई','bgmi':'बीजीएमआई','goat':'गोट','nodwin':'नॉडविन','retired':'रिटायर्ड','from':'फ़्रॉम','ipl':'आईपीएल','to':'टू','play':'प्ले','games':'गेम्स','sr':'सीनियर','ctv':'सीटीवी','how':'हाउ','d':'डी','ilt':'आईएलटी','adkriders':'एडीके राइडर्स','iamsrk':'आई एम एसआरके','dsa':'डीएसए','scoutop':'स्काउट ओपी','ishehnaaz':'आई शहनाज़','gill':'गिल','what':'व्हॉट','up':'अप','my':'माय','gang':'गैंग','welcome':'वेलकम','hood':'हुड','biggboss':'बिग बॉस','allwyn':'ऑलविन','coinweek':'कॉइन वीक','ngc':'एनजीसी','pluribus':'प्लूरिबस','unum':'ऊनम','mint':'मिंट','error':'एरर','news':'न्यूज़','blinkit':'ब्लिंकिट','pnr':'पीएनआर','dpa':'डीपीए'}
SC={'bn':S.BENGALI,'as':S.BENGALI,'gu':S.GUJARATI,'pa':S.GURMUKHI,'or':S.ORIYA,'ta':S.TAMIL,'kn':S.KANNADA,'ml':S.MALAYALAM}
CONS=set('कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहळ')
def conv(w,l):
    if l in ('hi','mr'):return w
    w=w.replace('़','').replace('ॉ','ो').replace('ॅ','े').replace('ऑ','ओ').replace('ऐ','ए')
    if l in ('ta','kn','ml','or'):   # say the last consonant without a vowel after it
        w=' '.join(x+'्' if x and x[-1] in CONS else x for x in w.split(' '))
    if l=='as':w=w.replace('व','\ue000')
    if l=='pa':w=w.replace('ं','ं')
    o=S.transliterate(w,S.DEVANAGARI,SC[l])
    if l=='as':o=o.replace('র','ৰ').replace('\ue000','ৱ')
    if l=='ta':
        import re
        o=re.sub(r'(?<=\S)ந','ன',o).replace('ன்ட','ண்ட')
    if l=='or':o=o.replace('ଵ','ୱ')
    return o
out={l:{k:conv(v,l) for k,v in DEV.items()} for l in ['hi','mr','bn','as','gu','pa','or','ta','kn','ml']}
json.dump(out,open(sys.argv[1],'w',encoding='utf-8'),ensure_ascii=False,indent=0)
for l in out:print(l,out[l]['foundation'],out[l]['whatsapp'],out[l]['donkey'],out[l]['runway'])
