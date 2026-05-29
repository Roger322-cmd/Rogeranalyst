from rest_framework import generics, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

import pandas as pd

from .models import DataSet
from .serializers import DataSetSerializer


class DataSetListCreateView(generics.ListCreateAPIView):
    serializer_class = DataSetSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return DataSet.objects.filter(user=self.request.user)


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def dataset_rows(request, pk):
    dataset = generics.get_object_or_404(DataSet, pk=pk, user=request.user)

    df = pd.read_excel(dataset.cleaned_file)
    limit = int(request.GET.get("limit", 100))
    data = df.head(limit).to_dict(orient="records")
    return Response({"rows": data})

@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def dataset_summary(request, pk):
    dataset = generics.get_object_or_404(DataSet, pk=pk, user=request.user)
    return Response(dataset.schema or {})

@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def dataset_all_rows(request, pk):
    # IMPORTANT: frontend calls this endpoint from the logged-in dashboard.
    # Ensure we return JSON errors (not HTML) if dataset reading fails.
    dataset = generics.get_object_or_404(DataSet, pk=pk, user=request.user)
    try:
        df = pd.read_excel(dataset.cleaned_file)

        # Sanitize NaN/inf and numpy scalar floats so DRF JSON encoding
        # doesn't fail with: "Out of range float values are not JSON compliant: nan".
        def _force_json(obj):
            if obj is None:
                return None
            try:
                if hasattr(obj, 'item') and not isinstance(obj, (str, bytes, dict, list)):
                    obj = obj.item()
            except Exception:
                pass

            if isinstance(obj, float):
                if (obj != obj) or (obj == float('inf')) or (obj == float('-inf')):
                    return None
                return obj

            if isinstance(obj, dict):
                return {k: _force_json(v) for k, v in obj.items()}
            if isinstance(obj, list):
                return [_force_json(v) for v in obj]

            try:
                if hasattr(obj, 'isoformat'):
                    return obj.isoformat()
            except Exception:
                pass

            return obj

        data = df.to_dict(orient="records")
        return Response({"rows": _force_json(data)})
    except Exception as e:
        return Response({"error": str(e)}, status=500)




@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def distinct_values(request, pk):
    dataset = generics.get_object_or_404(DataSet, pk=pk, user=request.user)
    column = (request.GET.get("column") or "").strip()
    limit = request.GET.get("limit")

    if not column:
        return Response({"error": "Missing column parameter."}, status=400)

    df = pd.read_excel(dataset.cleaned_file)

    # Resolve column with case-insensitive fallback
    if column not in df.columns:
        col_map = {str(c).lower(): c for c in df.columns}
        if column.lower() in col_map:
            column = col_map[column.lower()]
        else:
            return Response({"error": f"Unknown column: {column}"}, status=400)

    values = df[column].dropna().astype(str).unique().tolist()

    if limit and str(limit).isdigit():
        values = values[: int(limit)]

    # Keep stable-ish order by sorting strings
    values.sort(key=lambda x: x.lower())
    return Response({"column": column, "values": values})


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def if_aggregate(request, pk):
    dataset = generics.get_object_or_404(DataSet, pk=pk, user=request.user)
    df = pd.read_excel(dataset.cleaned_file)

    payload = request.data or {}
    function = (payload.get("function") or "").strip().lower()  # sumif/countif/averageif/medianif

    range_column = (payload.get("range_column") or "").strip()  # for countif this is unused
    criteria_column = (payload.get("criteria_column") or "").strip()
    operator = (payload.get("operator") or "=").strip()  # =, !=, >, <, >=, <=, contains
    criteria_value = payload.get("criteria_value")

    sum_range_column = (payload.get("sum_range_column") or "").strip()  # for sum/avg/median

    row_subset = payload.get("row_subset") or {"type": "all"}
    subset_type = (row_subset.get("type") or "all").strip().lower()
    subset_n = row_subset.get("n")

    if not function or function not in {"countif", "sumif", "averageif", "medianif"}:
        return Response({"error": "Invalid function."}, status=400)

    def _resolve_col(colname: str):
        if colname in df.columns:
            return colname
        col_map = {str(c).lower(): c for c in df.columns}
        if colname.lower() in col_map:
            return col_map[colname.lower()]
        raise ValueError(f"Unknown column: {colname}")

    try:
        criteria_column = _resolve_col(criteria_column)
        if function in {"sumif", "averageif", "medianif"}:
            sum_range_column = _resolve_col(sum_range_column)
        if function == "countif":
            # optional: allow counting non-null in range_column if provided
            if range_column:
                range_column = _resolve_col(range_column)
        else:
            if range_column:
                # ignore for now
                pass
    except Exception as e:
        return Response({"error": str(e)}, status=400)

    # Apply row subset first
    if subset_type in {"top", "head"}:
        if subset_n is None or not str(subset_n).isdigit():
            return Response({"error": "subset_n is required for top."}, status=400)
        df = df.head(int(subset_n))
    # all/bottom not implemented in first pass

    # Condition filter
    s = df[criteria_column]

    op = operator.lower()
    if op == "contains":
        mask = s.astype(str).str.contains(str(criteria_value), case=False, na=False)
    elif op in {"=", "=="}:
        mask = s.astype(str) == str(criteria_value)
    elif op == "!=":
        mask = s.astype(str) != str(criteria_value)
    elif op in {">", "<", ">=", "<="}:
        sn = pd.to_numeric(s, errors="coerce")
        vn = pd.to_numeric(criteria_value, errors="coerce")
        if pd.isna(vn):
            return Response({"error": "criteria_value must be numeric for numeric operators."}, status=400)
        if op == ">":
            mask = sn > vn
        elif op == "<":
            mask = sn < vn
        elif op == ">=":
            mask = sn >= vn
        else:
            mask = sn <= vn
    else:
        return Response({"error": "Unsupported operator."}, status=400)

    filtered = df[mask]

    if function == "countif":
        if range_column:
            # COUNT = count of non-null in range_column within the condition
            result = filtered[range_column].notna().sum()
            return Response({"result_text": f"COUNTIF: {result} rows matching condition"})
        return Response({"result_text": f"COUNTIF: {len(filtered)} rows matching condition"})

    # For sum/avg/median we aggregate sum_range_column over the filtered set
    sn = pd.to_numeric(filtered[sum_range_column], errors="coerce").dropna()
    if sn.empty:
        return Response({"result_text": "0"})

    if function == "sumif":
        val = sn.sum()
        return Response({"result_text": f"SUMIF: {val}"})
    if function == "averageif":
        val = sn.mean()
        return Response({"result_text": f"AVERAGEIF: {val}"})
    if function == "medianif":
        val = sn.median()
        return Response({"result_text": f"MEDIANIF: {val}"})

    return Response({"error": "Unsupported function."}, status=400)


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def dataset_query(request, pk):
    dataset = generics.get_object_or_404(DataSet, pk=pk, user=request.user)
    df = pd.read_excel(dataset.cleaned_file)

    try:
        payload = request.data or {}
    except Exception:
        payload = {}

    text = str(payload.get("text") or "").strip().lower()
    action = (payload.get("action") or "").strip().lower()
    column = (payload.get("column") or "").strip()
    date_column = (payload.get("date_column") or "").strip()
    y_column = (payload.get("y_column") or "").strip()

    # Optional simple filter (UI): filter_column == filter_value
    filter_column = (payload.get("filter_column") or "").strip()
    filter_value = payload.get("filter_value")

    # We do NOT apply UI filters here permanently, because COUNTIF/SUMIF/etc.
    # require their own condition parsing from the user text.
    # We'll apply UI filter only for actions that explicitly use it.


    def _as_number_series(s: pd.Series) -> pd.Series:
        return pd.to_numeric(s, errors="coerce")

    def _safe_float(x):
        if x is None:
            return None
        try:
            if pd.isna(x):
                return None
        except Exception:
            pass
        try:
            return float(x)
        except Exception:
            return None

    # Decide action using either explicit `action` or keywords in `text`
    chosen = action
    if not chosen:
        # Excel-like functions
        # Supported patterns:
        # - countif: "count rows if <col> = <value>" OR "countif <col> = <value>"
        # - sumif/averageif/medianif with same "if <col> = <value>" pattern
        if "countif" in text or ("count" in text and "if" in text):
            chosen = "countif"
        elif "sumif" in text or ("sum" in text and "if" in text):
            chosen = "sumif"
        elif "averageif" in text or ("average" in text and "if" in text):
            chosen = "averageif"
        elif "medianif" in text or ("median" in text and "if" in text):
            chosen = "medianif"

        # Sorting / filtering
        elif "filter" in text or "where" in text:
            chosen = "filter_equals"
        elif "sort" in text and "date" in text:
            chosen = "sort_by_date"
        elif "sort" in text and "column" in text:
            chosen = "sort_by_column"
        elif "sort" in text:
            chosen = "sort_by_column"

        # Simple aggregates
        elif "median" in text:
            chosen = "median"
        elif "average" in text or "mean" in text:
            chosen = "average"
        elif "sum" in text or "total" in text:
            chosen = "sum"
        elif "minimum" in text or "min" in text:
            chosen = "min"
        elif "maximum" in text or "max" in text:
            chosen = "max"
        elif "count" in text and "row" in text:
            chosen = "count_rows"
        elif "count" in text:
            chosen = "count_rows"

        # Charts
        elif "bar chart" in text or ("bar" in text and "chart" in text):
            chosen = "bar_chart"
        elif "pie chart" in text or ("pie" in text and "chart" in text):
            chosen = "pie_chart"
        elif "line chart" in text or ("line" in text and "chart" in text):
            chosen = "line_chart"
        elif "scatter" in text and "chart" in text:
            chosen = "scatter_chart"
        elif "plot" in text and "bar" in text:
            chosen = "bar_chart"
        elif "plot" in text and "pie" in text:
            chosen = "pie_chart"

    if not chosen:
        return Response({"error": "No action provided. Send action or a plain-English text request."}, status=400)

    # -------------------------------
    # Helper: parse simple conditions from plain-English
    # Supported format examples:
    # - "status = Active"
    # - "gender equal = Male"
    # - "sales > 1000"
    # - "country equals Kenya"
    # -------------------------------
    def _parse_condition_from_text(text_in: str):
        t = (text_in or "").lower()

        # normalize synonyms
        t = t.replace("equals", "=")
        t = t.replace("equal", "=")
        t = t.replace("contains", "~")
        t = t.replace("greater than", ">")
        t = t.replace("less than", "<")

        ops = [">=", "<=", "!=", "=", ">", "<", "~"]
        for op in ops:
            if op in t:
                left, right = t.split(op, 1)
                col = left.strip()
                # strip common prefixes
                col = col.replace("where ", "").strip()
                col = col.replace("if ", "").strip()
                col = col.replace("countif ", "").strip()
                col = col.replace("sumif ", "").strip()
                col = col.replace("averageif ", "").strip()
                col = col.replace("medianif ", "").strip()

                val = right.strip().strip('"').strip("'")
                return {"column": col, "op": op, "value": val}

        return None

    def _apply_condition(frame: pd.DataFrame, cond: dict) -> pd.DataFrame:
        if not cond:
            return frame

        col = cond["column"]
        op = cond["op"]
        value = cond["value"]

        # Resolve column: exact match first, otherwise try case-insensitive match.
        if col not in frame.columns:
            col_ci_map = {str(c).lower(): c for c in frame.columns}
            if col.lower() in col_ci_map:
                col = col_ci_map[col.lower()]
            else:
                raise ValueError(f"Unknown condition column: {cond['column']}")

        if op == "~":
            # contains (case-insensitive for strings)
            s = frame[col].astype(str)
            return frame[s.str.contains(str(value), case=False, na=False)]

        if op in {">", "<", ">=", "<="}:
            num = pd.to_numeric(frame[col], errors="coerce")
            vnum = pd.to_numeric(value, errors="coerce")
            if pd.isna(vnum):
                raise ValueError(f"Condition value is not numeric for {op}: {value}")
            if op == ">":
                return frame[num > vnum]
            if op == "<":
                return frame[num < vnum]
            if op == ">=":
                return frame[num >= vnum]
            if op == "<=":
                return frame[num <= vnum]

        # Equality / not equal
        if op == "=":
            return frame[frame[col].astype(str) == str(value)]
        if op == "!=":
            return frame[frame[col].astype(str) != str(value)]

        raise ValueError(f"Unsupported operator: {op}")

    def _get_condition_for_if_functions():
        # Priority: UI filter if provided, else parse from text.
        if filter_column:
            # map UI filter to condition
            return {"column": filter_column, "op": "=", "value": filter_value}
        return _parse_condition_from_text(text)

    # COUNT
    if chosen == "count_rows":
        return Response({"result_text": f"Count of rows: {len(df)}"})

    if chosen in {"countif", "sumif", "averageif", "medianif"}:
        cond = _get_condition_for_if_functions()
        try:
            filtered = _apply_condition(df, cond)
        except Exception as e:
            return Response({"error": f"Invalid condition: {e}"}, status=400)

        # Determine target aggregation column
        # Use UI column dropdown as priority, else try to infer from text.
        agg_col = column
        if not agg_col:
            # naive inference: after 'sum'/'average'/'median' comes the column name
            tokens = text.split()
            # pick first token that matches a column
            for c in df.columns:
                if str(c).lower() in tokens:
                    agg_col = c
                    break

        if chosen == "countif":
            return Response({"result_text": f"Count rows matching condition: {len(filtered)}"})

        if not agg_col or agg_col not in filtered.columns:
            return Response({"error": "Missing or invalid aggregation column for this IF function."}, status=400)

        s = _as_number_series(filtered[agg_col]).dropna()
        if s.empty:
            return Response({"result_text": f"No numeric data found in column: {agg_col}"})

        if chosen == "sumif":
            val = s.sum()
            return Response({"result_text": f"Sum of {agg_col} for condition: {_safe_float(val)}"})
        if chosen == "averageif":
            val = s.mean()
            return Response({"result_text": f"Average of {agg_col} for condition: {_safe_float(val)}"})
        if chosen == "medianif":
            val = s.median()
            return Response({"result_text": f"Median of {agg_col} for condition: {_safe_float(val)}"})


    # SORT
    if chosen == "sort_by_date":
        col = date_column or column
        if not col:
            return Response({"error": "Missing date column for sorting."}, status=400)
        if col not in df.columns:
            return Response({"error": f"Unknown date column: {col}"}, status=400)
        tmp = df.copy()
        tmp[col] = pd.to_datetime(tmp[col], errors="coerce")
        tmp = tmp.dropna(subset=[col]).sort_values(col)
        table_html = tmp.head(50).to_html(classes="table table-bordered table-sm", index=False)
        return Response({"result_text": f"Sorted by date: {col}", "table_html": table_html})

    if chosen == "sort_by_column":
        col = column
        if not col:
            return Response({"error": "Missing column for sorting."}, status=400)
        if col not in df.columns:
            return Response({"error": f"Unknown column: {col}"}, status=400)
        tmp = df.sort_values(col)
        table_html = tmp.head(50).to_html(classes="table table-bordered table-sm", index=False)
        return Response({"result_text": f"Sorted by: {col}", "table_html": table_html})

    # NUMERIC AGGREGATIONS
    if chosen in {"median", "sum", "min", "max", "average"}:
        if not column:
            return Response({"error": "Missing column for aggregation."}, status=400)
        if column not in df.columns:
            return Response({"error": f"Unknown column: {column}"}, status=400)

        s = _as_number_series(df[column]).dropna()
        if s.empty:
            return Response({"result_text": f"No numeric data found in column: {column}"})

        if chosen == "median":
            val = s.median()
            return Response({"result_text": f"Median of {column}: {_safe_float(val)}"})
        if chosen == "sum":
            val = s.sum()
            return Response({"result_text": f"Sum of {column}: {_safe_float(val)}"})
        if chosen == "min":
            val = s.min()
            return Response({"result_text": f"Minimum of {column}: {_safe_float(val)}"})
        if chosen == "max":
            val = s.max()
            return Response({"result_text": f"Maximum of {column}: {_safe_float(val)}"})
        if chosen == "average":
            val = s.mean()
            return Response({"result_text": f"Average of {column}: {_safe_float(val)}"})

    # CHART GENERATION
    if chosen == "line_chart":
        # The UI may send a non-date column even when action is line chart.
        # Always validate/parse the date column before using .dt.
        date_col = date_column or column
        value_col = (payload.get("value_column") or "").strip() or column

        if not date_col or date_col not in df.columns:
            return Response({"error": "Missing or invalid date column."}, status=400)
        if not value_col or value_col not in df.columns:
            return Response({"error": "Missing or invalid value column."}, status=400)

        tmp = df.copy()
        tmp.loc[:, date_col] = pd.to_datetime(tmp[date_col], errors="coerce")
        tmp.loc[:, value_col] = pd.to_numeric(tmp[value_col], errors="coerce")

        tmp = tmp.dropna(subset=[date_col, value_col]).sort_values(date_col).head(100)
        if tmp.empty:
            return Response({"error": "No rows left after parsing date/value for line chart."}, status=400)

        if not pd.api.types.is_datetime64_any_dtype(tmp[date_col]):
            return Response({"error": f"Column {date_col} could not be parsed as datetime."}, status=400)

        labels = tmp[date_col].dt.strftime("%Y-%m-%d").tolist()
        return Response({
            "result_text": f"Line chart: {value_col} over {date_col}",
            "chart_type": "line",
            "chart_data": {"labels": labels, "values": tmp[value_col].tolist()},
        })

    if chosen == "bar_chart":

        if not column:
            return Response({"error": "Missing column for bar chart."}, status=400)
        if column not in df.columns:
            return Response({"error": f"Unknown column: {column}"}, status=400)
        counts = df[column].value_counts().head(10).to_dict()
        return Response({
            "result_text": f"Bar chart for {column}",
            "chart_type": "bar",
            "chart_data": {"labels": list(counts.keys()), "values": list(counts.values())}
        })

    if chosen == "pie_chart":
        if not column:
            return Response({"error": "Missing column for pie chart."}, status=400)
        if column not in df.columns:
            return Response({"error": f"Unknown column: {column}"}, status=400)
        counts = df[column].value_counts().head(10).to_dict()
        return Response({
            "result_text": f"Pie chart for {column}",
            "chart_type": "pie",
            "chart_data": {"labels": list(counts.keys()), "values": list(counts.values())}
        })



    if chosen == "scatter_chart":
        x_col = (payload.get("x_column") or "").strip() or column
        y_col = (payload.get("y_column") or "").strip() or column
        if not x_col or x_col not in df.columns:
            return Response({"error": "Missing or invalid X column."}, status=400)
        if not y_col or y_col not in df.columns:
            return Response({"error": "Missing or invalid Y column."}, status=400)
        tmp = df[[x_col, y_col]].copy()
        # Robust conversion: ensure pandas Series before to_numeric.
        tmp.loc[:, x_col] = pd.to_numeric(pd.Series(tmp[x_col]), errors="coerce")
        tmp.loc[:, y_col] = pd.to_numeric(pd.Series(tmp[y_col]), errors="coerce")
        tmp = tmp.dropna().head(200)
        if tmp.empty:
            return Response({"error": "No valid numeric points available for scatter chart."}, status=400)
        return Response({
            "result_text": f"Scatter chart: {x_col} vs {y_col}",
            "chart_type": "scatter",
            "chart_data": {"x": tmp[x_col].tolist(), "y": tmp[y_col].tolist()}
        })

    return Response({"error": f"Unsupported action: {chosen}"}, status=400)