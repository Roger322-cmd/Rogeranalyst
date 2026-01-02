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
        df = _read_file_to_df(file, file.name)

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

        # Save dataset immediately (Option A)
        dataset = DataSet.objects.create(
            user=request.user,
            name=file.name,
            original_file=file,
            schema=summary
        )

        buffer = BytesIO()
        cleaned.to_excel(buffer, index=False)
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
    dataset = get_object_or_404(DataSet, pk=pk, user=request.user)
    schema = dataset.schema or {}
    return render(request, "excel_service/dashboard.html", {
        "dataset": dataset,
        "schema": schema,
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

    # Create the HTTP response with PDF headers
    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="dashboard_{dataset.name}.pdf"'

    # Create PDF canvas
    p = canvas.Canvas(response, pagesize=A4)
    width, height = A4

    # Title
    p.setFont("Helvetica-Bold", 16)
    p.drawString(50, height - 50, f"Dashboard Summary: {dataset.name}")

    # Basic info
    p.setFont("Helvetica", 12)
    y = height - 100
    p.drawString(50, y, f"Total Rows: {schema.get('row_count', '-')}")
    y -= 30

    # Column summaries
    p.setFont("Helvetica-Bold", 14)
    p.drawString(50, y, "Column Details:")
    y -= 25

    p.setFont("Helvetica", 11)

    for col in schema.get("columns", []):
        if y < 80:  # Start new page if space is low
            p.showPage()
            p.setFont("Helvetica", 11)
            y = height - 80

        p.drawString(50, y, f"- {col['name']} ({col.get('type', col['dtype'])})")
        y -= 20

        # Add details
        if col.get("type") == "numeric":
            p.drawString(70, y, f"Min: {col['min']}  Max: {col['max']}  Mean: {col['mean']}")
            y -= 20
        elif col.get("type") == "date":
            p.drawString(70, y, f"Min: {col['min']}  Max: {col['max']}")
            y -= 20
        else:
            p.drawString(70, y, f"Unique values: {col['unique']}")
            y -= 20

    # Finish PDF
    p.showPage()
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
    dataset = get_object_or_404(DataSet, pk=pk, user=request.user)
    df = pd.read_excel(dataset.cleaned_file)

    # Optional server-side filtering
    top = request.GET.get("top")
    if top and top.isdigit():
        df = df.head(int(top))

    # Convert NaN → None (JSON-safe)
    df = df.where(pd.notnull(df), None)

    rows = df.to_dict(orient="records")

    # JsonResponse requires safe=False for lists
    return JsonResponse({"rows": rows}, safe=False)
