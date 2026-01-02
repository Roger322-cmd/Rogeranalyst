import pandas as pd
from .json_safe import make_json_safe




def summarise_dataframe(df):
    summary = {
        "columns": [],
        "row_count": int(len(df)),
    }

    for col in df.columns:
        series = df[col]
        info = {
            "name": col,
            "dtype": str(series.dtype),
            "non_null": int(series.notna().sum()),
            "null": int(series.isna().sum()),
        }

        if pd.api.types.is_numeric_dtype(series):
            info.update({
                "type": "numeric",
                "min": float(series.min()) if series.notna().any() else None,
                "max": float(series.max()) if series.notna().any() else None,
                "mean": float(series.mean()) if series.notna().any() else None,
                "median": float(series.median()) if series.notna().any() else None,
            })

        elif pd.api.types.is_datetime64_any_dtype(series):
            info.update({
                "type": "date",
                "min": str(series.min()) if series.notna().any() else None,
                "max": str(series.max()) if series.notna().any() else None,
            })

        else:
            info.update({
                "type": "text",
                "unique": int(series.nunique()),
                "top_values": {str(k): int(v) for k, v in series.value_counts().head(5).items()},
            })

        summary["columns"].append(info)

    #return summary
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
