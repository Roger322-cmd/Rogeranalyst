from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.core.paginator import Paginator

from django.core.files.base import ContentFile
from .models import DataSet
#from .utils.cleaning import clean_dataframe, find_duplicates
from .utils.cleaning import (
    clean_dataframe,
    find_duplicates,
    remove_empty_rows,
    normalize_column_names,
    convert_text_numbers,
    normalize_numeric_spacing,
    fix_inconsistent_capitalization,   # ← ADD THIS
)

from .utils.summarizer import summarise_dataframe

import pandas as pd
from io import BytesIO

# PPTX + PDF
from pptx import Presentation
from pptx.util import Inches
#from xhtml2pdf import pisa
from django.template.loader import render_to_string
#from weasyprint import HTML
from .utils.json_safe import make_json_safe
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt










def _read_file_to_df(file_field, filename):
    if filename.lower().endswith(".csv"):
        return pd.read_csv(file_field)
    else:
        return pd.read_excel(file_field)


#@login_required
#def upload_file(request):
    #if request.method == "POST":
       # file = request.FILES.get("file")
       # if not file:
            #return render(request, "excel_service/upload.html", {"error": "Please choose a file."})

        #dataset = DataSet.objects.create(
            #user=request.user,
            #name=file.name,
            #original_file=file
      #  )

        #df = _read_file_to_df(dataset.original_file, file.name)

        #cleaned = clean_dataframe(df)
        #summary = summarise_dataframe(cleaned)
        #summary = summarise_dataframe(cleaned)
        #summary = make_json_safe(summary) 
        
       
        #←THIS FIXES EVERYTHING

        #buffer = BytesIO()
        #cleaned.to_excel(buffer, index=False)
        #dataset.cleaned_file.save(f"cleaned_{file.name}.xlsx", ContentFile(buffer.getvalue()))

        #dataset.schema = summary
        #dataset.save()
       # print("Cleaned column types:")
       # print(cleaned.dtypes)




        #return redirect("excel_preview", pk=dataset.pk)

    #return render(request, "excel_service/upload.html")


@login_required
def upload_file(request):
    if request.method == "POST":
        file = request.FILES.get("file")
        if not file:
            return render(request, "excel_service/upload.html", {"error": "Please choose a file."})
        # Toggles
        remove_duplicates_flag = request.POST.get("remove_duplicates")
        remove_empty_flag = request.POST.get("remove_empty_rows")
        normalize_flag = request.POST.get("normalize_columns")
        convert_numbers_flag = request.POST.get("convert_numbers")
        fix_caps_flag = request.POST.get("fix_capitalization")

        confirm_duplicates = request.POST.get("confirm_remove_duplicates")
        confirm_cleaning = request.POST.get("confirm_cleaning")


        # Read file
        #df = _read_file_to_df(file, file.name)
        df = _read_file_to_df(BytesIO(file.read()), file.name)


        # Apply cleaning toggles
        if request.POST.get("remove_duplicates"):
            df = df.drop_duplicates().reset_index(drop=True)

        if request.POST.get("remove_empty_rows"):
            df = remove_empty_rows(df)

        if request.POST.get("normalize_columns"):
            df = normalize_column_names(df)

        if request.POST.get("convert_numbers"):
            df = convert_text_numbers(df)

        if request.POST.get("fix_capitalization"):
            df = fix_inconsistent_capitalization(df)

        # Final cleaning pipeline
        cleaned = clean_dataframe(df)

        # Summarize
        summary = summarise_dataframe(cleaned)
        summary = make_json_safe(summary)
        
        file.seek(0)
        # Save dataset immediately (Option A)
        dataset = DataSet.objects.create(
            user=request.user,
            name=file.name,
            original_file=file,
            schema=summary
        )

        buffer = BytesIO()
        cleaned.to_excel(buffer, index=False)
        buffer.seek(0)
        dataset.cleaned_file.save(f"cleaned_{file.name}.xlsx", ContentFile(buffer.getvalue()))
        dataset.save()

        # Redirect to REAL preview page
        return redirect("excel_preview", pk=dataset.pk)

    return render(request, "excel_service/upload.html")


#@login_required
#def preview(request, pk):
    #dataset = get_object_or_404(DataSet, pk=pk, user=request.user)

   # df = pd.read_excel(dataset.cleaned_file)
    #preview_rows = df.head(20).to_html(classes="table table-striped table-sm", index=False)

    #return render(request, "excel_service/preview.html", {
        #"dataset": dataset,
       # "preview_table": preview_rows,
       # "summary": dataset.schema,
  #  })
#def preview_temp(request):
    #temp = request.session.get("cleaned_preview_df")
    #if not temp:
       # return redirect("excel_upload")

    #df = pd.DataFrame(temp["data"], columns=temp["columns"])

    #summary = summarise_dataframe(df)
    #preview_table = df.head(20).to_html(classes="table table-bordered table-sm")

    #return render(request, "excel_service/preview.html", {
        #"dataset": None,
      #  "summary": summary,
       # "preview_table": preview_table,
       # "is_temp": True,   # ← FIXED
  #  })



@login_required
def preview(request, pk):
    dataset = get_object_or_404(DataSet, pk=pk, user=request.user)
    df = pd.read_excel(dataset.cleaned_file)
    preview_table = df.head(20).to_html(classes="table table-bordered table-sm")

    return render(request, "excel_service/preview.html", {
        "dataset": dataset,
        "summary": dataset.schema,
        "preview_table": preview_table,
        "is_temp": False,
    })


@login_required
def dashboard(request, pk):
    import json

    dataset = get_object_or_404(DataSet, pk=pk, user=request.user)
    schema = dataset.schema or {}
    return render(request, "excel_service/dashboard.html", {
        "dataset": dataset,
        "schema": schema,
        "schema_json": json.dumps(schema),
    })



@login_required
def download_cleaned_excel(request, pk):
    dataset = get_object_or_404(DataSet, pk=pk, user=request.user)
    if not dataset.cleaned_file:
        return HttpResponse("No cleaned file available.", status=404)

    response = HttpResponse(dataset.cleaned_file.open("rb").read(),
                            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = f'attachment; filename="cleaned_{dataset.name}.xlsx"'
    return response

@login_required
def export_dashboard_pdf(request, pk):
    dataset = get_object_or_404(DataSet, pk=pk, user=request.user)
    schema = dataset.schema or {}

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="dashboard_{dataset.name}.pdf"'

    # Load cleaned dataset for real chart generation
    df = pd.read_excel(dataset.cleaned_file)

    p = canvas.Canvas(response, pagesize=A4)
    width, height = A4

    # Header
    p.setFont("Helvetica-Bold", 16)
    p.drawString(50, height - 50, f"Dashboard Report: {dataset.name}")

    p.setFont("Helvetica", 12)
    y = height - 100
    p.drawString(50, y, f"Total Rows: {schema.get('row_count', '-')}")
    y -= 25

    # Quick column details
    p.setFont("Helvetica-Bold", 14)
    p.drawString(50, y, "Profile")
    y -= 20
    p.setFont("Helvetica", 10)

    for col in schema.get("columns", [])[:20]:
        if y < 160:
            p.showPage()
            y = height - 70
            p.setFont("Helvetica", 10)

        p.drawString(50, y, f"{col['name']} ({col.get('type', col['dtype'])})")
        y -= 14

        if col.get("type") == "numeric":
            p.drawString(
                70,
                y,
                f"min={col.get('min')} max={col.get('max')} mean={col.get('mean')} median={col.get('median')}",
            )
            y -= 14
        elif col.get("type") == "date":
            p.drawString(70, y, f"min={col.get('min')} max={col.get('max')}")
            y -= 14
        else:
            # profiling payload provides unique_count
            p.drawString(70, y, f"unique={col.get('unique_count', col.get('unique'))}")
            y -= 14


    # Charts section (matplotlib -> embed images)
    numeric_cols = [c["name"] for c in schema.get("columns", []) if c.get("type") == "numeric"]
    date_cols = [c["name"] for c in schema.get("columns", []) if c.get("type") == "date"]
    text_cols = [c["name"] for c in schema.get("columns", []) if c.get("type") == "text"]

    def _plot_hist(numeric_series, title: str):
        numeric_series = numeric_series.dropna()
        plt.figure(figsize=(8, 3.5))
        plt.hist(numeric_series, bins=30, color="#4B9CD3", edgecolor="#1f2d3d")
        plt.title(title)
        plt.tight_layout()
        return plt.gcf()

    def _plot_top_categories(series, title: str, k: int = 10):
        s = series.dropna().astype(str)
        vc = s.value_counts().head(k)
        plt.figure(figsize=(8, 3.5))
        plt.bar(vc.index.astype(str), vc.values, color="#7D5BF6")
        plt.xticks(rotation=45, ha="right")
        plt.title(title)
        plt.tight_layout()
        return plt.gcf()

    def _save_figure_to_png_bytes(fig):
        buf = BytesIO()
        fig.savefig(buf, format="png", dpi=200)
        plt.close(fig)
        buf.seek(0)
        return buf


    def _drawImageFromBytesIO(pdf_canvas, img_buffer: BytesIO, x: float, y: float, w: float, h: float):
        """ReportLab drawImage doesn't reliably accept BytesIO everywhere.
        We write to a temp file to ensure compatibility."""
        import tempfile, os

        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
        try:
            tmp.write(img_buffer.getvalue())
            tmp.flush()
            tmp.close()
            pdf_canvas.drawImage(tmp.name, x, y, width=w, height=h, preserveAspectRatio=True, mask="auto")
        finally:
            try:
                os.unlink(tmp.name)
            except Exception:
                pass


    chart_targets = []

    if numeric_cols:
        chart_targets.append(("hist", numeric_cols[0]))

    if text_cols:
        chart_targets.append(("top", text_cols[0]))

    if date_cols and numeric_cols:
        chart_targets.append(("timeseries", (date_cols[0], numeric_cols[0])))

    # Render charts (bounded): one chart per page to avoid recursion/overflow issues.
    for target in chart_targets:
        p.showPage()
        y = height - 60

        chart_type = target[0]

        if chart_type == "hist":
            col = target[1]
            fig = _plot_hist(pd.to_numeric(df[col], errors="coerce"), f"Histogram: {col}")
            img_buf = _save_figure_to_png_bytes(fig)
            p.setFont("Helvetica-Bold", 12)
            p.drawString(50, y, f"Chart: {col}")
            y -= 10
            png_path = None
            try:
                tmp = BytesIO(img_buf.getvalue())
                # Ensure a filesystem path for ReportLab
                import tempfile, os
                f = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
                try:
                    f.write(tmp.getvalue())
                    f.flush()
                    f.close()
                    png_path = f.name
                    p.drawImage(png_path, 50, y, width=500, height=220, preserveAspectRatio=True, mask='auto')
                finally:
                    try:
                        os.unlink(f.name)
                    except Exception:
                        pass
            except Exception:
                # Fallback: ignore chart if image embedding fails
                pass

        elif chart_type == "top":
            col = target[1]
            fig = _plot_top_categories(df[col], f"Top categories: {col}")
            img_buf = _save_figure_to_png_bytes(fig)
            p.setFont("Helvetica-Bold", 12)
            p.drawString(50, y, f"Chart: {col}")
            y -= 10
            # ReportLab expects a filesystem path, not a BytesIO buffer.
            import tempfile, os
            tmp = BytesIO(img_buf.getvalue())
            f = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
            try:
                f.write(tmp.getvalue())
                f.flush()
                f.close()
                p.drawImage(f.name, 50, 200, width=500, height=220, preserveAspectRatio=True, mask="auto")
            finally:
                try:
                    os.unlink(f.name)
                except Exception:
                    pass

        elif chart_type == "timeseries":
            date_col, value_col = target[1]
            tmp = df.copy()
            tmp[date_col] = pd.to_datetime(tmp[date_col], errors="coerce")
            tmp[value_col] = pd.to_numeric(tmp[value_col], errors="coerce")
            tmp = tmp.dropna(subset=[date_col, value_col])
            tmp = tmp.sort_values(date_col)

            plt.figure(figsize=(8, 3.5))
            plt.plot(tmp[date_col], tmp[value_col], linewidth=1.5, color="#FF6B6B")
            plt.title(f"Trend: {value_col} by {date_col}")
            plt.gcf().autofmt_xdate()
            plt.tight_layout()
            fig = plt.gcf()
            img_buf = _save_figure_to_png_bytes(fig)

            p.setFont("Helvetica-Bold", 12)
            p.drawString(50, y, f"Chart: {value_col} over {date_col}")
            y -= 10
            p.drawImage(img_buf, 50, 200, width=500, height=220, preserveAspectRatio=True, mask='auto')

    p.save()
    return response


#@login_required
#def export_dashboard_pdf(request, pk):
    #dataset = get_object_or_404(DataSet, pk=pk, user=request.user)
  #  schema = dataset.schema or {}

  #  html = render_to_string("excel_service/dashboard_pdf.html", {
        #"dataset": dataset,
        #"schema": schema,
    #})

   # result = BytesIO()
   # pisa.CreatePDF(src=html, dest=result)
    #pdf = result.getvalue()
    #pdf = HTML(string=html).write_pdf()
     
    #response = HttpResponse(pdf, content_type="application/pdf")
 #   response["Content-Disposition"] = f'attachment; filename="dashboard_{dataset.name}.pdf"'
    #return response


@login_required
def export_dashboard_pptx(request, pk):
    dataset = get_object_or_404(DataSet, pk=pk, user=request.user)
    schema = dataset.schema or {}

    prs = Presentation()

    title_slide_layout = prs.slide_layouts[0]
    slide = prs.slides.add_slide(title_slide_layout)
    slide.shapes.title.text = "Data Dashboard"
    slide.placeholders[1].text = f"Dataset: {dataset.name}"

    bullet_slide_layout = prs.slide_layouts[1]
    slide = prs.slides.add_slide(bullet_slide_layout)
    slide.shapes.title.text = "Summary"

    body = slide.placeholders[1].text_frame
    body.text = f"Rows: {schema.get('row_count', 'N/A')}"

    for col in schema.get("columns", [])[:10]:
        p = body.add_paragraph()
        p.text = f"{col['name']} ({col.get('type', col['dtype'])})"
        p.level = 1

    output = BytesIO()
    prs.save(output)
    output.seek(0)

    response = HttpResponse(output.read(),
                            content_type="application/vnd.openxmlformats-officedocument.presentationml.presentation")
    response["Content-Disposition"] = f'attachment; filename="dashboard_{dataset.name}.pptx"'
    return response



@login_required
def api_all_rows(request, pk):
    # Must restrict to the logged-in user; otherwise dashboards can hit
    # inaccessible datasets.
    dataset = get_object_or_404(DataSet, pk=pk, user=getattr(request, 'user', None))

    try:
        if not dataset.cleaned_file:
            return JsonResponse(
                {"error": "No cleaned file available for this dataset."},
                status=404,
            )

        # Cap rows early (before JSON conversion) to avoid huge payloads / timeouts.
        top_raw = request.GET.get("top")
        top = None
        if top_raw is not None and str(top_raw).isdigit():
            top = int(top_raw)
        if top is None or top <= 0:
            top = 200
        # Hard cap to protect server
        top = min(top, 2000)

        df = pd.read_excel(dataset.cleaned_file)
        df = df.head(top)

        # Convert NaN/inf -> None (JSON-safe)
        df = df.replace([pd.NA, pd.NaT], None)
        df = df.where(pd.notnull(df), None)

        # pandas can still contain float('nan') / inf; ensure JSON compliance
        def _json_safe(v):
            try:
                if v is None:
                    return None
                if isinstance(v, float):
                    if v != v:  # NaN
                        return None
                    if v == float('inf') or v == float('-inf'):
                        return None
                return v
            except Exception:
                return None

        # Convert pandas timestamps / dates to JSON-safe strings
        for col in df.columns:
            try:
                if pd.api.types.is_datetime64_any_dtype(df[col]):
                    df[col] = df[col].dt.strftime("%Y-%m-%d %H:%M:%S")
            except Exception:
                pass

        rows = df.to_dict(orient="records")


        # Final recursive sanitization to guarantee JSON compliance
        # (DRF/Django JSON encoder rejects NaN/inf).
        def _sanitize_value(val):
            if val is None:
                return None
            if isinstance(val, float):
                # Python json cannot represent NaN/inf
                if (val != val) or (val == float('inf')) or (val == float('-inf')):
                    return None
                return val

            # pandas may use numpy types that compare strangely; coerce safely
            try:
                import math
                if isinstance(val, (int, str, bool)):
                    return val
                if hasattr(val, 'item'):
                    val2 = val.item()
                    return _sanitize_value(val2)
                # numpy.float64 and friends
                if isinstance(val, (type(float('nan')),)):
                    if math.isnan(val):
                        return None
                    if math.isinf(val):
                        return None
            except Exception:
                pass

            if isinstance(val, dict):
                return {k: _sanitize_value(v) for k, v in val.items()}
            if isinstance(val, list):
                return [_sanitize_value(v) for v in val]
            return val

        rows = [_sanitize_value(row) for row in rows]

        # Hard guarantee: ensure JSON encoding cannot emit NaN/inf.
        import json

        class _NaNToNullEncoder(json.JSONEncoder):
            def encode(self, o):
                # also handle nested floats via default hook
                return super().encode(o)

            def iterencode(self, o, _one_shot=False):
                return super().iterencode(o, _one_shot=_one_shot)

            def default(self, obj):
                return super().default(obj)

        def _replace_nan_inf(obj):
            if obj is None:
                return None
            if isinstance(obj, float):
                if (obj != obj) or obj in (float('inf'), float('-inf')):
                    return None
                return obj
            if isinstance(obj, dict):
                return {k: _replace_nan_inf(v) for k, v in obj.items()}
            if isinstance(obj, list):
                return [_replace_nan_inf(v) for v in obj]
            # pandas Timestamps, etc.
            try:
                if hasattr(obj, 'isoformat'):
                    return obj.isoformat()
            except Exception:
                pass
            return obj

        # Ensure every float is converted to Python float or None.
        # Also convert numpy floats to native python.
        def _force_json(obj):
            if obj is None:
                return None
            # numpy / pandas scalar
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
            if isinstance(obj, (int, str, bool)):
                return obj
            # datetimes/timestamps
            try:
                if hasattr(obj, 'isoformat'):
                    return obj.isoformat()
            except Exception:
                pass
            return str(obj)

        payload = {"rows": _force_json(rows)}
        json_text = json.dumps(payload, allow_nan=False, default=str)
        return HttpResponse(json_text, content_type="application/json")



    except Exception as e:
        return JsonResponse(

            {
                "error": "Failed to load dataset rows.",
                "detail": str(e),
                "type": e.__class__.__name__,
                "dataset_id": pk,
            },
            status=500,
        )




