import pandas as pd
from .json_safe import make_json_safe




def _safe_float(x):
    try:
        if x is None:
            return None
        if isinstance(x, (float, int)):
            return float(x)
        return float(x)
    except Exception:
        return None


def _entropy_from_value_counts(counts: dict) -> float | None:
    try:
        total = sum(counts.values())
        if total <= 0:
            return None
        ent = 0.0
        for v in counts.values():
            if v <= 0:
                continue
            p = v / total
            ent -= p * __import__("math").log(p, 2)
        return float(ent)
    except Exception:
        return None


def _infer_mixed_type_object(series: pd.Series) -> dict:
    """Detect mixed numeric/text/date-like values inside an object column via sampling."""
    result = {
        "mixed_type": False,
        "mixed_type_evidence": None,
    }

    if series.dtype != "object":
        return result

    s = series.dropna()
    if s.empty:
        return result

    sample = s.sample(min(len(s), 200), random_state=0) if len(s) > 200 else s

    numeric_hits = 0
    date_hits = 0
    text_hits = 0

    for v in sample:
        sv = v
        if sv is None:
            continue
        if isinstance(sv, (int, float)):
            numeric_hits += 1
            continue
        if isinstance(sv, str):
            stripped = sv.strip()
            if stripped == "":
                continue

            # numeric-ish
            try:
                cleaned = stripped.replace(",", "")
                num = float(cleaned)
                if __import__("math").isfinite(num):
                    numeric_hits += 1
                    continue
            except Exception:
                pass

            # date-ish
            try:
                dt = pd.to_datetime(stripped, errors="coerce", utc=False)
                if dt is not pd.NaT:
                    date_hits += 1
                    continue
            except Exception:
                pass

            text_hits += 1
        else:
            # unknown type, treat as text
            text_hits += 1

    hits = {
        "numeric": numeric_hits,
        "date": date_hits,
        "text": text_hits,
    }
    non_zero = [k for k, v in hits.items() if v > 0]
    if len(non_zero) >= 2:
        result["mixed_type"] = True
        result["mixed_type_evidence"] = hits

    return result


def summarise_dataframe(df):
    # pandas-profiling-style (custom) payload
    summary = {
        "columns": [],
        "row_count": int(len(df)),
    }

    for col in df.columns:
        series = df[col]
        non_null = int(series.notna().sum())
        null = int(series.isna().sum())
        null_rate = (null / len(df)) if len(df) else None

        info = {
            "name": col,
            "dtype": str(series.dtype),
            "non_null": non_null,
            "null": null,
            "null_rate": _safe_float(null_rate),
        }

        mixed = _infer_mixed_type_object(series)
        info.update(mixed)

        # Numeric
        if pd.api.types.is_numeric_dtype(series):
            info.update(
                {
                    "type": "numeric",
                    "unique_count": int(series.nunique(dropna=True)),
                    "min": _safe_float(series.min()),
                    "max": _safe_float(series.max()),
                    "mean": _safe_float(series.mean()),
                    "median": _safe_float(series.median()),
                    "std": _safe_float(series.std()) if series.notna().sum() > 1 else None,
                }
            )

        # Datetime
        elif pd.api.types.is_datetime64_any_dtype(series):
            info.update(
                {
                    "type": "date",
                    "unique_count": int(series.nunique(dropna=True)),
                    "min": str(series.min()) if series.notna().any() else None,
                    "max": str(series.max()) if series.notna().any() else None,
                }
            )

        # Try detect date in object columns
        elif series.dtype == "object":
            # attempt parse success rate for profiling purposes
            try:
                parsed = pd.to_datetime(series, errors="coerce", infer_datetime_format=True)
                parse_rate = float(parsed.notna().mean()) if len(series) else 0.0
            except Exception:
                parsed = None
                parse_rate = 0.0

            if parsed is not None and parse_rate >= 0.6:
                info.update(
                    {
                        "type": "date",
                        "date_parse_success_rate": _safe_float(parse_rate),
                        "unique_count": int(parsed.nunique(dropna=True)),
                        "min": str(parsed.min()) if parsed.notna().any() else None,
                        "max": str(parsed.max()) if parsed.notna().any() else None,
                    }
                )
            else:
                vc = series.value_counts(dropna=True)
                top_n = vc.head(10)
                counts_dict = {str(k): int(v) for k, v in top_n.items()}
                info.update(
                    {
                        "type": "text",
                        "unique_count": int(series.nunique(dropna=True)),
                        "top_values": counts_dict,
                        "entropy": _entropy_from_value_counts({k: v for k, v in top_n.items()}),
                    }
                )

        # Fallback: treat as text
        else:
            vc = series.value_counts(dropna=True)
            top_n = vc.head(10)
            info.update(
                {
                    "type": "text",
                    "unique_count": int(series.nunique(dropna=True)),
                    "top_values": {str(k): int(v) for k, v in top_n.items()},
                    "entropy": _entropy_from_value_counts({k: v for k, v in top_n.items()}),
                }
            )

        summary["columns"].append(make_json_safe(info))

    return make_json_safe(summary)


#def summarise_dataframe(df):
   # summary = {
        #"columns": [],
        #"row_count": int(len(df)),
  #  }

  #  for col in df.columns:
        #series = df[col]
        #info = {
           # "name": col,
            #"dtype": str(series.dtype),
           # "non_null": int(series.notna().sum()),
          #  "null": int(series.isna().sum()),
        #}

        #if pd.api.types.is_numeric_dtype(series):
           # info.update({
               # "type": "numeric",
                #"min": float(series.min()),
               # "max": float(series.max()),
              #  "mean": float(series.mean()) if series.notna().any() else None,
               # "median": float(series.median()) if series.notna().any() else None,
          #  })

        #elif pd.api.types.is_datetime64_any_dtype(series):
          #  info.update({
               # "type": "date",
            #    "min": str(series.min()) if series.notna().any() else None,
        #        "max": str(series.max()) if series.notna().any() else None,
          #  })

      #  else:
         #   info.update({
              #  "type": "text",
             #   "unique": int(series.nunique()),
           #     "top_values": series.value_counts().head(5).to_dict(),
         #   })

        #summary["columns"].append(info)

    #return summary
