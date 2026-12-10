"""Conditions whose source page sends the reader to a doctor for diagnosis (2026-12-09, user decision).

When one of these is the condition the result singles out (leader or approved single sign), the
result's urgency is at least "Doktor randevusu alın", never "Evde izlem". The level comes from the
NHS -> Türkiye table in docs/aciliyet-duzeyleri.md: NHS "See a GP" (non-urgent) -> appointment.

Rule for inclusion: the page itself says to see a doctor/GP/dentist when you have, or think you
have, the condition or its symptoms, or that a new finding must be checked by a doctor. Pages that
only say "see a GP if it does not improve / gets worse / keeps coming back" are NOT included:
home care with the usual "when to see a doctor" advice stays right for them.

Every page below was opened on 2026-12-09 and the quote is the page's own wording.
Not included, with reason:
- degenerative disc disease, tooth disorder: the page describes how a doctor diagnoses, but gives no
  "see a doctor if you have symptoms" instruction;
- molluscum contagiosum: GP only "if you're not sure your spots are caused by molluscum contagiosum";
- impetigo: the page sends the reader to a pharmacist, a GP only for babies or repeat infections;
- seborrheic dermatitis: the source page could not be opened (Mayo Clinic 403, NHS 404), not verified;
- fungal infections (CDC Ringworm signs page): no doctor instruction on the page;
- all other conditions: the page's doctor advice is conditional (not improving, worse, recurring).
"""

CHECKED_ON = '2026-12-09'

NHS_GP = 'Non-urgent advice: See a GP if:'

# disease -> (who, url, quote). who: 'doctor' or 'dentist'.
CONDITIONS = {
    'actinic keratosis': ('doctor', 'https://www.nhs.uk/conditions/actinic-keratoses/',
                          NHS_GP + ' you notice new patches on your skin'),
    'allergy': ('doctor', 'https://www.nhs.uk/conditions/allergies/',
                NHS_GP + ' you think you or your child may have an allergy'),
    'asthma': ('doctor', 'https://www.nhs.uk/conditions/asthma/',
               NHS_GP + ' you or your child have asthma symptoms'),
    'benign prostatic hyperplasia (bph)': ('doctor', 'https://www.nhs.uk/conditions/enlarged-prostate/',
                                           NHS_GP + ' you have difficulty peeing or need to pee more frequently'),
    'cholecystitis': ('doctor', 'https://www.nhs.uk/conditions/acute-cholecystitis/',
                      'You need to get medical help if you have acute cholecystitis.'),
    'chronic obstructive pulmonary disease (copd)': (
        'doctor', 'https://www.nhs.uk/conditions/chronic-obstructive-pulmonary-disease-copd/symptoms/',
        "It's important to get medical help if you think you have chronic obstructive pulmonary disease (COPD)."),
    'chronic otitis media': ('doctor', 'https://medlineplus.gov/ency/article/000619.htm',
                             'Contact your provider if: You or your child has signs of a chronic ear infection'),
    'dental caries': ('dentist', 'https://www.nhs.uk/conditions/tooth-decay/',
                      'See a dentist as soon as possible if you think you or your child has tooth decay.'),
    'diverticulitis': ('doctor', 'https://www.niddk.nih.gov/health-information/digestive-diseases/'
                                 'diverticulosis-diverticulitis/symptoms-causes',
                       'See your doctor if you have symptoms such as bloating, constipation or diarrhea, '
                       'or pain in your lower abdomen.'),
    'diverticulosis': ('doctor', 'https://www.niddk.nih.gov/health-information/digestive-diseases/'
                                 'diverticulosis-diverticulitis/symptoms-causes',
                       'See your doctor if you have symptoms such as bloating, constipation or diarrhea, '
                       'or pain in your lower abdomen.'),
    'eczema': ('doctor', 'https://www.nhs.uk/conditions/atopic-eczema/',
               NHS_GP + ' you or your child have symptoms of atopic eczema'),
    'esophagitis': ('doctor', 'https://my.clevelandclinic.org/health/diseases/10138-esophagitis',
                    'If you think you have esophagitis, see a healthcare provider for a diagnosis.'),
    'fibromyalgia': ('doctor', 'https://www.nhs.uk/conditions/fibromyalgia/symptoms/',
                     'See a GP if you think you have fibromyalgia.'),
    'gout': ('doctor', 'https://www.nhs.uk/conditions/gout/',
             NHS_GP + ' you have symptoms of gout for the first time'),
    'inguinal hernia': ('doctor', 'https://www.nhs.uk/conditions/hernia/',
                        NHS_GP + ' you think you have a hernia'),
    'iron deficiency anemia': ('doctor', 'https://www.nhs.uk/conditions/iron-deficiency-anaemia/',
                               NHS_GP + ' you think you might have iron deficiency anaemia'),
    # NHS: "Get urgent medical help if you have kidney stones that are causing symptoms." By the
    # Türkiye table that is "today"; raising it to "today" is an open user decision (2026-12-09).
    'kidney stone': ('doctor', 'https://www.nhs.uk/conditions/kidney-stones/',
                     'Get urgent medical help if you have kidney stones that are causing symptoms.'),
    'lipoma': ('doctor', 'https://www.nhs.uk/conditions/lipoma/',
               "it's important to get any lumps checked by a GP"),
    'neuralgia': ('doctor', 'https://medlineplus.gov/ency/article/001407.htm',
                  'Contact your provider if: You have symptoms of neuralgia'),
    'osteoarthritis': ('doctor', 'https://www.nhs.uk/conditions/osteoarthritis/symptoms/',
                       'You should see your GP if you have persistent symptoms of osteoarthritis '
                       'so they can confirm the diagnosis'),
    'panic disorder': ('doctor', 'https://www.nhs.uk/mental-health/conditions/panic-disorder/',
                       "See a GP if you've been experiencing symptoms of panic disorder."),
    'peripheral nerve disorder': ('doctor', 'https://www.nhs.uk/conditions/peripheral-neuropathy/symptoms/',
                                  NHS_GP + ' you have any symptoms of peripheral neuropathy'),
    'prostatitis': ('doctor', 'https://www.nhs.uk/conditions/prostatitis/',
                    NHS_GP + ' you have symptoms of prostatitis'),
    'psoriasis': ('doctor', 'https://www.nhs.uk/conditions/psoriasis/',
                  NHS_GP + ' you have symptoms of psoriasis'),
    'pyelonephritis': ('doctor', 'https://www.nhs.uk/conditions/kidney-infection/',
                       'Non-urgent advice: See a GP if you or your child have: pain, burning or stinging when you pee'),
    'rheumatoid arthritis': ('doctor', 'https://www.nhs.uk/conditions/rheumatoid-arthritis/diagnosis/',
                             'See a GP if you have these symptoms so they can try to determine the cause.'),
    'rosacea': ('doctor', 'https://www.nhs.uk/conditions/rosacea/',
                NHS_GP + ' you have symptoms of rosacea'),
    'sebaceous cyst': ('doctor', 'https://www.nhs.uk/conditions/skin-cyst/',
                       NHS_GP + ' you have a lump on your skin and you do not know what it is'),
    'seborrheic keratosis': ('doctor', 'https://my.clevelandclinic.org/health/diseases/21721-seborrheic-keratosis',
                             'You should always have new skin growths clinically diagnosed to make sure '
                             'they aren’t cancerous.'),
    'sinus bradycardia': ('doctor', 'https://my.clevelandclinic.org/health/diseases/22473-sinus-bradycardia',
                          'The best course of action is to see your healthcare provider if you have sinus '
                          'bradycardia symptoms.'),
    'spinal stenosis': ('doctor', 'https://my.clevelandclinic.org/health/diseases/17499-spinal-stenosis',
                        'If you notice new back pain or other symptoms, like tingling or weakness in your extremities'),
    'strep throat': ('doctor', 'https://www.cdc.gov/group-a-strep/about/strep-throat.html',
                     'Seek health care if you think you have a group A strep infection'),
    'urinary tract obstruction': ('doctor', 'https://www.niddk.nih.gov/health-information/urologic-diseases/'
                                            'urinary-retention/symptoms-causes',
                                  'It’s important to see a health care professional if you have symptoms '
                                  'of urinary retention.'),
    'vaginal yeast infection': ('doctor', 'https://www.nhs.uk/conditions/thrush-in-men-and-women/',
                                NHS_GP + ' you have symptoms of thrush for the first time'),
    'vaginitis': ('doctor', 'https://www.nhs.uk/conditions/vaginitis/',
                  'Non-urgent advice: See a GP or go to a sexual health clinic if: you have symptoms of vaginitis'),
    'varicocele of the testicles': ('doctor', 'https://my.clevelandclinic.org/health/diseases/15239-varicocele',
                                    'Talk to a healthcare provider if you have varicocele symptoms'),
}

TEXT = {
    'doctor': ('Aciliyet: Doktor randevusu alın. Acil bir durum görünmüyor; ancak öne çıkan durumun '
               'doğrulanması için doktor muayenesi gerekir. Belirtiler kötüleşirse daha erken başvurun.'),
    'dentist': ('Aciliyet: Diş hekiminden randevu alın. Acil bir durum görünmüyor; ancak öne çıkan durumun '
                'doğrulanması için diş hekimi muayenesi gerekir. Ağrı veya şişlik artarsa daha erken başvurun.'),
}


def needs_visit(disease):
    return disease in CONDITIONS


def text(disease):
    return TEXT[CONDITIONS[disease][0]]

