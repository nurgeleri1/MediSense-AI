"""Reviewed literal feature mappings; no fuzzy or clinical synonym guessing.

Unlisted model columns stay unknown, and are not used as follow-up questions.
Legacy safety tokens are handled separately from model features.
"""
ROWS = '''
anxiety and nervousness|anxiety|Kaygı ve sinirlilik
depression|depression|Depresif hissetme
shortness of breath|shortness_of_breath|Soluk almada güçlük
sharp chest pain|sharp_chest_pain|Keskin göğüs ağrısı
dizziness|dizziness|Baş dönmesi
insomnia|insomnia|Uykusuzluk
chest tightness|chest_tightness|Göğüste sıkışma
palpitations|palpitations|Çarpıntı
irregular heartbeat|irregular_heartbeat|Düzensiz kalp atımı
breathing fast|breathing_fast|Hızlı nefes alıp verme
hoarse voice|hoarse_voice|Ses kısıklığı
sore throat|sore_throat|Boğaz ağrısı
nasal congestion|blocked_nose|Burun tıkanıklığı
diminished hearing|hearing_difficulty|İşitme güçlüğü
throat feels tight|throat_tightness|Boğazda sıkışma
difficulty in swallowing|difficulty_swallowing|Yutma güçlüğü
cough|cough|Öksürük
retention of urine|retention_of_urine|İdrar yapamama
groin mass|groin_mass|Kasıkta kitle
leg pain|leg_pain|Bacak ağrısı
hip pain|hip_pain|Kalça ağrısı
suprapubic pain|suprapubic_pain|Kasık kemiğinin üstünde ağrı
blood in stool|bloody_stool|Dışkıda kan
swelling of scrotum|scrotal_swelling|Testis torbasında şişlik
pain in testicles|testicular_pain|Testis ağrısı
mass in scrotum|scrotal_mass|Testis torbasında kitle
flatulence|flatulence|Gaz şikâyeti
pus draining from ear|pus_draining_from_ear|Kulaktan irinli akıntı
jaundice|jaundice|Sarılık
white discharge from eye|white_eye_discharge|Gözden beyaz akıntı
sharp abdominal pain|sharp_abdominal_pain|Keskin karın ağrısı
feeling ill|malaise|Genel kırgınlık
vomiting|vomiting|Kusma
headache|headache|Baş ağrısı
nausea|nausea|Bulantı
diarrhea|diarrhoea|İshal
vaginal itching|vaginal_itching|Vajinal kaşıntı
painful urination|painful_urination|İdrar yaparken ağrı
involuntary urination|involuntary_urination|İstemsiz idrar kaçırma
pain during intercourse|pain_during_intercourse|Cinsel ilişki sırasında ağrı
frequent urination|frequent_urination|Sık idrara çıkma
lower abdominal pain|lower_abdominal_pain|Alt karın ağrısı
upper abdominal pain|upper_abdominal_pain|Üst karın ağrısı
vaginal discharge|vaginal_discharge|Vajinal akıntı
blood in urine|blood_in_urine|İdrarda kan
hot flashes|hot_flashes|Sıcak basması
intermenstrual bleeding|intermenstrual_bleeding|Adetler arasında kanama
hand or finger pain|hand_or_finger_pain|El veya parmak ağrısı
wrist pain|wrist_pain|El bileği ağrısı
hand or finger swelling|hand_or_finger_swelling|El veya parmakta şişlik
arm pain|arm_pain|Kol ağrısı
wrist swelling|wrist_swelling|El bileğinde şişlik
arm stiffness or tightness|arm_stiffness|Kolda sertlik veya gerginlik
arm swelling|arm_swelling|Kolda şişlik
hand or finger stiffness or tightness|hand_stiffness|El veya parmakta sertlik
toothache|toothache|Diş ağrısı
skin lesion|skin_lesion|Deride lezyon
acne or pimples|acne_or_pimples|Sivilce
facial pain|facial_pain|Yüz ağrısı
mouth ulcer|mouth_sores|Ağız yaraları
skin growth|skin_growth|Deride büyüyen oluşum
diminished vision|diminished_vision|Görmede azalma
double vision|double_vision|Çift görme
pain in eye|pain_in_eye|Göz ağrısı
abnormal movement of eyelid|abnormal_eyelid_movement|Göz kapağında istemsiz hareket
foreign body sensation in eye|foreign_body_eye|Gözde yabancı cisim hissi
swollen lymph nodes|swollen_lymph_nodes|Lenf düğümlerinde büyüme
back pain|back_pain|Sırt ağrısı
neck pain|neck_pain|Boyun ağrısı
low back pain|lower_back_pain|Bel ağrısı
pain of the anus|pain_in_anal_region|Makat bölgesinde ağrı
pelvic pain|pelvic_pain|Pelvik ağrı
vomiting blood|vomiting_blood|Kan kusma
regurgitation|regurgitation|Mide içeriğinin ağza geri gelmesi
burning abdominal pain|burning_abdominal_pain|Karında yanma şeklinde ağrı
restlessness|restlessness|Huzursuzluk
wheezing|wheezing|Hırıltılı solunum
peripheral edema|peripheral_edema|El veya ayakta ödem
neck mass|neck_mass|Boyunda kitle
ear pain|ear_pain|Kulak ağrısı
jaw swelling|jaw_swelling|Çenede şişlik
mouth dryness|dry_mouth|Ağız kuruluğu
neck swelling|neck_swelling|Boyunda şişlik
knee pain|knee_pain|Diz ağrısı
foot or toe pain|foot_or_toe_pain|Ayak veya ayak parmağı ağrısı
ankle pain|ankle_pain|Ayak bileği ağrısı
bones are painful|bone_pain|Kemik ağrısı
knee weakness|knee_weakness|Dizde güçsüzlük
elbow pain|elbow_pain|Dirsek ağrısı
knee swelling|knee_swelling|Dizde şişlik
skin moles|skin_moles|Ciltte ben
knee lump or mass|knee_mass|Dizde kitle
weight gain|weight_gain|Kilo alma
leg swelling|swollen_legs|Bacaklarda şişme
foot or toe swelling|foot_or_toe_swelling|Ayak veya ayak parmağında şişlik
heartburn|heartburn|Mide yanması
muscle pain|muscle_pain|Kas ağrısı
difficulty eating|difficulty_eating|Yemek yemede güçlük
vaginal pain|vaginal_pain|Vajinal ağrı
vaginal redness|vaginal_redness|Vajinal kızarıklık
vulvar irritation|vulvar_irritation|Vulvada tahriş
weakness|weakness|Güçsüzlük
decreased heart rate|decreased_heart_rate|Kalp hızında azalma
increased heart rate|fast_heart_rate|Kalp atımında hızlanma
bleeding or discharge from nipple|nipple_discharge|Meme ucundan kanama veya akıntı
ringing in ear|ringing_in_ear|Kulak çınlaması
plugged feeling in ear|plugged_ear|Kulakta tıkanıklık hissi
itchy ear(s)|ear_itching|Kulakta kaşıntı
frontal headache|frontal_headache|Alın bölgesinde baş ağrısı
fluid in ear|fluid_in_ear|Kulakta sıvı
neck stiffness or tightness|neck_tension|Boyunda gerginlik
spots or clouds in vision|spots_in_vision|Görüşte lekeler veya bulutlanma
eye redness|redness_of_eyes|Gözlerde kızarıklık
lacrimation|eye_tearing|Göz yaşarması
itchiness of eye|itchy_eyes|Gözlerde kaşıntı
eye burns or stings|eye_burning|Gözde yanma veya batma
itchy eyelid|itchy_eyelid|Göz kapağında kaşıntı
decreased appetite|loss_of_appetite|İştahsızlık
excessive appetite|excessive_hunger|Aşırı açlık
loss of sensation|loss_of_sensation|Duyu kaybı
paresthesia|tingling|Karıncalanma
side pain|flank_pain|Böğür ağrısı
fever|fever|Ateş
shoulder pain|shoulder_pain|Omuz ağrısı
shoulder stiffness or tightness|shoulder_stiffness|Omuzda sertlik
tongue lesions|ulcers_on_tongue|Dilde yaralar
leg cramps or spasms|leg_cramps|Bacakta kramp
ache all over|widespread_pain|Yaygın ağrı
cramps and spasms|cramps|Kramplar
stomach bloating|bloating|Şişkinlik
unusual color or odor to urine|unusual_urine|İdrar renginde veya kokusunda değişiklik
swollen abdomen|distention_of_abdomen|Karında genişleme veya şişme
leg stiffness or tightness|leg_stiffness|Bacakta sertlik
difficulty breathing|difficulty_breathing|Nefes almada güçlük
rib pain|rib_pain|Kaburga ağrısı
joint pain|joint_pain|Eklem ağrısı
hand or finger lump or mass|hand_mass|El veya parmakta kitle
chills|chills|Üşüme ve ürperme
groin pain|groin_pain|Kasık ağrısı
fatigue|fatigue|Yorgunluk
melena|melena|Katran gibi siyah dışkı
coughing up sputum|sputum|Balgam
excessive urination at night|nocturia|Geceleri sık idrara çıkma
bleeding from eye|bleeding_from_eye|Gözden kanama
rectal bleeding|rectal_bleeding|Makattan kanama
constipation|constipation|Kabızlık
hemoptysis|blood_in_sputum|Balgamda kan
lymphedema|lymphedema|Lenfödem
skin on leg or foot looks infected|infected_leg_skin|Bacak veya ayak derisinde enfeksiyon görünümü
allergic reaction|allergic_reaction|Alerjik reaksiyon
congestion in chest|chest_congestion|Göğüste tıkanıklık hissi
sleepiness|sleepiness|Uyku hali
apnea|apnea|Solunum duraklaması
abnormal breathing sounds|abnormal_breathing_sounds|Anormal solunum sesi
blood clots during menstrual periods|menstrual_clots|Adet sırasında pıhtı
gum pain|gum_pain|Diş eti ağrısı
redness in ear|redness_in_ear|Kulakta kızarıklık
fluid retention|fluid_overload|Vücutta sıvı birikimi
sinus congestion|sinus_congestion|Sinüslerde tıkanıklık
painful sinuses|painful_sinuses|Sinüslerde ağrı
burning chest pain|burning_chest_pain|Göğüste yanma şeklinde ağrı
back cramps or spasms|back_cramps|Sırtta kramp
stiffness all over|stiffness_all_over|Tüm vücutta sertlik
muscle cramps, contractures, or spasms|muscle_spasm|Kas spazmı
back mass or lump|back_mass|Sırtta kitle
nosebleed|nosebleed|Burun kanaması
long menstrual periods|long_menstrual_periods|Uzun süren adet
heavy menstrual flow|heavy_menstrual_flow|Yoğun adet kanaması
unpredictable menstruation|abnormal_menstruation|Adet düzensizliği
painful menstruation|painful_menstruation|Ağrılı adet
infertility|infertility|Kısırlık
frequent menstruation|frequent_menstruation|Sık adet görme
sweating|sweating|Terleme
mass on eyelid|eyelid_mass|Göz kapağında kitle
swollen eye|swollen_eye|Gözde şişlik
eyelid swelling|eyelid_swelling|Göz kapağında şişlik
eyelid lesion or rash|eyelid_rash|Göz kapağında lezyon veya döküntü
irregular appearing nails|irregular_nails|Tırnak görünümünde değişiklik
itching of skin|itching|Kaşıntı
hurts to breath|painful_breathing|Nefes alırken ağrı
skin dryness, peeling, scaliness, or roughness|skin_dryness_peeling|Ciltte kuruluk veya pullanma
skin on arm or hand looks infected|infected_arm_skin|Kol veya el derisinde enfeksiyon görünümü
skin irritation|skin_irritation|Ciltte tahriş
itchy scalp|itchy_scalp|Saçlı deride kaşıntı
warts|warts|Siğil
too little hair|hair_loss|Saçlarda azalma
skin rash|skin_rash|Deri döküntüsü
mass or swelling around the anus|anal_mass|Makat çevresinde şişlik veya kitle
ankle swelling|ankle_swelling|Ayak bileğinde şişlik
dry or flaky scalp|flaky_scalp|Saçlı deride kuruluk veya kepek
elbow swelling|elbow_swelling|Dirsekte şişlik
bleeding from ear|bleeding_from_ear|Kulaktan kanama
hand or finger weakness|hand_weakness|El veya parmakta güçsüzlük
itching of the anus|itching_of_anus|Makatta kaşıntı
swollen or red tonsils|swollen_tonsils|Bademciklerde şişlik veya kızarıklık
hip stiffness or tightness|hip_stiffness|Kalçada sertlik
mouth pain|mouth_pain|Ağız içinde ağrı
arm weakness|arm_weakness|Kolda güçsüzlük
loss of sex drive|loss_of_sex_drive|Cinsel istekte azalma
sneezing|sneezing|Hapşırma
leg weakness|leg_weakness|Bacakta güçsüzlük
shoulder lump or mass|shoulder_mass|Omuzda kitle
cloudy eye|cloudy_eye|Gözde bulanık görünüm
arm lump or mass|arm_mass|Kolda kitle
nightmares|nightmares|Kâbus görme
bleeding gums|bleeding_gums|Diş eti kanaması
pain in gums|pain_in_gums|Diş etlerinde ağrı
diaper rash|diaper_rash|Pişik
lump or mass of breast|breast_mass|Memede kitle
hesitancy|urinary_hesitancy|İdrara başlamada güçlük
joint swelling|swelling_joints|Eklemlerde şişlik
back stiffness or tightness|back_stiffness|Sırtta sertlik
wrist lump or mass|wrist_mass|El bileğinde kitle
low urine output|low_urine_output|İdrar miktarında azalma
sore in nose|sore_in_nose|Burunda yara
'''
FEATURES={}
FEATURE_LABELS={}
for row in ROWS.strip().splitlines():
    feature,token,label=row.split('|')
    FEATURES[token]=feature
    FEATURE_LABELS[token]=label

ALIASES={'breathlessness':'shortness of breath','red_eye':'eye redness',
         'watering_from_eyes':'lacrimation','watery_eyes':'lacrimation',
         'muscle_ache':'muscle pain','phlegm':'coughing up sputum',
         'swelled_lymph_nodes':'swollen lymph nodes','increased_appetite':'excessive appetite'}
POSITIVE_ONLY={'high_fever':'fever','mild_fever':'fever'}
CLARIFICATIONS={
    'abdominal_pain':'Karnınızın en çok hangi bölgesi ağrıyor?',
    'stomach_pain':'Karnınızın en çok hangi bölgesi ağrıyor?',
    'belly_pain':'Karnınızın en çok hangi bölgesi ağrıyor?',
    'runny_nose':'Burun akıntısını bu modelde tek bir özelliğe güvenle eşleyemiyorum. Burun tıkanıklığınız var mı?',
    'trembling':'Titremeyi bu modelde ayrı bir özelliğe güvenle eşleyemiyorum. Eşlik eden başka yakınmanız var mı?',
    'regurgitation.1':'Kaynakta anlamı ayrıştırılmamış bu sütun için belirti varsaymıyorum.'
}

DISEASE_ROWS='''acne|Akne
actinic keratosis|Aktinik keratoz
acute bronchiolitis|Akut bronşiolit
acute bronchitis|Akut bronşit
acute otitis media|Akut orta kulak iltihabı
acute sinusitis|Akut sinüzit
allergy|Alerji
anxiety|Kaygı bozukluğu
asthma|Astım
benign prostatic hyperplasia (bph)|İyi huylu prostat büyümesi
blepharitis|Göz kapağı iltihabı
bursitis|Bursit
carpal tunnel syndrome|Karpal tünel sendromu
chalazion|Şalazyon
cholecystitis|Safra kesesi iltihabı
chronic back pain|Kronik sırt ağrısı
chronic constipation|Kronik kabızlık
chronic obstructive pulmonary disease (copd)|KOAH
chronic otitis media|Kronik orta kulak iltihabı
chronic sinusitis|Kronik sinüzit
common cold|Soğuk algınlığı
conjunctivitis|Konjonktivit
conjunctivitis due to allergy|Alerjik konjonktivit
conjunctivitis due to virus|Viral konjonktivit
contact dermatitis|Temas dermatiti
cystitis|Sistit
degenerative disc disease|Dejeneratif disk hastalığı
dental caries|Diş çürüğü
depression|Depresyon
diaper rash|Pişik
diverticulitis|Divertikülit
diverticulosis|Divertiküloz
dry eye of unknown cause|Nedeni belirlenmemiş göz kuruluğu
ear wax impaction|Kulak kiri tıkanıklığı
eczema|Egzama
esophagitis|Yemek borusu iltihabı
eustachian tube dysfunction (ear disorder)|Östaki tüpü işlev bozukluğu
fibromyalgia|Fibromiyalji
flu|Grip
fungal infection of the hair|Saç mantarı enfeksiyonu
fungal infection of the skin|Deri mantarı enfeksiyonu
gallstone|Safra taşı
ganglion cyst|Ganglion kisti
gastritis|Gastrit
gastroesophageal reflux disease (gerd)|Gastroözofageal reflü
gout|Gut
gum disease|Diş eti hastalığı
hemorrhoids|Hemoroid
herniated disk|Disk fıtığı
hiatal hernia|Mide fıtığı
hypoglycemia|Kan şekeri düşüklüğü
impetigo|İmpetigo
infectious gastroenteritis|Enfeksiyöz gastroenterit
ingrown toe nail|Tırnak batması
inguinal hernia|Kasık fıtığı
iron deficiency anemia|Demir eksikliği anemisi
irritable bowel syndrome|İrritabl bağırsak sendromu
itching of unknown cause|Nedeni belirlenmemiş kaşıntı
kidney stone|Böbrek taşı
labyrinthitis|İç kulak iltihabı (labirentit)
laryngitis|Larenjit
lipoma|Lipom
migraine|Migren
molluscum contagiosum|Molluskum kontagiozum
muscle spasm|Kas spazmı
neuralgia|Nevralji
noninfectious gastroenteritis|Enfeksiyon dışı gastroenterit
onychomycosis|Tırnak mantarı
oral thrush (yeast infection)|Ağızda pamukçuk
osteoarthritis|Osteoartrit
otitis externa (swimmer's ear)|Dış kulak iltihabı
otitis media|Orta kulak iltihabı
panic disorder|Panik bozukluğu
peripheral nerve disorder|Periferik sinir bozukluğu
pneumonia|Zatürre
prostatitis|Prostatit
psoriasis|Sedef hastalığı
pyelonephritis|Böbrek enfeksiyonu (piyelonefrit)
rheumatoid arthritis|Romatoid artrit
rosacea|Rozasea
sciatica|Siyatik
seasonal allergies (hay fever)|Mevsimsel alerji (saman nezlesi)
sebaceous cyst|Sebase kist
seborrheic dermatitis|Seboreik dermatit
seborrheic keratosis|Seboreik keratoz
sinus bradycardia|Sinüs bradikardisi
spinal stenosis|Omurga kanalında daralma
spondylosis|Spondiloz
sprain or strain|Burkulma veya zorlanma
strep throat|Streptokokal boğaz enfeksiyonu
stye|Arpacık
tendinitis|Tendinit
tension headache|Gerilim tipi baş ağrısı
tooth abscess|Diş apsesi
tooth disorder|Diş hastalığı
urinary tract infection|İdrar yolu enfeksiyonu
urinary tract obstruction|İdrar yolu tıkanıklığı
vaginal yeast infection|Vajinal mantar enfeksiyonu
vaginitis|Vajinit
varicocele of the testicles|Varikosel
viral exanthem|Viral döküntü
vulvodynia|Vulvodini'''
DISEASE_LABELS=dict(row.split('|') for row in DISEASE_ROWS.splitlines())
NHS_KEYS={'acute bronchitis':'Acute bronchitis','acute sinusitis':'Acute sinusitis',
          'common cold':'Common Cold','migraine':'Migraine','panic disorder':'Panic disorder',
          'pneumonia':'Pneumonia','flu':'Influenza','asthma':'Bronchial Asthma',
          'tension headache':'Tension-type headache'}

def knowledge_candidates(candidates):
    return [dict(c,disease=NHS_KEYS.get(c['disease'],c['disease'])) for c in candidates]
