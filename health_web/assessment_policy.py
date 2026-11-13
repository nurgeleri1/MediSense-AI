"""Presentation safeguards around the unchanged research ranking model."""


def cautious_result(raw,positive):
    # The current backend uses shared source-backed missing-evidence rules,
    # including recurrent panic context, rather than a disease-name blacklist.
    if raw.get('ranking_policy')=='source_supported_coverage_then_model_rank':
        return raw
    # These observations alone cannot distinguish psychiatric from physical causes.
    # Keep the model and its inputs untouched; withhold the ranked disease list.
    nonspecific={'nausea','dizziness','fatigue'}
    if raw['status']=='possible_conditions' and not set(positive)&{'anxiety','persistent_worry','depression'}:
        ranked=raw.get('candidates',[])
        remaining=[c for c in ranked if c['disease'].lower() not in {'panic attack','panic disorder'}]
        if len(remaining)!=len(ranked):
            raw=dict(raw,candidates=remaining)
            if not remaining:
                return dict(raw,status='need_more_information',questions=[],assessment_deferred=True,
                            message='Bu belirtilerden psikiyatrik bir hastalık sonucu çıkarılamaz. Daha fazla bilgi ve sağlık değerlendirmesi gerekir.')
    if raw.get('backend')!='models_102' and raw['status']=='possible_conditions' and positive and set(positive)<=nonspecific:
        return dict(raw,status='need_more_information',candidates=[],questions=[],assessment_deferred=True,
                    message='Bu özgül olmayan belirtilerle hastalık adı önermek için yeterli bilgi yok. Eşlik eden başka yakınmalarınızı ve başlangıç zamanını belirtin.')
    return raw
