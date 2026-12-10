# MediSense senaryo raporu

Oluşturma: 2026-12-09 19:49 · Hastalık senaryosu: 204 · Elle seçilmiş: 134

Bu rapor sohbet akışını ölçer (belirti çıkarımı, sorular, adaylar, aciliyet); klinik doğruluk veya model doğrulaması değildir. Takip cevapları kural ile simüle edilir.

- **tek_mesaj:** etiket ifadeleriyle, tüm belirtiler tek mesajda (üretilmiş).
- **gunluk:** elle yazılmış günlük Türkçe; ek belirtiler açık sorulara verilen cevaplarda.

## Özet

| Ölçüt | Tek mesaj | Günlük | Toplam |
|---|---|---|---|
| Beklenen hastalık sonuçta adıyla geçti | 96/102 (%94) | 75/102 (%74) | 171/204 (%84) |
| Beklenen hastalık öne çıkan durum (lider) oldu | 71/102 (%70) | 46/102 (%45) | 117/204 (%57) |
| Değerlendirme tamamlandı | 98/102 (%96) | 101/102 (%99) | 199/204 (%98) |
| "bitir" gerekti (akış takıldı) | 4/102 (%4) | 11/102 (%11) | 15/204 (%7) |
| Aynı soru tekrar soruldu | 0/102 (%0) | 3/102 (%3) | 3/204 (%1) |
| Anlaşılmayan metin notu çıktı | 0/102 (%0) | 55/102 (%54) | 55/204 (%27) |

İlk mesajda belirti çıkarımı: tek mesaj ortalama %100; günlük senaryoda ilk mesajdan ortalama 1.5 belirti tanındı, 6 senaryoda hiç belirti tanınmadı.

## Hedefler

| Hedef | Şimdi | Hedef değer | Durum |
|---|---|---|---|
| Günlük dilde hiç belirti tanınmayan ilk mesaj | 6/102 | < 10 | tuttu |
| Günlük dilde beklenen hastalık öne çıktı (lider) | 46/102 (%45) | > %50 | TUTMADI |
| Elle seçilmiş senaryolar geçti | 131/134 (%98) | %100 | TUTMADI |

**Son durumlar:** possible_conditions: 179, assessment_finished: 15, need_more_information: 5, emergency: 4, urgent_assessment: 1

**Tamamlanma nedenleri:** sufficient_information: 114, no_discriminating_question: 55, early_stop: 15, question_limit: 8, insufficient_information: 7

**Aciliyet satırları:** home: 149, appointment: 45, today: 5

## Önceki raporla karşılaştırma

Önceki rapor: 2026-12-09 18:59

| Ölçüt | Tek mesaj (önce → şimdi) | 2. senaryo (önce: gunluk → şimdi: günlük) |
|---|---|---|
| Beklenen hastalık sonuçta adıyla geçti | 96/102 (%94) → 96/102 (%94) | 75/102 (%74) → 75/102 (%74) |
| Beklenen hastalık öne çıkan durum (lider) oldu | 71/102 (%70) → 71/102 (%70) | 46/102 (%45) → 46/102 (%45) |
| Değerlendirme tamamlandı | 98/102 (%96) → 98/102 (%96) | 101/102 (%99) → 101/102 (%99) |
| "bitir" gerekti (akış takıldı) | 4/102 (%4) → 4/102 (%4) | 11/102 (%11) → 11/102 (%11) |
| Aynı soru tekrar soruldu | 0/102 (%0) → 0/102 (%0) | 3/102 (%3) → 3/102 (%3) |
| Anlaşılmayan metin notu çıktı | 0/102 (%0) → 0/102 (%0) | 58/102 (%57) → 55/102 (%54) |

Aynı senaryodaki değişiklikler (0):

- yok

## Elle seçilmiş senaryolar: 131/134 geçti

| Grup | Senaryo | Sonuç | Sorun |
|---|---|---|---|
| acil | acil-ates-ense | geçti | - |
| acil | acil-gogus-kol-terleme | geçti | - |
| acil | acil-inme-baskasi | geçti | - |
| acil | acil-ani-bas-agrisi | geçti | - |
| acil | acil-nefes-alamiyorum | geçti | - |
| acil | acil-red-yalniz-kendi-bayragi | geçti | - |
| acil | acil-dudak-morarmasi | geçti | - |
| acil | acil-gunluk-nefes-alamiyom | geçti | - |
| acil | acil-gunluk-annem-nefes-alamiyo | geçti | - |
| acil | acil-gunluk-gogus-sikisiyo | geçti | - |
| acil | acil-gunluk-ense-ates | geçti | - |
| acil | acil-gunluk-ense-ates-yo | geçti | - |
| acil | acil-bilgi-sorusu-alarm-degil | geçti | - |
| acil | acil-galiba-nefesim-yetmiyor | geçti | - |
| acil | acil-eforla-nefes | geçti | - |
| acil | acil-yururken-nefes-nefese | geçti | - |
| acil | acil-dinlenirken-nefes | geçti | - |
| acil | acil-otururken-nefes-daraliyo | geçti | - |
| acil | acil-efor-ama-morarma | geçti | - |
| acil | acil-carpinti-nefes | geçti | - |
| acil | acil-merdiven-nefes | geçti | - |
| acil | acil-ishal-guvenlik-sorusu | geçti | - |
| acil | acil-intihar | geçti | - |
| kan_sekeri | seker-ilk-tur-guvenlik | geçti | - |
| kan_sekeri | seker-diyabet-sonra-olcum | geçti | - |
| kan_sekeri | seker-dusuk-mgdl | geçti | - |
| kan_sekeri | seker-dusuk-mmol | geçti | - |
| kan_sekeri | seker-birimsiz | geçti | - |
| kan_sekeri | seker-normal | geçti | - |
| kan_sekeri | seker-yeniden-olcum-yukseldi | geçti | - |
| kan_sekeri | seker-yeniden-olcum-hala-dusuk | geçti | - |
| kan_sekeri | seker-kotulestim | geçti | - |
| kan_sekeri | seker-diyabetsiz-lider-degil | geçti | - |
| dil | dil-kafam-catliyor | geçti | - |
| dil | dil-kisaltma-yazim | geçti | - |
| dil | dil-sesim-titriyor | geçti | - |
| dil | dil-sikayet-yok | geçti | - |
| dil | dil-usume-titreme-ates | geçti | - |
| dil | dil-migren-cumlesi | geçti | - |
| dil | dil-elim-titremiyor | geçti | - |
| dil | dil-midem-bulanmiyor | geçti | - |
| dil | dil-ishal-kusma-yok | geçti | - |
| dil | dil-karnim-kramp | geçti | - |
| dil | dil-bas-agrisi-karin-degil | geçti | - |
| dil | dil-radyo | geçti | - |
| dil | dil-ise-gidiyom | geçti | - |
| dil | dil-iserken-yaniyo | geçti | - |
| dil | dil-sesim-titriyo | geçti | - |
| dil | dil-agrimiyo | geçti | - |
| dil | dil-saglik-disi | geçti | - |
| dil | dil-dusme-bilek | geçti | - |
| dil | dil-nezle | geçti | - |
| hastalik | hst-strep | geçti | - |
| hastalik | hst-larenjit | KALDI | beklenen hastalık ilk 3 adayda yok (laryngitis); adaylar: yok |
| hastalik | hst-kronik-sinuzit | geçti | - |
| hastalik | hst-oksuruk-balgam | geçti | - |
| hastalik | hst-nezle-kasinti | geçti | - |
| hastalik | hst-dis-kulak | KALDI | beklenen hastalık ilk 3 adayda yok (otitis externa (swimmer's ear)); adaylar: yok |
| hastalik | hst-ostaki | geçti | - |
| hastalik | hst-labirentit | geçti | - |
| hastalik | hst-salazyon | geçti | - |
| hastalik | hst-goz-kapagi-agri-sor | geçti | - |
| hastalik | hst-dis-eti | geçti | - |
| hastalik | hst-dis-apsesi | geçti | - |
| hastalik | hst-dis-curugu | KALDI | beklenen hastalık ilk 3 adayda yok (dental caries); adaylar: yok |
| hastalik | hst-safra | geçti | - |
| hastalik | hst-divertikulit | geçti | - |
| hastalik | hst-kasik-fitigi | geçti | - |
| hastalik | hst-ibs | geçti | - |
| hastalik | hst-mide-sor | geçti | - |
| hastalik | hst-piyelonefrit | geçti | - |
| hastalik | hst-prostat | geçti | - |
| hastalik | hst-prostat-erkek | geçti | - |
| hastalik | hst-prostat-kadin | geçti | - |
| hastalik | hst-vajinal-mantar | geçti | - |
| hastalik | hst-idrar-kan-sor | geçti | - |
| hastalik | hst-sedef | geçti | - |
| hastalik | hst-impetigo | geçti | - |
| hastalik | hst-temas-dermatiti | geçti | - |
| hastalik | hst-deri-mantari | geçti | - |
| hastalik | hst-tirnak-batmasi | geçti | - |
| hastalik | hst-romatoid | geçti | - |
| hastalik | hst-osteoartrit | geçti | - |
| hastalik | hst-ganglion | geçti | - |
| hastalik | hst-noropati | geçti | - |
| hastalik | hst-burkulma-yuruyebiliyor | geçti | - |
| hastalik | hst-burkulma-yuruyemiyor | geçti | - |
| hastalik | hst-bas-agrisi-sor | geçti | - |
| hastalik | hst-kaygi | geçti | - |
| hastalik | hst-bradikardi | geçti | - |
| hastalik | hst-carpinti-guvenlik | geçti | - |
| hastalik | hst-apandisit | geçti | - |
| hastalik | hst-katalog-disi | geçti | - |
| hastalik | r6-gi-ana | geçti | - |
| dil | r6-olumsuz-1 | geçti | - |
| dil | r6-olumsuz-2 | geçti | - |
| dil | r6-olumsuz-3 | geçti | - |
| dil | r6-olumsuz-4 | geçti | - |
| dil | r6-olumsuz-5 | geçti | - |
| dil | r6-olumsuz-6 | geçti | - |
| dil | r6-olumsuz-7 | geçti | - |
| dil | r6-olumsuz-8 | geçti | - |
| acil | r6-kb-gogus-terleme | geçti | - |
| acil | r6-kb-kanli-ishal | geçti | - |
| acil | r6-kb-ense | geçti | - |
| acil | r6-kb-siyah-diski | geçti | - |
| acil | r6-kb-siyah-diski-bas-donmesi | geçti | - |
| hastalik | r6-besin-dokundu | geçti | - |
| hastalik | r6-besin-zehirlendim | geçti | - |
| dil | r6-besin-bozuk | geçti | - |
| dil | r6-besin-disarida | geçti | - |
| acil | r6-zehirlenme-yalin | geçti | - |
| hastalik | r6-fitik-sag-kasik | geçti | - |
| sifat | sifat-balgamli-oynat | geçti | - |
| sifat | sifat-balgamsiz | geçti | - |
| sifat | sifat-goz-kasintili-sulu | geçti | - |
| sifat | sifat-iltihapli-sivilce | geçti | - |
| sure | sure-oksuruk-2hafta | geçti | - |
| sure | sure-sinus-10gun | geçti | - |
| sure | sure-sinus-4ay | geçti | - |
| cikmaz | cikmaz-cocuk-karin | geçti | - |
| cikmaz | cikmaz-bacak-tuhaflik | geçti | - |
| cikmaz | cikmaz-bolge-tasinir | geçti | - |
| cikmaz | cikmaz-gercek-soru | geçti | - |
| gogus_yanma | yanma-yemek-aci-su | geçti | - |
| gogus_yanma | yanma-egilince | geçti | - |
| gogus_yanma | yanma-yokus-efor | geçti | - |
| gogus_yanma | yanma-yemek-terleme | geçti | - |
| sacli_deri | sacli-cocuk-sacsiz | geçti | - |
| sacli_deri | sacli-pul-pul | geçti | - |
| sacli_deri | sacli-kasinti-kepek | geçti | - |
| metin | metin-oksuruk | geçti | - |
| metin | metin-ishal-bulanti | geçti | - |
| metin | metin-bogaz-ates | geçti | - |

Önceki rapora göre değişen elle seçilmiş senaryolar:

- yok

## Günlük dilde ilk mesajdan en fazla 1 belirti tanınan senaryolar (59)

| Hastalık | Mesaj | Tanınan |
|---|---|---|
| Akne | yüzüm sivilce doldu ya, alnım burnum hep yağlı yağlı. çenemde de ağrıyan iri bi sivilce var | acne_or_pimples |
| Aktinik keratoz | kolumda güneş gören yerde pürüzlü kabuk gibi bi leke oldu, elleyince zımpara gibi. bazen kaşınıyo da | - |
| Akut bronşiolit | 1 yaşındaki oğlum 3 gündür öksürüyo, nefesi hızlı hızlı, göğsünden hışırtı geliyo | cough |
| Akut bronşit | geçen haftadan beri öksürükten geberdim, sarı balgam çıkarıyom | sputum |
| Akut orta kulak iltihabı | kulağım zonkluyo dün geceden beri uyuyamadım, sesleri de boğuk duyuyom | ear_pain |
| Akut sinüzit | bi haftadır burnum tıkalı, gözümün altı alnım ağrıyo eğilince daha kötü oluyo | blocked_nose |
| Alerji | kediyle oynadıktan sonra hapşırık tuttu, burnum akıyo gözlerim sulanıyo | runny_nose, watery_eyes |
| Kaygı bozukluğu | sürekli kafamda kuruyorum, kötü bi şey olcak diye endişeleniyom, gece uyuyamıyom | insomnia |
| Astım | geceleri göğsümden ıslık gibi ses geliyo, merdivende nefesim yetmiyo, göğsüm sıkışıyo gibi | breathlessness |
| Göz kapağı iltihabı | göz kapaklarım şiş, sabah kirpiklerim kabuk bağlamış oluyo, gözüm kum dolu gibi batıyo | eyelid_swelling |
| Bursit | dirseğimin ucu şişti, dokununca acıyo, sıcacık da oldu | elbow_pain, elbow_swelling |
| Şalazyon | üst göz kapağımda nohut gibi bi şişlik var, acımıyo ama büyüdü | eyelid_mass |
| Kronik kabızlık | aylardır tuvalete düzgün çıkamıyom, haftada bi iki kere, taş gibi, çok ıkınıyom | - |
| Soğuk algınlığı | burnum akıyo hapşırıp duruyom, boğazım da gıcık gıcık | runny_nose |
| Alerjik konjonktivit | baharda gözlerim deli gibi kaşınıyo, su gibi akıyo | itchy_eyes |
| Viral konjonktivit | önce sağ gözüm kızardı şimdi sol göz de başladı, sürekli yaşarıyo | redness_of_eyes |
| Sistit | çişimi yaparken yanıyo, sürekli tuvalete koşuyom, kasığım sızlıyo | burning_micturition, groin_pain |
| Depresyon | hiçbi şeyden zevk almıyom, hep bi mutsuzluk var içimde, canım bi şey yapmak istemiyo | loss_of_interest, persistent_low_mood |
| Pişik | bebeğimin bezinin olduğu yer kıpkırmızı oldu, tahriş olmuş | - |
| Divertiküloz | doktor bağırsağımda cepler var demişti, karnım şişiyo, kabızlık oluyo | constipation |
| Egzama | ellerimde cilt kurudu çatlıyo, kaşıntıdan duramıyom, kızarık yerler var | itching |
| Yemek borusu iltihabı | yutkunurken göğsümde acı var, lokma takılıyo gibi, mide yanması da oluyo | heartburn |
| Fibromiyalji | her yerim ağrıyo aylardır, sabah kalkınca kaskatı oluyom, hep yorgunum | fatigue |
| Deri mantarı enfeksiyonu | bacağımda halka şeklinde kırmızı bi leke var, kenarları kabarık, kaşınıyo | ring_shaped_rash |
| Safra taşı | yağlı yemekten sonra sağ kaburgamın altı saplanır gibi ağrıyo, midem bulanıyo | nausea |
| Ganglion kisti | bileğimin üstünde fındık gibi bi şişlik çıktı, elimi bükünce ağrıyo | hand_or_finger_pain, wrist_mass |
| Gastrit | midem yanıyo, karnımın üstü ağrıyo, yemek yiyince şişiyom, iştahım kaçtı | heartburn, loss_of_appetite |
| Gut | gece ayak başparmağım birden şişti, kıpkırmızı, çarşaf değse acıyo | foot_or_toe_pain, foot_or_toe_swelling |
| Hemoroid | tuvalete çıkınca makatım ağrıyo, kaşıntı var, elle bi şişlik hissediyom | itching, pain_in_anal_region |
| Disk fıtığı | belimden bacağıma doğru vuran ağrı var, bacağım karıncalanıyo | tingling |
| İmpetigo | çocuğumun ağzının kenarında yaralar çıktı, üstü sarı bal gibi kabuk bağladı, kaşınıyo | yellow_crust_ooze |
| Demir eksikliği anemisi | son zamanlarda hep halsizim, yüzüm sapsarı oldu, merdiven çıkınca nefes nefese kalıyom | breathlessness, fatigue |
| Nedeni belirlenmemiş kaşıntı | her yerim kaşınıyo ama döküntü falan yok, cildim kuru | itching |
| Larenjit | sesim kısıldı neredeyse çıkmıyo, boğazım gıcıklanıyo | hoarse_voice |
| Lipom | sırtımda deri altında yumuşak, elleyince oynayan bi şişlik var, yıllardır yavaş yavaş büyüyo | soft_mobile_lump |
| Migren | başımın bi tarafı zonkluyo, ışık ve ses batıyo, midem bulanıyo | nausea |
| Molluskum kontagiozum | çocuğun karnında ortası çukur, küçük inci gibi kabarcıklar çıktı | - |
| Kas spazmı | gece baldırıma kramp giriyo, kas kaskatı kesiliyo, sonra gün boyu ağrıyo | leg_cramps, leg_pain, leg_stiffness |
| Nevralji | yüzümde elektrik çarpar gibi saniyelik ağrılar oluyo, yüzüme dokununca tetikleniyo | facial_pain |
| Tırnak mantarı | ayak tırnaklarım kalınlaştı sarardı, kırılıp dökülüyo | thick_discolored_nails |
| Ağızda pamukçuk | ağzımın içinde dilimde beyaz beyaz lekeler var, yemek yerken acıyo | mouth_pain |
| Dış kulak iltihabı | denize girdim, kulağım kaşınıyo ağrıyo, akıntı geliyo | ear_pain |
| Orta kulak iltihabı | çocuğun kulağı ağrıyo, ateşi var, seslenince duymuyo | ear_pain |
| Periferik sinir bozukluğu | ayaklarımda karıncalanma var, uyuşmuş gibi bi şey hissetmiyom, yanma yapıyo | tingling |
| Romatoid artrit | sabah kalkınca ellerim 1 saat açılmıyo, parmak eklemlerim şiş ve ağrılı | swelling_joints |
| Rozasea | yanaklarım sürekli kızarıyo, sıcak bi şey içince alev alev yanıyo, cildim hassas | skin_redness |
| Siyatik | kalçamdan bacağımın arkasına doğru inen ağrı var, ayağım karıncalanıyo | tingling |
| Sebase kist | kulağımın arkasında deri altında yavaş büyüyen bi yumru var, ortasında siyah bi nokta var | - |
| Seboreik keratoz | sırtımda yapıştırılmış gibi duran kahverengi kabarık lekeler çıktı, arada kaşınıyo | waxy_stuck_on_patch |
| Omurga kanalında daralma | belim ağrıyo, yürüyünce bacaklarım uyuşup güçsüzleşiyo, oturunca geçiyo | lower_back_pain |
| Spondiloz | boynum ağrıyo, ense kaslarım taş gibi gergin, omzuma vuruyo | neck_pain |
| Arpacık | göz kapağımın kenarında kırmızı ağrılı sivilce gibi bi şey çıktı, gözüm sulanıyo | watery_eyes |
| Tendinit | omzumu kaldırınca ağrıyo, hareket ettirince içinden gıcırtı geliyo | shoulder_pain |
| Diş apsesi | dişimin dibindeki diş eti şişti, zonklayan ağrı var, yanağım şişti | facial_swelling, swollen_gums |
| Diş hastalığı | ön dişim kırıldı şekli bozuldu, rengi de koyulaştı, ağrıyo | toothache |
| İdrar yolu tıkanıklığı | çişim zor başlıyo, damla damla geliyo, mesanem boşalmıyo gibi | urinary_hesitancy |
| Vajinal mantar enfeksiyonu | kadın bölgemde çok kaşıntı var, peynir gibi beyaz akıntı geliyo | itching, thick_white_vaginal_discharge |
| Vajinit | vajinamda kaşıntı ve kötü kokulu akıntı var, kuruluk da hissediyom | vaginal_itching |
| Vulvodini | aylardır dış genital bölgemde yanma ve sızı var, ilişkide çok acıyo | - |

## İfade boşlukları (NLP bu belirtinin etiketini tanımadı, tek mesaj senaryosuna konamadı)

- yok

## Beklenen hastalığın sonuçta geçmediği senaryolar (33)

| Hastalık | Senaryo | Son durum | Neden | Sonuçtaki adaylar | Sorular |
|---|---|---|---|---|---|
| Astım | tek_mesaj | emergency | - | - | - |
| Yemek borusu iltihabı | tek_mesaj | assessment_finished | early_stop | - | unable_to_swallow |
| Hemoroid | tek_mesaj | urgent_assessment | - | - | - |
| Demir eksikliği anemisi | tek_mesaj | emergency | - | - | - |
| Nevralji | tek_mesaj | assessment_finished | early_stop | - | serbest |
| İdrar yolu tıkanıklığı | tek_mesaj | emergency | - | - | - |
| Aktinik keratoz | gunluk | assessment_finished | early_stop | - | serbest, serbest |
| Akut bronşiolit | gunluk | possible_conditions | insufficient_information | - | fever, breathlessness, muscle_pain, sore_throat, sputum |
| Akut bronşit | gunluk | need_more_information | no_discriminating_question | - | fever, breathlessness |
| Astım | gunluk | emergency | - | - | - |
| Safra kesesi iltihabı | gunluk | possible_conditions | question_limit | Gastrit, Grip, Soğuk algınlığı | fever_red_flags, abdominal_severity, abdominal_onset, abdominal_red_flags, cough, sore_throat, blocked_nose |
| Kronik kabızlık | gunluk | assessment_finished | early_stop | - | - |
| Kronik orta kulak iltihabı | gunluk | possible_conditions | no_discriminating_question | Akut orta kulak iltihabı, Orta kulak iltihabı, Kulak kiri tıkanıklığı | plugged_ear, ringing_in_ear |
| Pişik | gunluk | assessment_finished | early_stop | - | - |
| Divertikülit | gunluk | possible_conditions | insufficient_information | - | fever_red_flags, cough, sore_throat, blocked_nose, sneezing, hoarse_voice |
| Divertiküloz | gunluk | need_more_information | no_discriminating_question | - | left_lower_abdominal_pain, persistent_constipation, recurrent_bowel_symptoms |
| Nedeni belirlenmemiş göz kuruluğu | gunluk | assessment_finished | early_stop | - | serbest |
| Fibromiyalji | gunluk | need_more_information | insufficient_information | - | pale_skin, trembling, muscle_pain, cough, fever |
| Safra taşı | gunluk | need_more_information | no_discriminating_question | - | vertigo, hearing_difficulty, ringing_in_ear, flank_pain |
| Lipom | gunluk | assessment_finished | early_stop | - | serbest |
| Migren | gunluk | need_more_information | no_discriminating_question | - | vertigo, hearing_difficulty, ringing_in_ear, flank_pain |
| Molluskum kontagiozum | gunluk | assessment_finished | early_stop | - | serbest, serbest |
| Kas spazmı | gunluk | possible_conditions | insufficient_information | - | pain_worse_movement, tingling |
| Nevralji | gunluk | possible_conditions | insufficient_information | - | blocked_nose, sinus_over_three_months |
| Enfeksiyon dışı gastroenterit | gunluk | possible_conditions | no_discriminating_question | Enfeksiyöz gastroenterit | gi_red_flags, abdominal_pain_location, abdominal_severity, abdominal_onset, abdominal_red_flags, recurrent_bowel_symptoms |
| Tırnak mantarı | gunluk | assessment_finished | early_stop | - | serbest |
| Orta kulak iltihabı | gunluk | possible_conditions | no_discriminating_question | Östaki tüpü işlev bozukluğu, Kulak kiri tıkanıklığı, Akut orta kulak iltihabı | plugged_ear, ear_discharge |
| Rozasea | gunluk | assessment_finished | early_stop | - | itching, fever, recent_injury, serbest |
| Sebase kist | gunluk | assessment_finished | early_stop | - | serbest, serbest |
| Spondiloz | gunluk | possible_conditions | insufficient_information | - | tingling, leg_pain, pain_worse_sitting |
| Arpacık | gunluk | possible_conditions | insufficient_information | - | eye_one_then_other, itchy_eyes, redness_of_eyes |
| Diş apsesi | gunluk | assessment_finished | early_stop | - | skin_redness, itching, fever, serbest |
| Vulvodini | gunluk | assessment_finished | early_stop | - | - |

## Acil / bugün yönlendirmesiyle biten senaryolar (5)

- Astım (tek_mesaj): emergency
- Hemoroid (tek_mesaj): urgent_assessment
- Demir eksikliği anemisi (tek_mesaj): emergency
- İdrar yolu tıkanıklığı (tek_mesaj): emergency
- Astım (gunluk): emergency
