"""Measure the saved 102-class model on its own held-out data; changes nothing else.

Run from the project root:  python -m health_web.model_eval
Optional:                   python -m health_web.model_eval --no-cv   (skips 5-fold CV)

The test set is rebuilt with the same split function and seed as
train_medisense_102.py, so it is the exact held-out set used in training.
Outputs: reports/model_eval_YYYY-MM-DD.md and two confusion-matrix PNGs.
"""
from collections import Counter
from datetime import date
from pathlib import Path
import argparse
import time

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_recall_fscore_support, top_k_accuracy_score)
from sklearn.model_selection import StratifiedKFold, cross_val_score

from .mapping_102 import DISEASE_LABELS
from .model_102 import DATA, load_bundle
from .train_medisense_102 import SEED, MAX_MASKED_TEST, group_split, keep_k_symptoms

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / 'reports'
CV_FOLDS = 5
# Sequential blue ramp (light -> dark) for the heatmaps.
RAMP = ['#ffffff', '#cce3fd', '#84b9f3', '#338ced', '#1b64be', '#0e3d7e']


def load_data(features):
    df = pd.read_csv(DATA, low_memory=False)
    if [c for c in df.columns if c != 'diseases'] != features:
        raise ValueError('CSV columns differ from the model feature order')
    Xdf = df[features]
    X = Xdf.to_numpy(dtype=np.uint8)
    y = df['diseases'].astype(str).str.strip().to_numpy()
    groups = pd.util.hash_pandas_object(Xdf, index=False).to_numpy()
    return X, y, groups


def nearest_train_distance(Xtr, Xte, chunk=500):
    """Hamming distance from each test row to its closest training row, and that row's index."""
    A = Xtr.astype(np.float32)
    a_count = A.sum(axis=1)
    dist = np.empty(len(Xte), dtype=np.int32)
    idx = np.empty(len(Xte), dtype=np.int64)
    for start in range(0, len(Xte), chunk):
        B = Xte[start:start + chunk].astype(np.float32)
        d = B.sum(axis=1)[:, None] + a_count[None, :] - 2 * (B @ A.T)
        j = d.argmin(axis=1)
        idx[start:start + chunk] = j
        dist[start:start + chunk] = np.rint(d[np.arange(len(j)), j]).astype(np.int32)
    return dist, idx


def label(name):
    return f'{DISEASE_LABELS.get(name, name)} ({name})'


def heatmap(matrix, classes, path, title, vmax, note):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list('seq_blue', RAMP)
    cmap.set_bad('#d9d9d9')
    n = len(classes)
    fig, ax = plt.subplots(figsize=(22, 21), dpi=110)
    im = ax.imshow(matrix, cmap=cmap, vmin=0, vmax=vmax, interpolation='nearest')
    ax.set_xticks(range(n)); ax.set_yticks(range(n))
    ax.set_xticklabels(classes, rotation=90, fontsize=5.5, color='#333333')
    ax.set_yticklabels(classes, fontsize=5.5, color='#333333')
    ax.set_xlabel('Tahmin edilen hastalık', fontsize=11, color='#333333')
    ax.set_ylabel('Gerçek hastalık (test etiketi)', fontsize=11, color='#333333')
    ax.set_title(title, fontsize=14, color='#111111', loc='left', pad=12)
    for side in ax.spines.values():
        side.set_visible(False)
    bar = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01)
    bar.ax.tick_params(labelsize=8, colors='#333333')
    bar.outline.set_visible(False)
    fig.text(0.01, 0.005, note, fontsize=9, color='#555555')
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def md_table(header, rows):
    out = ['| ' + ' | '.join(header) + ' |', '|' + '|'.join('---' for _ in header) + '|']
    out += ['| ' + ' | '.join(str(v) for v in row) + ' |' for row in rows]
    return '\n'.join(out)


def pct(value):
    return f'{100 * value:.2f}'


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--no-cv', action='store_true', help='skip 5-fold cross-validation')
    args = parser.parse_args()
    started = time.perf_counter()
    today = date.today().isoformat()
    REPORTS.mkdir(exist_ok=True)

    model, meta, _ = load_bundle()   # SHA-256 of model, metadata and CSV are checked here
    features, classes = meta['feature_names'], list(model.classes_)
    X, y, groups = load_data(features)
    print(f'Veri: {len(X):,} satır, {len(classes)} hastalık, {len(features)} belirti', flush=True)

    # 1. The training script's own split (same function, same seed).
    tr, te = group_split(X, y, groups)
    Xtr, Xte, ytr, yte = X[tr], X[te], y[tr], y[te]
    if (len(tr), len(te)) != (meta['train_rows'], meta['test_rows']):
        raise ValueError('Rebuilt split sizes differ from metadata.json')
    print(f'Eğitim {len(tr):,} / test {len(te):,} (eğitim betiğiyle aynı bölme)', flush=True)

    # 2. Leakage checks.
    full_dupes = int(pd.DataFrame(np.column_stack([X, y])).duplicated().sum())
    vector_dupes = int(pd.Series(groups).duplicated().sum())
    shared = len(set(groups[tr]) & set(groups[te]))
    print('Yakın kopya taraması...', flush=True)
    dist, nn = nearest_train_distance(Xtr, Xte)
    nn_same = ytr[nn] == yte
    dist_counts = Counter(np.minimum(dist, 4).tolist())

    # 3. Held-out metrics for the saved model.
    proba = model.predict_proba(Xte)
    pred = np.asarray(classes)[proba.argmax(axis=1)]
    acc = accuracy_score(yte, pred)
    macro = f1_score(yte, pred, average='macro', zero_division=0)
    weighted = f1_score(yte, pred, average='weighted', zero_division=0)
    top3 = top_k_accuracy_score(yte, proba, k=3, labels=classes)
    dummy = DummyClassifier(strategy='most_frequent').fit(Xtr, ytr)
    base_acc = accuracy_score(yte, dummy.predict(Xte))
    base_class = dummy.classes_[np.argmax(dummy.class_prior_)]

    p, r, f, s = precision_recall_fscore_support(yte, pred, labels=classes, zero_division=0)
    per_class = pd.DataFrame({'disease': classes, 'precision': p, 'recall': r, 'f1': f, 'support': s,
                              'train': [int((ytr == c).sum()) for c in classes]})
    per_class = per_class.sort_values(['f1', 'recall', 'disease']).reset_index(drop=True)

    cm = confusion_matrix(yte, pred, labels=classes)
    pairs = []
    for i in range(len(classes)):
        for j in range(i + 1, len(classes)):
            if cm[i, j] + cm[j, i]:
                pairs.append((int(cm[i, j] + cm[j, i]), classes[i], classes[j], int(cm[i, j]), int(cm[j, i])))
    pairs.sort(key=lambda t: (-t[0], t[1], t[2]))

    # 4. Same masked check as the training script (only 2, 3 or 4 symptoms kept).
    rng = np.random.default_rng(SEED + 200)
    masked = []
    for k in (2, 3, 4):
        eligible = np.flatnonzero(Xte.sum(axis=1) >= k)
        chosen = rng.choice(eligible, size=min(MAX_MASKED_TEST, len(eligible)), replace=False)
        Xk, yk = keep_k_symptoms(Xte[chosen], k, rng), yte[chosen]
        pk = model.predict_proba(Xk)
        predk = np.asarray(classes)[pk.argmax(axis=1)]
        masked.append((k, len(yk), accuracy_score(yk, predk),
                       f1_score(yk, predk, average='macro', zero_division=0),
                       top_k_accuracy_score(yk, pk, k=3, labels=classes)))

    # 5. Confusion-matrix images (rows normalised to the true class).
    row_norm = cm / cm.sum(axis=1, keepdims=True)
    png_full = REPORTS / f'model_eval_{today}_confusion.png'
    png_err = REPORTS / f'model_eval_{today}_confusion_errors.png'
    names = [DISEASE_LABELS.get(c, c) for c in classes]
    heatmap(row_norm, names, png_full,
            'model_102 karışıklık matrisi: her satır gerçek hastalığın test örneklerinin dağılımı',
            1.0, 'Sentetik test verisi, satır oranı (0-1). Köşegen = doğru tahmin.')
    errors = row_norm.copy()
    np.fill_diagonal(errors, np.nan)
    heatmap(errors, names, png_err,
            'Yalnız hatalar: köşegen gizlendi (gri), renk ölçeği hatalara göre',
            max(float(np.nanmax(errors)), 0.01),
            'Sentetik test verisi, satır oranı. Koyu hücre = o hastalığın örneklerinin sık karıştırıldığı tahmin.')

    # 6. 5-fold cross-validation: retrains a fresh copy with the training script's settings.
    cv = None
    if not args.no_cv:
        print('5 katlı çapraz doğrulama (5 yeni model eğitilir, birkaç dakika sürebilir)...', flush=True)
        folds = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=SEED)
        estimator = LogisticRegression(max_iter=1200, solver='lbfgs')
        cv_acc = cross_val_score(estimator, X, y, cv=folds, scoring='accuracy', n_jobs=-1)
        cv_f1 = cross_val_score(estimator, X, y, cv=folds, scoring='f1_macro', n_jobs=-1)
        cv = (cv_acc, cv_f1)

    counts = pd.Series(y).value_counts()
    symptoms_per_row = X.sum(axis=1)
    report = REPORTS / f'model_eval_{today}.md'
    lines = [
        f'# model_102 değerlendirmesi ({today})', '',
        'Komut: `python -m health_web.model_eval`. Ölçülen model: '
        '`health_web/models_102/logistic_regression.joblib` (uygulamanın kullandığı model; '
        'yükleme sırasında model, metadata ve CSV SHA-256 değerleri doğrulandı).', '',
        '> **Önemli:** Bütün sayılar sentetik veri setine aittir. Gerçek hastalarda doğruluk '
        'ölçülmemiştir; ayrıntı "Sınırlamalar" bölümünde.', '',
        '## Veri ve bölme', '',
        md_table(['Öğe', 'Değer'], [
            ['Veri', f'`health_web/data/{DATA.name}`'],
            ['Satır', f'{len(X):,}'],
            ['Hastalık (sınıf)', len(classes)],
            ['Belirti (özellik, 0/1)', len(features)],
            ['Satır başına belirti', f'ort. {symptoms_per_row.mean():.2f}, en az {symptoms_per_row.min()}, en çok {symptoms_per_row.max()}'],
            ['Hastalık başına örnek', f'en az {counts.min()} ({counts.idxmin()}), medyan {int(counts.median())}, en çok {counts.max()} ({counts.idxmax()})'],
            ['Bölme', '`train_medisense_102.group_split` aynen kullanıldı: GroupShuffleSplit, test %20, seed 42; aynı belirti vektörleri aynı tarafta tutulur. Veride tekrar eden vektör olmadığı için bu pratikte basit rastgele bölmedir; katmanlı (stratified) değildir.'],
            ['Eğitim / test', f'{len(tr):,} / {len(te):,} (metadata.json ile aynı)'],
            ['Testte eğitimde olmayan sınıf', len(set(yte) - set(ytr))],
        ]), '',
        '### Sızıntı (leakage) kontrolü', '',
        md_table(['Kontrol', 'Sonuç'], [
            ['Tam aynı satır (belirtiler + etiket)', full_dupes],
            ['Aynı belirti vektörü (veri setinin tamamında)', vector_dupes],
            ['Hem eğitimde hem testte bulunan vektör', shared],
            ['Test satırının en yakın eğitim satırına uzaklığı 1 belirti', f'{dist_counts.get(1, 0):,} ({pct(dist_counts.get(1, 0) / len(te))}%)'],
            ['Uzaklık 2', f'{dist_counts.get(2, 0):,} ({pct(dist_counts.get(2, 0) / len(te))}%)'],
            ['Uzaklık 3', f'{dist_counts.get(3, 0):,} ({pct(dist_counts.get(3, 0) / len(te))}%)'],
            ['Uzaklık 4 ve üstü', f'{dist_counts.get(4, 0):,} ({pct(dist_counts.get(4, 0) / len(te))}%)'],
            ['En yakın eğitim satırı aynı hastalık (1-NN)', f'{pct(nn_same.mean())}%'],
        ]), '',
        'Birebir kopya sızıntısı yoktur. Ancak test satırlarının çoğu, eğitimdeki bir satırdan '
        'yalnız bir-iki belirtiyle ayrılır; bu, sentetik üretimin doğal sonucudur ve test '
        'sonucunun neden bu kadar yüksek olduğunu açıklar.', '',
        '## Test sonuçları (ayrılmış test seti)', '',
        md_table(['Ölçüt', 'Değer'], [
            ['Doğruluk (accuracy)', pct(acc) + '%'],
            ['Makro F1', f'{macro:.4f}'],
            ['Ağırlıklı F1', f'{weighted:.4f}'],
            ['İlk 3 doğruluğu (top-3)', pct(top3) + '%'],
            [f'Taban çizgisi: hep en sık sınıf ({base_class})', pct(base_acc) + '%'],
            ['Rastgele tahmin (1/102)', pct(1 / len(classes)) + '%'],
        ]), '',
    ]
    if cv is not None:
        cv_acc, cv_f1 = cv
        lines += ['## 5 katlı çapraz doğrulama', '',
                  'Tüm veri üzerinde StratifiedKFold (5 kat, karıştırmalı, seed 42). Her katta '
                  'eğitim betiğindeki ayarlarla (LogisticRegression, lbfgs, max_iter=1200) yeni bir '
                  'model eğitilir; kayıtlı model değişmez.', '',
                  md_table(['Ölçüt', 'Ortalama', 'Std. sapma', 'Katlar'], [
                      ['Doğruluk', pct(cv_acc.mean()) + '%', pct(cv_acc.std()) + '%', ', '.join(pct(v) for v in cv_acc)],
                      ['Makro F1', f'{cv_f1.mean():.4f}', f'{cv_f1.std():.4f}', ', '.join(f'{v:.4f}' for v in cv_f1)],
                  ]), '']
    else:
        lines += ['## 5 katlı çapraz doğrulama', '', '`--no-cv` ile atlandı.', '']
    lines += [
        '## Az belirtiyle test (gerçek kullanıma daha yakın)', '',
        'Eğitim betiğinin yöntemi: test satırlarından rastgele yalnız k belirti bırakılır '
        '(her k için en çok 5.000 satır, seed 242). Sohbette kullanıcılar çoğu zaman 2-3 belirti yazar.', '',
        md_table(['Kalan belirti', 'Örnek', 'Doğruluk', 'Makro F1', 'İlk 3'],
                 [[k, n, pct(a) + '%', f'{m:.4f}', pct(t3) + '%'] for k, n, a, m, t3 in masked]), '',
        '## En kötü 15 hastalık (F1\'e göre)', '',
        md_table(['#', 'Hastalık', 'Precision', 'Recall', 'F1', 'Test örneği', 'Eğitim örneği'],
                 [[i + 1, label(row.disease), f'{row.precision:.3f}', f'{row.recall:.3f}', f'{row.f1:.3f}', row.support, row.train]
                  for i, row in per_class.head(15).iterrows()]), '',
        '## En çok karıştırılan 10 hastalık çifti', '',
        md_table(['#', 'Hastalık A', 'Hastalık B', 'Toplam hata', 'A → B', 'B → A'],
                 [[i + 1, label(a), label(b), total, ab, ba] for i, (total, a, b, ab, ba) in enumerate(pairs[:10])]), '',
        '"A → B": gerçek hastalık A iken model B dedi.', '',
        '## Karışıklık matrisi', '',
        f'- `{png_full.relative_to(ROOT).as_posix()}`: satırlar gerçek hastalık, sütunlar tahmin; '
        'her satır 1\'e normalleştirildi. Koyu köşegen = doğru tahmin.',
        f'- `{png_err.relative_to(ROOT).as_posix()}`: köşegen gizli, renk ölçeği yalnız hatalara göre; '
        'köşegen dışındaki koyu hücreler sistematik karışıklıklardır.', '',
        '## Sınırlamalar', '',
        '- **Veri sentetiktir.** Eğitim betiğinin metadata notu: "Synthetic-dataset evaluation only; '
        'not clinical accuracy or validation." Satırlar gerçek hasta kayıtları değildir; hastalık-belirti '
        'listelerinden üretilmiş örneklerdir. Depoda veri setinin özgün kaynağı ve üretim yöntemi '
        'kayıtlı değildir (doğrulanmadı).',
        f'- **Yüksek test doğruluğu gerçek kullanımdaki başarıyı göstermez.** Test satırları eğitimle aynı '
        f'üretim sürecinden gelir; %{pct(dist_counts.get(1, 0) / len(te))} test satırı eğitimdeki bir satırdan yalnız '
        'bir belirtiyle ayrılır. Model bu sentetik örüntüyü öğrenir; gerçek hastaların belirti dağılımı ölçülmedi.',
        f'- **Az belirtide başarı belirgin düşer:** 2 belirtiyle doğruluk %{pct(masked[0][2])}. Sohbette '
        'kullanıcıların yazdığı belirti sayısı bu duruma daha yakındır.',
        '- **Etiketler tek hastalıktır.** Gerçekte bir kişide birden çok durum, yaş, cinsiyet, süre, şiddet ve '
        'risk etkenleri bulunur; veri setinde bunlar yoktur. Belirtiler yalnız var/yok (0/1) bilgisidir.',
        '- **Sınıf dağılımı gerçek sıklığı yansıtmaz.** Örneğin migren ve gerilim tipi baş ağrısı en az örneğe '
        'sahiptir; toplumda en sık durumlardandır. Sınıf oranları önsel olasılık olarak yorumlanamaz.',
        '- **Uygulamadaki ek katmanlar ölçülmedi.** Bu rapor yalnız modelin ham tahminini ölçer; Türkçe metin '
        'anlama, acil durum kuralları ve aday filtreleri ayrı testlerle değerlendirilir.',
        '- Bu sonuç klinik doğrulama değildir; uygulama tanı koymaz.', '',
        f'Çalışma süresi: {time.perf_counter() - started:.0f} sn.', '',
        '## Ek: tüm hastalıklar (F1\'e göre artan)', '',
        md_table(['Hastalık', 'Precision', 'Recall', 'F1', 'Test', 'Eğitim'],
                 [[label(row.disease), f'{row.precision:.3f}', f'{row.recall:.3f}', f'{row.f1:.3f}', row.support, row.train]
                  for row in per_class.itertuples()]), '',
    ]
    report.write_text('\n'.join(lines), encoding='utf-8')
    print(f'Doğruluk {pct(acc)}% | makro F1 {macro:.4f} | ağırlıklı F1 {weighted:.4f} | ilk 3 {pct(top3)}% | taban {pct(base_acc)}%')
    if cv is not None:
        print(f'5 katlı CV doğruluk {pct(cv[0].mean())}% ± {pct(cv[0].std())}%')
    print(f'Rapor: {report}\nGörseller: {png_full.name}, {png_err.name}')


if __name__ == '__main__':
    main()
