from __future__ import annotations

import math


def _sigmoid(x: float) -> float:
    try:
        return 1.0 / (1.0 + math.exp(-x))
    except OverflowError:
        return 0.0 if x < 0 else 1.0


def score_from_features(features: dict) -> int:
    """
    Kiçik, izaholunan AI skoru (linear + sigmoid).
    Giriş: risk_engine.analyze_file_static nəticələrindən və (opsional) dinamik xüsusiyyətlərdən ibarət dict.
    """
    # Default-lar
    entropy = float(features.get("entropy", 0.0) or 0.0)
    sus_hits = int(((features.get("suspicious_strings") or {}).get("suspect_hits")) or 0)
    url_cnt = int(((features.get("suspicious_strings") or {}).get("url_count")) or 0)
    zip_info = features.get("zip_info") or {}
    pe_info = features.get("pe_info") or {}

    zip_members = int(zip_info.get("members", 0) or 0)
    zip_exe = int(zip_info.get("exe_like", 0) or 0)
    zip_script = int(zip_info.get("script_like", 0) or 0)
    zip_enc = int(zip_info.get("encrypted", 0) or 0)

    pe_imports = int(pe_info.get("imports_hits", 0) or 0)
    pe_packed = int(pe_info.get("suspicious_sections", 0) or 0)

    # Linear kombinasiyalar (təqribi çəkilər)
    z = 0.0
    z += 0.35 * (entropy - 5.0)            # 5-dən yuxarı artdıqca risk artır
    z += 0.50 * sus_hits                   # şübhəli sətrlərin sayı
    z += 0.30 * min(url_cnt, 10)
    z += 0.45 * min(zip_exe, 5)
    z += 0.30 * min(zip_script, 5)
    z += 0.25 * min(zip_members, 50) / 10.0
    z += 0.60 * min(zip_enc, 1)            # şifrəli arxiv bonus rizki
    z += 0.40 * min(pe_imports, 10)
    z += 0.50 * min(pe_packed, 10)

    # Sigmoid → 0..1, sonra 0..100
    score = int(round(_sigmoid(z / 6.0) * 100))
    return max(0, min(score, 100))
