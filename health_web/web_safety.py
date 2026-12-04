"""Additional explicit red flags, reviewed against NHS pages on 2026-10-18."""
SOURCES=[dict(id='expanded_chest_safety',title='NHS · Göğüs ağrısı',url='https://www.nhs.uk/symptoms/chest-pain/',checked_on='2026-10-18'),
         dict(id='expanded_airway_safety',title='NHS · Anafilaksi',url='https://www.nhs.uk/conditions/anaphylaxis/',checked_on='2026-10-18'),
         dict(id='expanded_bleeding_safety',title='NHS · Kan kusma',url='https://www.nhs.uk/symptoms/vomiting-blood/',checked_on='2026-10-18'),
         dict(id='expanded_retention_safety',title='NIDDK · Urinary retention',url='https://www.niddk.nih.gov/health-information/urologic-diseases/urinary-retention/symptoms-causes',checked_on='2026-10-18')]

STROKE_TOKENS={'stroke_face_warning','stroke_speech_warning','stroke_limb_warning',
               'sudden_face_droop','sudden_speech_difficulty','sudden_one_sided_weakness'}
STROKE_SOURCE=dict(id='stroke_safety',title='NHS · İnme belirtileri',
    url='https://www.nhs.uk/conditions/stroke/symptoms/',checked_on='2026-10-26')


def emergency(positive):
    p=set(positive)
    if p & STROKE_TOKENS:
        return dict(status='emergency',candidates=[],questions=[],sources=[STROKE_SOURCE],
            message='Bildirdiğiniz bulgular inme gibi acil bir durumun belirtisi olabilir. Hemen 112’yi arayın; belirtiler geçmiş olsa bile beklemeyin. Kendiniz araç kullanmayın. Bu sohbetin sonucunu beklemeyin.')
    bleeding='vomiting_blood' in p and bool(p&{'dizziness','melena','abdominal_pain','sharp_abdominal_pain','malaise'})
    chest=bool(p&{'chest_pain','chest_tightness','sharp_chest_pain','burning_chest_pain'}) and bool(p&{'sweating','nausea','dizziness','breathlessness','shortness_of_breath','difficulty_breathing'})
    severe_breathing=bool(p&{'severe_difficulty_breathing','unable_to_speak_due_to_breathlessness'})
    if 'acute_airway_swelling' in p or 'retention_of_urine' in p or bleeding or chest or severe_breathing:
        return dict(status='emergency',candidates=[],questions=[],sources=SOURCES,
                    message='Bildirilen bulgular acil değerlendirme gerektirebilir. 112’yi arayın; sohbetin sonucunu beklemeyin.')
    # NHS: sıkışma/ağırlık/baskı şeklindeki göğüs ağrısı acil aramayı gerektirir. Bildirilmişse
    # eşlik eden bulgu sorulmaz ve hastalık sıralaması yapılmaz (yanlış güvence olmasın).
    if 'chest_tightness' in p:
        return dict(status='emergency',candidates=[],questions=[],sources=SOURCES[:1],
            message='Göğüste sıkışma, baskı veya ağırlık hissi kalp kaynaklı acil bir durumun belirtisi olabilir. '
                    'Hemen 112’yi arayın; belirti birkaç gündür sürse ya da zaman zaman hafiflese bile beklemeyin. '
                    'Kendiniz araç kullanmayın ve bu sohbetin sonucunu beklemeyin. Bu bir tanı değildir.')
    return None
