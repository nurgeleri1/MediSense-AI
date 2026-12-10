"""Presentation safeguards around the unchanged research ranking model."""

# Observations that alone cannot point to a particular condition.
NONSPECIFIC={'nausea','dizziness','fatigue'}


def _supported(raw):
    return [r for r in raw.get('candidate_audit',[]) if r.get('compatibility')=='supported']


def nonspecific_only(raw):
    """Every source-supported candidate rests only on nonspecific observations."""
    supported=_supported(raw)
    return bool(supported) and all(set(r.get('matched_symptoms',[]))<=NONSPECIFIC for r in supported)


def insufficient_evidence(raw):
    """No supported candidate is matched by at least two reported symptoms, one of them specific.

    Candidate names are then withheld from the final summary. Model scores and the
    audit are unchanged; this is a presentation rule, not a clinical judgement.
    """
    supported=_supported(raw)
    # A user-approved single specific sign (symptom_compatibility.SIGNATURES) is enough on its own.
    if any(r.get('signature') for r in supported):return False
    return bool(supported) and not any(
        len(set(r.get('matched_symptoms',[])))>=2 and set(r.get('matched_symptoms',[]))-NONSPECIFIC
        for r in supported)


def cautious_result(raw,positive):
    # The current backend uses shared source-backed missing-evidence rules,
    # including recurrent panic context, rather than a disease-name blacklist.
    if raw.get('ranking_policy')=='source_supported_coverage_then_model_rank':
        # Nonspecific observations alone (e.g. only dizziness) never name a condition,
        # also in intermediate replies. The audit stays for follow-up question selection.
        if raw['status']=='possible_conditions' and nonspecific_only(raw):
            return dict(raw,status='need_more_information',candidates=[],insufficient_evidence=True)
        return raw
    # These observations alone cannot distinguish psychiatric from physical causes.
    # Keep the model and its inputs untouched; withhold the ranked disease list.
    nonspecific=NONSPECIFIC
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
