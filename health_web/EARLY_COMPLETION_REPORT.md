# Erken sonuçlandırma ve soru seçimi

30 Ekim 2026. İstek doğrultusunda test çalıştırılmadı. Değişiklikler kod okumasıyla incelendi; çalışma zamanı doğrulaması yapılmadı.

## Bulunan nedenler

Mevcut soru üreticisi, kayıtlı soruları eksik ayırıcı bulgu ve hastalıklar arasındaki ilişki dağılımına göre sıralıyor, ancak yanıtın değerlendirmeyi değiştirip değiştirmeyeceğini eleme koşulu yapmıyordu. Konuşma akışı bu listenin ilk sorusunu seçiyordu. Erken durdurmanın bir kolu önce en az bir soru sorulmasını gerektiriyordu. İlk sunum üç durumu açıklarken son özet ancak belirli bitiş koşullarında çağrılıyordu.

## Değişiklikler

- `response_presentation.py`: Yakın değerlendirmelerde kayıtlı eksik ayırıcı veya ayırt edici belirtilerle sınırlı soru filtresi eklendi. Bilinen olumlu, olumsuz ve belirsiz yanıtlar eşdeğer belirti adlarıyla birlikte elenir. Olası var/yok yanıtları mevcut `assess()` bilgi değerlendirmesinden geçirilir; öne çıkan durum veya desteklenen ilk durumların sırası değişmiyorsa soru elenir. Bu kontrol yeni tahmin modeli değildir; mevcut model sırası sabit tutulur ve aynı hastalık bilgileri kullanılır. Olası yanıtlar sohbet kaydına yazılmaz.
- `conversation.py`: Güvenilir destek oluştuğunda veya işe yarayan soru kalmadığında ilk tur dahil son özete geçilir. Normal akışta iki sorudan sonra sonuçlandırma hedeflenir. En yakın durumun değerlendirmesini değiştirebilecek zorunlu ayırıcı sorular kaldığında mevcut beş soru sınırına kadar devam edilebilir. Yanıtlanmamış yararlı soru korunur; yeterli bilgi oluştuğunda soru kapatılır. Gerçek kullanıcı yanıtlarında mevcut model yine olumlu/olumsuz/belirsiz kayıtlarla çağrılır.
- İlk ve sonraki sunumlarda yalnız güvenilir biçimde desteklenen tek durum öne çıkarılır. Böyle bir durum yoksa isim seçilmez. Mevcut iç değerlendirme ve API hastalık kayıtları değiştirilmez.
- `final_assessment.py`: Kullanıcıya görünen sonuç metnindeki teknik ifadeler sadeleştirildi. Öz bakım, doktora başvuru, bölüm önerisi ve kaynak bağlantıları korunur.

Belirti sayısı tek başına hastalık seçme veya durdurma koşulu değildir. İki soruda mutlaka hastalık bulunacağı garanti edilmez; belirsiz sonuç da değerlendirmeyi tamamlayabilir. Boyun veya omuz gibi genel ilişkili belirtiler sırf listede bulunduğu için sorulmaz: kayıtlı ayırıcı ilişki ve yanıt etkisi koşullarını geçmeleri gerekir.

Acil güvenlik soruları bu filtreye ve iki soru hedefine tabi değildir. Mevcut acil akış, 112 önceliği, düzeltmeler ve beş normal takip sorusu üst sınırı korunur. İlaç, model, hastalık verileri ve arayüz dosyaları değiştirilmedi.
