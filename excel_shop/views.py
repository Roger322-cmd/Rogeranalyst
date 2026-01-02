from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.http import HttpResponseForbidden, FileResponse, Http404, JsonResponse
from django.core.mail import send_mail
from django.conf import settings

from .models import ExcelTemplate, TemplateCategory, PurchaseRequest, TemplateReview


def _send_download_email(purchase_request: PurchaseRequest):
    """
    Sends an email with the secure download link.
    Called after manual approval or PayPal payment.
    """
    download_url = settings.SITE_BASE_URL + purchase_request.get_download_url()
    subject = f"Your download link for {purchase_request.template.title}"
    message = (
        f"Hello {purchase_request.full_name},\n\n"
        f"Thank you for purchasing the template: {purchase_request.template.title}.\n"
        f"You can download your file using this secure link:\n\n"
        f"{download_url}\n\n"
        f"If the link does not work or expires, please contact us.\n\n"
        f"Best regards,\nRogerAnalyst"
    )
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [purchase_request.email],
        fail_silently=True,
    )
    purchase_request.download_sent = True
    purchase_request.save(update_fields=["download_sent"])


def template_list(request):
    category_name = request.GET.get("category")
    categories = TemplateCategory.objects.all()
    templates = ExcelTemplate.objects.filter(is_active=True)

    selected_category = None
    if category_name:
        templates = templates.filter(category__name=category_name)
        selected_category = category_name

    context = {
        "categories": categories,
        "templates": templates,
        "selected_category": selected_category,
        "title": "Excel Templates",
    }
    return render(request, "excel_shop/template_list.html", context)


def template_detail(request, slug):
    template_obj = get_object_or_404(ExcelTemplate, slug=slug, is_active=True)
    reviews = template_obj.reviews.filter(approved=True)

    context = {
            "item": template_obj,
            "reviews": reviews,
            "title": template_obj.title,
            "PAYPAL_CLIENT_ID": settings.PAYPAL_CLIENT_ID,
    

    }
    return render(request, "excel_shop/template_detail.html", context)


def purchase_request_view(request, slug):
    template_obj = get_object_or_404(ExcelTemplate, slug=slug, is_active=True)

    if request.method == "POST":
        full_name = request.POST.get("full_name")
        email = request.POST.get("email")
        company = request.POST.get("company", "")
        message = request.POST.get("message", "")
        payment_method = request.POST.get("payment_method", "paypal")

        PurchaseRequest.objects.create(
            template=template_obj,
            full_name=full_name,
            email=email,
            company=company,
            message=message,
            payment_method=payment_method,
        )

        return render(
            request,
            "excel_shop/purchase_request_success.html",
            {"item": template_obj, "title": "Request received"},
        )

    return render(
        request,
        "excel_shop/purchase_request_form.html",
        {"item": template_obj, "title": "Request to buy"},
    )


def paypal_complete_view(request, slug):
    """
    Called from the frontend after PayPal confirms payment.
    Expects JSON with payer info and transaction ID.
    """
    if request.method != "POST":
        return HttpResponseForbidden("Invalid method.")

    template_obj = get_object_or_404(ExcelTemplate, slug=slug, is_active=True)

    full_name = request.POST.get("full_name")
    email = request.POST.get("email")
    transaction_id = request.POST.get("transaction_id")

    pr = PurchaseRequest.objects.create(
        template=template_obj,
        full_name=full_name or "PayPal Buyer",
        email=email,
        payment_method="paypal",
        is_paid=True,
        approved=True,
        provider="PayPal",
        transaction_id=transaction_id or "",
    )

    # Send email with download link
    _send_download_email(pr)

    download_url = pr.get_download_url()
    return JsonResponse({"download_url": download_url})


def secure_download_view(request, token):
    pr = get_object_or_404(PurchaseRequest, download_token=token)

    if not (pr.approved and (pr.is_paid or pr.payment_method == "manual")):
        return HttpResponseForbidden("This download is not approved yet.")

    template_file = pr.template.download_file
    if not template_file:
        raise Http404("File not found")

    return FileResponse(template_file.open("rb"), as_attachment=True, filename=template_file.name)


def submit_review(request, slug):
    template_obj = get_object_or_404(ExcelTemplate, slug=slug, is_active=True)

    if request.method == "POST":
        name = request.POST.get("name")
        rating = int(request.POST.get("rating", 5))
        comment = request.POST.get("comment")

        TemplateReview.objects.create(
            template=template_obj,
            name=name,
            rating=rating,
            comment=comment,
            approved=True,  # or False if you want to moderate
        )

    return redirect(template_obj.get_absolute_url())
